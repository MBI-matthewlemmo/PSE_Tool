# Workflow review package

New uncommitted files based on 90249eaf838d710bf4ec7cd3845abc86182cc3f4. Candidate output exists; final receipt and scenario evidence inspected separately.

## New file: workbooks/quantity-standard/support/build-selection-workflow.mjs

```
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';

const support=path.dirname(fileURLToPath(import.meta.url)),root=path.dirname(support);
const source=JSON.parse(await fs.readFile(path.join(support,'selection-source.json'),'utf8'));
const oldContract=JSON.parse(await fs.readFile(path.join(root,'workbook-contract.json'),'utf8'));
const catalog=JSON.parse(await fs.readFile(path.join(root,'item-catalog.json'),'utf8'));
const out=path.join(root,'PSE-Quantity-Workflow.xlsx');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(root,'PSE-Quantity-Browser.xlsx')));
const navy='#193A50',ink='#173042',amber='#FFF2CC',pale='#EDF4F7';
const col=n=>{let s='';while(n){n--;s=String.fromCharCode(65+n%26)+s;n=Math.floor(n/26);}return s;};
const num=s=>[...s].reduce((a,c)=>a*26+c.charCodeAt(0)-64,0);
const q=n=>`'${n.replaceAll("'","''")}'!`;
const c=h=>`[@[${h}]]`;
const originalNative=[],native=new Map(),changes=new Map(),tables=new Map(),records=[];
const allNames=source.sheets.map(s=>s.name);
const specs=oldContract.disciplineTables;
const capacity={items:100,perDiscipline:20,sections:140};
const stage=n=>console.log(`Stage ${n}: ${Math.round(process.memoryUsage().rss/1048576)} MB RSS, ${Math.round(process.uptime())} sec`);
const extra=['Selection ID','Section ID','Start ft','End ft','Offset/Side','Item Description','Project Discipline','Basis Confirmed','Open Workup'];
const historyExtra=['Selection ID','Section ID','Start ft','End ft','Offset/Side','Item Description','Project Discipline','Basis Confirmed'];
const itemExtra=['Selection ID','Project Discipline','Catalog Status','Catalog Source'];
for(const name of ['Item Selection','Quantity Sections','Item Search','Item Catalog','Section Workups']){wb.worksheets.add(name);allNames.push(name);}
const key=(s,a)=>s+'!'+a;
function setV(s,a,v){const sh=typeof s==='string'?wb.worksheets.getItem(s):s;sh.getRange(a).clear({applyTo:'contents'});sh.getRange(a).values=[[typeof v==='string'&&v.startsWith('=')?"'"+v:v]];native.delete(key(sh.name,a));changes.set(key(sh.name,a),{sheet:sh.name,address:a});}
function setF(s,a,f){const sh=typeof s==='string'?wb.worksheets.getItem(s):s;native.set(key(sh.name,a),{sheet:sh.name,address:a,formula:f});changes.set(key(sh.name,a),{sheet:sh.name,address:a});}
function setup(name,title,note,last=20,end=30){const sh=wb.worksheets.getItem(name);sh.showGridLines=false;sh.getRangeByIndexes(0,0,end,last).format={font:{name:'Arial',size:10,color:ink},verticalAlignment:'center',rowHeight:25};sh.getRangeByIndexes(0,0,end,last).format.columnWidth=15;setV(sh,'A2',title);sh.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:navy};setV(sh,'A3',note);sh.getRange('A3').format.font={name:'Arial',size:10,italic:true,color:'#5A6F7B'};return sh;}
function registerTable(sheet,name,headers,startRow,startCol,endRow,existing=false){const sh=wb.worksheets.getItem(sheet);if(existing){const old=sh.tables.items.find(t=>t.name===name);if(old)old.delete();}sh.getRangeByIndexes(startRow-1,startCol-1,1,headers.length).values=[headers];const ref=`${col(startCol)}${startRow}:${col(startCol+headers.length-1)}${endRow}`;const t=sh.tables.add(ref,true,name);t.style='TableStyleMedium2';sh.getRangeByIndexes(startRow-1,startCol-1,1,headers.length).format={fill:navy,font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},wrapText:true,horizontalAlignment:'center',verticalAlignment:'center',rowHeight:46};tables.set(name,{name,sheet,headers,startRow,startCol,endRow,ref,changed:true});return t;}
for(const t of oldContract.tables){const saved=source.tables.find(s=>s.name===t.name);const m=saved.ref.match(/([A-Z]+)(\d+):([A-Z]+)(\d+)/);tables.set(t.name,{...t,startRow:+m[2],startCol:num(m[1]),endRow:+m[4],ref:saved.ref,changed:false});}
// Read-only import has unsupported structured-reference evaluation. Native formulas
// are retained separately, then evaluated through equivalent bounded A1 formulas.
for(const s of source.sheets){const sh=wb.worksheets.getItem(s.name);for(const cell of s.cells){if(cell.formula){const f='='+cell.formula;originalNative.push({sheet:s.name,address:cell.address,formula:f});native.set(key(s.name,cell.address),{sheet:s.name,address:cell.address,formula:f});}else if(['Baselines','Reviews','Change Log'].includes(s.name)&&typeof cell.value==='string'&&cell.value.startsWith('=')){setV(sh,cell.address,cell.value);}if(cell.value instanceof Date)setV(sh,cell.address,(cell.value.getTime()-Date.UTC(1899,11,30))/86400000);}}
// Clean literal history strings that the import interprets as formulas.
for(const s of source.sheets.filter(s=>['Baselines','Reviews','Change Log'].includes(s.name)))for(const cell of s.cells)if(typeof cell.value==='string'&&cell.value.startsWith('='))setV(s.name,cell.address,cell.value);

const itemHeaders=['Selection ID','Exact Item Code','Prefix','Suffix','Description','UOM','Project Discipline','Catalog Discipline','Item Type','Custom Description','Custom UOM','Spec Reference','Catalog Status','Source Reference','Validation','Quantity Sections','Open Search'];
const select=setup('Item Selection','Project item selection','100 prepared items. Enter an exact code; use Custom or Modified for project items. Amber cells are editable.',17,110);
registerTable('Item Selection','tblSelection',itemHeaders,6,1,106);select.freezePanes.freezeRows(6);select.freezePanes.freezeColumns(2);
select.getRange('A1:Q1').format.rowHeight=15;select.getRange('E1:E107').format.columnWidth=47;select.getRange('G1:H107').format.columnWidth=24;select.getRange('J1:J107').format.columnWidth=42;select.getRange('N1:N107').format.columnWidth=47;select.getRange('O1:P107').format.columnWidth=25;
select.getRange('B7:B106').setNumberFormat('@');select.getRange('C7:D106').setNumberFormat('@');
const find=(table,returnHeader,idHeader,id,blank='""')=>`IF(COUNTIF(${table}[${idHeader}],${id})<>1,${blank},IF(ISBLANK(INDEX(${table}[${returnHeader}],MATCH(${id},${table}[${idHeader}],0))),"",INDEX(${table}[${returnHeader}],MATCH(${id},${table}[${idHeader}],0))))`;
for(let i=1;i<=100;i++){const r=i+6;setV(select,'A'+r,`ITEM-${String(i).padStart(3,'0')}`);setV(select,'I'+r,'Catalog');for(const [column,header] of [['C','Prefix'],['D','Suffix'],['H','Discipline'],['M','Status'],['N','Source Reference']])setF(select,column+r,`=IF(${c('Exact Item Code')}="","",${find('tblCatalog',header,'Code',c('Exact Item Code'))})`);
 for(const [column,header] of [['C','Prefix'],['D','Suffix']])setF(select,column+r,`=IF(${c('Exact Item Code')}="","",IF(COUNTIF(tblCatalog[Code],${c('Exact Item Code')})=1,TEXT(INDEX(tblCatalog[${header}],MATCH(${c('Exact Item Code')},tblCatalog[Code],0)),"0000"),IF(AND(LEN(${c('Exact Item Code')})=9,MID(${c('Exact Item Code')},5,1)="-"),${column==='C'?'LEFT':'RIGHT'}(${c('Exact Item Code')},4),"")))`);
 setF(select,'E'+r,`=IF(${c('Exact Item Code')}="","",IF(${c('Item Type')}="Catalog",${find('tblCatalog','Description','Code',c('Exact Item Code'))},${c('Custom Description')}))`);
 setF(select,'F'+r,`=IF(${c('Exact Item Code')}="","",IF(${c('Item Type')}="Catalog",${find('tblCatalog','UOM','Code',c('Exact Item Code'))},${c('Custom UOM')}))`);
 setF(select,'O'+r,`=IF(${c('Exact Item Code')}="","Unused",IF(COUNTIF(tblSelection[Selection ID],${c('Selection ID')})<>1,"Duplicate Selection ID",IF(COUNTIF(tblSelection[Exact Item Code],${c('Exact Item Code')})<>1,"Duplicate item code",IF(AND(${c('Item Type')}="Catalog",COUNTIF(tblCatalog[Code],${c('Exact Item Code')})<>1),"Unknown exact code",IF(OR(${c('Description')}="",${c('UOM')}="",${c('Project Discipline')}="",${c('Project Discipline')}="Unassigned"),"Enter description/UOM/discipline",IF(AND(${c('Item Type')}<>"Catalog",${c('Spec Reference')}=""),"Enter custom spec/basis","Ready"))))))`);
 setF(select,'P'+r,`=IF(${c('Exact Item Code')}="","Unused",IF(COUNTIF(tblSections[Selection ID],${c('Selection ID')})=0,"Needs section",IF(COUNTIFS(tblSections[Selection ID],${c('Selection ID')},tblSections[Assignment],"<>Ready")>0,"Resolve section assignment","Assigned")))`);
 setF(select,'Q'+r,'=HYPERLINK("#\'Item Search\'!A2","Open Search")');
}
setV(select,'B7','0960-0002');setV(select,'G7','Pavement Markings');
for(const a of ['B7:B106','G7:G106','I7:L106'])select.getRange(a).format.fill=amber;
select.getRange('G7:G106').dataValidation={rule:{type:'list',values:specs.map(s=>s.sheet)}};select.getRange('I7:I106').dataValidation={rule:{type:'list',values:['Catalog','Modified','Custom']}};
for(const a of ['O7:O106','P7:P106'])select.getRange(a).conditionalFormats.addCustom(`AND(${a[0]}7<>"Ready",${a[0]}7<>"Assigned",${a[0]}7<>"Unused")`,{fill:'#FCE4D6',font:{color:'#9C3F13'}});

