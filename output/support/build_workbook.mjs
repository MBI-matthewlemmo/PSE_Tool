import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';

const support = path.dirname(fileURLToPath(import.meta.url));
const out = path.dirname(support);
const data = JSON.parse(await fs.readFile(path.join(out, 'Pub408-2026-Ledger.json'), 'utf8'));
const wb = Workbook.create();
const font = 'Arial', navy='#24445C', ink='#203040', gray='#627485';
const definitions = [];
const fieldLabel = key => key.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase()).replace(/Pdf/g,'PDF').replace(/Id\b/g,'ID').replace(/Ecms/g,'ECMS');
// PDF soft/nonbreaking hyphens can arrive as U+FFFE. Excel XML cannot store it.
const xmlText = v => typeof v === 'string' ? v.replaceAll('\uFFFE','-').replaceAll('\uFFFF','[unmapped glyph]') : v;
const serial = v => v === null || v === undefined ? null : xmlText(Array.isArray(v) || typeof v === 'object' ? JSON.stringify(v) : v);

function tableSheet(name, collection, preferred, options={}) {
  const rows = data[collection];
  const fields = [...preferred, ...[...new Set(rows.flatMap(Object.keys))].filter(k=>!preferred.includes(k))];
  const sheet = wb.worksheets.add(name);
  sheet.showGridLines=false;
  sheet.tabColor=options.color ?? navy;
  sheet.getRange('A2').values=[[name]];
  sheet.getRange('A2').format.font={name:font,size:14,bold:true,color:ink};
  sheet.getRange('A3').values=[[options.note ?? '2026 Initial Edition. Later 2026 changes unchecked.']];
  sheet.getRange('A3').format.font={name:font,size:10,color:gray};
  const matrix=[fields.map(fieldLabel),...rows.map(r=>fields.map(k=>serial(r[k])))];
  sheet.getRangeByIndexes(4,0,matrix.length,fields.length).values=matrix;
  const range=sheet.getRangeByIndexes(4,0,matrix.length,fields.length);
  range.format.font={name:font,size:10,color:ink};
  range.format.verticalAlignment='top';
  range.format.rowHeight=22;
  range.format.columnWidth=22;
  const header=sheet.getRangeByIndexes(4,0,1,fields.length);
  header.format.fill=navy;
  header.format.font={name:font,size:10,color:'#FFFFFF',bold:true};
  header.format.wrapText=true;
  header.format.rowHeight=42;
  header.format.horizontalAlignment='center';
  const table=sheet.tables.add(range,true,'Ledger_'+collection);
  table.showFilterButton=true;
table.showBandedRows=true;
  sheet.freezePanes.freezeRows(5);
  sheet.freezePanes.freezeColumns(options.freeze ?? 2);
  for(let col=0;col<fields.length;col++) {
    const key=fields[col], column=sheet.getRangeByIndexes(5,col,rows.length,1);
    const isText=rows.every(r=>r[key]==null || typeof r[key]==='string'||Array.isArray(r[key])||typeof r[key]==='object');
    if(isText) column.setNumberFormat('@');
    if(/description|title|heading|summary|note|detail|work$|conditions_and_exceptions|^text$|role$|locator_basis/.test(key)) {
      column.format.columnWidth=/^text$|conditions_and_exceptions/.test(key)?100:62;
      column.format.wrapText=true;
    }
    if(/_id$|_ids$|_refs$|pages$|flags$/.test(key))column.format.columnWidth=34;
    if(['categories','pdf_pages','printed_pages','target_section_refs','applicable_item_codes'].includes(key)){
      column.format.wrapText=true;
      column.format.columnWidth=36;
    }
    if(key==='unit_price')column.setNumberFormat('"$"#,##0.00');
    if(key==='quantity')column.setNumberFormat('#,##0.000');
    if(/^(use_from|use_to|letting_date)$/.test(key)) {
      column.values=rows.map(r=>[r[key]?new Date(r[key]+'T00:00:00Z'):null]);
      column.setNumberFormat('mm/dd/yyyy');
      column.format.columnWidth=17;
    }
    definitions.push([name,fieldLabel(key),key,describeField(key)]);
  }
  // Long text remains fully stored; compact rows permit filtering and formula-bar reading.
  const rowHeight=collection==='requirements'||collection==='relationships'?68:collection==='sections'?65:collection==='items'?42:30;
  sheet.getRangeByIndexes(5,0,rows.length,fields.length).format.rowHeight=rowHeight;
  const statusCol=fields.indexOf('mapping_status');
  if(statusCol>=0) sheet.getRangeByIndexes(5,statusCol,rows.length,1).conditionalFormats.add('containsText',{text:'No direct',format:{fill:'#FFF1D6',font:{color:'#8B5A13'}}});
  return {sheet,collection,fields,rows:rows.length,table:table.name};
}

