import test from 'node:test';
import assert from 'node:assert/strict';
import { escapeText, statusTone, formatCurrency, formatQuantity, routeFromHash, quantityFields, reviewPrerequisite, canReview, importMatches, importDeltas, sourceAuthority, costPayload } from '../web/ui.js';

test('untrusted engineering evidence cannot create markup', () => {
  assert.equal(escapeText('<img src=x onerror="alert(1)"> & \'review\''), '&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; &#39;review&#39;');
  assert.equal(escapeText(null), '');
});
test('statuses distinguish unresolved release holds from accepted work', () => {
  assert.equal(statusTone('blocking'), 'danger');
  assert.equal(statusTone('accepted'), 'success');
  assert.equal(statusTone('changes_requested'), 'danger');
  assert.equal(statusTone('submitted'), 'warning');
  assert.equal(statusTone('unexpected'), 'neutral');
});
test('display formatting handles exact decimal strings and invalid numbers', () => {
  assert.equal(formatCurrency('1234567.895'), '$1,234,567.90');
  assert.equal(formatCurrency('invalid'), '—');
  assert.equal(formatQuantity('0.000001'), '0.000001');
  assert.equal(formatQuantity('12345.678901'), '12,345.678901');
});
test('hash routes are allowlisted and ignore arbitrary page values', () => {
  assert.equal(routeFromHash('#/quantities'), 'quantities');
  assert.equal(routeFromHash('#estimate'), 'estimate');
  assert.equal(routeFromHash('#/<script>'), 'overview');
  assert.equal(routeFromHash(''), 'overview');
});
test('quantity methods expose dimensions rather than generic quantities', () => {
  assert.deepEqual(quantityFields('area').map(x => x.key), ['length', 'width']);
  assert.deepEqual(quantityFields('volume').map(x => x.key), ['length', 'width', 'depth']);
  assert.equal(quantityFields('asphalt_tonnage').some(x => x.key === 'density_lb_ft3'), true);
});
test('item approval is held until all active quantity evidence is accepted', () => {
  const quantities = [{ item_id: 'i1', active: true, review_status: 'pending' }, { item_id: 'i1', active: false, review_status: 'pending' }];
  assert.match(reviewPrerequisite('item', 'i1', { quantities, items: [] }), /quantity/i);
  quantities[0].review_status = 'accepted';
  assert.equal(reviewPrerequisite('item', 'i1', { quantities, items: [] }), '');
});
test('only assigned reviewer and administrator roles can review', () => {
  assert.equal(canReview('Reviewer'), true);
  assert.equal(canReview('Administrator'), true);
  assert.equal(canReview('Engineer'), false);
  assert.equal(canReview('Unknown'), false);
});
test('item acceptance is held by unresolved findings even with accepted quantities', () => {
  assert.match(reviewPrerequisite('item', 'i1', { quantities: [{ item_id: 'i1', review_status: 'accepted' }], findings: [{ item_id: 'i1', status: 'submitted' }] }), /finding/i);
});
test('discipline review checks only its own cost components', () => {
  assert.equal(reviewPrerequisite('discipline', 'Roadway', { items: [{ discipline: 'Roadway', review_status: 'accepted' }], cost_components: [{ discipline: 'Structures', review_status: 'pending' }] }), '');
});
test('replacement matches preserve stable source identity and item units', () => {
  const items = [{ id: 'i1', item_code: 'P1' }];
  const quantities = [{ id: 'q1', item_id: 'i1', source_id: 'E1', unit: 'SY' }, { id: 'q2', item_id: 'i1', source_id: 'row:2', unit: 'SY' }];
  assert.deepEqual(importMatches([{ item_code: 'P1', source_id: 'E1', unit: 'SY' }, { item_code: 'P1', source_id: 'row:2', unit: 'SY' }, { item_code: 'P1', source_id: 'E2', unit: 'SY' }], quantities, items), { E1: 'q1' });
  assert.deepEqual(importMatches([{ item_code: 'P1', source_id: 'E1', unit: 'CY' }], quantities, items), {});
});
test('source file integrity does not establish verified authority', () => {
  assert.equal(sourceAuthority({ sha256: 'checksum', status: 'verified', verified: false }), 'unverified');
  assert.equal(sourceAuthority({ verified: true }), 'verified');
  assert.equal(sourceAuthority({ verified: 'true' }), 'unverified');
});
test('import differences are exact decimal strings and omitted geometry is preserved', () => {
  const items = [{ id: 'i1', item_code: 'P1' }];
  const quantities = [{ id: 'q1', item_id: 'i1', source_id: 'E1', unit: 'SY', calculated_quantity: '9007199254740993.01', source_import_id: 'A' }, { id: 'q2', item_id: 'i1', source_id: 'E2', unit: 'SY', calculated_quantity: '15.5', source_import_id: 'A' }];
  const delta = importDeltas([{ item_code: 'P1', source_id: 'E1', unit: 'SY', quantity: '9007199254740994.02' }], quantities, items);
  assert.deepEqual(delta.map(d => [d.source_id, d.previous, d.incoming, d.delta, d.status]), [['E1', '9007199254740993.01', '9007199254740994.02', '1.01', 'matched'], ['E2', '15.5', null, null, 'preserved']]);
  assert.equal(importDeltas([{ item_code: 'P1', source_id: 'E2', unit: 'SY', quantity: '12.2500' }], quantities, items)[0].delta, '-3.25');
});
test('import difference does not infer a delta for incompatible units or new sources', () => {
  const rows = importDeltas([{ item_code: 'P1', source_id: 'E1', unit: 'CY', quantity: '5' }, { item_code: 'P1', source_id: 'E3', unit: 'SY', quantity: '2' }], [{ id: 'q1', item_id: 'i1', source_id: 'E1', unit: 'SY', calculated_quantity: '10' }], [{ id: 'i1', item_code: 'P1' }]);
  assert.equal(rows.find(d => d.source_id === 'E1').delta, null);
  assert.equal(rows.find(d => d.source_id === 'E1').status, 'unmatched');
  assert.equal(rows.find(d => d.source_id === 'E3').status, 'new');
});
test('cost revision retains decimal strings and sends explicit inclusive calculation', () => {
  assert.deepEqual(costPayload({ label: 'Allowance', category: 'allowances', discipline: 'Roadway', method: 'percentage', rate: '0.0375', base: 'contract_subtotal', basis: 'inclusive', basis_note: 'Approved scope' }, { revision: 4 }), { label: 'Allowance', name: 'Allowance', category: 'allowances', discipline: 'Roadway', method: 'percentage', rate: '0.0375', base: 'contract_subtotal', basis: 'inclusive', inclusive: true, basis_note: 'Approved scope', expected_revision: 4 });
});
test('a discipline containing only reviewed project costs can be accepted', () => {
  assert.equal(reviewPrerequisite('discipline', 'Estimate', { items: [], cost_components: [{ discipline: 'Estimate', review_status: 'accepted' }] }), '');
});
