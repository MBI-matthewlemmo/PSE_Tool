from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json

out=Path(__file__).resolve().parent.parent
files=[out/'Pub408-2026-Item-Ledger.xlsx',out/'Pub408-2026-Ledger.json',*[out/(name+'.csv') for name in ['items','sections','requirements','relationships','bids','sources','coverage']],out/'README.md']
verification=json.loads((out/'support/verification.json').read_text())
assert verification['passed'] and any('saved workbook data cells' in c for c in verification['checks'])
manifest={f.name:{'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files}
(out/'package-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
with ZipFile(out/'Pub408-2026-Ledger-Package.zip','w',ZIP_DEFLATED,compresslevel=6) as z:
    for f in files+[out/'package-manifest.json']:
        z.write(f,f.name)
    z.write(out/'support/verification.json','verification.json')
with ZipFile(out/'Pub408-2026-Ledger-Package.zip') as z:
    assert z.testzip() is None
    for filename,meta in manifest.items():assert hashlib.sha256(z.read(filename)).hexdigest()==meta['sha256']
print('Package verified:',(out/'Pub408-2026-Ledger-Package.zip').stat().st_size,'bytes')
