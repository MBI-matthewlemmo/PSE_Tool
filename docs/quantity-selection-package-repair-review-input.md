# Packaging repair review input

Read docs/quantity-selection-corruption-repair.md for diagnosis, source constraints and test evidence. Native opening is pending. New-file/current-finalizer excerpt package, with exact snapshot files inspected independently.

## workbooks/quantity-standard/support/finalize-selection-workflow.py
```
"""Preserve the original package and complete artifact-tool's missing serialization.
Only engine-derived caches are copied. Original untouched native objects stay intact.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as E
import json,copy,re,hashlib,importlib.util,posixpath
ROOT=Path(__file__).resolve().parent.parent
N='http://schemas.openxmlformats.org/spreadsheetml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';P='http://schemas.openxmlformats.org/package/2006/relationships';C='http://schemas.openxmlformats.org/package/2006/content-types'
E.register_namespace('',N);E.register_namespace('r',R)
for prefix,uri in [('mc','http://schemas.openxmlformats.org/markup-compatibility/2006'),('x15','http://schemas.microsoft.com/office/spreadsheetml/2010/11/main'),('xr','http://schemas.microsoft.com/office/spreadsheetml/2014/revision'),('xr2','http://schemas.microsoft.com/office/spreadsheetml/2015/revision2'),('xr6','http://schemas.microsoft.com/office/spreadsheetml/2016/revision6'),('xr10','http://schemas.microsoft.com/office/spreadsheetml/2016/revision10'),('x14ac','http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac')]:E.register_namespace(prefix,uri)
q=lambda x:'{'+N+'}'+x
def load(p):
 with ZipFile(p) as z:return {n:z.read(n) for n in z.namelist()}
source=load(ROOT/'PSE-Quantity-Browser.xlsx');auth=load(ROOT/'support/selection-authored.xlsx');result=dict(source)
contract=json.loads((ROOT/'selection-contract.json').read_text());forms=json.loads((ROOT/'support/selection-native-formulas.json').read_text());caches=json.loads((ROOT/'support/selection-calculated-values.json').read_text());changes={(x['sheet'],x['address']) for x in json.loads((ROOT/'support/selection-changes.json').read_text())}
formula={(x['sheet'],x['address']):x['formula'] for x in forms};cache={(x['sheet'],x['address']):x['value'] for x in caches}
spec=importlib.util.spec_from_file_location('serialize',ROOT/'support/excel-formula-serialization.py');serializer=importlib.util.module_from_spec(spec);spec.loader.exec_module(serializer)
ss=[''.join(e.itertext()) for e in E.fromstring(auth.get('xl/sharedStrings.xml',b'<sst/>')).findall(q('si'))]
def workbook(files):
 w=E.fromstring(files['xl/workbook.xml']);rels=E.fromstring(files['xl/_rels/workbook.xml.rels']);rt={e.get('Id'):e.get('Target') for e in rels};s={}
 for e in w.find(q('sheets')):
  p=rt[e.get('{'+R+'}id')];s[e.get('name')]=p.lstrip('/') if p.startswith('/') else posixpath.normpath('xl/'+p)
 return w,rels,s
sw,sr,sm=workbook(source);aw,ar,am=workbook(auth)
# Append exported styles to the original style collection so untouched native styles
# retain their exact indexes and original drawings/fonts remain valid.
st=E.fromstring(source['xl/styles.xml']);at=E.fromstring(auth['xl/styles.xml']);offsets={}
numMap={};sn=st.find(q('numFmts'));an=at.find(q('numFmts'))
if sn is None:sn=E.Element(q('numFmts'),{'count':'0'});st.insert(0,sn)
used=[int(n.get('numFmtId')) for n in sn];nextNum=max([163]+used)+1
if an is not None:
 for e in an:
  old=int(e.get('numFmtId'));numMap[old]=nextNum;node=copy.deepcopy(e);node.set('numFmtId',str(nextNum));sn.append(node);nextNum+=1
sn.set('count',str(len(sn)))
for name in ['fonts','fills','borders','cellStyleXfs','cellXfs','dxfs']:
 dst=st.find(q(name));src=at.find(q(name))
 if dst is None:dst=E.SubElement(st,q(name),{'count':'0'})
 offsets[name]=len(dst)
 if src is not None:
  for e in src:
   n=copy.deepcopy(e)
   if name in ['cellStyleXfs','cellXfs']:
    for attr,target in [('fontId','fonts'),('fillId','fills'),('borderId','borders'),('xfId','cellStyleXfs')]:
     if attr in n.attrib:n.set(attr,str(int(n.get(attr))+offsets[target]))
    if int(n.get('numFmtId','0')) in numMap:n.set('numFmtId',str(numMap[int(n.get('numFmtId'))]))
   dst.append(n)
 dst.set('count',str(len(dst)))
result['xl/styles.xml']=E.tostring(st,encoding='utf-8',xml_declaration=True)
def remap(root):
 for c in root.iter(q('c')):
  if c.get('s') is not None:c.set('s',str(int(c.get('s'))+offsets['cellXfs']))
  if c.get('t')=='s':
   v=c.find(q('v'));value=ss[int(v.text)] if v is not None else '';c.remove(v);c.set('t','inlineStr');E.SubElement(E.SubElement(c,q('is')),q('t')).text=value
 for node in root.iter():
  if node.get('dxfId') is not None:node.set('dxfId',str(int(node.get('dxfId'))+offsets['dxfs']))
 return root
def set_cache(c,value):
 for e in list(c):
  if e.tag in [q('v'),q('is')]:c.remove(e)
 if isinstance(value,(int,float)) and not isinstance(value,bool):c.attrib.pop('t',None);E.SubElement(c,q('v')).text=str(value)
 elif isinstance(value,bool):c.set('t','b');E.SubElement(c,q('v')).text='1' if value else '0'
 else:
  if isinstance(value,str) and re.fullmatch(r'#(?:REF!|DIV/0!|VALUE!|NAME\?|N/A|NUM!|NULL!|SPILL!|CALC!)',value):raise ValueError('Calculated error at '+c.get('r')+': '+value)
  c.set('t','str');E.SubElement(c,q('v')).text='' if value is None else str(value)
tableByName={}
for p,b in source.items():
 if p.startswith('xl/tables/') and p.endswith('.xml'):tableByName[E.fromstring(b).get('name')]=p
newTableNum=max(int(re.search(r'table(\d+)',p).group(1)) for p in tableByName.values())+1
authTables={};authTableRoots={}
for p,b in auth.items():
 if p.startswith('xl/tables/') and p.endswith('.xml'):
  t=E.fromstring(b);authTables[p]=t.get('name');authTableRoots[t.get('name')]=t
for t in contract['tables']:
 if not t.get('changed'):continue
 name=t['name'];tr=copy.deepcopy(authTableRoots[name])
 if name not in tableByName:tableByName[name]=f'xl/tables/table{newTableNum}.xml';newTableNum+=1
 tr.set('id',re.search(r'table(\d+)',tableByName[name]).group(1))
 for i,column in enumerate(tr.find(q('tableColumns'))):
  for e in list(column):
   if e.tag==q('calculatedColumnFormula'):column.remove(e)
  address='';v=t['startCol']+i
  while v:v,r=divmod(v-1,26);address=chr(65+r)+address
  f=formula.get((t['sheet'],address+str(t['startRow']+1)))
  # Mixed legacy/workflow tables have different current-row formulas. Avoid a single
  # calculatedColumnFormula overriding either branch; manual extension is documented.
  mixed=t['name'] in ['tblItems','tblRoadway','tblES','tblSigning','tblMarkings','tblMPT','tblSignals','tblLighting','tblCaptureCalcs','tblCaptureItems']
  if f and not mixed:E.SubElement(column,q('calculatedColumnFormula')).text=serializer.stored_formula(f.lstrip('='))
 result[tableByName[name]]=E.tostring(tr,encoding='utf-8',xml_declaration=True)
modified={s for s,a in changes}|{t['sheet'] for t in contract['tables'] if t.get('changed')}
newSheets=[n for n in am if n not in sm];maxSheetId=max(int(e.get('sheetId')) for e in sw.find(q('sheets')))
maxRel=max([int(e.get('Id')[3:]) for e in sr if e.get('Id','').startswith('rId')])
originalSheetCount=len(sm)
for i,name in enumerate(newSheets,1):
 p=f'xl/worksheets/sheet{originalSheetCount+i}.xml';sm[name]=p;maxRel+=1
 E.SubElement(sw.find(q('sheets')),q('sheet'),{'name':name,'sheetId':str(maxSheetId+i),'{'+R+'}id':'rId'+str(maxRel)})
 E.SubElement(sr,'{'+P+'}Relationship',{'Id':'rId'+str(maxRel),'Type':R+'/worksheet','Target':p[3:]})
sheetroots={};genuine=0
for name,p in sm.items():
 if name not in modified and name not in newSheets:continue
 authored=remap(E.fromstring(auth[am[name]]));original=E.fromstring(source[p]) if p in source else None
 if original is not None:
  oldCells={c.get('r'):c for c in original.iter(q('c'))}
  for row in authored.find(q('sheetData')):
   for i,c in enumerate(list(row)):
    address=c.get('r')
    if address in oldCells and (name,address) not in changes and (name,address) not in formula:row.remove(c);row.insert(i,copy.deepcopy(oldCells[address]))
  # Preserve original drawings, links, page settings and existing worksheet views.
  for tag in ['sheetViews','drawing','legacyDrawing','legacyDrawingHF','picture','oleObjects','controls','pageMargins','pageSetup','headerFooter','rowBreaks','colBreaks']:
   prior=original.find(q(tag));current=authored.find(q(tag))
   if current is not None:authored.remove(current)
   if prior is not None:authored.append(copy.deepcopy(prior))
 for c in authored.iter(q('c')):
  address=c.get('r');f=formula.get((name,address))
  if f:
   old=c.find(q('f'))
   if old is not None:c.remove(old)
   E.SubElement(c,q('f')).text=serializer.stored_formula(f.lstrip('='));set_cache(c,cache[(name,address)]);genuine+=1
   if name=='Item Catalog' and address.startswith('K'):
    c.find(q('f')).text=c.find(q('f')).text.replace('ROW()-6','ROW()-ROW(tblCatalog[#Headers])')
 if name=='Quantity Sections':
  for node in authored.iter(q('dataValidation')):
   if node.get('sqref')=='C7:C146':
    f1=node.find(q('formula1'))
    if f1 is not None:f1.text='SelectionIDs'
 # Table relationship targets need to use original/native object identities.
 relpath=posixpath.dirname(p)+'/_rels/'+posixpath.basename(p)+'.rels';authrelpath=posixpath.dirname(am[name])+'/_rels/'+posixpath.basename(am[name])+'.rels'
 rels=E.fromstring(source[relpath]) if relpath in source else E.Element('{'+P+'}Relationships')
 for e in list(rels):
  if e.get('Type')==R+'/table':rels.remove(e)
 tableParts=authored.find(q('tableParts'))
 if tableParts is not None:
  artrels={e.get('Id'):e for e in E.fromstring(auth[authrelpath])} if authrelpath in auth else {}
  for part in tableParts:
   aid=part.get('{'+R+'}id');target=artrels[aid].get('Target');ap=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.dirname(am[name])+'/'+target);tname=authTables[ap];rid='rIdSelectionTable'+str(len(rels)+1);part.set('{'+R+'}id',rid)
   E.SubElement(rels,'{'+P+'}Relationship',{'Id':rid,'Type':R+'/table','Target':posixpath.relpath(tableByName[tname],posixpath.dirname(p))})
 if len(rels):result[relpath]=E.tostring(rels,encoding='utf-8',xml_declaration=True)
 if name=='Section Workups':
  for tag in ['pageMargins','pageSetup','rowBreaks']:
   e=authored.find(q(tag))
   if e is not None:authored.remove(e)
  E.SubElement(authored,q('pageMargins'),{'left':'0.25','right':'0.25','top':'0.35','bottom':'0.35','header':'0.1','footer':'0.1'})
  E.SubElement(authored,q('pageSetup'),{'paperSize':'1','orientation':'portrait','fitToWidth':'1','fitToHeight':'0'})
  br=E.SubElement(authored,q('rowBreaks'),{'count':str(len(contract['records'])-1),'manualBreakCount':str(len(contract['records'])-1)})
  for rec in contract['records'][1:]:E.SubElement(br,q('brk'),{'id':str(rec['workupBlock']-1),'min':'0','max':'16383','man':'1'})
 order=['sheetPr','dimension','sheetViews','sheetFormatPr','cols','sheetData','sheetCalcPr','sheetProtection','protectedRanges','scenarios','autoFilter','sortState','dataConsolidate','customSheetViews','mergeCells','phoneticPr','conditionalFormatting','dataValidations','hyperlinks','printOptions','pageMargins','pageSetup','headerFooter','rowBreaks','colBreaks','customProperties','cellWatches','ignoredErrors','smartTags','drawing','legacyDrawing','legacyDrawingHF','picture','oleObjects','controls','webPublishItems','tableParts','extLst']
 authored[:]=sorted(list(authored),key=lambda e:order.index(e.tag.split('}')[-1]) if e.tag.split('}')[-1] in order else 999)
 result[p]=E.tostring(authored,encoding='utf-8',xml_declaration=True);sheetroots[name]=authored
# New workflow tabs precede the original, whose relative order remains untouched.
sheets=sw.find(q('sheets'));by={e.get('name'):e for e in sheets};sheets[:]=[by[n] for n in contract['tabOrder']]
dn=sw.find(q('definedNames'))
if dn is not None:
 oldOrder=list(workbook(source)[2])
 for e in dn:
  if e.get('localSheetId') is not None:e.set('localSheetId',str(contract['tabOrder'].index(oldOrder[int(e.get('localSheetId'))])))
else:dn=E.SubElement(sw,q('definedNames'))
E.SubElement(dn,q('definedName'),{'name':'SelectionIDs'}).text="'Item Selection'!$A$7:$A$106"
printareas={'Section Workups':('I',4068),'Item Selection':('Q',106),'Quantity Sections':('S',146),'Item Search':('G',32),'Item Catalog':('J',len(json.loads((ROOT/'item-catalog.json').read_text(encoding='utf-8')))+6),'Instructions':('B',27),'Read Me':('B',17),'Detailed Workups':('K',214)}
for t in contract['tables']:
 if t['name'] in ['tblRoadway','tblES','tblSigning','tblMarkings','tblMPT','tblSignals','tblLighting']:printareas[t['sheet']]=('P',t['endRow'])
 if t['name']=='tblItems':printareas[t['sheet']]=('P',t['endRow'])
for name,(last,end) in printareas.items():
 sid=str(contract['tabOrder'].index(name))
 for e in list(dn):
  if e.get('name')=='_xlnm.Print_Area' and e.get('localSheetId')==sid:dn.remove(e)
 E.SubElement(dn,q('definedName'),{'name':'_xlnm.Print_Area','localSheetId':sid}).text=f"'{name}'!$A$1:${last}${end}"
calc=sw.find(q('calcPr'))
if calc is None:calc=E.SubElement(sw,q('calcPr'))
calc.attrib.update({'calcMode':'auto','fullCalcOnLoad':'1','forceFullCalc':'1'})
# Keep the source's complete native sequence, including mc:AlternateContent and
# xr:revisionPtr. Sorting only core SpreadsheetML names moved these Office nodes
# past extLst, putting the AlternateContent absPath outside its schema position.
# This finalizer modifies existing workbook containers; it adds no root children
# to this source except definedNames/calcPr, which are already present here.
original_workbook_order = [e.tag for e in E.fromstring(source['xl/workbook.xml'])]
if any(e.tag not in original_workbook_order for e in sw):
 raise ValueError('A new workbook root element requires an explicit schema position')
sw[:]=sorted(list(sw), key=lambda e: original_workbook_order.index(e.tag))
result['xl/workbook.xml']=E.tostring(sw,encoding='utf-8',xml_declaration=True);result['xl/_rels/workbook.xml.rels']=E.tostring(sr,encoding='utf-8',xml_declaration=True)
content=E.fromstring(result['[Content_Types].xml']);partnames={e.get('PartName') for e in content}
for name,p in sm.items():
 if '/'+p not in partnames:E.SubElement(content,'{'+C+'}Override',{'PartName':'/'+p,'ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'})
for p in tableByName.values():
 if '/'+p not in partnames:E.SubElement(content,'{'+C+'}Override',{'PartName':'/'+p,'ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml'})
result['[Content_Types].xml']=E.tostring(content,encoding='utf-8',xml_declaration=True)
# ElementTree omits namespace declarations referenced only by mc:Ignorable.
# Retain those original declarations so Office compatibility lists remain valid.
for p,b in list(result.items()):
 if not p.endswith('.xml') or b==source.get(p):continue
 original=source.get(p,auth.get(p,b''));namespaces=dict(re.findall(rb'xmlns:([\w]+)="([^"]+)"',original))
 missing=[]
 for value in re.findall(rb'(?:[\w]+:)?Ignorable="([^"]+)"',b):
  for prefix in value.split():
   if b'xmlns:'+prefix+b'=' not in b:
    uri=namespaces.get(prefix)
    if uri:missing.append(b' xmlns:'+prefix+b'="'+uri+b'"')
 if missing:
  start=b.find(b'<',b.find(b'?>')+2 if b.startswith(b'<?xml') else 0);end=b.find(b'>',start);b=b[:end]+b''.join(dict.fromkeys(missing))+b[end:];result[p]=b
out=ROOT/'PSE-Quantity-Workflow.xlsx'
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for p,b in result.items():z.writestr(p,b)
receipt={'sourceSha256':hashlib.sha256((ROOT/'PSE-Quantity-Browser.xlsx').read_bytes()).hexdigest(),'sourceUnchanged':hashlib.sha256((ROOT/'PSE-Quantity-Browser.xlsx').read_bytes()).hexdigest()==contract['sourceSha256'],'outputSha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'genuineArtifactFormulaCaches':genuine,'preservedOriginalParts':sum(result.get(p)==b for p,b in source.items()),'totalOriginalParts':len(source),'nativeExecution':'Unavailable; previous native route failed before execution','mixedTableCalculatedColumnFormula':'Omitted on mixed legacy/workflow columns so existing formulas cannot overwrite new keyed workflow formulas; manual extension instructions supplied.'}
(ROOT/'support/selection-preservation.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))

```