const catHeaders=['Code','Prefix','Suffix','Description','UOM','Discipline','Status','Prefix Description','Source Reference','Verification','Search Match'];
const cat=setup('Item Catalog','Item catalog','Historical local ECMS export. Verify current applicability and project payment basis.',12,catalog.length+7);
cat.getRangeByIndexes(6,0,catalog.length,10).values=catalog.map(i=>[i.code,i.prefix,i.suffix,i.description,i.uom,i.discipline,i.status,i.prefixDescription,`${i.source}, line ${i.sourceRow}`,i.verification.reviewFlags.join('; ')||'Historical status; current ECMS not verified']);
registerTable('Item Catalog','tblCatalog',catHeaders,6,1,catalog.length+6);cat.freezePanes.freezeRows(6);cat.freezePanes.freezeColumns(1);cat.getRange(`A7:C${catalog.length+6}`).setNumberFormat('@');cat.getRange(`D1:D${catalog.length+6}`).format.columnWidth=62;cat.getRange(`F1:F${catalog.length+6}`).format.columnWidth=25;cat.getRange(`H1:J${catalog.length+6}`).format.columnWidth=48;
for(let r=7;r<catalog.length+7;r++)setF(cat,'K'+r,`=IF(AND(OR('Item Search'!$B$4="All",${c('Discipline')}='Item Search'!$B$4),OR('Item Search'!$B$5="",ISNUMBER(SEARCH('Item Search'!$B$5,${c('Code')}&" "&${c('Description')})))),ROW()-6,1000000)`);
const search=setup('Item Search','Find an item','Type words or a code. Copy an exact code into Item Selection. First 25 matches shown; narrow search or filter Item Catalog.',8,35);
setV(search,'A4','Discipline');setV(search,'B4','Pavement Markings');setV(search,'A5','Search text');setV(search,'B5','yellow');search.getRange('B4:B5').format.fill=amber;search.getRange('B4').dataValidation={rule:{type:'list',values:['All',...specs.map(s=>s.sheet),'Unassigned']}};
setV(search,'D4','Total matches');setF(search,'E4','=COUNTIF(tblCatalog[Search Match],"<1000000")');search.getRange('B1:B110').format.columnWidth=65;search.getRange('C1:C110').format.columnWidth=12;search.getRange('D1:D110').format.columnWidth=25;search.getRange('G1:G110').format.columnWidth=42;
registerTable('Item Search','tblSearchResults',['Exact Code','Description','UOM','Suggested Discipline','Prefix','Suffix','Source Reference','Match Number'],7,1,32);
for(let i=1;i<=25;i++){const r=i+7;setV(search,'H'+r,i);setF(search,'I'+r,`=IF($H${r}>$E$4,"",SMALL(tblCatalog[Search Match],$H${r}))`);for(const [j,h] of ['Code','Description','UOM','Discipline','Prefix','Suffix','Source Reference'].entries())setF(search,col(j+1)+r,`=IF($I${r}="","",INDEX(tblCatalog[${h}],$I${r}))`);}
setF(search,'D5','=HYPERLINK("#\'Item Selection\'!A2","Choose project items")');search.freezePanes.freezeRows(7);