function describeField(k) {
  const common={text:'Complete source clause text; numbered parts preserve long clauses without truncation.',summary:'Source excerpt; [...] marks shortened presentation. Full text remains in Requirements.',conditions_and_exceptions:'Enclosing source clause text, including nested exceptions; numbered parts for long text.',mapping_status:'Exact prefix-to-section link only. Current item/payment applicability is not inferred.',matched_payment_refs:'Limited named pay work plus exact unit matches; source conditions still apply.',section_payment_refs:'Section payment references for navigation; these do not assert applicability to this item.',target_section_refs:'Referenced source section tokens; referenced work does not establish separate payment.',applicable_item_codes:'Only explicitly matched item descriptions and units; an empty array means no individual item mapping.',clause_ref:'Numbered source subsection plus printed nested labels. See locator basis.',pdf_pages:'One-based pages in the source PDF.',printed_pages:'Printed source page labels.',context_pdf_pages:'PDF pages of the enclosing clause context.',current_ecms_verified:'False: supplied historical status has not been checked against live ECMS.',date_source_row:'Physical source line in the Section 0201 detail CSV.',source_row:'One-based CSV source row.',catalog_source_row:'Physical source start line in the original shifted master CSV.',original_unit:'Original catalog unit wording; normalized display unit is separately retained.',unit:'Exact normalized catalog/bid unit; no conversion.',unit_price:'Actual historical bid unit price. No estimate or recommended price.',bid_rank:'Original observed bid rank; bidder names unavailable.',historical_status:'Status from historical local export.',part:'Numbered continuation part.',parts:'Total continuation parts.',page_count_matches_toc:'Exact body page count compared with supplied TOC. Mismatches are source discrepancies.',interpretation_status:'Relationship evidence limits and required scope review.',relative_path:'Workspace-relative source path; filenames/hashes identify preserved source inputs.',sha256:'SHA-256 fingerprint of the exact source file.'};
  return common[k]?? (k.endsWith('_id')?'Stable cross-format record/source identifier.':k.endsWith('_summary')?'Source excerpt of categorized requirements; full text is in Requirements.':fieldLabel(k)+' as retained or derived from the named source.');
}

