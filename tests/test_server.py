import json
import base64
import io
import zipfile
import shutil
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from pse.server import make_server
from pse.service import PSEService


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.root=Path('tmp/tests')/str(uuid4());self.root.mkdir(parents=True)
        service=PSEService(self.root,seed=False)
        self.service=service
        service.create_user('engineer','test-password-123','Engineer')
        self.server=make_server(service,port=0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base='http://127.0.0.1:'+str(self.server.server_address[1])

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
        shutil.rmtree(self.root)

    def request(self,path,method='GET',data=None,headers=None):
        req=Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,method=method,headers={'Content-Type':'application/json',**(headers or {})})
        return urlopen(req)

    def test_unauthenticated_projects_are_forbidden(self):
        with self.assertRaises(HTTPError) as caught:self.request('/api/projects')
        self.assertEqual(caught.exception.code,401)

    def test_cookie_login_and_project_creation(self):
        response=self.request('/api/login','POST',{'username':'engineer','password':'test-password-123'},{'X-PSE-Request':'1'})
        cookie=response.headers['Set-Cookie'].split(';')[0]
        result=json.loads(response.read());self.assertEqual(result['user']['role'],'Engineer')
        response=self.request('/api/projects','POST',{'name':'API project'},{'Cookie':cookie,'X-PSE-Request':'1'})
        project=json.loads(response.read());self.assertEqual(project['name'],'API project')

    def test_cross_site_mutation_rejected(self):
        with self.assertRaises(HTTPError) as caught:self.request('/api/login','POST',{'username':'engineer','password':'test-password-123'},{'Origin':'https://evil.example'})
        self.assertEqual(caught.exception.code,403)

    def test_source_path_traversal_is_not_served(self):
        with self.assertRaises(HTTPError):self.request('/api/sources/../../.env/file')

    def test_xlsx_original_roundtrip_and_evidence_download_are_exact(self):
        response=self.request('/api/login','POST',{'username':'engineer','password':'test-password-123'},{'X-PSE-Request':'1'})
        headers={'Cookie':response.headers['Set-Cookie'].split(';')[0],'X-PSE-Request':'1'}
        project=json.loads(self.request('/api/projects','POST',{'name':'Import API project'},headers).read())
        stream=io.BytesIO()
        cells=['item_code','quantity','unit','source_id'];values=['DEMO','12','FT','element-1']
        xml='<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
        for n,row in enumerate((cells,values),1):
            xml+=f'<row r="{n}">'+''.join(f'<c r="{chr(65+i)}{n}" t="inlineStr"><is><t>{v}</t></is></c>' for i,v in enumerate(row))+'</row>'
        xml+='</sheetData></worksheet>'
        with zipfile.ZipFile(stream,'w') as archive:archive.writestr('xl/worksheets/sheet1.xml',xml)
        raw=stream.getvalue();pid=project['id']
        record=json.loads(self.request('/api/projects/'+pid+'/imports','POST',{'filename':'source.xlsx','design_revision':'A','base64':base64.b64encode(raw).decode()},headers).read())
        self.assertEqual(record['records'][0]['quantity'],'12')
        self.assertEqual(self.request('/api/projects/'+pid+'/imports/'+record['id']+'/source',headers=headers).read(),raw)
        self.assertEqual(self.request('/api/sources/'+record['id']+'/file',headers=headers).read(),raw)
        evidence=b'Example project evidence\n'
        source=json.loads(self.request('/api/projects/'+pid+'/evidence','POST',{'filename':'measurement.txt','base64':base64.b64encode(evidence).decode()},headers).read())
        self.assertEqual(self.request('/api/sources/'+source['id']+'/file',headers=headers).read(),evidence)
        registered=Path(__file__).resolve().parents[1]/source['path'];registered.write_bytes(b'Changed evidence')
        with self.assertRaises(HTTPError) as caught:self.request('/api/sources/'+source['id']+'/file',headers=headers)
        self.assertEqual(caught.exception.code,409)


if __name__=='__main__':unittest.main()