// Assignment IDs are literal permanent keys; Section ID is a reusable group label.
const sectionHeaders=['Calc ID','Section ID','Selection ID','Discipline Schedule','Alignment','Location','Start ft','End ft','Offset/Side','Phase','Item Code','Description','UOM','Assignment','Quantity','Review State','Open Workup','Section Check','Record State'];
const sections=setup('Quantity Sections','Station sections and item assignments','140 prepared calculations: 20 per discipline. Reuse Section ID for items sharing a section; keep each Calc ID unique.',18,150);
registerTable('Quantity Sections','tblSections',sectionHeaders,6,1,146);sections.freezePanes.freezeRows(6);sections.freezePanes.freezeColumns(3);sections.getRange('D1:D146').format.columnWidth=25;sections.getRange('F1:F146').format.columnWidth=32;sections.getRange('L1:L146').format.columnWidth=46;sections.getRange('N1:S146').format.columnWidth=24;sections.getRange('G7:H146').setNumberFormat('0"+"00.00');sections.getRange('O7:O146').setNumberFormat('#,##0.00');sections.getRange('S7:S146').format.fill=amber;sections.getRange('S7:S146').dataValidation={rule:{type:'list',values:['Active','Retired']}};
const order=[specs.find(s=>s.sheet==='Pavement Markings'),...specs.filter(s=>s.sheet!=='Pavement Markings')];
let index=0;
for(const spec of order){const old=tables.get(spec.table),start=old.endRow+1;const headers=[...spec.headers,...extra];registerTable(spec.sheet,spec.table,headers,old.startRow,old.startCol,old.endRow+20,true);wb.worksheets.getItem(spec.sheet).getRange(`AQ1:AY${old.endRow+20}`).format.columnWidth=19;
 for(let i=1;i<=20;i++){const sr=7+index++,r=start+i-1,calcId=`${spec.prefix}-S${String(i).padStart(3,'0')}`,block=5+(index-1)*29;
  records.push({calcId,discipline:spec.sheet,table:spec.table,sectionRow:sr,scheduleRow:r,sectionCell:'A'+sr,workupBlock:block,workupIdCell:'B'+block,workupQuantityCell:'B'+(block+10),workupNotesCell:'B'+(block+15)});
  setV(sections,'A'+sr,calcId);setV(sections,'D'+sr,spec.sheet);setV(sections,'S'+sr,'Active');setV(spec.sheet,'A'+r,calcId);
  const scheduleSet=(h,f)=>setF(spec.sheet,col(headers.indexOf(h)+1)+r,f);
  for(const [h,sh] of [['Selection ID','Selection ID'],['Section ID','Section ID'],['Start ft','Start ft'],['End ft','End ft'],['Offset/Side','Offset/Side'],['Item Description','Description'],['Project Discipline','Discipline Schedule'],['Pay Item','Item Code'],['Location','Location'],['Alignment','Alignment'],['Phase','Phase'],['Unit','UOM']])scheduleSet(h,`=${find('tblSections',sh,'Calc ID',c('Calc ID'))}`);
  const stationText=h=>`TEXT(INT(${c(h)}/100),"0")&"+"&TEXT(MOD(${c(h)},100),"00.00")`;
  scheduleSet('Location',`=IF(${c('Selection ID')}="","",${c('Section ID')}&" "&${c('Alignment')}&" "&${stationText('Start ft')}&" to "&${stationText('End ft')}&" "&${find('tblSections','Location','Calc ID',c('Calc ID'))})`);
  scheduleSet('Project Discipline',`=IF(${c('Selection ID')}="","",${find('tblSelection','Project Discipline','Selection ID',c('Selection ID'))})`);
  scheduleSet('Station',`=IF(${c('Selection ID')}="","",${stationText('Start ft')}&" to "&${stationText('End ft')})`);
  scheduleSet('Scope',`=IF(${c('Selection ID')}="","Unused",${find('tblSections','Record State','Calc ID',c('Calc ID'))})`);scheduleSet('Payment',`=IF(${c('Selection ID')}="","",${find('tblItems','Payment','Selection ID',c('Selection ID'))})`);setV(spec.sheet,col(headers.indexOf('Input Units')+1)+r,'ft/count/fraction/day');setV(spec.sheet,col(headers.indexOf('Basis Confirmed')+1)+r,'No');
  const matchRow=`MATCH(${c('Calc ID')},tblSections[Calc ID],0)`;
  const assignment=`INDEX(tblSections[Assignment],${matchRow})`;
  const unitChecks=`IF(${c('Method')}="manual",${c('Unit')}<>"",IF(OR(${c('Method')}="stripe_ft",${c('Method')}="length_ft"),${c('Unit')}="LF",IF(${c('Method')}="stripe_sf",${c('Unit')}="SF",IF(OR(${c('Method')}="area_sy",${c('Method')}="cadd_area_sy",${c('Method')}="workup_sy"),${c('Unit')}="SY",IF(${c('Method')}="volume_cy",${c('Unit')}="CY",IF(${c('Method')}="area_ac",OR(${c('Unit')}="AC",${c('Unit')}="ACRE"),OR(${c('Unit')}="EA",AND(${c('Method')}="device-days",${c('Unit')}="EA-DAY"))))))))`;
  const needed=`IF(OR(${c('Method')}="stripe_ft",${c('Method')}="stripe_sf"),AND(ISNUMBER(${c('Length ft')}),ISNUMBER(${c('Count')}),ISNUMBER(${c('Coverage')}),${c('Length ft')}>=0,${c('Count')}>=0,${c('Coverage')}>=0,${c('Coverage')}<=1,IF(${c('Method')}="stripe_sf",AND(ISNUMBER(${c('Width ft')}),${c('Width ft')}>=0),TRUE)),IF(${c('Method')}="length_ft",AND(ISNUMBER(${c('Length ft')}),${c('Length ft')}>=0),IF(${c('Method')}="count",AND(ISNUMBER(${c('Count')}),${c('Count')}>=0),IF(OR(${c('Method')}="area_sy",${c('Method')}="area_ac"),AND(ISNUMBER(${c('Length ft')}),ISNUMBER(${c('Width ft')}),${c('Length ft')}>=0,${c('Width ft')}>=0),IF(${c('Method')}="volume_cy",AND(ISNUMBER(${c('Length ft')}),ISNUMBER(${c('Width ft')}),ISNUMBER(${c('Depth ft')}),MIN(${c('Length ft')},${c('Width ft')},${c('Depth ft')})>=0),IF(${c('Method')}="cadd_area_sy",AND(ISNUMBER(${c('Measured Area sf')}),${c('Measured Area sf')}>=0),IF(${c('Method')}="manual",AND(ISNUMBER(${c('Manual Qty')}),${c('Manual Qty')}>=0,${c('Manual Basis')}<>""),IF(OR(${c('Method')}="peak",${c('Method')}="sum"),AND(COUNT(${c('Count')},${c('Stage 2')},${c('Stage 3')})=3,MIN(${c('Count')},${c('Stage 2')},${c('Stage 3')})>=0),IF(${c('Method')}="device-days",AND(COUNT(${c('Count')},${c('Stage 2')},${c('Stage 3')},${c('Days 1')},${c('Days 2')},${c('Days 3')})=6,MIN(${c('Count')},${c('Stage 2')},${c('Stage 3')},${c('Days 1')},${c('Days 2')},${c('Days 3')})>=0),FALSE)))))))))`;
  scheduleSet('Validation',`=IF(${c('Selection ID')}="","Unused",IF(${assignment}<>"Ready",${assignment},IF(COUNTIF(${spec.table}[Calc ID],${c('Calc ID')})<>1,"Duplicate Calc ID",IF(${c('Basis Confirmed')}<>"Yes","Confirm item and measurement basis",IF(NOT(${unitChecks}),"Method/UOM mismatch",IF(NOT(${needed}),"Missing/invalid measurement",IF(OR(${c('Source Revision')}="",${c('Evidence')}="",${c('Preparer')}=""),"Enter source revision/evidence/preparer","Ready")))))))`);
  const measuredValidation=native.get(key(spec.sheet,col(headers.indexOf('Validation')+1)+r)).formula.slice(1);
  scheduleSet('Validation',`=IF(${c('Selection ID')}="","Unused",IF(${c('Scope')}="Retired",IF(AND(${assignment}="Ready",${c('Evidence')}<>"",${c('Source Revision')}<>"",${c('Preparer')}<>""),"Ready","Resolve retired assignment/evidence"),${measuredValidation}))`);
  const sourceQ=source.sheets.find(s=>s.name===spec.sheet).cells.find(cell=>cell.address===col(spec.headers.indexOf('Quantity')+1)+'7').formula;
  scheduleSet('Quantity',`=IF(${c('Scope')}="Retired",0,${sourceQ})`);scheduleSet('Formula',`=FORMULATEXT(${c('Quantity')})`);
  const sigFields=['Calc ID','Selection ID','Section ID','Pay Item','Item Description','Project Discipline','Unit','Start ft','End ft','Offset/Side','Alignment','Location','Phase','Method','Length ft','Width ft','Depth ft','Count','Coverage','Manual Qty','Manual Basis','Measured Area sf','Stage 2','Stage 3','Days 1','Days 2','Days 3','Scope','Payment','Basis Confirmed','Source','Input Units','Parent Item','Workup ID','Source Revision','Evidence','Preparer','Formula'];
  scheduleSet('Signature','='+sigFields.map(h=>`LEN(${c(h)}&"")&":"&${c(h)}&";"`).join('&')+`&LEN('Section Workups'!$B$${block+15}&"")&":"&'Section Workups'!$B$${block+15}&";"&LEN('Section Workups'!$B$${block+16}&"")&":"&'Section Workups'!$B$${block+16}&";"`);
  const baseSignature=native.get(key(spec.sheet,col(headers.indexOf('Signature')+1)+r)).formula;
  scheduleSet('Signature',baseSignature+`&LEN(${find('tblSelection','Spec Reference','Selection ID',c('Selection ID'))}&"")&":"&${find('tblSelection','Spec Reference','Selection ID',c('Selection ID'))}&";"&LEN(${find('tblSelection','Catalog Status','Selection ID',c('Selection ID'))}&"")&":"&${find('tblSelection','Catalog Status','Selection ID',c('Selection ID'))}&";"&LEN(${find('tblSelection','Source Reference','Selection ID',c('Selection ID'))}&"")&":"&${find('tblSelection','Source Reference','Selection ID',c('Selection ID'))}&";"`);
  const frozenMatch=`SUMPRODUCT(--(tblReviews[Revision]='Project & Estimate'!$B$4),--(tblReviews[Baseline ID]='Project & Estimate'!$B$5),--(tblReviews[Calc ID]=${c('Calc ID')}),--EXACT(tblReviews[Signature],${c('Signature')}),--(tblReviews[Reviewer]<>""),--ISNUMBER(tblReviews[Review Date]),--(tblReviews[Review Date]>0),--(tblReviews[Decision]="Accepted"))`;
  scheduleSet('Review State',`=IF(${c('Validation')}="Unused","Unused",IF(${c('Validation')}<>"Ready","Resolve inputs",IF(${frozenMatch}>0,"Accepted","Needs review")))`);
  for(const h of ['Baseline Qty','Qty Delta','Change','Checked By','Checked Date']){const oldF=source.sheets.find(s=>s.name===spec.sheet).cells.find(cell=>cell.address===col(spec.headers.indexOf(h)+1)+'7')?.formula;if(oldF)scheduleSet(h,`=IF(${c('Validation')}="Unused","",${oldF})`);}
  scheduleSet('Workup Signature',`=IF(${c('Selection ID')}="","",'Section Workups'!$B$${block+15}&";"&'Section Workups'!$B$${block+16})`);setV(spec.sheet,col(headers.indexOf('Workup ID')+1)+r,calcId);scheduleSet('Workup Area sf','=0');
  scheduleSet('Open Workup',`=HYPERLINK("#'Section Workups'!A${block}","Open Workup")`);
  for(const [column,header] of [['K','Exact Item Code'],['L','Description'],['M','UOM']])setF(sections,column+sr,`=IF(${c('Selection ID')}="","",${find('tblSelection',header,'Selection ID',c('Selection ID'))})`);
  const sectionInputs=`AND(${c('Section ID')}<>"",${c('Alignment')}<>"",${c('Location')}<>"",ISNUMBER(${c('Start ft')}),ISNUMBER(${c('End ft')}),${c('Start ft')}>=0,${c('End ft')}>${c('Start ft')},${c('Offset/Side')}<>"",${c('Phase')}<>"",OR(${c('Record State')}="Active",${c('Record State')}="Retired"))`;
  const mismatch=`INDEX(tblSelection[Project Discipline],MATCH(${c('Selection ID')},tblSelection[Selection ID],0))<>${c('Discipline Schedule')}`;
  setF(sections,'N'+sr,`=IF(${c('Selection ID')}="","Unused",IF(COUNTIF(tblSections[Calc ID],${c('Calc ID')})<>1,"Duplicate Calc ID",IF(COUNTIF(tblSelection[Selection ID],${c('Selection ID')})<>1,"Missing/duplicate item selection",IF(INDEX(tblSelection[Validation],MATCH(${c('Selection ID')},tblSelection[Selection ID],0))<>"Ready","Resolve item selection",IF(${mismatch},"Discipline mismatch",IF(NOT(${sectionInputs}),"Enter valid station/section fields","Ready"))))))`);
  for(const [column,h] of [['O','Quantity'],['P','Review State']])setF(sections,column+sr,`=IF(${c('Selection ID')}="","",${find(spec.table,h,'Calc ID',c('Calc ID'))})`);
  setF(sections,'Q'+sr,`=HYPERLINK("#'Section Workups'!A${block}","Open Workup")`);
  setF(sections,'R'+sr,`=IF(${c('Selection ID')}="","Unused",IF(${c('Assignment')}<>"Ready",${c('Assignment')},IF(COUNTIFS(tblSections[Selection ID],${c('Selection ID')},tblSections[Alignment],${c('Alignment')},tblSections[Offset/Side],${c('Offset/Side')},tblSections[Phase],${c('Phase')},tblSections[Start ft],"<"&${c('End ft')},tblSections[End ft],">"&${c('Start ft')})>1,"Overlapping item sections","Ready")))`);
  setF(sections,'R'+sr,`=IF(${c('Selection ID')}="","Unused",IF(${c('Assignment')}<>"Ready",${c('Assignment')},IF(${c('Record State')}="Retired","Ready",IF(COUNTIFS(tblSections[Selection ID],${c('Selection ID')},tblSections[Alignment],${c('Alignment')},tblSections[Offset/Side],${c('Offset/Side')},tblSections[Phase],${c('Phase')},tblSections[Record State],"Active",tblSections[Start ft],"<"&${c('End ft')},tblSections[End ft],">"&${c('Start ft')})>1,"Overlapping item sections","Ready"))))`);
 }
 const sh=wb.worksheets.getItem(spec.sheet);setV(sh,'A4','Assign items/stations on Quantity Sections. Enter measurements here; confirm basis in column AX. Original DEMO rows precede workflow slots.');setF(sh,'A3','=HYPERLINK("#\'Quantity Sections\'!A2","Assign sections / open proofs")');sh.getRange('AQ7:AR'+(old.endRow+20)).format.fill=pale;sh.getRange('AS7:AT'+(old.endRow+20)).setNumberFormat('0"+"00.00');sh.getRange('AX'+start+':AX'+(old.endRow+20)).format.fill=amber;sh.getRange('AX'+start+':AX'+(old.endRow+20)).dataValidation={rule:{type:'list',values:['No','Yes']}};
 for(const h of ['Method','Length ft','Width ft','Depth ft','Count','Coverage','Manual Qty','Manual Basis','Measured Area sf','Source Revision','Evidence','Preparer','Stage 2','Stage 3','Days 1','Days 2','Days 3']){const cc=col(headers.indexOf(h)+1);sh.getRange(`${cc}${start}:${cc}${old.endRow+20}`).format.fill=amber;}
 sh.getRange(`D${start}:D${old.endRow+20}`).dataValidation={rule:{type:'list',values:[...new Set([...spec.methods,'manual'])]}};
}
for(const a of ['B7:C146','E7:J146'])sections.getRange(a).format.fill=amber;
stage('0 sections');
sections.getRange('C7:C146').dataValidation={rule:{type:'list',formula1:"'Item Selection'!$A$7:$A$106"}};
for(const [r,start,end] of [[7,10000,25000],[8,25000,50000]]){for(const [cc,v] of [['B',r===7?'SEC-01':'SEC-02'],['C','ITEM-001'],['E','Mainline'],['F','DY4 centerline'],['G',start],['H',end],['I','Centerline'],['J','Final']])setV(sections,cc+r,v);const rec=records[r-7],headers=tables.get(rec.table).headers;for(const [h,v] of [['Method','stripe_ft'],['Length ft',end-start],['Count',2],['Coverage',1],['Width ft',4/12],['Basis Confirmed','Yes'],['Source Revision','D01'],['Evidence',`Illustrative two-stripe run, ${r===7?'SEC-01':'SEC-02'}. Replace with plan evidence.`],['Preparer','Demo engineer'],['Source','Illustrative station measurement; LF basis confirmed for example']])setV(rec.discipline,col(headers.indexOf(h)+1)+rec.scheduleRow,v);}

