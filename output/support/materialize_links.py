"""Repair unsupported toolkit HYPERLINK caches as native Excel hyperlinks."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as E
import re

out=Path(__file__).resolve().parent.parent
filename=out/'Pub408-2026-Item-Ledger.xlsx'
main='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
rels='http://schemas.openxmlformats.org/package/2006/relationships'
docrels='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
E.register_namespace('',main);E.register_namespace('r',docrels)
q=lambda s:'{'+main+'}'+s
with ZipFile(filename) as z:payload={n:z.read(n) for n in z.namelist()}
count=0
for i in range(1,8):
    path=f'xl/worksheets/sheet{i}.xml'
    tree=E.fromstring(payload[path])
    relpath=f'xl/worksheets/_rels/sheet{i}.xml.rels'
    reltree=E.fromstring(payload[relpath]) if relpath in payload else E.Element('{'+rels+'}Relationships')
    used={r.get('Id') for r in reltree}
    links=tree.find(q('hyperlinks'))
    if links is None:links=E.Element(q('hyperlinks'))
    for cell in tree.iter(q('c')):
        formula=cell.find(q('f'))
        if formula is None:continue
        match=re.fullmatch(r'HYPERLINK\("([^"\n]*)","([^"\n]*)"\)',formula.text or '')
        if not match:continue
        target,label=match.groups()
        cell.remove(formula)
        for tag in ['v','is']:
            old=cell.find(q(tag))
            if old is not None:cell.remove(old)
        cell.set('t','inlineStr')
        E.SubElement(E.SubElement(cell,q('is')),q('t')).text=label
        attr={'ref':cell.get('r'),'display':label}
        if target.startswith('#'):attr['location']=target[1:]
        else:
            ident='rIdLedger'+str(count+1)
            while ident in used:ident+='x'
            used.add(ident)
            E.SubElement(reltree,'{'+rels+'}Relationship',{'Id':ident,'Type':docrels+'/hyperlink','Target':target,'TargetMode':'External'})
            attr['{'+docrels+'}id']=ident
        E.SubElement(links,q('hyperlink'),attr)
        count+=1
    if list(links) and tree.find(q('hyperlinks')) is None:
        # Worksheet schema: hyperlinks follows table/filter and precedes print settings.
        before=next((j for j,c in enumerate(tree) if c.tag in [q(t) for t in ['printOptions','pageMargins','pageSetup','headerFooter','drawing','tableParts','extLst']]),len(tree))
        tree.insert(before,links)
    payload[path]=E.tostring(tree,encoding='utf-8',xml_declaration=True)
    if list(reltree):payload[relpath]=E.tostring(reltree,encoding='utf-8',xml_declaration=True)
temporary=filename.with_suffix('.native-links.xlsx')
for path,content in list(payload.items()):
    if path.startswith('xl/tables/') and path.endswith('.xml'):
        tree=E.fromstring(content)
        if tree.find(q('autoFilter')) is None:
            tree.insert(0,E.Element(q('autoFilter'),{'ref':tree.get('ref')}))
            payload[path]=E.tostring(tree,encoding='utf-8',xml_declaration=True)
with ZipFile(temporary,'w',ZIP_DEFLATED) as z:
    for path,content in payload.items():z.writestr(path,content)
temporary.replace(filename)
print('Native Excel hyperlinks:',count)