const pdfUrl='../../../Old/408_2026_ie.pdf';
function addPdfLink(entry, field, array=false){
  const col=entry.fields.length;
  entry.sheet.getCell(4,col).values=[['Source PDF']];
  entry.sheet.getCell(4,col).format={fill:navy,font:{name:font,size:10,bold:true,color:'#FFFFFF'},horizontalAlignment:'center',rowHeight:42};
  const rows=data[entry.collection];
  const formulas=rows.map(r=>{
    const n=array?r[field]?.[0]:r[field];
    return [n?`=HYPERLINK("../../Old/408_2026_ie.pdf#page=${n}","PDF page ${n}")`:''];
  });
  entry.sheet.getRangeByIndexes(5,col,rows.length,1).formulas=formulas;
  entry.sheet.getRangeByIndexes(5,col,rows.length,1).format={columnWidth:20,font:{name:font,size:10,color:'#225C90'},rowHeight:entry.collection==='items'?42:68};
}
const tables=[];
tables.push(tableSheet('Item Ledger','items',['code','description','unit','historical_status','mapping_status','section_number','section_title','matched_payment_refs','bid_observation_count'],{freeze:1,note:'12,530 historical ECMS codes. Section links do not establish individual payment applicability.'}));
tables.push(tableSheet('Section Reference','sections',['number','title','division','kind','pdf_start','pdf_end','description_summary','materials_summary','construction_summary','measurement_summary','payment_summary'],{freeze:2,note:'343 specification sections plus supporting provisions. Summaries are source excerpts.'}));
tables.push(tableSheet('Requirements','requirements',['clause_ref','heading','categories','summary','text','pdf_pages','printed_pages','requirement_id','section_id'],{freeze:1,note:'Complete extracted clause text. Nested references preserve printed source labels.'}));
tables.push(tableSheet('Relationships','relationships',['clause_ref','relationship_type','parent_work','related_work','conditions_and_exceptions','target_section_refs','applicable_item_codes','pdf_pages','printed_pages'],{freeze:2,note:'Source wording and enclosing conditions retained. Review complete evidence before applying a relationship.'}));
tables.push(tableSheet('Bid History','bids',['item_code','description','project','district','letting_date','quantity','unit','bid_rank','unit_price'],{freeze:1,note:'103 unique historical observations. District 06, 2022–2025. Bidder names unavailable.'}));
tables.push(tableSheet('Coverage','coverage',['category','subject','count','detail','section_id','pdf_page'],{freeze:2,note:'Source gaps, reconciliation, mapping coverage, and visual content references.'}));
addPdfLink(tables[0],'section_pdf_start');
addPdfLink(tables[1],'pdf_start');
addPdfLink(tables[2],'pdf_pages',true);
addPdfLink(tables[3],'pdf_pages',true);
const sectionEntry=tables[1],detailCol=sectionEntry.fields.length+1;
sectionEntry.sheet.getCell(4,detailCol).values=[['Detailed Requirements']];
sectionEntry.sheet.getCell(4,detailCol).format={fill:navy,font:{name:font,size:10,bold:true,color:'#FFFFFF'},rowHeight:42,wrapText:true};
const firstReq=new Map();data.requirements.forEach((r,i)=>{if(!firstReq.has(r.section_id))firstReq.set(r.section_id,i+6);});
sectionEntry.sheet.getRangeByIndexes(5,detailCol,data.sections.length,1).formulas=data.sections.map(s=>[`=HYPERLINK("#'Requirements'!A${firstReq.get(s.section_id)}","View requirements")`]);
sectionEntry.sheet.getRangeByIndexes(5,detailCol,data.sections.length,1).format={columnWidth:25,font:{name:font,size:10,color:'#225C90'}};