const work=setup('Section Workups','Section calculation proofs','Each permanent Calc ID has its own notes and screenshot space. Numeric results link to the discipline schedule.',9,4068);
work.getRange('A1:A4068').format.columnWidth=29;work.getRange('B1:B4068').format.columnWidth=40;work.getRange('C1:I4068').format.columnWidth=14;
for(const rec of records){const b=rec.workupBlock;setV(work,'A'+b,'Calc ID');setV(work,'B'+b,rec.calcId);work.getRange(`A${b}:I${b}`).format={fill:navy,font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'}};
 const lookup=(t,h,k)=>`=${find(t,h,k,`$B$${b}`)}`;
 for(const [delta,label,t,h,k] of [[1,'Section ID','tblSections','Section ID','Calc ID'],[2,'Item code','tblSections','Item Code','Calc ID'],[3,'Description','tblSections','Description','Calc ID'],[4,'Alignment','tblSections','Alignment','Calc ID'],[5,'Start station','tblSections','Start ft','Calc ID'],[6,'End station','tblSections','End ft','Calc ID'],[7,'Measured length ft',rec.table,'Length ft','Calc ID'],[8,'Stripes/count',rec.table,'Count','Calc ID'],[9,'Coverage',rec.table,'Coverage','Calc ID'],[10,'Calculated quantity',rec.table,'Quantity','Calc ID'],[11,'UOM',rec.table,'Unit','Calc ID'],[12,'Review state',rec.table,'Review State','Calc ID'],[13,'Source revision',rec.table,'Source Revision','Calc ID'],[14,'Evidence',rec.table,'Evidence','Calc ID']]){setV(work,'A'+(b+delta),label);setF(work,'B'+(b+delta),lookup(t,h,k));}
 work.getRange(`B${b+5}:B${b+6}`).setNumberFormat('0"+"00.00');work.getRange('B'+(b+9)).setNumberFormat('0.0%');work.getRange('B'+(b+10)).setNumberFormat('#,##0.00');work.getRange('B'+(b+3)).format.wrapText=true;work.getRange('B'+(b+3)).format.rowHeight=42;work.getRange('B'+(b+14)).format.wrapText=true;work.getRange('B'+(b+14)).format.rowHeight=42;
 setV(work,'A'+(b+15),'Rough calculation notes');setV(work,'A'+(b+16),'Screenshot/source revision');work.getRange(`B${b+15}:I${b+15}`).merge();work.getRange(`B${b+16}:I${b+16}`).merge();work.getRange(`B${b+15}:I${b+16}`).format={fill:amber,wrapText:true,rowHeight:36};
 setV(work,'A'+(b+18),'Plan screenshot space');work.getRange(`A${b+19}:I${b+26}`).format={fill:'#F6F8FA',borders:{preset:'outside',style:'thin',color:'#A5B6C1'}};setV(work,'A'+(b+27),'Update the screenshot/source revision when replacing an image.');setF(work,'F'+(b+1),`=HYPERLINK("#'${rec.discipline}'!A"&(MATCH($B$${b},${rec.table}[Calc ID],0)+6),"Open measurements")`);
 for(const [j,h] of ['Method','Width ft','Depth ft','Measured Area sf','Manual Qty','Manual Basis','Stage 2','Stage 3','Days 1','Days 2','Days 3','Basis Confirmed','Scope'].entries()){setV(work,'E'+(b+2+j),h);setF(work,'F'+(b+2+j),lookup(rec.table,h,'Calc ID'));work.getRange('F'+(b+2+j)).format.wrapText=true;}
 if(rec.sectionRow<=8){setV(work,'B'+(b+15),`${rec.sectionRow===7?'15,000':'25,000'} measured run feet x 2 stripes x 100% coverage = ${rec.sectionRow===7?'30,000':'50,000'} LF. Station span is a reference; the run length is entered separately.`);setV(work,'B'+(b+16),`D01 example ${rec.sectionRow===7?'SEC-01':'SEC-02'} proof. No project plan screenshot supplied.`);}
}
stage('0 proofs');

// Register selected items alongside the original illustrative DEMO items.
const oldItems=tables.get('tblItems');const itemStart=oldItems.endRow+1;const projectHeaders=[...oldItems.headers,...itemExtra];registerTable('Project & Estimate','tblItems',projectHeaders,15,1,oldItems.endRow+100,true);
const sumBy=h=>specs.map(s=>`SUMIFS(${s.table}[${h}],${s.table}[Pay Item],${c('Pay Item')},${s.table}[Scope],"Active")`).join('+');
const badBy=specs.map(s=>`COUNTIFS(${s.table}[Pay Item],${c('Pay Item')},${s.table}[Scope],"Active",${s.table}[Validation],"<>Ready")`).join('+');
const project=wb.worksheets.getItem('Project & Estimate');
for(let i=1;i<=100;i++){const r=itemStart+i-1;setV(project,'AA'+r,`ITEM-${String(i).padStart(3,'0')}`);const pf=(h,f)=>setF(project,col(projectHeaders.indexOf(h)+1)+r,f);
 for(const [h,from] of [['Pay Item','Exact Item Code'],['Description','Description'],['Unit','UOM'],['Project Discipline','Project Discipline'],['Catalog Status','Catalog Status'],['Catalog Source','Source Reference'],['Spec Reference','Spec Reference']])pf(h,`=${find('tblSelection',from,'Selection ID',c('Selection ID'))}`);
 pf('Classification',`=IF(${c('Pay Item')}="","",IF(INDEX(tblSelection[Item Type],MATCH(${c('Selection ID')},tblSelection[Selection ID],0))="Catalog","Standard",INDEX(tblSelection[Item Type],MATCH(${c('Selection ID')},tblSelection[Selection ID],0))))`);
 for(const [h,v] of [['Payment','Pay'],['Rounding Method','None'],['Round Increment',1]])setV(project,col(projectHeaders.indexOf(h)+1)+r,v);
 if(i===1){setV(project,'J'+r,0.5);setV(project,'Y'+r,'Illustrative $0.50/LF; replace with project price');}
 pf('Validation',`=IF(${c('Pay Item')}="","Unused",IF(INDEX(tblSelection[Validation],MATCH(${c('Selection ID')},tblSelection[Selection ID],0))<>"Ready","Resolve item selection",IF(COUNTIF(tblItems[Pay Item],${c('Pay Item')})<>1,"Duplicate pay item",IF(COUNTIF(tblSections[Selection ID],${c('Selection ID')})=0,"Needs section",IF(COUNTIFS(tblSections[Selection ID],${c('Selection ID')},tblSections[Section Check],"<>Ready")>0,"Resolve station sections",IF(${badBy}>0,"Resolve quantity inputs",IF(OR(NOT(ISNUMBER(${c('Unit Price')})),${c('Unit Price')}<0,${c('Price Basis')}=""),"Enter unit price and basis",IF(OR(NOT(ISNUMBER(${c('Round Increment')})),${c('Round Increment')}<=0),"Enter positive rounding increment","Ready"))))))))`);
 const priorValidation=native.get(key('Project & Estimate','O'+r)).formula.slice(1);
 pf('Validation',`=IF(${c('Pay Item')}="","Unused",IF(NOT(OR(${c('Payment')}="Pay",${c('Payment')}="Lump Sum",${c('Payment')}="Component",${c('Payment')}="Incidental")),"Invalid payment",IF(NOT(OR(${c('Rounding Method')}="None",${c('Rounding Method')}="Nearest",${c('Rounding Method')}="Up",${c('Rounding Method')}="Down")),"Invalid rounding method",IF(AND(${c('Payment')}="Lump Sum",COUNTIFS(tblSections[Selection ID],${c('Selection ID')},tblSections[Record State],"Active")>1),"LS needs one explicit parent calculation",${priorValidation}))))`);
 pf('Raw Qty',`=IF(${c('Validation')}<>"Ready","",${sumBy('Quantity')})`);
 for(const h of ['Pay Qty','Extension','Component Cost','Review State','Baseline Qty','Baseline Price','Baseline Round','Baseline Extension','Qty Delta','Price Delta','Round Delta','Cost Delta']){const f=source.sheets.find(s=>s.name==='Project & Estimate').cells.find(cell=>cell.address===col(oldItems.headers.indexOf(h)+1)+'16')?.formula;if(f)pf(h,`=IF(${c('Validation')}="Unused","",${f})`);}
 const sig=['Pay Item','Description','Unit','Payment','Classification','Spec Reference','Spec Edition','Rounding Method','Round Increment','Unit Price','Price Basis','Raw Qty','Selection ID','Project Discipline','Catalog Status','Catalog Source'];pf('Signature',`=IF(${c('Validation')}="Unused","",`+sig.map(h=>`LEN(${c(h)}&"")&":"&${c(h)}&";"`).join('&')+')');
}
setV(project,'A12','Start on Item Selection, then Quantity Sections. Original DEMO rows remain for comparison; retire them for project use.');setF(project,'D12','=HYPERLINK("#\'Item Selection\'!A2","Select items")');
setF(project,'G4',`=IF(${specs.map(s=>`COUNTIFS(${s.table}[Validation],"<>Ready",${s.table}[Validation],"<>Unused")`).join('+')}>0,"Resolve quantity inputs",IF(COUNTIFS(tblItems[Validation],"<>Ready",tblItems[Validation],"<>Unused")>0,"Resolve item inputs",SUM(tblItems[Extension])))`);
project.getRange(`AA1:AD${oldItems.endRow+100}`).format.columnWidth=23;

// Extend capture/history schema, retaining every existing historical value.
for(const tname of ['tblBaselineCalcs','tblCaptureCalcs']){const t=tables.get(tname);registerTable(t.sheet,tname,[...t.headers,...historyExtra],t.startRow,t.startCol,t.endRow+(tname==='tblCaptureCalcs'?140:0),true);}
for(const tname of ['tblCaptureItems']){const t=tables.get(tname);registerTable(t.sheet,tname,t.headers,t.startRow,t.startCol,t.endRow+100,true);}
const cap=tables.get('tblCaptureCalcs'),capOriginal=source.tables.find(t=>t.name==='tblCaptureCalcs'),capEnd=+capOriginal.ref.match(/(\d+)$/)[1];
for(const [idx,rec] of records.entries()){const r=capEnd+idx+1;setV('Current Capture','C'+r,rec.calcId);setV('Current Capture','D'+r,rec.table);for(const h of cap.headers){if(['Calc ID','Source Table'].includes(h))continue;setF('Current Capture',col(cap.startCol+cap.headers.indexOf(h))+r,h==='Baseline ID'?"='Project & Estimate'!$B$6":h==='Revision'?"='Project & Estimate'!$B$4":`=${find(rec.table,h,'Calc ID',c('Calc ID'))}`);}}
for(let r=7;r<=capEnd;r++)for(const h of historyExtra)setV('Current Capture',col(cap.startCol+cap.headers.indexOf(h))+r,'');
const capItem=tables.get('tblCaptureItems'),oldCapItem=source.tables.find(t=>t.name==='tblCaptureItems'),oldCapItemEnd=+oldCapItem.ref.match(/(\d+)$/)[1];
for(let i=1;i<=100;i++){const r=oldCapItemEnd+i,id=`"ITEM-${String(i).padStart(3,'0')}"`;for(const h of capItem.headers)setF('Current Capture',col(capItem.startCol+capItem.headers.indexOf(h))+r,h==='Baseline ID'?"='Project & Estimate'!$B$6":h==='Revision'?"='Project & Estimate'!$B$4":`=${find('tblItems',h,'Selection ID',id)}`);}
setV('Current Capture','A4','Filter out Validation=Unused before snapshotting. Include all used and retired records; headers match the extended Baselines tables.');

// Keep the user's guide and original steps, updating the required workflow entries.
const guide=[['A14','Item Selection'],['B14','Choose exact catalog codes or enter a Custom/Modified project item with description, UOM and spec basis. The selected record supplies estimate metadata. Project Discipline is editable.'],['A15','Quantity Sections'],['B15','Assign a selected item to a permanent Calc ID, reusable Section ID and numeric station limits. Filter by discipline/section; Open Workup reaches that calculation proof. Station span does not set measured length.'],['A16','Item Search and Item Catalog'],['B16','Search typed text and discipline, then copy an exact item code into Item Selection. The full catalog retains historical status, source lines and review flags. Check current applicability.'],['A17','Section Workups'],['B17','Permanent proof blocks retrieve item/section, measurements, quantity and review by Calc ID. Each has editable rough notes and screenshot space. Numeric quantities come from the discipline schedule.'],['B5','Retrieves selected item descriptions/UOMs from Item Selection and totals linked discipline quantities. Set engineering payment treatment, specification, rounding and unit price. The original DEMO items remain visible for comparison.'],['B8','Retains geometry and lump-sum proofs and provides a directory to the permanent Section Workups. Each assigned calculation has an Open Workup link.']];
for(const [a,v] of guide){setV('Read Me',a,v);if(+a.slice(1)>=14){const sh=wb.worksheets.getItem('Read Me');sh.getRange(a).format={font:{name:'Arial',size:10,color:a[0]==='A'?'#216E79':ink,bold:a[0]==='A'},wrapText:true,rowHeight:65};}}
const steps=[['B6','First select project items on Item Selection. Use Item Search for exact catalog keys; Custom/Modified items need entered description, UOM and spec basis. Next fill Quantity Sections with Section ID, selected item, alignment, numeric start/end, side and phase. Choose the matching discipline slot. Enter dimensions/counts, evidence and confirmed payment basis in that schedule.'],['B7','Use the prepared 100 item slots and 20 Calc IDs per discipline first. Every slot has linked estimate/capture formulas and a permanent proof block. Keep these literal IDs when sorting. Extension instructions below explain how to add more without overwriting earlier records.'],['B8','Resolve Item Selection, section assignment/check and schedule Validation messages. Unused slots do not represent scope. A selected item without a section shows Needs section. Zero is a measured result; a blank required measurement is unavailable.'],['B11','Filter Validation=Unused out of source and capture tables. Require Ready and Accepted for every used or retired record and selected item. Use a new baseline ID and matching calc/item/registry counts.'],['B12','Filter out Unused, then copy data rows only from tblCaptureCalcs. Paste Values below tblBaselineCalcs and expand the destination table. The new selection/Section ID/numeric station/basis fields are included. Never overwrite prior history.'],['B17','The catalog is a historical local ECMS export with source file/line and quality flags. Verify current item applicability. Replace illustrative measurements/proofs with actual plan revision/location evidence.'],['A21','Prepared capacity'],['B21','100 project items, 140 section calculations (20 per discipline). Unused slots remain visibly unused and do not enter the estimate. Original DEMO items and history remain for comparison; retire original DEMO schedule scope before project use.'],['A22','Add an item beyond capacity'],['B22','Add a tblSelection table row and enter a new literal ITEM ID. Copy metadata/validation formulas. Add a tblItems row with that Selection ID; copy a prepared selection row including lookup, aggregate, signature and review formulas. Add tblCaptureItems row with the same Selection ID and matching formulas. Extend selection validation lists to include the new ID.'],['A23','Add a calculation beyond capacity'],['B23','Copy a prepared tblSections row and a prepared row in the appropriate discipline table; replace both Calc IDs with one new literal ID. Keep Section ID as the shared station group. Copy a complete Section Workups block, enter the new Calc ID at its top, and update both Open Workup hyperlinks plus the source Signature/Workup Signature note references to the new notes cells.'],['A24','Complete the extension'],['B24','Add the new Calc ID and Source Table to tblCaptureCalcs and copy lookup formulas. Use Table Design > Resize Table if a copied row is outside a table. Before measuring, check the item lookup and proof link; after measuring, compare the schedule result with its section, workup and item aggregate. Save a copy before changing capacity.'],['A25','DY4 example basis'],['B25','0960-0002 uses LF in this historical catalog. The example confirms two 4-inch yellow stripes at 100% coverage, with entered run lengths 15,000 and 25,000 ft. The resulting 30,000 and 50,000 LF sum to 80,000 LF. Confirm actual plan geometry and payment basis before use.'],['A26','Workup evidence'],['B26','Use Open Workup for that Calc ID. Enter rough notes and paste a plan image in that block screenshot space. Update the screenshot/source revision field whenever replacing an image; Excel cannot detect image or external plan edits automatically.'],['A27','Manual method / uncommon UOM'],['B27','For LB, metric units or another project payment basis, use manual in the discipline schedule. Enter Manual Qty and Manual Basis in the selected item UOM, evidence, source revision, preparer and Basis Confirmed=Yes. Do not infer quantity from the station span.']];
for(const [a,v] of steps){setV('Instructions',a,v);const sh=wb.worksheets.getItem('Instructions');sh.getRange(a).format={font:{name:'Arial',size:10,color:a[0]==='A'?'#216E79':ink,bold:a[0]==='A'},wrapText:true,rowHeight:+a.slice(1)>20?90:95};}
setV('Detailed Workups','A73','Section workup directory');setV('Detailed Workups','A74','Calc ID');setV('Detailed Workups','B74','Section ID');setV('Detailed Workups','C74','Item');setV('Detailed Workups','D74','Open Workup');
for(const [i,rec] of records.entries()){const r=75+i;setV('Detailed Workups','A'+r,rec.calcId);setF('Detailed Workups','B'+r,`=${find('tblSections','Section ID','Calc ID',`$A${r}`)}`);setF('Detailed Workups','C'+r,`=${find('tblSections','Item Code','Calc ID',`$A${r}`)}`);setF('Detailed Workups','D'+r,`=HYPERLINK("#'Section Workups'!A${rec.workupBlock}","Open Workup")`);}

// Map native formulas to A1 for artifact evaluation; quoted strings are immutable.
stage('0 guides/capture');
function executable(f,fn){return f.split(/("(?:[^"]|"")*")/g).map((p,i)=>i%2?p:fn(p)).join('');}
function ui(f){return executable(f,p=>p.replace(/\b(tbl\w+)\[\[#This Row\],\[([^\]]+)\]\]/g,'[@[$2]]').replace(/\[\[#This Row\],\[([^\]]+)\]\]/g,'[@[$1]]').replace(/\[#This Row\]/g,'@'));}
function translate(f,table,row){
 f=ui(f);f=executable(f,p=>p.replace(/\[@\[([^\]]+)\]\]|\[@([^\]]+)\]/g,(_,a,b)=>{const h=a||b;if(!table||!table.headers.includes(h))throw Error(`Unknown row header ${h}: ${table?.name}`);return `$${col(table.startCol+table.headers.indexOf(h))}${row}`;}).replace(/\b(tbl\w+)\[([^\]]+)\]/g,(_,name,h)=>{const t=tables.get(name);if(!t||!t.headers.includes(h))throw Error(`Unknown table ${name}[${h}]`);const cc=col(t.startCol+t.headers.indexOf(h));let end=t.endRow;if(name==='tblCatalog'){end=t.endRow;}else if(name==='tblSelection'){end=8;}else if(name==='tblSections'){end=9;}else if(name==='tblItems'){end=itemStart+1;}else if(name==='tblCaptureItems'){end=oldCapItemEnd+2;}else if(name==='tblCaptureCalcs'){end=capEnd+3;}else{const lastOriginal=source.tables.find(z=>z.name===name);const recs=records.filter(r=>r.table===name&&r.sectionRow<=9);if(recs.length)end=Math.max(+lastOriginal.ref.match(/(\d+)$/)[1],...recs.map(r=>r.scheduleRow));else if(lastOriginal)end=+lastOriginal.ref.match(/(\d+)$/)[1];}return `${q(t.sheet)}$${cc}$${t.startRow+1}:$${cc}$${end}`;}));
 f=f.replace(/MATCH\(1,INDEX\((.*?)\,0\),0\)/g,(whole,expr)=>{const ranges=[...expr.matchAll(/('[^']+'!)\$([A-Z]+)\$(\d+):\$[A-Z]+\$(\d+)\s*=\s*([^)*]+)|EXACT\(('[^']+'!)\$([A-Z]+)\$(\d+):\$[A-Z]+\$(\d+),([^)]*)\)/g)];if(!ranges.length)return whole;const end=Number(ranges[0][4]||ranges[0][9]),start=Number(ranges[0][3]||ranges[0][8]);for(let i=start;i<=end;i++){let ok=true;for(const m of ranges){const sn=(m[1]||m[6]).slice(1,-2),column=m[2]||m[7],rhs=(m[5]||m[10]).trim(),actual=wb.worksheets.getItem(sn).getRange(column+i).values[0][0];let target;if(rhs.startsWith('"'))target=rhs.slice(1,-1);else if(rhs.includes('!')){const [sheet,a]=rhs.split('!');target=wb.worksheets.getItem(sheet.replaceAll("'",'')).getRange(a).values[0][0];}else target=wb.worksheets.getItem(table.sheet).getRange(rhs).values[0][0];if(actual!==target){ok=false;break;}}if(ok)return String(i-start+1);}return whole;});
 if(f.includes('SUMPRODUCT(')&&f.includes('EXACT(')){const start=f.indexOf('SUMPRODUCT(');let depth=1,end=start+11;for(;depth&&end<f.length;end++){if(f[end]==='(')depth++;else if(f[end]===')')depth--;}const body=f.slice(start+11,end-1),first=body.match(/'[^']+'!\$[A-Z]+\$(\d+):\$[A-Z]+\$(\d+)/);if(first){const terms=[];for(let r=+first[1];r<=+first[2];r++){const scalar=body.replace(/('[^']+'!\$[A-Z]+)\$(\d+):\$[A-Z]+\$(\d+)/g,(_,a,b)=>a+'$'+(r-Number(first[1])+Number(b)));let d=0,parts=[],anchor=0;for(let i=0;i<scalar.length;i++){if(scalar[i]==='(')d++;else if(scalar[i]===')')d--;else if(scalar[i]===','&&d===0){parts.push(scalar.slice(anchor,i));anchor=i+1;}}parts.push(scalar.slice(anchor));terms.push(parts.map(p=>'('+p+')').join('*'));}f=f.slice(0,start)+'SUM('+terms.join(',')+')'+f.slice(end);}}
 return f;
}
const formulaRecords=[...native.values()];
function tableFor(s,a){const m=a.match(/([A-Z]+)(\d+)/),cc=num(m[1]),r=+m[2];return [...tables.values()].find(t=>t.sheet===s&&r>t.startRow&&r<=t.endRow&&cc>=t.startCol&&cc<t.startCol+t.headers.length);}
console.log('Authoring blocks complete; evaluating',formulaRecords.length,'formulas');
stage('1 authored');
const formulaGroups=new Map();
// Static table column references are identical across cells. Expand once per native
// table/header so repeated lookups do not rebuild 12,530-row dependencies.
const nativeColumns=new Map();for(const t of tables.values())for(const h of t.headers){const cc=col(t.startCol+t.headers.indexOf(h));nativeColumns.set(`${t.name}[${h}]`,`${q(t.sheet)}$${cc}$${t.startRow+1}:$${cc}$${t.endRow}`);}
const guardSpecialized=[];
for(const f of formulaRecords.filter(f=>f.sheet!=='Item Catalog')){
 const t=tableFor(f.sheet,f.address),r=+f.address.match(/\d+/)[0],cc=f.address.match(/[A-Z]+/)[0];
 const rec=records.find(z=>z.discipline===f.sheet&&z.scheduleRow===r);
 const inactive=(t?.name==='tblSelection'&&r>8)||(t?.name==='tblSections'&&r>9)||(t?.name==='tblItems'&&r>itemStart+1)||(rec&&rec.sectionRow>9)||(t?.name==='tblCaptureCalcs'&&r>capEnd+3)||(t?.name==='tblCaptureItems'&&r>oldCapItemEnd+2)||(f.sheet==='Section Workups'&&records.find(z=>r>=z.workupBlock&&r<z.workupBlock+29)?.sectionRow>9);
 const h=t?.headers[num(cc)-t.startCol];
 if(/\b(?:_xlfn\.)?FORMULATEXT\(/.test(f.formula)){const m=ui(f.formula).match(/\[@\[([^\]]+)\]\]|\[@([^\]]+)\]/),address=col(t.startCol+t.headers.indexOf(m[1]||m[2]))+r,actual=ui(native.get(key(f.sheet,address)).formula);wb.worksheets.getItem(f.sheet).getRange(f.address).clear({applyTo:'contents'});wb.worksheets.getItem(f.sheet).getRange(f.address).values=[["'"+actual]];continue;}
 let evaluated;
 if(inactive&&!f.formula.includes('HYPERLINK(')){
  let value=['Validation','Review State','Assignment','Section Check','Quantity Sections','Scope'].includes(h)?'Unused':'';
  if(rec&&['Selection ID','Section ID','Pay Item','Unit','Item Description','Project Discipline','Location','Alignment','Phase','Start ft','End ft','Offset/Side'].includes(h))value='';
  const inactiveRecord=rec||(t?.name==='tblCaptureCalcs'?records[r-capEnd-1]:null)||(f.sheet==='Section Workups'?records.find(z=>r>=z.workupBlock&&r<z.workupBlock+29):null);
  const input=inactiveRecord?`${q('Quantity Sections')}$C${inactiveRecord.sectionRow}`:t?.name==='tblSelection'?`${q(f.sheet)}$B${r}`:t?.name==='tblSections'?`${q(f.sheet)}$C${r}`:t?.name==='tblItems'?`${q('Item Selection')}$B${7+r-itemStart}`:t?.name==='tblCaptureItems'?`${q('Item Selection')}$B${6+r-oldCapItemEnd}`:'""';
  evaluated=`=IF(${input}="","${value}","Verification scope exceeded")`;guardSpecialized.push({sheet:f.sheet,address:f.address,prerequisite:input,branch:value});
 }else evaluated=translate(f.formula,t,r);
 const gkey=f.sheet+'!'+cc,group=formulaGroups.get(gkey)||[];group.push({row:r,formula:evaluated});formulaGroups.set(gkey,group);
}
stage('2 translated');let lastSheet='';for(const [gkey,items] of formulaGroups){items.sort((a,b)=>a.row-b.row);const split=gkey.lastIndexOf('!'),sheet=gkey.slice(0,split),cc=gkey.slice(split+1);if(sheet!==lastSheet){stage(`3 inserting ${sheet}`);lastSheet=sheet;}let start=0;for(let i=1;i<=items.length;i++)if(i===items.length||items[i].row!==items[i-1].row+1){wb.worksheets.getItem(sheet).getRange(`${cc}${items[start].row}:${cc}${items[i-1].row}`).formulas=items.slice(start,i).map(f=>[f.formula]);start=i;}}
cat.getRange(`K7:K${catalog.length+6}`).formulas=Array.from({length:catalog.length},(_,i)=>[translate(native.get(key('Item Catalog','K'+(i+7))).formula,tables.get('tblCatalog'),i+7)]);
console.log('Formula batches inserted; recalculating');
// Date cells are numeric serials in the intended engine.
for(const s of allNames){const sh=wb.worksheets.getItem(s),vals=sh.getUsedRange().values;for(let r=0;r<vals.length;r++)for(let j=0;j<(vals[r]?.length||0);j++)if(vals[r][j] instanceof Date)sh.getCell(r,j).values=[[(vals[r][j].getTime()-Date.UTC(1899,11,30))/86400000]];}
wb.recalculate();

