import json
import shutil
import unittest
import zipfile
from pathlib import Path
from uuid import uuid4

from pse.exports import build_package


class ExportTests(unittest.TestCase):
    def test_release_package_contains_verifiable_schedules_and_documents(self):
        root=Path('tmp/tests')/str(uuid4());root.mkdir(parents=True)
        snapshot={'project':{'name':'Roadway review','district':'06','estimate_date':'2026-10-06'},'items':[{'id':'I1','item_code':'0201-0001','description':'Clearing','unit':'LS','quantity':'1','unit_price':'1000','extended_cost':'1000.00','discipline':'Roadway','specification':'Approved reference applies.','specification_source':'Pub 408 Section 201','justification':{}}],'quantities':[{'id':'Q1','item_id':'I1','label':'Whole site','calculated_quantity':'1','unit':'LS','location':'Project wide','design_revision':'A','method':'manual','inputs':{'quantity':'1'},'evidence_note':'Plan sheet 1','review_status':'accepted'}],'totals':{'bid_total':'1000.00','contract_total':'1000.00','project_total':'1000.00','allowances':'0.00','non_bid':'0.00','contingency':'0.00'},'cost_components':[],'findings':[],'disciplines':[{'name':'Roadway','review_status':'accepted'}]}
        snapshot['items'].append({**snapshot['items'][0],'id':'I2','quantity':'1','unit_price':'9007199254740993','extended_cost':'9007199254740993.00','description':'Exact large value'})
        evidence=root/'evidence.txt';evidence.write_bytes(b'Preserved measurement evidence')
        snapshot['quantities'][0]['evidence_ids']=['source-1']
        snapshot['sources']=[{'id':'source-1','name':evidence.name,'path':str(evidence.resolve()),'sha256':__import__('hashlib').sha256(evidence.read_bytes()).hexdigest()}]
        try:
            path=build_package({'id':'release-test','version':7,'created':'2026-10-06T12:00:00Z','snapshot':snapshot},root)
            with zipfile.ZipFile(path) as archive:
                self.assertTrue({'quantities-estimate.xlsx','specifications.docx','review-summary.pdf','manifest.json'}.issubset(archive.namelist()))
                manifest=json.loads(archive.read('manifest.json'));self.assertEqual(manifest['totals']['bid_total'],'1000.00')
                self.assertEqual(archive.read(manifest['attachments'][0]['member']),evidence.read_bytes())
                with zipfile.ZipFile(__import__('io').BytesIO(archive.read('quantities-estimate.xlsx'))) as workbook:
                    self.assertIn('xl/workbook.xml',workbook.namelist())
                    self.assertIn(b'9007199254740993.00',b''.join(workbook.read(n) for n in workbook.namelist() if n.startswith('xl/') and n.endswith('.xml')))
                with zipfile.ZipFile(__import__('io').BytesIO(archive.read('specifications.docx'))) as document:
                    self.assertIn(b'Approved reference applies',document.read('word/document.xml'))
                self.assertTrue(archive.read('review-summary.pdf').startswith(b'%PDF'))
            self.assertEqual(build_package({'id':'release-test','version':7,'created':'2026-10-06T12:00:00Z','snapshot':snapshot},root),path)
            with self.assertRaisesRegex(RuntimeError,'different snapshot'):
                build_package({'id':'release-test','version':8,'created':'2026-10-06T12:00:00Z','snapshot':snapshot},root)
        finally:shutil.rmtree(root)


if __name__=='__main__':unittest.main()
