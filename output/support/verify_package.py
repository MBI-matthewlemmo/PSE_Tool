"""Independent source and file-format checks; no builder helpers are imported."""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent.parent
ROOT = OUT.parents[1]
DATA = json.loads((OUT / "Pub408-2026-Ledger.json").read_text(encoding="utf-8"))
checks = []


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    checks.append(message)


check(len(DATA["pages"]) == 1522, "1,522 PDF pages retained")
check([p["pdf_page"] for p in DATA["pages"]] == list(range(1, 1523)), "Every page has a unique contiguous one-based PDF locator")
check(len([s for s in DATA["sections"] if s["number"]]) == 343, "343 numbered specification sections retained")
check(len({s["number"] for s in DATA["sections"] if s["number"]}) == 343, "No duplicate numbered specification sections")
check(len(DATA["items"]) == len({i["code"] for i in DATA["items"]}) == 12530, "12,530 unique exact item codes")
check(Counter(i["mapping_status"] for i in DATA["items"]) == {"Section-level link": 8917, "No direct 2026 section": 3613}, "Mapping counts reconcile to all item codes")
check(all(not i["section_id"] for i in DATA["items"] if i["prefix"].startswith("2")), "Legacy prefixes are not rewritten")
check(all(not i["current_ecms_verified"] for i in DATA["items"]), "Historical activity never presented as current ECMS verification")

catalog=json.loads((ROOT / "workbooks/quantity-standard/item-catalog.json").read_text(encoding="utf-8"))
source_by_code={i["code"]:i for i in catalog}
for row in DATA["items"]:
    raw=source_by_code[row["code"]]
    assert all(row[key] == raw[other] for key,other in [("description","description"),("unit","uom"),("prefix","prefix"),("suffix","suffix"),("historical_status","status"),("catalog_source_row","sourceRow")]),row["code"]
    assert row["original_unit"] == raw["verification"]["sourceUom"],row["code"]
check(True, "All catalog descriptions, code parts, units, statuses, and source lines match original cleaned catalog")
with (ROOT / "Old/ECMS_0201_Items.csv").open(encoding="utf-8-sig",newline="") as f:
    source_dates={r["Item_Code"]:r for r in csv.DictReader(f)}
for row in DATA["items"]:
    raw=source_dates.get(row["code"])
    assert (row["use_from"]==datetime.strptime(raw["Use_From"],"%m/%d/%Y").date().isoformat() and row["use_to"]==datetime.strptime(raw["Use_To"],"%m/%d/%Y").date().isoformat()) if raw else row["use_from"] is None and row["use_to"] is None
check(True, "Only the seven detail records supply use dates; all other use dates remain missing")

req_by_section=defaultdict(list)
req_by_id={r["requirement_id"]:r for r in DATA["requirements"]}
for row in DATA["requirements"]:
    req_by_section[row["section_id"]].append(row)
    assert row["source_id"]=="PUB408-2026-IE" and row["pdf_pages"]
    assert len(row["text"])<=28000
    assert all(1<=p<=1522 for p in row["pdf_pages"])
for sec in DATA["sections"]:
    source="\n".join(p["body"] for p in DATA["pages"][sec["pdf_start"]-1:sec["pdf_end"]])
    retained="\n".join(r["text"] for r in req_by_section[sec["section_id"]])
    assert re.sub(r"\s+","",source)==re.sub(r"\s+","",retained),sec["section_id"]
check(True, "Every assigned page body survives in Requirements, with whitespace-only differences")
check(all(p["section_id"] is not None for p in DATA["pages"][12:]), "Preface, all specification pages, appendices, DSPs, transmittal, and change index assigned")
check({s["number"] for s in DATA["sections"] if s["number"] and not s["page_count_matches_toc"]}=={"480","482","1108"}, "Only the three supplied TOC discrepancies are recorded")
check({r["subject"] for r in DATA["coverage"] if r["category"]=="Missing referenced DSP text"}=={"DSP1","DSP2","DSP3","DSP10","DSP11","DSP14"}, "Missing referenced DSP bodies recorded explicitly")
for ref in ["102.07","112.05","706.1","706.2","708.1","724.5","738.4","937.4","413.4(a)4.a.1.a"]:
    assert any(r["clause_ref"]==ref for r in DATA["requirements"]),ref
