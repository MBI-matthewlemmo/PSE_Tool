import base64
import shutil
import uuid
import unittest
from pathlib import Path

from pse.service import PSEService, Conflict, Forbidden, Validation


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        test_root = Path(__file__).resolve().parents[1] / 'tmp' / 'tests'
        test_root.mkdir(parents=True, exist_ok=True)
        self.temp = test_root / uuid.uuid4().hex
        self.temp.mkdir()
        self.service = PSEService(self.temp, seed=False)
        self.engineer = self.service.create_user('engineer', 'testing-password-1', 'Engineer')
        self.reviewer = self.service.create_user('reviewer', 'testing-password-2', 'Reviewer')
        self.project = self.service.create_project(self.engineer, {'name': 'Test roadway', 'district': '06', 'estimate_date': '2026-10-06'})
        self.pid = self.project['id']

    def tearDown(self):
        shutil.rmtree(self.temp)

    def create_item(self, **extra):
        values = {'item_code': '0201-0001', 'description': 'Clearing', 'classification': 'Standard', 'unit': 'LS', 'discipline': 'Roadway', 'unit_price': '1000', 'price_basis': 'Reviewed historical comparison', 'specification': 'Reference to approved project specifications', 'specification_source': 'Pub 408/2026 Section 201', **extra}
        return self.service.create_item(self.pid, self.engineer, values)

    def quantity(self, item):
        return self.service.create_quantity(self.pid, self.engineer, {'item_id': item['id'], 'label': 'Site allowance', 'method': 'manual', 'inputs': {'quantity': '1'}, 'unit': 'LS', 'location': 'Project wide', 'design_revision': 'Design A', 'evidence_note': 'Measured and checked against plan sheet 1'})

    def approve(self, item, q):
        self.record_review(self.reviewer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': q['revision'], 'decision': 'accepted', 'comment': 'Checked calculation and evidence'})
        self.record_review(self.reviewer, {'kind': 'item', 'subject_id': item['id'], 'revision': item['revision'], 'decision': 'accepted', 'comment': 'Checked specification and price'})
        self.record_review(self.reviewer, {'kind': 'discipline', 'subject_id': 'Roadway', 'decision': 'accepted', 'comment': 'Discipline complete'})

    def record_review(self, actor, values):
        collection = {'quantity': 'quantities', 'item': 'items', 'cost': 'cost_components', 'discipline': 'disciplines'}[values['kind']]
        current = next(v for v in self.service.detail(self.pid)[collection] if v['id'] == values['subject_id'])
        return self.service.review(self.pid, actor, {'fingerprint': current['fingerprint'], **values})

    def test_self_approval_rejected(self):
        item = self.create_item(); q = self.quantity(item)
        with self.assertRaises(Forbidden):
            self.service.review(self.pid, self.engineer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': q['revision'], 'decision': 'accepted'})

    def test_stale_item_revision_rejected(self):
        item = self.create_item()
        self.service.update_item(self.pid, item['id'], self.engineer, {'expected_revision': 1, 'unit_price': '1200'})
        with self.assertRaises(Conflict):
            self.service.update_item(self.pid, item['id'], self.engineer, {'expected_revision': 1, 'unit_price': '1300'})

    def test_release_requires_current_approval_and_is_idempotent(self):
        item = self.create_item(); q = self.quantity(item)
        with self.assertRaises(Validation):
            self.service.release(self.pid, self.engineer, {'expected_version': self.service.project(self.pid)['version'], 'idempotency_key': 'release-1'})
        self.approve(item,q)
        values = {'expected_version': self.service.project(self.pid)['version'], 'idempotency_key': 'release-1'}
        release = self.service.release(self.pid, self.engineer, values)
        repeated = self.service.release(self.pid, self.engineer, values)
        self.assertEqual(release['id'], repeated['id'])
        self.assertEqual(release['snapshot']['totals']['bid_total'], '1000.00')

    def test_price_change_preserves_quantity_review_and_reopens_item(self):
        item = self.create_item(); q = self.quantity(item); self.approve(item,q)
        self.service.update_item(self.pid,item['id'],self.engineer,{'expected_revision':1,'unit_price':'1200'})
        detail = self.service.detail(self.pid)
        self.assertEqual(detail['quantities'][0]['review_status'],'accepted')
        self.assertEqual(detail['items'][0]['review_status'],'pending')
        self.assertEqual(detail['disciplines'][0]['review_status'],'pending')

    def test_quantity_change_reopens_dependent_reviews(self):
        item=self.create_item(); q=self.quantity(item); self.approve(item,q)
        self.service.update_quantity(self.pid,q['id'],self.engineer,{'expected_revision':1,'inputs':{'quantity':'2'},'change_reason':'Updated site limits'})
        detail=self.service.detail(self.pid)
        self.assertEqual(detail['quantities'][0]['review_status'],'pending')
        self.assertEqual(detail['items'][0]['review_status'],'pending')
        self.assertEqual(detail['totals']['bid_total'],'2000.00')

    def test_custom_item_cannot_clear_hold_with_unreviewed_fields(self):
        item=self.create_item(classification='Custom',justification={'reason':'Standard is unsuitable','benefit':'Longer lifecycle','measurement_payment':'Lump sum','supporting_references':'Design note 1'})
        self.quantity(item)
        self.assertTrue(any(f['severity']=='blocking' and f['status']!='resolved' for f in self.service.detail(self.pid)['findings']))

    def test_import_is_staged_preserved_and_deduplicated(self):
        text='item_code,description,quantity,unit,source_id,location\n0201-0001,Clearing,1,LS,E1,Project wide\n'
        staged=self.service.stage_import(self.pid,self.engineer,{'filename':'export.csv','text':text,'design_revision':'A'})
        again=self.service.stage_import(self.pid,self.engineer,{'filename':'export.csv','text':text,'design_revision':'A'})
        self.assertEqual(staged['id'],again['id'])
        self.assertEqual(len(self.service.detail(self.pid)['quantities']),0)
        self.service.apply_import(self.pid,staged['id'],self.engineer,{'mode':'replace','reason':'Initial import'})
        with self.assertRaises(Conflict):
            self.service.apply_import(self.pid,staged['id'],self.engineer,{'mode':'supplement','reason':'Accidental retry'})
        self.assertEqual(self.service.import_source(self.pid,staged['id']),text)

    def test_project_data_survives_reopening(self):
        self.create_item()
        reopened=PSEService(self.temp,seed=False)
        self.assertEqual(len(reopened.detail(self.pid)['items']),1)

    def test_login_logout_and_database_role_authorization(self):
        session = self.service.login('engineer', 'testing-password-1')
        self.assertEqual(self.service.authenticate(session['token'])['id'], self.engineer['id'])
        self.service.logout(session['token'])
        with self.assertRaises(Forbidden):
            self.service.authenticate(session['token'])
        with self.assertRaises(Forbidden):
            self.service.login('engineer', 'incorrect-password')
        forged = {**self.engineer, 'role': 'Reviewer'}
        item = self.create_item(); q = self.quantity(item)
        with self.assertRaises(Forbidden):
            self.service.review(self.pid, forged, {'kind': 'quantity', 'subject_id': q['id'], 'revision': 1, 'decision': 'accepted'})

    def test_item_and_discipline_require_child_reviews(self):
        item = self.create_item(); q = self.quantity(item)
        with self.assertRaises(Validation):
            self.record_review(self.reviewer, {'kind': 'item', 'subject_id': item['id'], 'revision': 1, 'decision': 'accepted'})
        with self.assertRaises(Validation):
            self.record_review(self.reviewer, {'kind': 'discipline', 'subject_id': 'Roadway', 'decision': 'accepted'})

    def test_stale_item_fingerprint_rejected_after_quantity_edit(self):
        item = self.create_item(); q = self.quantity(item)
        before = self.service.detail(self.pid)['items'][0]['fingerprint']
        self.service.update_quantity(self.pid, q['id'], self.engineer, {'expected_revision': 1, 'inputs': {'quantity': '2'}, 'change_reason': 'Plan change'})
        q2 = self.service.detail(self.pid)['quantities'][0]
        self.record_review(self.reviewer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': 2, 'decision': 'accepted'})
        with self.assertRaises(Conflict):
            self.service.review(self.pid, self.reviewer, {'kind': 'item', 'subject_id': item['id'], 'revision': 1, 'fingerprint': before, 'decision': 'accepted'})
        self.assertEqual(q2['calculated_quantity'], '2')

    def test_cost_component_reopens_discipline_and_requires_review(self):
        item = self.create_item(); q = self.quantity(item); self.approve(item, q)
        cost = self.service.create_cost(self.pid, self.engineer, {'name': 'Contingency', 'kind': 'contingency', 'amount': '100', 'discipline': 'Roadway', 'basis': 'Risk allowance'})
        detail = self.service.detail(self.pid)
        self.assertFalse(detail['readiness']['ready'])
        self.assertEqual(detail['disciplines'][0]['review_status'], 'pending')
        self.assertEqual(detail['totals']['project_total'], '1100.00')
        self.record_review(self.reviewer, {'kind': 'cost', 'subject_id': cost['id'], 'revision': 1, 'decision': 'accepted'})
        self.record_review(self.reviewer, {'kind': 'discipline', 'subject_id': 'Roadway', 'decision': 'accepted'})
        self.assertTrue(self.service.detail(self.pid)['readiness']['ready'])

    def test_custom_disposition_requires_documents_and_current_revision(self):
        item = self.create_item(classification='Custom', specification='', justification='')
        self.quantity(item)
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'custom-docs')
        with self.assertRaises(Validation):
            self.service.disposition(self.pid, self.reviewer, {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'accepted', 'reason': 'Checked'})
        updated = self.service.update_item(self.pid, item['id'], self.engineer, {'expected_revision': 1, 'specification': 'Attached specification', 'justification': {'reason': 'Needed', 'benefit': 'Durable', 'measurement_payment': 'LS', 'supporting_references': 'Design note 1'}})
        with self.assertRaises(Conflict):
            self.service.disposition(self.pid, self.reviewer, {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'accepted', 'reason': 'Old review'})
        current = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'custom-docs')
        self.service.disposition(self.pid, self.reviewer, {'finding_id': current['id'], 'fingerprint': current['fingerprint'], 'decision': 'accepted', 'reason': 'Reviewed mandatory specification and justification', 'evidence': 'Design note 1'})
        self.assertEqual(next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'custom-docs')['status'], 'resolved')
        self.assertEqual(updated['revision'], 2)

    def test_import_duplicate_source_id_rolls_back_and_replace_needs_match(self):
        staged = self.service.stage_import(self.pid, self.engineer, {'filename': 'duplicates.csv', 'text': 'item_code,description,quantity,unit,source_id\n0201-0001,Clearing,1,LS,E1\n0201-0001,Clearing,2,LS,E1\n', 'design_revision': 'A'})
        with self.assertRaises(Validation):
            self.service.apply_import(self.pid, staged['id'], self.engineer, {'mode': 'replace', 'reason': 'Initial'})
        self.assertEqual(self.service.detail(self.pid)['items'], [])
        first = self.service.stage_import(self.pid, self.engineer, {'filename': 'one.csv', 'text': 'item_code,description,quantity,unit,source_id\n0201-0001,Clearing,1,LS,E2\n', 'design_revision': 'A'})
        self.service.apply_import(self.pid, first['id'], self.engineer, {'mode': 'replace', 'reason': 'Initial'})
        second = self.service.stage_import(self.pid, self.engineer, {'filename': 'two.csv', 'text': 'item_code,description,quantity,unit,source_id\n0201-0001,Clearing,3,LS,E2\n', 'design_revision': 'B'})
        with self.assertRaises(Validation):
            self.service.apply_import(self.pid, second['id'], self.engineer, {'mode': 'replace', 'reason': 'Revised'})
        self.assertEqual(self.service.detail(self.pid)['quantities'][0]['calculated_quantity'], '1')

    def test_release_retry_does_not_bypass_role_and_snapshot_is_immutable(self):
        item = self.create_item(); q = self.quantity(item); self.approve(item, q)
        values = {'expected_version': self.service.project(self.pid)['version'], 'idempotency_key': 'immutable'}
        release = self.service.release(self.pid, self.engineer, values)
        with self.assertRaises(Forbidden):
            self.service.release(self.pid, self.reviewer, values)
        self.service.update_item(self.pid, item['id'], self.engineer, {'expected_revision': 1, 'unit_price': '1500'})
        old = self.service.detail(self.pid)['releases'][0]
        self.assertEqual(old['snapshot']['totals']['bid_total'], '1000.00')
        self.assertEqual(old['snapshot_hash'], release['snapshot_hash'])

    def test_registered_sources_rules_and_price_evidence(self):
        administrator = self.service.create_user('admin', 'testing-password-3', 'Administrator')
        source = self.service.register_source(administrator, {'name': 'Example decision guide', 'path': 'resources/manifest.json', 'authority': 'Example', 'version': '1', 'verified': False})
        rule = self.service.register_rule(administrator, {'source_id': source['id'], 'version': '1', 'key': 'configured-associated', 'type': 'related', 'match': {'tags': ['guide']}, 'target_item_code': 'EXAMPLE-2', 'title': 'Review associated item', 'basis': 'Example only', 'required_action': 'Record scope decision'})
        self.assertEqual(rule['source_id'], source['id'])
        self.assertTrue(any(s['id'] == source['id'] for s in self.service.sources()))
        self.assertTrue(self.service.catalog('0201'))
        item = self.create_item()
        self.assertIn('suggested_price', self.service.price_suggestion(self.pid, item['id']))

    def test_ui_field_names_and_recommendation_submission_are_supported(self):
        item = self.create_item(tags=['paving'])
        self.quantity(item)
        cost = self.service.create_cost(self.pid, self.engineer, {'label': 'Allowance', 'category': 'allowances', 'method': 'percentage', 'rate': '0.1', 'basis': 'subtotal', 'basis_note': 'Design risk basis'})
        self.assertEqual(cost['label'], 'Allowance')
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'paving-index')
        values = {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'reason_code': 'engineering_judgment', 'reason': 'Index excluded', 'evidence': 'Contract reference', 'resolution': 'submitted'}
        self.service.disposition(self.pid, self.engineer, values)
        self.assertEqual(next(f for f in self.service.detail(self.pid)['findings'] if f['id'] == finding['id'])['status'], 'submitted')
        self.service.disposition(self.pid, self.reviewer, {**values, 'resolution': 'resolved'})
        self.assertEqual(next(f for f in self.service.detail(self.pid)['findings'] if f['id'] == finding['id'])['status'], 'resolved')

    def test_proprietary_classification_always_requires_independent_applicability(self):
        item = self.create_item(classification='Proprietary', description='Example device')
        self.quantity(item)
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'proprietary-applicability')
        self.assertEqual(finding['severity'], 'blocking')

    def test_original_binary_import_is_preserved_and_synthetic_id_cannot_replace(self):
        text = 'item_code,description,quantity,unit\n0201-0001,Clearing,1,LS\n'
        raw = b'original-workbook-bytes'
        staged = self.service.stage_import(self.pid, self.engineer, {'filename': 'original.xlsx', 'text': text, 'original_base64': base64.b64encode(raw).decode(), 'design_revision': 'A'})
        self.assertEqual(self.service.import_original(self.pid, staged['id'])['bytes'], raw)
        self.service.apply_import(self.pid, staged['id'], self.engineer, {'mode': 'replace', 'reason': 'Initial'})
        q = self.service.detail(self.pid)['quantities'][0]
        next_import = self.service.stage_import(self.pid, self.engineer, {'filename': 'changed.csv', 'text': text.replace(',1,LS', ',2,LS'), 'design_revision': 'B'})
        with self.assertRaises(Validation):
            self.service.apply_import(self.pid, next_import['id'], self.engineer, {'mode': 'replace', 'reason': 'Changed', 'matches': {'row:2': q['id']}})

    def test_replace_explicit_match_keeps_history_and_unmatched_geometry(self):
        first = self.service.stage_import(self.pid, self.engineer, {'filename': 'A.csv', 'text': 'item_code,description,quantity,unit,source_id\n0201-0001,Clearing,1,LS,E1\n0201-0001,Clearing,2,LS,E2\n', 'design_revision': 'A'})
        self.service.apply_import(self.pid, first['id'], self.engineer, {'mode': 'replace', 'reason': 'Initial'})
        q = next(q for q in self.service.detail(self.pid)['quantities'] if q['source_id'] == 'E1')
        revision = self.service.stage_import(self.pid, self.engineer, {'filename': 'B.csv', 'text': 'item_code,description,quantity,unit,source_id\n0201-0001,Clearing,3,LS,E1\n', 'design_revision': 'B'})
        self.service.apply_import(self.pid, revision['id'], self.engineer, {'mode': 'replace', 'reason': 'Revised scope', 'matches': {'E1': q['id']}})
        self.assertEqual(self.service.detail(self.pid)['items'][0]['quantity'], '5')
        self.assertEqual(len(self.service.history(self.pid, q['id'])), 2)

    def test_quantity_rejection_reopens_previously_accepted_item(self):
        item = self.create_item(); q = self.quantity(item); self.approve(item, q)
        self.record_review(self.reviewer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': 1, 'decision': 'changes_requested', 'comment': 'Evidence needs recheck'})
        self.assertEqual(self.service.detail(self.pid)['items'][0]['review_status'], 'pending')
        self.record_review(self.reviewer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': 1, 'decision': 'accepted', 'comment': 'Rechecked'})
        self.assertEqual(self.service.detail(self.pid)['items'][0]['review_status'], 'pending')

    def test_administrator_cannot_approve_parent_of_own_quantity(self):
        administrator = self.service.create_user('admin', 'testing-password-3', 'Administrator')
        item = self.create_item()
        q = self.service.create_quantity(self.pid, administrator, {'item_id': item['id'], 'label': 'Admin measurement', 'method': 'manual', 'inputs': {'quantity': '1'}, 'unit': 'LS', 'design_revision': 'A', 'evidence_note': 'Plan 1'})
        self.record_review(self.reviewer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': 1, 'decision': 'accepted'})
        with self.assertRaises(Forbidden):
            self.record_review(administrator, {'kind': 'item', 'subject_id': item['id'], 'revision': 1, 'decision': 'accepted'})

    def test_review_requires_dependency_fingerprint(self):
        item = self.create_item(); q = self.quantity(item)
        with self.assertRaises(Conflict):
            self.service.review(self.pid, self.reviewer, {'kind': 'quantity', 'subject_id': q['id'], 'revision': 1, 'decision': 'accepted'})

    def test_disposition_requires_evidence_and_external_approval_reference(self):
        item = self.create_item(tags=['paving']); self.quantity(item)
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'paving-index')
        values = {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'not_applicable', 'reason': 'Reviewed applicability'}
        with self.assertRaises(Validation):
            self.service.disposition(self.pid, self.reviewer, values)
        with self.assertRaises(Validation):
            self.service.disposition(self.pid, self.reviewer, {**values, 'evidence': 'Contract reference', 'external_approval_required': True})
        with self.assertRaises(Validation):
            self.service.disposition(self.pid, self.reviewer, {**values, 'evidence': 'Contract reference', 'external_approval_required': True, 'approval_reference': 'Concurrence'})
        self.service.disposition(self.pid, self.reviewer, {**values, 'evidence': 'Contract reference', 'external_approval_required': True, 'approval_reference': 'Written concurrence dated 2026-10-06', 'approval_evidence': 'Preserved approval correspondence'})

    def test_container_and_none_custom_document_values_do_not_clear_hold(self):
        for invalid in (None, {}, [], True):
            item = self.create_item(classification='Custom', justification={'reason': invalid, 'benefit': 'Benefit', 'measurement_payment': 'LS', 'supporting_references': 'Note'})
            self.quantity(item)
            finding = next(f for f in self.service.detail(self.pid)['findings'] if f['item_id'] == item['id'] and f['key'] == 'custom-docs')
            with self.assertRaises(Validation):
                self.service.disposition(self.pid, self.reviewer, {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'accepted', 'reason': 'Checked', 'evidence': 'Note'})

    def test_unrelated_item_edit_preserves_resolved_disposition(self):
        item = self.create_item(classification='Custom', justification={'reason': 'Needed', 'benefit': 'Benefit', 'measurement_payment': 'LS', 'supporting_references': 'Note'})
        self.quantity(item)
        other = self.create_item(item_code='OTHER-1')
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['item_id'] == item['id'] and f['key'] == 'custom-docs')
        self.service.disposition(self.pid, self.reviewer, {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'accepted', 'reason': 'Checked', 'evidence': 'Note'})
        self.service.update_item(self.pid, other['id'], self.engineer, {'expected_revision': 1, 'unit_price': '2000'})
        current = next(f for f in self.service.detail(self.pid)['findings'] if f['id'] == finding['id'])
        self.assertEqual(current['status'], 'resolved')
        self.assertEqual(current['fingerprint'], finding['fingerprint'])

    def test_scalar_justification_cannot_replace_required_structured_fields(self):
        item = self.create_item(classification='Custom', justification='Some justification')
        self.quantity(item)
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'custom-docs')
        with self.assertRaises(Validation):
            self.service.disposition(self.pid, self.reviewer, {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'accepted', 'reason': 'Checked', 'evidence': 'Note'})

    def test_source_local_path_cannot_override_valid_registered_path(self):
        source = self.service.register_source(self.engineer, {'name': 'Safe evidence', 'path': 'resources/manifest.json', 'local_path': '../outside.txt'})
        self.assertEqual(source.get('local_path', source['path']), source['path'])

    def test_revised_disposition_reopens_current_item_review(self):
        item = self.create_item(classification='Custom', justification={'reason': 'Needed', 'benefit': 'Benefit', 'measurement_payment': 'LS', 'supporting_references': 'Note'})
        q = self.quantity(item)
        finding = next(f for f in self.service.detail(self.pid)['findings'] if f['key'] == 'custom-docs')
        values = {'finding_id': finding['id'], 'fingerprint': finding['fingerprint'], 'decision': 'accepted', 'reason': 'Checked', 'evidence': 'Note'}
        self.service.disposition(self.pid, self.reviewer, values)
        self.approve(item, q)
        self.service.disposition(self.pid, self.reviewer, {**values, 'reason': 'Revised independent decision'})
        self.assertEqual(self.service.detail(self.pid)['items'][0]['review_status'], 'pending')

    def test_imported_quantity_metadata_is_immutable_and_override_is_categorized(self):
        staged = self.service.stage_import(self.pid, self.engineer, {'filename': 'A.csv', 'text': 'item_code,description,quantity,unit,source_id\n0201-0001,Clearing,1,LS,E1\n', 'design_revision': 'A'})
        self.service.apply_import(self.pid, staged['id'], self.engineer, {'mode': 'replace', 'reason': 'Initial'})
        q = self.service.detail(self.pid)['quantities'][0]
        for key in ('source_id', 'source_import_id', 'import_id', 'source_hash', 'synthetic_source_id'):
            with self.assertRaises(Validation):
                self.service.update_quantity(self.pid, q['id'], self.engineer, {'expected_revision': 1, 'change_reason': 'Edited', key: 'forged'})
        with self.assertRaises(Validation):
            self.service.update_quantity(self.pid, q['id'], self.engineer, {'expected_revision': 1, 'change_reason': 'Edited measurement', 'inputs': {'quantity': '2'}})
        updated = self.service.update_quantity(self.pid, q['id'], self.engineer, {'expected_revision': 1, 'change_reason': 'Design revision correction', 'inputs': {'quantity': '2'}, 'override_category': 'measurement_correction'})
        self.assertEqual(updated['source_hash'], q['source_hash'])
        self.assertEqual(updated['calculated_quantity'], '2')

    def test_calculated_provenance_cannot_be_attached_to_new_manual_quantity(self):
        item = self.create_item()
        with self.assertRaises(Validation):
            self.service.create_quantity(self.pid, self.engineer, {'item_id': item['id'], 'label': 'Forged origin', 'unit': 'LS', 'method': 'manual', 'inputs': {'quantity': '1'}, 'import_id': 'not-a-real-import', 'source_hash': 'forged'})

    def test_estimate_aggregation_preserves_long_decimal_quantities(self):
        item = self.create_item(unit_price='1')
        exact = '0.123456789012345678901234567890123456789'
        self.service.create_quantity(self.pid, self.engineer, {'item_id': item['id'], 'label': 'Exact measure', 'unit': 'LS', 'method': 'manual', 'inputs': {'quantity': exact}})
        self.assertEqual(self.service.detail(self.pid)['items'][0]['quantity'], exact)

    def test_bid_import_cannot_verify_source_authority_as_engineer(self):
        text = 'contract_id,bidder_id,line_id,item_code,unit,district,letting_date,quantity,unit_price\nC1,B1,L1,0201-0001,LS,06,2026-01-01,1,1000\n'
        with self.assertRaises(Forbidden):
            self.service.import_bids(self.engineer, text, {'name': 'Invented authority', 'url': 'https://example.com/reference', 'verified': True})

    def test_cost_method_switches_discard_incompatible_fields(self):
        item = self.create_item(); self.quantity(item)
        cost = self.service.create_cost(self.pid, self.engineer, {'label': 'Allowance', 'category': 'allowances', 'method': 'percentage', 'rate': '0.1', 'basis': 'inclusive', 'basis_note': 'Design risk'})
        fixed = self.service.update_cost(self.pid, cost['id'], self.engineer, {'expected_revision': 1, 'method': 'fixed', 'amount': '75', 'basis_note': 'Fixed risk budget'})
        self.assertEqual(fixed['method'], 'fixed')
        self.assertEqual(self.service.detail(self.pid)['cost_components'][0]['calculated_amount'], '75.00')
        for field in ('rate', 'base', 'inclusive', 'basis'):
            self.assertNotIn(field, fixed)
        percentage = self.service.update_cost(self.pid, cost['id'], self.engineer, {'expected_revision': 2, 'method': 'percentage', 'rate': '0.1', 'basis': 'subtotal', 'base': 'bid_total'})
        self.assertEqual(percentage['method'], 'percentage')
        self.assertNotIn('amount', percentage)
        self.assertEqual(self.service.detail(self.pid)['cost_components'][0]['calculated_amount'], '100.00')
        inclusive = self.service.update_cost(self.pid, cost['id'], self.engineer, {'expected_revision': 3, 'method': 'percentage', 'basis': 'inclusive'})
        self.assertEqual(self.service.detail(self.pid)['cost_components'][0]['calculated_amount'], '111.11')
        self.service.update_cost(self.pid, cost['id'], self.engineer, {'expected_revision': inclusive['revision'], 'method': 'percentage', 'basis': 'subtotal'})
        self.assertEqual(self.service.detail(self.pid)['cost_components'][0]['calculated_amount'], '100.00')

    def test_base_estimate_separates_contingency(self):
        item = self.create_item(); self.quantity(item)
        self.service.create_cost(self.pid, self.engineer, {'name': 'Allowance', 'kind': 'allowance', 'amount': '100'})
        self.service.create_cost(self.pid, self.engineer, {'name': 'Contingency', 'kind': 'contingency', 'amount': '50'})
        self.service.create_cost(self.pid, self.engineer, {'name': 'Non-bid', 'kind': 'non_bid', 'amount': '25'})
        totals = self.service.detail(self.pid)['totals']
        self.assertEqual(totals['base_estimate'], '1100.00')
        self.assertEqual(totals['contract_total'], '1150.00')
        self.assertEqual(totals['project_total'], '1175.00')


if __name__ == '__main__':
    unittest.main()
