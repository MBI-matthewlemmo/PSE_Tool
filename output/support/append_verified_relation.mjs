// Apply the final source-supported post-payment relationship to the saved workbook.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
const support=path.dirname(fileURLToPath(import.meta.url)), out=path.dirname(support);
const filename=path.join(out,'Pub408-2026-Item-Ledger.xlsx');
const data=JSON.parse(await fs.readFile(path.join(out,'Pub408-2026-Ledger.json'),'utf8'));
const contract=JSON.parse(await fs.readFile(path.join(support,'workbook-contract.json'),'utf8'));
const entry=contract.tables.find(t=>t.collection==='relationships');
if(data.relationships.length!==entry.rows+1)throw new Error('Expected exactly one newly verified relationship');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(filename));
const sheet=wb.worksheets.getItem('Relationships');
const record=data.relationships.at(-1);
const serial=v=>v==null?null:Array.isArray(v)||typeof v==='object'?JSON.stringify(v):v;
sheet.tables.items[0].rows.add(null,[entry.fields.map(k=>serial(record[k]))]);
const newRow=entry.rows+5;
sheet.getRangeByIndexes(newRow,0,1,entry.fields.length).format={font:{name:'Arial',size:10,color:'#203040'},rowHeight:68,verticalAlignment:'top'};
for(let i=0;i<entry.fields.length;i++){
  if(/work$|conditions_and_exceptions/.test(entry.fields[i]))sheet.getCell(newRow,i).format.wrapText=true;
  if(record[entry.fields[i]]==null||typeof record[entry.fields[i]]==='string'||Array.isArray(record[entry.fields[i]]))sheet.getCell(newRow,i).setNumberFormat('@');
}
sheet.getCell(newRow,entry.fields.length).formulas=[[`=HYPERLINK("../../Old/408_2026_ie.pdf#page=${record.pdf_pages[0]}","PDF page ${record.pdf_pages[0]}")`]];
entry.rows=data.relationships.length;
for(const t of contract.tables){
  const tab=wb.worksheets.getItem(({items:'Item Ledger',sections:'Section Reference',requirements:'Requirements',relationships:'Relationships',bids:'Bid History',coverage:'Coverage'})[t.collection]);
  for(let i=0;i<t.fields.length;i++){
    if(['categories','pdf_pages','printed_pages','target_section_refs','applicable_item_codes'].includes(t.fields[i])){
      tab.getRangeByIndexes(5,i,t.rows,1).format.wrapText=true;
      tab.getRangeByIndexes(5,i,t.rows,1).format.columnWidth=36;
    }
  }
}
const sectionTable=contract.tables.find(t=>t.collection==='sections');
const sec=wb.worksheets.getItem('Section Reference'),linkCol=sectionTable.fields.length+1;
sec.getCell(4,linkCol).values=[['Detailed Requirements']];
sec.getCell(4,linkCol).format={fill:'#24445C',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},rowHeight:42,wrapText:true};
const firstReq=new Map();data.requirements.forEach((r,i)=>{if(!firstReq.has(r.section_id))firstReq.set(r.section_id,i+6);});
sec.getRangeByIndexes(5,linkCol,data.sections.length,1).formulas=data.sections.map(s=>[`=HYPERLINK("#'Requirements'!A${firstReq.get(s.section_id)}","View requirements")`]);
sec.getRangeByIndexes(5,linkCol,data.sections.length,1).format={columnWidth:25,font:{name:'Arial',size:10,color:'#225C90'}};
wb.recalculate();
await (await SpreadsheetFile.exportXlsx(wb)).save(filename);
await fs.writeFile(path.join(support,'workbook-contract.json'),JSON.stringify(contract,null,2));
console.log('Appended source-supported',record.clause_ref,'post payment relationship');
const dir=path.join(support,'reopened-renders');await fs.mkdir(dir,{recursive:true});
for(const sheetName of ['Item Ledger','Section Reference','Requirements','Relationships','Bid History','Coverage','Read Me']){
  const range=sheetName==='Read Me'?'A1:A24':sheetName==='Bid History'?'A1:I10':sheetName==='Requirements'||sheetName==='Relationships'?'A1:E9':'A1:F10';
  const pic=await wb.render({sheetName,range,scale:1.25,format:'png'});
  await fs.writeFile(path.join(dir,sheetName.replaceAll(' ','-')+'.png'),new Uint8Array(await pic.arrayBuffer()));
  console.log('Reopened and rendered',sheetName);
}