const read=wb.worksheets.add('Read Me');read.showGridLines=false;read.tabColor='#80929B';
const metadata=[['Pub 408/2026 Engineering Item Ledger'],['2026 Initial Edition. Effective April 10, 2026. Generated October 8, 2026.'],['Later 2026 changes unchecked.'],['The online update check failed because the approval service returned HTTP 404. The local baseline was selected.'],['Item Ledger retains all 12,530 historical catalog codes. 8,917 link by exact numbered section; 3,613 have no direct match.'],['Section-level links identify the applicable specification family, not a verified suffix-to-payment mapping.'],['Only named pay work plus exact unit matches populate matched payment references. Legacy aliases are not rewritten.'],['Historical Active status does not establish current ECMS availability. Missing source dates remain blank.'],['Requirement summaries are excerpts. [...] marks shortened summaries; complete text is in Requirements.'],['Open the source PDF at the stated page or printed label to inspect tables, formulas, diagrams, and exceptions.'],['Rows with long text stay compact; use the formula bar or expand row height for the complete text.'],['CSV arrays use JSON text. Blank CSV/Excel cells correspond to JSON null; empty arrays mean no recorded links.'],['JSON includes the complete page text archive. Requirements, relationships, and item identifiers match the CSV files.'],['Bid History uses only the 103 original PDDownloadFile observations. No recommended prices or escalation are calculated.'],['The 700-row repeated-history file is excluded. Six item codes have bid observations; missing prices remain unavailable.'],['The supplied TOC overstates body page counts for Sections 480, 482, and 1108; Coverage retains the discrepancies.'],['DSP1, DSP2, DSP3, DSP10, DSP11, and DSP14 are listed but their separate text is absent from this supplied PDF.'],['Contract plans, special provisions, and governing effective dates determine project applicability.'],['PDF nonbreaking hyphens are normalized to ASCII hyphens. JSON raw_text preserves the original extraction.'],['Six pages have unmapped formula symbols. Read those equations in the original PDF; Coverage identifies the pages.'],['Filters and frozen headers support browsing. Use stable record IDs to join matching CSV/JSON tables.']];
metadata.push(['Repeated printed nested labels are flagged in Requirements and Coverage. Use unique requirement IDs, source headings and PDF pages to distinguish referenced modification blocks.']);
read.freezePanes.freezeRows(1);
read.getRangeByIndexes(1,0,metadata.length,1).values=metadata;
read.getRangeByIndexes(1,0,metadata.length,1).format={font:{name:font,size:10,color:ink},columnWidth:125,wrapText:true,rowHeight:31};
read.getRange('A2').format.font={name:font,size:14,bold:true,color:ink};
read.getRange('A4').format.font={name:font,size:10,bold:true,color:'#8B5A13'};
const sourceStart=metadata.length+5;
const sourceFields=Object.keys(data.sources[0]);
const sourceMatrix=[sourceFields.map(fieldLabel),...data.sources.map(r=>sourceFields.map(k=>serial(r[k])))];
read.getRangeByIndexes(sourceStart,0,sourceMatrix.length,sourceFields.length).values=sourceMatrix;
read.getRangeByIndexes(sourceStart,0,sourceMatrix.length,sourceFields.length).format.font={name:font,size:10,color:ink};
read.getRangeByIndexes(sourceStart,0,1,sourceFields.length).format={fill:navy,font:{color:'#FFFFFF',bold:true},wrapText:true,rowHeight:40};
read.tables.add(read.getRangeByIndexes(sourceStart,0,sourceMatrix.length,sourceFields.length),true,'Ledger_sources');
read.getRangeByIndexes(sourceStart+1,1,data.sources.length,1).format.columnWidth=45;
read.getRangeByIndexes(sourceStart+1,2,data.sources.length,1).format.columnWidth=65;
read.getRangeByIndexes(sourceStart+1,3,data.sources.length,1).format.columnWidth=74;
read.getRangeByIndexes(sourceStart+1,5,data.sources.length,1).format.columnWidth=58;
for(const k of sourceFields)definitions.push(['Read Me',fieldLabel(k),k,describeField(k)]);
const defStart=sourceStart+sourceMatrix.length+4;
read.getRangeByIndexes(defStart,0,definitions.length+1,4).values=[['Worksheet','Column','JSON / CSV field','Definition'],...definitions];
read.getRangeByIndexes(defStart,0,definitions.length+1,4).format.font={name:font,size:10,color:ink};
read.getRangeByIndexes(defStart,0,1,4).format={fill:navy,font:{color:'#FFFFFF',bold:true},rowHeight:26};
read.getRangeByIndexes(defStart+1,3,definitions.length,1).format={columnWidth:125,wrapText:true,rowHeight:32};
read.tables.add(read.getRangeByIndexes(defStart,0,definitions.length+1,4),true,'Ledger_dictionary');

wb.recalculate();
const renderDir=path.join(support,'renders');await fs.mkdir(renderDir,{recursive:true});
for(const name of ['Item Ledger','Section Reference','Requirements','Relationships','Bid History','Coverage','Read Me']){
  const range=name==='Read Me'?'A1:A20':name==='Bid History'?'A1:I10':name==='Requirements'?'A1:E10':name==='Relationships'?'A1:E10':name==='Section Reference'?'A1:F10':'A1:F10';
  const img=await wb.render({sheetName:name,range,scale:1.25,format:'png'});
  await fs.writeFile(path.join(renderDir,name.replaceAll(' ','-')+'.png'),new Uint8Array(await img.arrayBuffer()));
  console.log('Rendered',name);
}
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'ledger export error scan',maxChars:1500});
console.log(errors.ndjson);
const file=await SpreadsheetFile.exportXlsx(wb);
await file.save(path.join(out,'Pub408-2026-Item-Ledger.xlsx'));
await fs.writeFile(path.join(support,'workbook-contract.json'),JSON.stringify({tables:tables.map(({collection,fields,rows,table})=>({collection,fields,rows,table})),sourceTable:{sheet:'Read Me',row:sourceStart+1,fields:sourceFields,rows:data.sources.length},dateFields:['use_from','use_to','letting_date']},null,2));
console.log('Exported',path.join(out,'Pub408-2026-Item-Ledger.xlsx'));