const cases=[],read=(s,a)=>wb.worksheets.getItem(s).getRange(a).values[0][0],put=(s,a,v)=>wb.worksheets.getItem(s).getRange(a).values=[[v]];
function check(label,actual,expected){const pass=typeof actual==='number'&&typeof expected==='number'?Math.abs(actual-expected)<1e-7:(actual??'')===(expected??'');cases.push({label,actual,expected,pass});if(!pass)console.log('FAIL',label,JSON.stringify(actual),'wanted',JSON.stringify(expected));}
const pm=records[0],pm2=records[1],pmh=tables.get(pm.table).headers,pmcell=(h,rec=pm)=>col(pmh.indexOf(h)+1)+rec.scheduleRow;
check('exact-code prefix',read('Item Selection','C7'),'0960');check('exact-code suffix leading zeros',read('Item Selection','D7'),'0002');check('exact-code UOM',read('Item Selection','F7'),'LF');check('two stripes first quantity',read(pm.discipline,pmcell('Quantity')),30000);check('two stripes second quantity',read(pm.discipline,pmcell('Quantity',pm2)),50000);check('item aggregate once',read('Project & Estimate','K'+itemStart),80000);check('proof first numeric link',read('Section Workups',pm.workupQuantityCell),30000);check('proof second numeric link',read('Section Workups',pm2.workupQuantityCell),50000);
check('proof method input',read('Section Workups','F'+(pm.workupBlock+2)),'stripe_ft');check('proof width input',read('Section Workups','F'+(pm.workupBlock+3)),4/12);
put('Quantity Sections','S7','Retired');wb.recalculate();check('retired section quantity zero',read(pm.discipline,pmcell('Quantity')),0);check('retired section aggregate excludes once',read('Project & Estimate','K'+itemStart),50000);put('Quantity Sections','S7','Active');
const signature=read(pm.discipline,pmcell('Signature'));put('Quantity Sections','G7',10100);put('Quantity Sections','H7',25100);wb.recalculate();check('same-total station edit quantity',read(pm.discipline,pmcell('Quantity')),30000);check('same-total station edit signature',read(pm.discipline,pmcell('Signature'))===signature,false);put('Quantity Sections','G7',10000);put('Quantity Sections','H7',25000);
put(pm.discipline,pmcell('Length ft'),null);wb.recalculate();check('blank measurement unavailable',read(pm.discipline,pmcell('Quantity')),'');check('blank aggregate unavailable',read('Project & Estimate','K'+itemStart),'');put(pm.discipline,pmcell('Length ft'),0);wb.recalculate();check('zero measurement remains numeric',read(pm.discipline,pmcell('Quantity')),0);put(pm.discipline,pmcell('Length ft'),15000);
put('Item Selection','G7','Signing');wb.recalculate();check('discipline-only assignment mismatch',read('Quantity Sections','N7'),'Discipline mismatch');check('discipline-only signature changed',read(pm.discipline,pmcell('Signature'))===signature,false);put('Item Selection','G7','Pavement Markings');
const notes=read('Section Workups',pm.workupNotesCell);put('Section Workups',pm.workupNotesCell,'Updated rough calculation notes');wb.recalculate();check('proof notes reopen signature',read(pm.discipline,pmcell('Signature'))===signature,false);put('Section Workups',pm.workupNotesCell,notes);
// Sort whole assignment records; stable IDs keep source measurements and proof association.
const sectionSaved=wb.worksheets.getItem('Quantity Sections').getRange('A7:S8').values;const literalCols=[0,1,2,3,4,5,6,7,8,9,18];for(const j of literalCols){put('Quantity Sections',col(j+1)+'7',sectionSaved[1][j]);put('Quantity Sections',col(j+1)+'8',sectionSaved[0][j]);}wb.recalculate();check('sort stable first section',read(pm.discipline,pmcell('Section ID')),'SEC-01');check('sort proof association',read('Section Workups','B'+(pm.workupBlock+1)),'SEC-01');check('sort quantity stays attached',read(pm.discipline,pmcell('Quantity')),30000);for(const j of literalCols){put('Quantity Sections',col(j+1)+'7',sectionSaved[0][j]);put('Quantity Sections',col(j+1)+'8',sectionSaved[1][j]);}
put('Item Selection','B8','0930-0110');put('Item Selection','G8','Signing');wb.recalculate();check('missing section visible',read('Item Selection','P8'),'Needs section');check('missing section item unavailable',read('Project & Estimate','K'+(itemStart+1)),'');put('Item Selection','B8',null);put('Item Selection','G8',null);
const next=records[2];for(const [cc,v] of [['B','SEC-03'],['C','ITEM-001'],['E','Mainline'],['F','Third section'],['G',50000],['H',51000],['I','Centerline'],['J','Final']])put('Quantity Sections',cc+next.sectionRow,v);for(const [h,v] of [['Method','stripe_ft'],['Length ft',1000],['Count',2],['Coverage',1],['Basis Confirmed','Yes'],['Source Revision','D01'],['Evidence','Third prepared record'],['Preparer','Demo engineer']])put(next.discipline,pmcell(h,next),v);wb.recalculate();check('new slot quantity',read(next.discipline,pmcell('Quantity',next)),2000);check('new slot aggregate',read('Project & Estimate','K'+itemStart),82000);for(const cc of ['B','C','E','F','G','H','I','J'])put('Quantity Sections',cc+next.sectionRow,null);for(const h of ['Method','Length ft','Count','Coverage','Source Revision','Evidence','Preparer'])put(next.discipline,pmcell(h,next),null);put(next.discipline,pmcell('Basis Confirmed',next),'No');
const searchCount=read('Item Search','E4');put('Item Search','B5','0960-0002');wb.recalculate();check('typed exact search changes matches',read('Item Search','E4'),1);check('typed exact search results code',read('Item Search','A8'),'0960-0002');put('Item Search','B5','yellow');
put('Item Search','B4','Signing');wb.recalculate();check('search discipline changes results',read('Item Search','E4')===searchCount,false);put('Item Search','B4','Pavement Markings');
wb.recalculate();
await fs.writeFile(path.join(support,'selection-engine-tests.json'),JSON.stringify(cases,null,2));
await fs.writeFile(path.join(support,'selection-guard-specialization.json'),JSON.stringify(guardSpecialized,null,2));
await fs.writeFile(path.join(root,'selection-contract.json'),JSON.stringify({schemaVersion:1,output:'PSE-Quantity-Workflow.xlsx',sourceSha256:source.sha256,capacity,records,tables:[...tables.values()],nativeFormulaCount:formulaRecords.length,preparedItemStart:itemStart,tabOrder:['Item Selection','Quantity Sections',...source.sheets.map(s=>s.name),'Item Search','Item Catalog','Section Workups'],historyExtra,itemExtra,engineVerification:'equivalent bounded A1 formulas; native Excel and Excel web execution unavailable'},null,2));
await fs.writeFile(path.join(support,'selection-native-formulas.json'),JSON.stringify(formulaRecords));
await fs.writeFile(path.join(support,'selection-changes.json'),JSON.stringify([...changes.values()]));
const cache=[];for(const f of formulaRecords)cache.push({sheet:f.sheet,address:f.address,value:read(f.sheet,f.address)});await fs.writeFile(path.join(support,'selection-calculated-values.json'),JSON.stringify(cache));
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:50},maxChars:6500});await fs.writeFile(path.join(support,'selection-errors.ndjson'),errors.ndjson);
await (await SpreadsheetFile.exportXlsx(wb)).save(path.join(support,'selection-authored.xlsx'));
await fs.mkdir(path.join(support,'selection-renders'),{recursive:true});
const ranges={'Item Selection':'A1:Q10','Quantity Sections':'A1:R10','Item Search':'A1:G15','Item Catalog':'A1:J12','Section Workups':'A1:I62','Project & Estimate':'A25:P35','Instructions':'A1:B27','Read Me':'A1:B17','Detailed Workups':'A73:D80','Current Capture':'A22:H30','Baselines':'A1:H12'};
for(const spec of specs)ranges[spec.sheet]=`A${tables.get(spec.table).endRow-21}:P${tables.get(spec.table).endRow-15}`;
for(const [name,range] of Object.entries(ranges)){try{const preview=await wb.render({sheetName:name,range,scale:1.1,format:'png'});await fs.writeFile(path.join(support,'selection-renders',name.replaceAll(/[&/ ]/g,'-')+'.png'),new Uint8Array(await preview.arrayBuffer()));}catch(e){console.log('Render unavailable',name,e.message);}}
console.log(JSON.stringify({passed:cases.filter(c=>c.pass).length,failed:cases.filter(c=>!c.pass).length,nativeFormulas:formulaRecords.length,authored:'support/selection-authored.xlsx'}));
if(cases.some(c=>!c.pass))process.exitCode=1;

