import fs from 'node:fs/promises';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';

const [input, output] = process.argv.slice(2);
const release=JSON.parse(await fs.readFile(input,'utf8'));
const snapshot=release.snapshot;
const workbook=Workbook.create();
const sheets=['Estimate','Quantity evidence','Cost components','Review findings'];
for (const name of sheets) workbook.worksheets.add(name);
const literal=value=>typeof value==='string'&&/^[=+@-]/.test(value)?"'"+value:value;
// Excel numeric cells retain about 15 significant digits. Keep larger values
// as exact text and never replace the service's decimal amount with a float.
const excelNumber=value=>{
  const significant=String(value??'0').replace(/[^0-9]/g,'').replace(/^0+/,'').length;
  return significant<=15&&Number.isFinite(Number(value))?Number(value):String(value);
};
function write(name,headers,rows,widths){
  const sheet=workbook.worksheets.getItem(name);
  sheet.getRange('A1').values=[[snapshot.project.name+' — '+name]];
  sheet.getRange('A2').values=[['Issued revision '+release.version+' | '+snapshot.project.estimate_date]];
  sheet.getRangeByIndexes(3,0,1,headers.length).values=[headers];
  if(rows.length) sheet.getRangeByIndexes(4,0,rows.length,headers.length).values=rows.map(r=>r.map(literal));
  sheet.getRangeByIndexes(0,0,rows.length+5,headers.length).format.font.name='Aptos';
  sheet.getRangeByIndexes(0,0,rows.length+5,headers.length).format.font.size=11;
  sheet.getRangeByIndexes(3,0,1,headers.length).format.fill='#17334D';
  sheet.getRangeByIndexes(3,0,1,headers.length).format.font.color='#FFFFFF';
  sheet.getRangeByIndexes(3,0,1,headers.length).format.font.bold=true;
  sheet.getRangeByIndexes(3,0,rows.length+1,headers.length).format.borders={preset:'all',style:'thin',color:'#D9D9D9'};
  sheet.getRangeByIndexes(3,0,rows.length+1,headers.length).format.wrapText=true;
  sheet.getRangeByIndexes(3,0,rows.length+1,headers.length).format.verticalAlignment='top';
  // columnWidth is Excel character units; incoming widths are design pixels.
  for(let n=0;n<headers.length;n++)sheet.getRangeByIndexes(0,n,rows.length+5,1).format.columnWidth=Math.round((widths[n]||110)/7);
  sheet.getRangeByIndexes(3,0,rows.length+1,headers.length).format.autofitRows();
  sheet.getRange('A1').format.font.size=18;
  return sheet;
}
const items=snapshot.items||[];
const estimate=write('Estimate',['Item','Description','Discipline','Quantity','Unit','Unit price','Extension','Price basis'],items.map(i=>[i.item_code,i.description,i.discipline,excelNumber(i.quantity),i.unit,excelNumber(i.unit_price),excelNumber(i.extended_cost),i.price_basis||'']),[110,330,140,100,70,110,125,330]);
if(items.length){
  for(let n=0;n<items.length;n++){
    const i=items[n];
    if([i.quantity,i.unit_price,i.extended_cost].every(v=>typeof excelNumber(v)==='number')&&Math.round(Number(i.quantity)*Number(i.unit_price)*100)/100===Number(i.extended_cost))
      estimate.getCell(n+4,6).formulas=[[`=ROUND(D${n+5}*F${n+5},2)`]];
  }
  let row=items.length+5;
  for(const [key,value] of Object.entries(snapshot.totals||{})){
    estimate.getCell(row,1).values=[[key.replaceAll('_',' ')]];
    estimate.getCell(row++,6).values=[[excelNumber(value)]];
  }
  estimate.getRangeByIndexes(4,5,items.length+10,2).setNumberFormat('$#,##0.00');
}
write('Quantity evidence',['Record','Item','Location','Design revision','Method','Inputs / formula','Quantity','Unit','Evidence','Review'],(snapshot.quantities||[]).filter(q=>q.active!==false).map(q=>[q.id,items.find(i=>i.id===q.item_id)?.item_code||q.item_id,q.location,q.design_revision,q.method,Object.entries(q.inputs||{}).map(([k,v])=>k.replaceAll('_',' ')+': '+v).join('\n')+'\n'+(q.calculation?.formula||''),excelNumber(q.calculated_quantity),q.unit,q.evidence_note||'',q.review_status]),[120,110,210,120,120,260,100,70,400,120]);
const costs=write('Cost components',['Component','Category','Method','Rate / amount','Basis','Calculated amount','Basis note'],(snapshot.cost_components||[]).map(c=>[c.label||c.name,c.category||c.kind,c.method,c.rate||c.amount,(c.base||c.basis||'')+(c.inclusive?' / inclusive':''),excelNumber(c.calculated_amount||c.amount||0),c.basis_note||c.basis||'']),[260,130,110,100,160,130,400]);
if(snapshot.cost_components?.length)costs.getRangeByIndexes(4,5,snapshot.cost_components.length,1).setNumberFormat('$#,##0.00');
write('Review findings',['Finding','Severity','Status','Source / basis','Determination'],(snapshot.findings||[]).map(f=>{
  const d=f.disposition||{};const paying=items.find(i=>i.id===d.paying_item_id);
  return [f.title,f.severity,f.status,(f.source?.title||f.source?.name||'')+'\n'+(f.basis||''),[d.decision,paying?'Paying item: '+paying.item_code:'',d.reason,d.evidence,d.approval_reference||d.external_approval_reference].filter(Boolean).join('\n')];
}),[330,120,100,420,420]);
workbook.recalculate();
// Preserve an accepted amount if the spreadsheet engine rounds differently.
for(let n=0;n<items.length;n++){
  const cell=estimate.getCell(n+4,6);const actual=cell.values?.[0]?.[0];
  if(typeof actual==='number'&&actual!==Number(items[n].extended_cost))cell.values=[[excelNumber(items[n].extended_cost)]];
}
const exported=await SpreadsheetFile.exportXlsx(workbook);await exported.save(output);
if(process.env.PSE_RENDER_EXPORT==='1'){
  for (const [name,lastRow,lastColumn] of [['Estimate',items.length+14,'H'],['Quantity evidence',(snapshot.quantities||[]).length+5,'J'],['Cost components',(snapshot.cost_components||[]).length+5,'G'],['Review findings',(snapshot.findings||[]).length+5,'E']]){
    const image=await workbook.render({sheetName:name,range:'A1:'+lastColumn+Math.min(lastRow,24),scale:1.4});
    await fs.writeFile(output+'.'+name.toLowerCase().replaceAll(' ','-')+'.png',new Uint8Array(await image.arrayBuffer()));
  }
}