check(True, "Mixed-case, alternate-punctuation, and deep nested headings retained")

rel=DATA["relationships"]
for row in rel:
    assert row["requirement_id"] in req_by_id and row["pdf_pages"] and row["source_id"]=="PUB408-2026-IE"
    assert len(row["conditions_and_exceptions"])<=28000
check(any(r['clause_ref']=='930.4(b)' and r['relationship_type']=='Separate payment' and 'but not furnishing and galvanizing posts' in r['conditions_and_exceptions'] for r in rel),"Steel post separate pay work retains sign-price exclusion and post payment clause")
for sec,term in [("201","If no item of work"),("601","bedding material"),("930","but not furnishing and galvanizing posts"),("960","paid for under Section 963")]:
    rows=[r for r in rel if r["section_id"]=="408-2026-IE:S"+sec]
    assert any(term in r["conditions_and_exceptions"] for r in rows),(sec,term)
check(True, "Key conditional incidental and separate-payment wording preserved for Sections 201, 601, 930, and 960")
for row in rel:
    if row["relationship_type"]=="Separate payment":
        assert not re.search(r"no separate payment|will not be paid for separately",row["related_work"],re.I),row["clause_ref"]
check(True, "No negated separate-payment phrase presented as an affirmative relationship")

with (ROOT / "Old/PDDownloadFile.csv").open(encoding="utf-8-sig",newline="") as f:
    raw=list(csv.DictReader(f))
def raw_bid(r):
    return (r["Item Number"],r["Project"],r["District"],datetime.strptime(r["Let"],"%m/%d/%Y").date().isoformat(),float(r["Quantity"]),r["Unit of Measure"],int(r["Bid Rank"]),float(r["Unit Price"]))
def saved_bid(r):
    return tuple(r[k] for k in ["item_code","project","district","letting_date","quantity","unit","bid_rank","unit_price"])
check(len(DATA["bids"])==103 and set(map(saved_bid,DATA["bids"]))==set(map(raw_bid,raw)), "All 103 historical bids match original download exactly")
check({b["district"] for b in DATA["bids"]}=={"06"} and len({b["item_code"] for b in DATA["bids"]})==6, "Bid coverage is exactly six codes in District 06")
for source in DATA["sources"]:
    assert hashlib.sha256((ROOT/source["relative_path"]).read_bytes()).hexdigest()==source["sha256"]
check(True,"Every retained source fingerprint matches unchanged source bytes")