```


## New file: workbooks/quantity-standard/support/finalize-selection-workflow.py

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
worder=['fileVersion','fileSharing','workbookPr','workbookProtection','bookViews','sheets','functionGroups','externalReferences','definedNames','calcPr','oleSize','customWorkbookViews','pivotCaches','smartTagPr','smartTagTypes','webPublishing','fileRecoveryPr','webPublishObjects','extLst']
sw[:]=sorted(list(sw),key=lambda e:worder.index(e.tag.split('}')[-1]) if e.tag.split('}')[-1] in worder else 999)
result['xl/workbook.xml']=E.tostring(sw,encoding='utf-8',xml_declaration=True);result['xl/_rels/workbook.xml.rels']=E.tostring(sr,encoding='utf-8',xml_declaration=True)
content=E.fromstring(result['[Content_Types].xml']);partnames={e.get('PartName') for e in content}
for name,p in sm.items():
 if '/'+p not in partnames:E.SubElement(content,'{'+C+'}Override',{'PartName':'/'+p,'ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'})
for p in tableByName.values():
 if '/'+p not in partnames:E.SubElement(content,'{'+C+'}Override',{'PartName':'/'+p,'ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml'})
result['[Content_Types].xml']=E.tostring(content,encoding='utf-8',xml_declaration=True)
out=ROOT/'PSE-Quantity-Workflow.xlsx'
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for p,b in result.items():z.writestr(p,b)
receipt={'sourceSha256':hashlib.sha256((ROOT/'PSE-Quantity-Browser.xlsx').read_bytes()).hexdigest(),'sourceUnchanged':hashlib.sha256((ROOT/'PSE-Quantity-Browser.xlsx').read_bytes()).hexdigest()==contract['sourceSha256'],'outputSha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'genuineArtifactFormulaCaches':genuine,'preservedOriginalParts':sum(result.get(p)==b for p,b in source.items()),'totalOriginalParts':len(source),'nativeExecution':'Unavailable; previous native route failed before execution','mixedTableCalculatedColumnFormula':'Omitted on mixed legacy/workflow columns so existing formulas cannot overwrite new keyed workflow formulas; manual extension instructions supplied.'}
(ROOT/'support/selection-preservation.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))

```