## workbooks/quantity-standard/support/repair-workbook-package-order.py
```
"""Repair the root sequence only; preserve every worksheet and package part."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
import hashlib, json, shutil

ROOT = Path(__file__).resolve().parent.parent
target = ROOT / 'PSE-Quantity-Workflow.xlsx'
comparison = ROOT / 'PSE-Quantity-Browser.xlsx'
backup = ROOT / 'support/debug/rejected-workflow-20261008.xlsx'
backup.parent.mkdir(parents=True, exist_ok=True)
if not backup.exists():
    shutil.copyfile(target, backup)

with ZipFile(comparison) as source, ZipFile(target) as original:
    parts = {info.filename: original.read(info.filename) for info in original.infolist()}
    infos = original.infolist()
    order = [e.tag for e in E.fromstring(source.read('xl/workbook.xml'))]
    workbook = E.fromstring(parts['xl/workbook.xml'])
    if any(e.tag not in order for e in workbook):
        raise ValueError('Unknown root child; refusing to guess its position')
    workbook[:] = sorted(workbook, key=lambda e: order.index(e.tag))
    before = parts['xl/workbook.xml']
    parts['xl/workbook.xml'] = E.tostring(workbook, encoding='utf-8', xml_declaration=True)
    if parts['xl/workbook.xml'] == before:
        raise ValueError('Repair produced no change')
    temporary = target.with_name('workflow-package-repair.tmp')
    with ZipFile(temporary, 'w', ZIP_DEFLATED) as repaired:
        for info in infos:
            repaired.writestr(info, parts[info.filename])
temporary.replace(target)

with ZipFile(backup) as rejected, ZipFile(target) as fixed:
    changed = [n for n in fixed.namelist() if fixed.read(n) != rejected.read(n)]
    assert changed == ['xl/workbook.xml'], changed
    a, b = E.fromstring(rejected.read('xl/workbook.xml')), E.fromstring(fixed.read('xl/workbook.xml'))
    assert a.attrib == b.attrib
    assert sorted(E.tostring(e) for e in a) == sorted(E.tostring(e) for e in b)
    assert [e.tag for e in b] == order

receipt = {'rejectedSha256':hashlib.sha256(backup.read_bytes()).hexdigest(),
           'outputSha256':hashlib.sha256(target.read_bytes()).hexdigest(),
           'comparisonSha256':hashlib.sha256(comparison.read_bytes()).hexdigest(),
           'changedParts':changed,
           'preservedCellFormulaStyleParts':True,
           'rootOrder':[E.QName(e).localname for e in workbook],
           'nativeExcel':'User reported rejection before repair; automated inspection blocked by approval-service HTTP 404'}
(ROOT / 'support/package-order-repair.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
generation = ROOT / 'support/selection-preservation.json'
record = json.loads(generation.read_text())
record['outputSha256'] = receipt['outputSha256']
record['bytes'] = target.stat().st_size
record['packageOrderRepair'] = 'support/package-order-repair.json'
record['nativeExecution'] = receipt['nativeExcel']
generation.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt,indent=2))

```


