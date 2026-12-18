"""Read bounded, style-preserving worksheet excerpts for saved-file visual QA."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as E
import json

out=Path(__file__).resolve().parent.parent
ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
q=lambda s:'{'+ns+'}'+s
with ZipFile(out/'Pub408-2026-Item-Ledger.xlsx') as original:
    with ZipFile(out/'support/saved-workbook-preview.xlsx','w',ZIP_DEFLATED) as preview:
        for name in original.namelist():
            content=original.read(name)
            if name.startswith('xl/worksheets/sheet') and name.endswith('.xml'):
                tree=E.fromstring(content)
                data=tree.find(q('sheetData'))
                sheet_number=int(name.split('sheet')[-1].split('.')[0])
                for row in list(data):
                    number=int(row.get('r'))
                    if number > (46 if sheet_number==7 else 16):data.remove(row)
                dimension=tree.find(q('dimension'))
                if dimension is not None:dimension.set('ref','A1:AZ46' if sheet_number==7 else 'A1:AZ16')
                content=E.tostring(tree,encoding='utf-8',xml_declaration=True)
            elif name.startswith('xl/tables/') and name.endswith('.xml'):
                tree=E.fromstring(content)
                old=tree.get('ref')
                left,right=old.split(':')
                import re
                start=int(re.sub(r'\D','',left));end=int(re.sub(r'\D','',right))
                bounded_end=max(start,min(end,46 if 'sources' in tree.get('name','') or 'dictionary' in tree.get('name','') else 16))
                new=left+':'+re.sub(r'\d','',right)+str(bounded_end)
                tree.set('ref',new)
                filt=tree.find(q('autoFilter'))
                if filt is not None:filt.set('ref',new)
                content=E.tostring(tree,encoding='utf-8',xml_declaration=True)
            preview.writestr(name,content)
print('Saved XML styles and values preserved in bounded preview for every tab')