## New file: workbooks/quantity-standard/support/repair-selection-candidate.mjs

```
import fs from 'node:fs/promises';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const file=new URL('selection-authored.xlsx',import.meta.url).pathname.replace(/^\/([A-Za-z]:)/,'$1');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(file));
const native=JSON.parse(await fs.readFile(new URL('selection-native-formulas.json',import.meta.url),'utf8'));
const contract=JSON.parse(await fs.readFile(new URL('../selection-contract.json',import.meta.url),'utf8'));
const cases=JSON.parse(await fs.readFile(new URL('selection-engine-tests.json',import.meta.url),'utf8'));
const read=(s,a)=>wb.worksheets.getItem(s).getRange(a).values[0][0],put=(s,a,v)=>wb.worksheets.getItem(s).getRange(a).values=[[v]];
for(const f of native){if(f.formula.includes('HYPERLINK(')){const friendly=f.formula.match(/,"([^"]+)"\)\s*$/)?.[1];if(friendly)wb.worksheets.getItem(f.sheet).getRange(f.address).formulas=[[`="${friendly}"`]];}}
for(const address of ['C7','D7'])wb.worksheets.getItem('Item Selection').getRange(address).formulas=[[`=${address[0]==='C'?'LEFT':'RIGHT'}(B7,4)&""`]];
for(const name of contract.tabOrder){const sh=wb.worksheets.getItem(name),forms=sh.getUsedRange().formulas;for(let r=0;r<forms.length;r++)for(let j=0;j<(forms[r]?.length||0);j++){const f=forms[r][j];if(!f?.includes("'Detailed Workups'!"))continue;const fixed=f.replace(/INDEX\(('Detailed Workups'!\$([A-Z]+)\$40:\$\2\$40),MATCH\([^)]*\)\)/g,(_,range)=>range.split(':')[0]);if(fixed!==f)sh.getCell(r,j).formulas=[[fixed]];}}
for(const f of native){if(f.sheet==='Pavement Markings'&&['C9','C10','C11','AK9','AK10','AK11'].includes(f.address)){const row=+f.address.match(/\d+/)[0];const sh=wb.worksheets.getItem(f.sheet),formula=sh.getRange(f.address).formulas[0][0];sh.getRange(f.address).formulas=[[formula.replace(/TEXT\((\$[A-Z]+\d+),"0\+00\.00"\)/g,(_,a)=>`TEXT(INT(${a}/100),"0")&"+"&TEXT(MOD(${a},100),"00.00")`)]];f.formula=f.formula.replace(/TEXT\((\[@\[([^\]]+)\]\]),"0\+00\.00"\)/g,(_,a)=>`TEXT(INT(${a}/100),"0")&"+"&TEXT(MOD(${a},100),"00.00")`);}}
// The imported artifact evaluator returns #VALUE! when a SUMIFS range contains an
// unmatched text/error result. Scalar IFs implement the identical inclusion rule.
for(const name of ['Project & Estimate','Current Capture']){const sh=wb.worksheets.getItem(name),forms=sh.getUsedRange().formulas;for(let r=0;r<forms.length;r++)for(let j=0;j<(forms[r]?.length||0);j++){let f=forms[r][j];if(!f?.includes("SUMIFS('Roadway & Drainage'!"))continue;f=f.replace(/SUMIFS\('Roadway & Drainage'!\$([A-Z]+)\$(\d+):\$[A-Z]+\$(\d+),'Roadway & Drainage'!\$([A-Z]+)\$\d+:\$[A-Z]+\$\d+,([^,]+),'Roadway & Drainage'!\$([A-Z]+)\$\d+:\$[A-Z]+\$\d+,"Active"\)/g,(_,sum,start,end,item,rhs,scope)=>`SUM(${Array.from({length:+end-+start+1},(_,i)=>`IF(AND('Roadway & Drainage'!$${item}$${+start+i}=${rhs},'Roadway & Drainage'!$${scope}$${+start+i}="Active"),'Roadway & Drainage'!$${sum}$${+start+i},0)`).join(',')})`);sh.getCell(r,j).formulas=[[f]];}}
wb.recalculate();
const pm=wb.worksheets.getItem('Pavement Markings');const sig=read('Pavement Markings','AN9');
const rerun=(label,actual,expected)=>{const c=cases.find(c=>c.label===label);if(c)Object.assign(c,{actual,expected,pass:actual===expected});};
rerun('item aggregate once',read('Project & Estimate','K31'),80000);
put('Quantity Sections','S7','Retired');wb.recalculate();rerun('retired section aggregate excludes once',read('Project & Estimate','K31'),50000);put('Quantity Sections','S7','Active');
put('Quantity Sections','G7',10100);put('Quantity Sections','H7',25100);wb.recalculate();rerun('same-total station edit signature',read('Pavement Markings','AN9')===sig,false);put('Quantity Sections','G7',10000);put('Quantity Sections','H7',25000);
put('Item Selection','G7','Signing');wb.recalculate();rerun('discipline-only signature changed',read('Pavement Markings','AN9')===sig,false);put('Item Selection','G7','Pavement Markings');
const note=read('Section Workups','B20');put('Section Workups','B20','Changed proof notes');wb.recalculate();rerun('proof notes reopen signature',read('Pavement Markings','AN9')===sig,false);put('Section Workups','B20',note);
for(const [a,v] of [['B9','SEC-03'],['C9','ITEM-001'],['E9','Mainline'],['F9','Third section'],['G9',50000],['H9',51000],['I9','Centerline'],['J9','Final']])put('Quantity Sections',a,v);for(const [a,v] of [['D11','stripe_ft'],['E11',1000],['F11',2],['G11',1],['AX11','Yes'],['N11','D01'],['O11','Third record'],['P11','Demo engineer']])put('Pavement Markings',a,v);wb.recalculate();rerun('new slot aggregate',read('Project & Estimate','K31'),82000);for(const a of ['B9','C9','E9','F9','G9','H9','I9','J9'])put('Quantity Sections',a,null);for(const a of ['D11','E11','F11','G11','N11','O11','P11'])put('Pavement Markings',a,null);put('Pavement Markings','AX11','No');
wb.recalculate();
const caches=native.map(f=>({sheet:f.sheet,address:f.address,value:read(f.sheet,f.address)}));
const errors=caches.filter(c=>typeof c.value==='string'&&/^#(?:VALUE!|NAME\?|REF!|DIV\/0!|N\/A|NUM!)/.test(c.value));
console.log('remaining errors',JSON.stringify(errors.slice(0,20)),'count',errors.length);console.log('failed tests',JSON.stringify(cases.filter(c=>!c.pass)));
await fs.writeFile(new URL('selection-calculated-values.json',import.meta.url),JSON.stringify(caches));await fs.writeFile(new URL('selection-native-formulas.json',import.meta.url),JSON.stringify(native));await fs.writeFile(new URL('selection-engine-tests.json',import.meta.url),JSON.stringify(cases,null,2));
await (await SpreadsheetFile.exportXlsx(wb)).save(file);
for(const name of ['Item Selection','Quantity Sections','Pavement Markings','Project & Estimate','Section Workups']){const range=name==='Pavement Markings'?'A6:P12':name==='Project & Estimate'?'A25:P34':name==='Section Workups'?'A1:I62':name==='Item Selection'?'A1:Q10':'A1:S10';const p=await wb.render({sheetName:name,range,scale:1.1,format:'png'});await fs.writeFile(new URL('selection-renders/'+name.replaceAll(/[&/ ]/g,'-')+'.png',import.meta.url),new Uint8Array(await p.arrayBuffer()));}
if(errors.length||cases.some(c=>!c.pass))process.exitCode=1;

```