## workbooks/quantity-standard/support/test-workbook-package-order.py
```
"""Regression: Excel compatibility nodes must retain source workbook positions."""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import unittest
import importlib.util

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('schema_audit', ROOT / 'support/audit-selection-schema.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class WorkbookOrder(unittest.TestCase):
    def test_compatibility_and_revision_nodes_retain_original_order(self):
        with ZipFile(ROOT / 'PSE-Quantity-Browser.xlsx') as original, ZipFile(ROOT / 'PSE-Quantity-Workflow.xlsx') as revised:
            expected = [e.tag for e in E.fromstring(original.read('xl/workbook.xml'))]
            actual = [e.tag for e in E.fromstring(revised.read('xl/workbook.xml'))]
            self.assertEqual(actual, expected)

    def test_sdk_child_order_and_attributes(self):
        self.assertEqual(audit.audit(ROOT / 'PSE-Quantity-Workflow.xlsx'), [])

if __name__ == '__main__':
    unittest.main()

```


## workbooks/quantity-standard/support/audit-selection-schema.py
```
"""Read-only SDK-metadata audit of schema attributes and ordered child elements."""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import json, collections

ROOT = Path(__file__).resolve().parent.parent
N = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
schema = json.loads((ROOT / 'support/openxml-main-schema.json').read_text())
types = {t['Name']: t for t in schema['Types']}
classes = {t['ClassName']: t for t in schema['Types']}

def tag_name(name):
    return name.rsplit('/', 1)[-1].split(':', 1)[-1]

def inherited(t, field):
    parent = classes.get(t.get('BaseClass'))
    return inherited(parent, field) + t.get(field, []) if parent else t.get(field, [])

def audit(path):
    issues = []
    with ZipFile(path) as z:
        for part in z.namelist():
            if not part.endswith('.xml'):
                continue
            tree = E.fromstring(z.read(part))
            candidates = [t for t in schema['Types'] if tag_name(t['Name']) == E.QName(tree).localname and t['Name'].startswith('x:')]
            if E.QName(tree).namespace != N or len(candidates) != 1:
                continue
            def visit(e, t):
                allowed = {a['QName'].split(':', 1)[-1] for a in inherited(t, 'Attributes') if a['QName'].startswith(':')}
                for k in e.attrib:
                    if not k.startswith('{') and k not in allowed:
                        issues.append({'part':part,'location':tree.getroottree().getpath(e),'kind':'attribute','value':k})
                children = inherited(t, 'Children')
                choices = {tag_name(c['Name']):types.get(c['Name']) for c in children}
                particle = t.get('Particle', {})
                order = {tag_name(c['Name']):i for i,c in enumerate(particle.get('Items', [])) if 'Name' in c}
                previous = -1
                for child in e:
                    if not isinstance(child.tag, str):
                        continue
                    q = E.QName(child)
                    if q.namespace == MC and q.localname == 'AlternateContent':
                        # Choice content occupies its target's position in the parent sequence.
                        descendants = [E.QName(x).localname for x in child.iter() if isinstance(x.tag,str) and E.QName(x).namespace != MC]
                        position = next((order[n] for n in descendants if n in order), -1)
                        if position >= 0 and particle.get('Kind') == 'Sequence':
                            if position < previous:
                                issues.append({'part':part,'location':tree.getroottree().getpath(child),'kind':'alternate-content-order','value':descendants})
                            previous = position
                        continue
                    if q.namespace != N:
                        continue
                    if children and q.localname not in choices:
                        issues.append({'part':part,'location':tree.getroottree().getpath(child),'kind':'child','value':q.localname})
                    if particle.get('Kind') == 'Sequence' and q.localname in order:
                        if order[q.localname] < previous:
                            issues.append({'part':part,'location':tree.getroottree().getpath(child),'kind':'order','value':q.localname})
                        previous = order[q.localname]
                    if choices.get(q.localname):
                        visit(child, choices[q.localname])
            visit(tree, candidates[0])
    return issues

if __name__ == '__main__':
    for filename in ['PSE-Quantity-Browser.xlsx','PSE-Quantity-Workflow.xlsx']:
        issues = audit(ROOT / filename)
        print(filename, len(issues), dict(collections.Counter((i['kind'],str(i['value'])) for i in issues)))
        print(json.dumps(issues[:40], indent=2))

```
