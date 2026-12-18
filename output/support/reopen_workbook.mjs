import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
const support=path.dirname(fileURLToPath(import.meta.url));
const out=path.dirname(support);
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(support,'saved-workbook-preview.xlsx')));
const dir=path.join(support,'reopened-renders');await fs.mkdir(dir,{recursive:true});
for(const sheetName of ['Item Ledger','Section Reference','Requirements','Relationships','Bid History','Coverage','Read Me']){
  const range=sheetName==='Read Me'?'A1:A24':sheetName==='Bid History'?'A1:I10':sheetName==='Requirements'||sheetName==='Relationships'?'A1:E9':'A1:F10';
  const pic=await wb.render({sheetName,range,scale:1.25,format:'png'});
  await fs.writeFile(path.join(dir,sheetName.replaceAll(' ','-')+'.png'),new Uint8Array(await pic.arrayBuffer()));
  console.log('Reopened and rendered',sheetName);
}
console.log('Saved workbook visual verification renders complete');
for(const [name,range,label] of [['Read Me','B28:D35','Source-Hashes'],['Read Me','B40:D45','Field-Dictionary'],['Section Reference','AA5:AC10','Requirements-Links']]){
  const pic=await wb.render({sheetName:name,range,scale:1.25,format:'png'});
  await fs.writeFile(path.join(dir,label+'.png'),new Uint8Array(await pic.arrayBuffer()));
  console.log('Reopened and rendered',label);
}