## New file: workbooks/quantity-standard/support/selection-feature-tests.py

```
"""Saved-workbook feature assertions; rerun after the builder and finalizer."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
import json,re,unittest
ROOT=Path(__file__).resolve().parent.parent
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def read_book(path):
 with ZipFile(path) as z:files={n:z.read(n) for n in z.namelist()}
 ss=[''.join(e.itertext()) for e in E.fromstring(files.get('xl/sharedStrings.xml',b'<sst/>')).findall(N+'si')]
 rel={e.get('Id'):e.get('Target') for e in E.fromstring(files['xl/_rels/workbook.xml.rels'])}
 data={}
 for s in E.fromstring(files['xl/workbook.xml']).find(N+'sheets'):
  p=rel[s.get(R+'id')];p='xl/'+p if not p.startswith('/') else p[1:];cells={}
  for c in E.fromstring(files[p]).iter(N+'c'):
   v=c.find(N+'v');v=v.text if v is not None else ''
   if c.get('t')=='s':v=ss[int(v)]
   if c.get('t')=='inlineStr':v=''.join(c.find(N+'is').itertext())
   if c.get('t') in [None,'n'] and v!='':
    try:v=float(v)
    except ValueError:pass
   f=c.find(N+'f');cells[c.get('r')]={'value':v,'formula':f.text if f is not None else ''}
  data[s.get('name')]=cells
 return files,data
class FeatureTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.files,cls.book=read_book(ROOT/'PSE-Quantity-Workflow.xlsx')
  cls.contract=json.loads((ROOT/'selection-contract.json').read_text())
 def test_catalog_ids_and_units(self):
  catalog=json.loads((ROOT/'item-catalog.json').read_text(encoding='utf-8'));by={i['code']:i for i in catalog}
  self.assertEqual(by['0960-0002']['uom'],'LF')
  self.assertEqual(by['0930-0004']['uom'],'SF')
  self.assertEqual(by['0930-0101']['uom'],'LB')
  self.assertEqual(by['0930-0110']['uom'],'EA')
  self.assertTrue(all(re.fullmatch(r'\d{4}-\d{4}',i['code']) for i in catalog))
 def test_exact_item_lookup(self):
  s=self.book['Item Selection'];self.assertEqual(s['B7']['value'],'0960-0002')
  self.assertEqual(s['C7']['value'],'0960');self.assertEqual(s['D7']['value'],'0002');self.assertEqual(s['F7']['value'],'LF')
  self.assertIn('MATCH',s['C7']['formula']);self.assertIn(',0)',s['C7']['formula'])
 def test_two_sections_and_individual_proofs(self):
  s=self.book['Quantity Sections'];self.assertEqual(s['G7']['value'],10000);self.assertEqual(s['H7']['value'],25000)
  self.assertEqual(s['G8']['value'],25000);self.assertEqual(s['H8']['value'],50000)
  self.assertEqual(s['O7']['value'],30000);self.assertEqual(s['O8']['value'],50000)
  self.assertNotEqual(s['Q7']['formula'],s['Q8']['formula'])
  self.assertIn('HYPERLINK',s['Q7']['formula']);self.assertIn('Section Workups',s['Q7']['formula'])
 def test_stable_keys_and_real_source(self):
  for record in self.contract['records']:
   self.assertNotIn('ROW(',self.book['Quantity Sections'][record['sectionCell']]['formula'])
   w=self.book['Section Workups'];self.assertEqual(w[record['workupIdCell']]['value'],record['calcId'])
   self.assertIn('MATCH',w[record['workupQuantityCell']]['formula'])
 def test_all_engine_feature_cases(self):
  cases=json.loads((ROOT/'support/selection-engine-tests.json').read_text());self.assertGreaterEqual(len(cases),15)
  self.assertEqual([c for c in cases if not c['pass']],[])
  for topic in ['sort','blank','zero','discipline','same-total','aggregate','missing section','proof','new slot']:
   self.assertTrue(any(topic in c['label'] for c in cases),topic)
 def test_history_and_original_preserved(self):
  _,before=read_book(ROOT/'PSE-Quantity-Browser.xlsx')
  for sheet in ['Baselines','Reviews','Change Log']:
   for address,c in before[sheet].items():self.assertEqual(self.book[sheet][address]['value'],c['value'],(sheet,address))
  originals=list(before);new=[n for n in self.book if n in before];self.assertEqual(new,originals)
 def test_native_serialization(self):
  for p,b in self.files.items():
   if p.startswith(('xl/worksheets/','xl/tables/')) and p.endswith('.xml'):
    for node in E.fromstring(b).iter():
     if node.tag in [N+'f',N+'calculatedColumnFormula']:
      executable=re.sub(r'"(?:[^"]|"")*"','""',node.text or '')
      self.assertNotIn('[@',executable,p)
      self.assertIsNone(re.search(r'(?<![\w.])FORMULATEXT\(',executable),p)
if __name__=='__main__':unittest.main()

```


## New file: workbooks/quantity-standard/support/README-Selection.md

```
# Item and station-section workflow

Open the revised **PSE-Quantity-Workflow.xlsx**. The comparison file **PSE-Quantity-Browser.xlsx** stays unchanged. The two new workflow tabs lead into the original tabs, whose relative order is preserved.

Start on Item Selection. Use Item Search to type words or a code and select a discipline. Copy the exact code into an amber item-code cell; description, prefix, suffix and UOM populate from the historical ECMS catalog. Enter Project Discipline. Custom or Modified project items use entered description/UOM and spec basis.

Next, on Quantity Sections, choose an existing permanent Calc ID from the matching discipline, enter a reusable Section ID and the selected ITEM ID, then alignment, numeric station feet, side and phase. Enter `10000` for 100+00. Station span is context, not a measured marking length. Multiple item calculations can use one Section ID. Change Record State to Retired to preserve old scope and its evidence; do not clear the selection to retire it.

Measure in the discipline schedule. The Location field shows the Section ID and station range. Choose the method, enter measurements, evidence, source revision and preparer, and set Basis Confirmed in AX to Yes after confirming item/UOM/payment and measurement basis. A blank required input leaves quantity unavailable; numeric zero is preserved.

The example selects 0960-0002 LF for double yellow 4-inch markings, with two stripes at 100% coverage. Separate measured run lengths of 15,000 and 25,000 ft yield 30,000 and 50,000 LF, summing once to 80,000 LF. These are illustrative inputs and basis choices.

Open Workup on Quantity Sections or a discipline row reaches that Calc ID's permanent proof block. Detailed Workups also has a directory beginning at row 73. Each block has linked measurements/results, editable rough notes and its own plan screenshot space. Update screenshot/source revision when replacing an image; image content itself cannot trigger a signature change.

100 item slots and 20 calculations per discipline are prepared, including lookup, capture and proof links. Instructions rows 21–24 explain exact manual extension steps. Unused slots do not enter estimates or snapshots. Original DEMO records remain visible for comparison; retire their schedule Scope before replacing the example with project scope.

Use the existing review/baseline workflow. Filter Unused out of capture tables, retain used and retired records, and append values to history. Calculation snapshots have new Selection ID/Section ID/start/end/basis fields. New item selection, discipline and catalog source metadata are retained in the frozen item Signature; item-history columns remain unchanged to preserve the adjacent baseline registry.

The workbook has ordinary formulas and internal hyperlinks, with no VBA. Artifact-tool evaluates equivalent bounded A1 formulas and supplies only its actual computed caches. Saved formulas retain native structured references serialized with `[#This Row]`. Mixed legacy/workflow tables omit one universal calculated-column formula because it would overwrite one branch; copy a prepared workflow row when extending.

Native Excel opening/recalculation and Excel web editing remain unverified for this new workbook. The earlier native approval route failed before execution and was not bypassed. Use automatic calculation and inspect current visible results before recording a project review or baseline.

```
