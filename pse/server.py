"""Same-origin HTTP API and browser shell for the PSE companion."""
import base64
import io
import json
import mimetypes
import os
import re
import time
import traceback
from collections import defaultdict
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from .service import Conflict, Forbidden, Validation, NotFound

APP_ROOT=Path(__file__).resolve().parent.parent
MAX_BODY=25*1024*1024


def make_server(service,host='127.0.0.1',port=8765):
    attempts=defaultdict(list)

    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'

        def log_message(self,format,*args):
            if os.environ.get('PSE_HTTP_LOG')=='1':super().log_message(format,*args)

        def _send(self,status,payload,content_type='application/json',extra=None):
            raw=payload if isinstance(payload,bytes) else json.dumps(payload,default=str).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Referrer-Policy','same-origin')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'self'; frame-ancestors 'none'; base-uri 'self'")
            for key,value in (extra or {}).items():self.send_header(key,value)
            self.end_headers();self.wfile.write(raw)

        def _json(self):
            length=int(self.headers.get('Content-Length','0'))
            if length<0 or length>MAX_BODY:raise Validation('File/request is too large (25 MB maximum)')
            if 'application/json' not in self.headers.get('Content-Type',''):raise Validation('Use a JSON request')
            try:values=json.loads(self.rfile.read(length))
            except (ValueError,UnicodeError):raise Validation('Invalid JSON request')
            if not isinstance(values,dict):raise Validation('JSON body must be an object')
            return values

        def _token(self):
            try:
                cookies=SimpleCookie(self.headers.get('Cookie',''));return cookies['pse_session'].value if 'pse_session' in cookies else ''
            except Exception:return ''

        def _origin_check(self):
            origin=self.headers.get('Origin')
            expected='https://' if os.environ.get('PSE_SECURE_COOKIE')=='1' else 'http://'
            if origin and origin!=expected+self.headers.get('Host',''):raise Forbidden('Cross-origin requests are not permitted')
            if self.headers.get('X-PSE-Request')!='1':raise Forbidden('Missing same-origin request header')

        def _file(self,path,download=False):
            path=Path(path).resolve()
            if not path.is_relative_to(APP_ROOT):raise Forbidden('File must be inside PSE_Tool')
            if not path.is_file():raise NotFound('File not found')
            extra={'Content-Disposition':'attachment; filename="'+re.sub(r'[^A-Za-z0-9_. -]','_',path.name)+'"'} if download else {}
            return self._send(200,path.read_bytes(),mimetypes.guess_type(path.name)[0] or 'application/octet-stream',extra)

        def _route(self,method):
            parsed=urlsplit(self.path);path=unquote(parsed.path);query=parse_qs(parsed.query)
            if '..' in path.split('/') or '\\' in path:raise NotFound('Invalid path')
            if not path.startswith('/api/'):
                if method!='GET':raise NotFound('Unknown route')
                target=APP_ROOT/'web'/('index.html' if path in ('/','/index.html') else path.lstrip('/'))
                if not target.resolve().is_relative_to(APP_ROOT/'web'):raise NotFound('Invalid asset path')
                return self._file(target)
            if method!='GET':self._origin_check()
            if path=='/api/config' and method=='GET':return self._send(200,{'demo_mode':os.environ.get('PSE_DEMO','1')=='1','version':'0.1.0'})
            if path=='/api/login' and method=='POST':
                values=self._json();address=self.client_address[0];clock=time.monotonic()
                attempts[address]=[t for t in attempts[address] if clock-t<300]
                if len(attempts[address])>=15:return self._send(429,{'error':'Too many attempts. Try again in five minutes.'})
                attempts[address].append(clock)
                result=service.login(str(values.get('username','')),str(values.get('password','')))
                attempts[address]=[]
                secure='; Secure' if os.environ.get('PSE_SECURE_COOKIE')=='1' else ''
                return self._send(200,{'user':result['user']},extra={'Set-Cookie':'pse_session='+result['token']+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'+secure})
            try:actor=service.authenticate(self._token())
            except (Forbidden,NotFound):return self._send(401,{'error':'Sign in to continue'})
            if path=='/api/session' and method=='GET':return self._send(200,{'user':actor})
            if path=='/api/logout' and method=='POST':
                service.logout(self._token());return self._send(200,{'ok':True},extra={'Set-Cookie':'pse_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
            if path=='/api/projects':
                if method=='GET':return self._send(200,service.projects())
                if method=='POST':return self._send(201,service.create_project(actor,self._json()))
            if path=='/api/catalog' and method=='GET':return self._send(200,service.catalog(query.get('q',[''])[0]))
            if path=='/api/sources' and method=='GET':return self._send(200,service.sources())
            if path=='/api/rules':
                if method=='GET':return self._send(200,service.rules())
                if method=='POST':return self._send(201,service.register_rule(actor,self._json()))
            source_match=re.fullmatch(r'/api/sources/([^/]+)/file',path)
            if source_match and method=='GET':
                source=next((s for s in service.sources() if s['id']==source_match[1]),None)
                if not source:raise NotFound('Source not found')
                if source.get('import_id') and source.get('project_id'):
                    original=service.import_original(source['project_id'],source['import_id'])
                    return self._send(200,original['bytes'],original['mime_type'])
                source_path=source.get('local_path') or source.get('path')
                if not source_path:raise NotFound('Source has no retained file')
                source_file=(APP_ROOT/source_path).resolve()
                if not source_file.is_relative_to(APP_ROOT):raise Forbidden('Source file must be inside PSE_Tool')
                if not source_file.is_file():raise NotFound('Source file not found')
                if source.get('sha256') and __import__('hashlib').sha256(source_file.read_bytes()).hexdigest()!=source['sha256']:
                    raise Conflict('Source file changed since registration; register and review a new source revision')
                return self._file(source_file)
            match=re.fullmatch(r'/api/projects/([^/]+)(?:/(.*))?',path)
            if not match:raise NotFound('Unknown API route')
            pid,tail=match.groups();tail=tail or '';service.project(pid)
            if not tail and method=='GET':return self._send(200,service.detail(pid))
            if tail=='items' and method=='POST':return self._send(201,service.create_item(pid,actor,self._json()))
            if tail.startswith('items/') and method=='PATCH':return self._send(200,service.update_item(pid,tail[6:],actor,self._json()))
            if tail=='quantities' and method=='POST':return self._send(201,service.create_quantity(pid,actor,self._json()))
            if tail.startswith('quantities/') and method=='PATCH':return self._send(200,service.update_quantity(pid,tail[11:],actor,self._json()))
            if tail=='costs' and method=='POST':return self._send(201,service.create_cost(pid,actor,self._json()))
            if tail.startswith('costs/') and method=='PATCH':return self._send(200,service.update_cost(pid,tail[6:],actor,self._json()))
            if tail=='reviews' and method=='POST':return self._send(201,service.review(pid,actor,self._json()))
            if tail=='dispositions' and method=='POST':return self._send(200,service.disposition(pid,actor,self._json()))
            if tail=='imports' and method=='POST':
                values=self._json()
                if values.get('base64'):
                    raw=base64.b64decode(values['base64'],validate=True)
                    values['text']=xlsx_to_csv(raw) if str(values.get('filename','')).lower().endswith(('.xlsx','.xlsm')) else raw.decode('utf-8-sig')
                    values['original_base64']=values['base64']
                return self._send(201,service.stage_import(pid,actor,values))
            im=re.fullmatch(r'imports/([^/]+)/(apply|source)',tail)
            if im:
                if im[2]=='apply' and method=='POST':return self._send(200,service.apply_import(pid,im[1],actor,self._json()))
                if im[2]=='source' and method=='GET':
                    original=service.import_original(pid,im[1])
                    return self._send(200,original['bytes'],original['mime_type'],{'Content-Disposition':"attachment; filename*=UTF-8''"+__import__('urllib.parse',fromlist=['quote']).quote(original['filename'],safe='')})
            if tail.startswith('history/') and method=='GET':return self._send(200,service.history(pid,tail[8:]))
            if tail.startswith('prices/') and method=='GET':return self._send(200,service.price_suggestion(pid,tail[7:]))
            if tail.startswith('spec-drafts/') and method=='POST':
                values=self._json();item=next((i for i in service.detail(pid)['items'] if i['id']==tail[12:]),None)
                if not item:raise NotFound('Item not found')
                return self._send(200,specification_draft(item,values,service.sources()))
            if tail=='scenario' and method=='GET':
                from .domain import calculate_scenario
                return self._send(200,calculate_scenario(*(query.get(k,[''])[0] for k in ('base','eligible','base_index','scenario_index'))))
            if tail=='evidence' and method=='POST':
                if actor['role'] not in ('Engineer','Administrator'):raise Forbidden('Only preparing engineers can attach evidence')
                values=self._json();name=Path(values.get('filename','')).name
                if not name or Path(name).suffix.lower() not in ('.pdf','.png','.jpg','.jpeg','.csv','.xlsx','.xlsm','.docx','.dgn','.txt'):raise Validation('Unsupported evidence file type')
                raw=base64.b64decode(values.get('base64',''),validate=True)
                from uuid import uuid4
                sid=uuid4().hex;folder=service.root/'evidence'/pid;folder.mkdir(parents=True,exist_ok=True);target=folder/(sid+Path(name).suffix.lower());target.write_bytes(raw)
                source=service.register_source(actor,{'id':sid,'project_id':pid,'name':name,'description':values.get('description',''),'local_path':str(target.relative_to(APP_ROOT)),'verified':False,'authority':'project evidence','sha256':__import__('hashlib').sha256(raw).hexdigest()})
                return self._send(201,source)
            if tail=='releases' and method=='POST':return self._send(201,service.release(pid,actor,self._json()))
            rm=re.fullmatch(r'releases/([^/]+)/download',tail)
            if rm and method=='GET':
                release=next((r for r in service.detail(pid)['releases'] if r['id']==rm[1]),None)
                if not release:raise NotFound('Release not found')
                from .exports import build_package
                return self._file(build_package(release,APP_ROOT/'output',service),True)
            raise NotFound('Unknown API route')

        def _handle(self,method):
            try:self._route(method)
            except Conflict as exc:self._send(409,{'error':str(exc)})
            except Forbidden as exc:self._send(403,{'error':str(exc)})
            except NotFound as exc:self._send(404,{'error':str(exc)})
            except (Validation,ValueError,KeyError,TypeError) as exc:self._send(422,{'error':str(exc)})
            except (BrokenPipeError,ConnectionResetError):pass
            except Exception:
                traceback.print_exc();self._send(500,{'error':'The action could not be completed. See the server log.'})

        def do_GET(self):self._handle('GET')
        def do_POST(self):self._handle('POST')
        def do_PATCH(self):self._handle('PATCH')

    server=ThreadingHTTPServer((host,port),Handler);server.daemon_threads=True
    return server


def xlsx_to_csv(raw):
    """Read cached workbook data only. Never execute macros or recalculate sources."""
    import csv,zipfile,xml.etree.ElementTree as ET
    if len(raw)>MAX_BODY:raise Validation('Workbook too large')
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if sum(i.file_size for i in archive.infolist())>150*1024*1024:raise Validation('Expanded workbook too large')
        strings=[]
        if 'xl/sharedStrings.xml' in archive.namelist():
            xml=ET.fromstring(archive.read('xl/sharedStrings.xml'))
            strings=[''.join(n.itertext()) for n in xml.findall('s:si',ns)]
        sheets=sorted(n for n in archive.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml',n))
        if not sheets:raise Validation('Workbook has no worksheet')
        sheet=ET.fromstring(archive.read(sheets[0]));rows=[]
        for row in sheet.findall('s:sheetData/s:row',ns):
            result=[]
            for cell in row.findall('s:c',ns):
                letters=re.match(r'[A-Z]+',cell.get('r','A1'))[0];column=0
                for letter in letters:column=column*26+ord(letter)-64
                if column>200:raise Validation('Import worksheet is too wide')
                while len(result)<column:result.append('')
                value=cell.find('s:v',ns);text=value.text if value is not None else ''
                if cell.get('t')=='s':text=strings[int(text)] if text else ''
                elif cell.get('t')=='inlineStr':text=''.join(cell.find('s:is',ns).itertext())
                if cell.find('s:f',ns) is not None and not text:raise Validation('Formula cells require a cached value; export a values-only CSV from ORD/Excel')
                result[column-1]=text or ''
            if any(result):rows.append(result)
        out=io.StringIO();csv.writer(out).writerows(rows);return out.getvalue()


def specification_draft(item,values,sources):
    """Populate a reviewable source-based template. No unsourced engineering assertions."""
    reference=item.get('specification_source') or values.get('source_reference','')
    if not reference:raise Validation('Select or enter an approved specification reference first')
    justification=item.get('justification') or {}
    text='\n\n'.join([
        item.get('description','Item specification'),
        'REFERENCE\n'+reference,
        'DESCRIPTION\n'+item.get('description','')+'\n'+str(justification.get('reason','Engineer to describe the proposed work and limits.')),
        'MATERIALS\nEngineer to identify materials and applicable approved source clauses.',
        'CONSTRUCTION\nEngineer to state the construction requirements and identify any modifications to the reference.',
        'MEASUREMENT AND PAYMENT\n'+str(justification.get('measurement_payment') or 'Engineer to confirm measurement and payment requirements from the cited reference.'),
        'ENGINEERING BASIS\n'+str(justification.get('benefit') or 'Engineer to document benefit or justified non-applicability.')])
    return {'text':text,'specification':text,'draft':text,'mode':'sourced_template','source_reference':reference,'requires_review':True,'missing_fields':['materials','construction']}