for name in ["items","sections","requirements","relationships","bids","sources","coverage"]:
    with (OUT/f"{name}.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(DATA[name]),name
    for actual,expected in zip(rows,DATA[name]):
        for key,value in actual.items():
            want=expected.get(key)
            if isinstance(want,(list,dict)):
                assert json.loads(value)==want,(name,key)
            elif want is None:
                assert value=="",(name,key)
            else:
                assert value==str(want),(name,key)
check(True,"Every CSV field and row matches the consolidated JSON")

xlsx=OUT/"Pub408-2026-Item-Ledger.xlsx"
if xlsx.exists() and '--dataset-only' not in sys.argv:
    contract=json.loads((OUT/"support/workbook-contract.json").read_text())
    ns={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    q=lambda s:'{'+ns['m']+'}'+s
    with ZipFile(xlsx) as z:
        strings=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall(q('si'))]
        def value(c):
            v=c.find(q('v'))
            if c.get('t')=='inlineStr':return ''.join(c.find(q('is')).itertext())
            if v is None:return None
            if c.get('t')=='s':return strings[int(v.text)]
            if c.get('t') in ('str','d'):return v.text
            if c.get('t')=='b':return v.text=='1'
            return float(v.text) if v.text else None
        names=[s.get('name') for s in ET.fromstring(z.read('xl/workbook.xml')).find(q('sheets'))]
        assert names==['Item Ledger','Section Reference','Requirements','Relationships','Bid History','Coverage','Read Me']
        for index,table in enumerate(contract['tables'],1):
            sheet=ET.fromstring(z.read(f'xl/worksheets/sheet{index}.xml'))
            assert sheet.find(q('sheetViews')).find(q('sheetView')).find(q('pane')).get('state')=='frozen'
            assert not any(c.get('t')=='e' for c in sheet.iter(q('c')))
            xmlrows=sheet.find(q('sheetData')).findall(q('row'))
            table_rows=[r for r in xmlrows if int(r.get('r'))>=6]
            assert len(table_rows)==table['rows'],table['collection']
            for r,record in zip(table_rows,DATA[table['collection']]):
                bycolumn={re.sub(r'\d','',c.get('r')):value(c) for c in r.findall(q('c'))}
                for i,key in enumerate(table['fields']):
                    col='';n=i+1
                    while n: n,d=divmod(n-1,26);col=chr(65+d)+col
                    actual=bycolumn.get(col)
                    want=record.get(key)
                    if isinstance(want,(list,dict)):want=json.dumps(want,ensure_ascii=False,separators=(',',':'))
                    if key in contract['dateFields'] and want:
                        saved_date=datetime.fromisoformat(actual.replace('Z','+00:00')).date().isoformat() if isinstance(actual,str) else (datetime(1899,12,30)+timedelta(days=actual)).date().isoformat()
                        assert saved_date==want,(table['collection'],key)
                    elif want is None:assert actual is None,(table['collection'],key,actual)
                    else:assert actual==want,(table['collection'],key,actual,want)
        tablefiles=[n for n in z.namelist() if n.startswith('xl/tables/') and n.endswith('.xml')]
        check(len(tablefiles)==8,"Saved workbook contains six data tables plus source inventory and field dictionary")
        check(all(ET.fromstring(z.read(n)).find(q('autoFilter')) is not None for n in tablefiles),"Every native Excel table retains filters")
        source_contract=contract['sourceTable']
        sheet=ET.fromstring(z.read('xl/worksheets/sheet7.xml'))
        source_rows=[r for r in sheet.find(q('sheetData')).findall(q('row')) if source_contract['row'] < int(r.get('r')) <= source_contract['row']+source_contract['rows']]
        assert len(source_rows)==len(DATA['sources'])
        for r,record in zip(source_rows,DATA['sources']):
            cells={re.sub(r'\d','',c.get('r')):value(c) for c in r.findall(q('c'))}
            for i,key in enumerate(source_contract['fields']):
                assert cells.get(chr(65+i))==record[key],(key,cells.get(chr(65+i)),record[key])
        check(True,"Workbook source inventory matches exact source hashes and CSV/JSON metadata")
        source_path=ROOT/'Old/408_2026_ie.pdf'
        assert source_path.exists()
        for i,t in enumerate(contract['tables'][:4],1):
            sheet=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
            links=sheet.find(q('hyperlinks'))
            assert links is not None and len(links)>0
            targets=ET.fromstring(z.read(f'xl/worksheets/_rels/sheet{i}.xml.rels'))
            assert all(r.get('Target').startswith('../../Old/408_2026_ie.pdf#page=') for r in targets if r.get('Type').endswith('/hyperlink'))
        check(True,"Workbook PDF hyperlinks resolve to the supplied workspace source")
    check(True,"All saved workbook data cells match JSON, with typed dates/numbers and frozen headers")

report={"passed":True,"checks":checks,"counts":{k:len(DATA[k]) for k in ["pages","items","sections","requirements","relationships","bids","coverage"]},"limitations":["Later 2026 changes unchecked", "Current ECMS activity unverified", "Three source TOC page-count discrepancies", "Six referenced DSP bodies absent from supplied PDF", "PDF formulas/flowcharts require original layout"]}
(OUT/'support/verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
