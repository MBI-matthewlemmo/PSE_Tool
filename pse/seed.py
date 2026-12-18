"""Explicit local setup. Demo data is engineering illustration, never policy."""
import json
import secrets
from pathlib import Path


def seed_service(service, demo=True):
    with service.db.read() as connection:
        existing = connection.execute('SELECT id FROM users LIMIT 1').fetchone()
    if existing:
        return
    credentials = []
    users = {}
    for username, role in [('engineer', 'Engineer'), ('reviewer', 'Reviewer'), ('administrator', 'Administrator')]:
        password = secrets.token_urlsafe(18)
        users[username] = service.create_user(username, password, role)
        credentials.append(f'{username}: {password}')
    service.root.mkdir(parents=True, exist_ok=True)
    (service.root / 'local-credentials.txt').write_text(
        'PSE Companion local accounts. Keep this file private.\n'
        'These random passwords are generated once; restarting preserves accounts and work.\n\n'
        + '\n'.join(credentials) + '\n', encoding='utf-8')
    admin, engineer = users['administrator'], users['engineer']
    repository = Path(__file__).resolve().parents[1]
    for filename, name, edition in [
        ('408_2026_ie.pdf', 'PennDOT Publication 408 — 2026 initial edition', '2026 initial'),
        ('408_2020_11.pdf', 'PennDOT Publication 408 — 2020 Change 11', '2020 Change 11'),
        ('ECMS_0201_Items.csv', 'Archived ECMS Section 0201 item extract', 'local extract'),
        ('PDDownloadFile.csv', 'Archived District 06 bid-price extract', '2022–2025 local extract')]:
        path = repository / 'Old' / filename
        if path.is_file():
            service.register_source(admin, {'name': name, 'path': str(path), 'version': edition,
                'verified': False, 'authority': 'PennDOT reference; project applicability requires verification',
                'description': 'Preserved local reference. Status, effective dates, amendments, and applicability must be reviewed before use.'})
    manifest = repository / 'resources' / 'manifest.json'
    evidence = []
    if manifest.is_file():
        for file in json.loads(manifest.read_text(encoding='utf-8'))['files']:
            if (repository / file['local_path']).is_file():
                evidence.append(service.register_source(admin, {'name': file['name'], 'path': file['local_path'],
                    'verified': False, 'authority': file['authority'], 'description': 'Byte-identical project example copied with source path and hash in resources/manifest.json.'}))
    if not demo:
        return
    project = service.create_project(engineer, {'name': 'Demonstration · Roadway & signing', 'district': '06',
        'estimate_date': '2026-10-06', 'design_revision': 'Demo A', 'tags': [],
        'description': 'Illustrative quantity workflow. Sample quantities and specifications require engineering review; this is not a construction estimate.', 'demo': True})
    pid = project['id']
    clearing = service.create_item(pid, engineer, {'item_code': '0201-0001', 'description': 'CLEARING AND GRUBBING',
        'unit': 'LS', 'discipline': 'Roadway', 'classification': 'Standard', 'unit_price': '50000',
        'price_basis': 'Illustrative selected price. Compare the archived District 06 history and document project-specific selection.',
        'specification_source': 'Publication 408 Section 201; confirm governing edition and amendments',
        'specification': 'Demo reference only. Engineer must verify and incorporate the governing Section 201 requirements before issuing.',
        'relationships': []})
    service.create_quantity(pid, engineer, {'item_id': clearing['id'], 'label': 'Project-wide clearing scope', 'unit': 'LS',
        'method': 'manual', 'inputs': {'quantity': '1'}, 'location': 'Project wide', 'phase': 'Initial work',
        'design_revision': 'Demo A', 'evidence_note': 'Illustrative lump sum. Document limits, inclusions and the basis of the lump-sum estimate.',
        'source_id': 'demo-clearing-01', 'evidence_ids': [evidence[0]['id']] if evidence else []})
    marking = service.create_item(pid, engineer, {'item_code': 'DEMO-MARKING', 'description': 'Demonstration pavement-marking scope',
        'unit': 'SF', 'discipline': 'Signing & Pavement Marking', 'classification': 'Custom', 'unit_price': '10',
        'price_basis': 'Illustrative unit price; obtain project comparables or a documented build-up.', 'tags': [],
        'specification_source': 'Engineer to select applicable Pub 408 marking reference',
        'specification': '', 'justification': {'reason': 'Demonstrates the custom-item documentation workflow; this is not an assigned PennDOT item number.',
        'measurement_payment': 'Engineer to define measured area, inclusions, and payment before review.'},
        'relationships': [{'item_code': 'DEMO-SURFACE-PREP', 'kind': 'incidental', 'reason': 'Engineering prompt: decide whether surface preparation is included in the selected marking item or paid separately.'}]})
    service.create_quantity(pid, engineer, {'item_id': marking['id'], 'label': 'Marking area example', 'unit': 'SF', 'method': 'area',
        'inputs': {'length': '100', 'width': '0.5', 'input_unit': 'FT'}, 'location': 'Sta 102+50 to 103+50 RT',
        'phase': 'Final condition', 'design_revision': 'Demo A', 'evidence_note': 'Illustration: 100 ft × 0.5 ft. Attach the marked plan and confirm treatment of gaps and overlaps.'})
    service.create_cost(pid, engineer, {'name': 'Demonstration allowance', 'label': 'Demonstration allowance', 'category': 'allowance', 'method': 'fixed',
        'amount': '1000', 'discipline': 'Roadway', 'basis_note': 'Illustrative allowance only; engineer must identify the actual authorized scope and basis.'})
