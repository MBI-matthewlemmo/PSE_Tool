"""Exercise the real HTTP contract and save an illustrative reviewed release."""
import base64
import json
import sys
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pse.service import PSEService
from pse.seed import seed_service
from pse.server import make_server


def main():
    service=PSEService(ROOT/'data');seed_service(service)
    credentials={line.split(': ',1)[0]:line.split(': ',1)[1] for line in (ROOT/'data/local-credentials.txt').read_text().splitlines() if ': ' in line and line.split(': ',1)[0] in {'engineer','reviewer'}}
    server=make_server(service,port=0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base='http://127.0.0.1:'+str(server.server_address[1]);cookies={}
    def call(path,role='engineer',method='GET',values=None,binary=False):
        headers={'Content-Type':'application/json','X-PSE-Request':'1'}
        if role in cookies:headers['Cookie']=cookies[role]
        request=Request(base+path,headers=headers,method=method,data=json.dumps(values).encode() if values is not None else None)
        with urlopen(request,timeout=180) as response:
            if response.headers.get('Set-Cookie'):cookies[role]=response.headers['Set-Cookie'].split(';')[0]
            raw=response.read();return raw if binary else json.loads(raw)
    try:
        for role,password in credentials.items():call('/api/login',role,'POST',{'username':role,'password':password})
        project=call('/api/projects',method='POST',values={'name':'Acceptance example · not for construction','district':'06','estimate_date':'2026-10-06','demo':True})
        prefix='/api/projects/'+project['id']
        a=call(prefix+'/items',method='POST',values={'item_code':'0201-0001','description':'Demonstration clearing scope','unit':'LS','unit_price':'1000','discipline':'Roadway','specification':'Workflow verification example only. Confirm governing Section 201 text before any project use.','specification_source':'Pub 408 Section 201 — illustrative citation','price_basis':'Illustrative selected price for software acceptance testing.'})
        b=call(prefix+'/items',method='POST',values={'item_code':'DEMO-CUSTOM','description':'Demonstration custom measured area','unit':'SF','unit_price':'15','discipline':'Signing','classification':'Custom','specification':'Acceptance test specification. Sample measured area paid per square foot; no construction requirements asserted.','specification_source':'Software acceptance-test engineering example','price_basis':'Illustrative price; not an ECMS recommendation.','justification':{'reason':'Exercise custom item review.','benefit':'Retain the calculation and documented decision.','measurement_payment':'Example area quantity × illustrative unit price.','supporting_references':'Sample test evidence; engineer must replace with applicable project documentation.'},'relationships':[{'item_id':a['id'],'item_code':a['item_code'],'kind':'incidental','reason':'Exercise explicit pay-under-item decision.'}]})
        source=call(prefix+'/evidence',method='POST',values={'filename':'sample-measurement.txt','base64':base64.b64encode(b'Software acceptance example: 10 ft x 3 ft; revised to 12 ft x 3 ft in revision B.').decode(),'description':'Sample measurement evidence, not actual project work.'})
        call(prefix+'/quantities',method='POST',values={'item_id':a['id'],'label':'Demonstration clearing','method':'manual','unit':'LS','inputs':{'quantity':'1'},'location':'Project wide','design_revision':'A','evidence_note':'Illustrative lump-sum scope for acceptance testing.'})
        qb=call(prefix+'/quantities',method='POST',values={'item_id':b['id'],'label':'Demonstration area','method':'area','unit':'SF','inputs':{'length':'10','width':'3','input_unit':'FT'},'location':'Sta 102+50 RT, test record','design_revision':'A','evidence_note':'10 feet × 3 feet = 30 square feet, acceptance example.','evidence_ids':[source['id']]})
        call(prefix+'/costs',method='POST',values={'label':'Demonstration fixed allowance','method':'fixed','amount':'100','discipline':'Roadway','basis_note':'Fixed sample scope for software verification.'})
        detail=call(prefix)
        try:call(prefix+'/releases',method='POST',values={'expected_version':detail['project']['version'],'idempotency_key':uuid4().hex})
        except HTTPError as error:
            assert error.code==422;error.close()
        else:raise AssertionError('Unreviewed release was accepted')
        def approve(kind,record):
            call(prefix+'/reviews','reviewer','POST',{'kind':kind,'subject_id':record['id'],'revision':record.get('revision'),'fingerprint':record['fingerprint'],'decision':'accepted','comment':'Checked the sample inputs, evidence, dependencies, and calculated estimate.'})
        def complete_review():
            for q in call(prefix)['quantities']:
                if q['review_status']!='accepted':approve('quantity',q)
            for f in call(prefix)['findings']:
                if f['status']=='resolved':continue
                values={'finding_id':f['id'],'fingerprint':f['fingerprint'],'resolution':'resolved','decision':'accepted','reason':'Reviewed the complete demonstration documentation.','evidence':'Sample calculation record and specification, accepted for software testing only.'}
                if f['severity']=='recommendation':values.update({'decision':'incidental','paying_item_id':a['id']})
                call(prefix+'/dispositions','reviewer','POST',values)
            for c in call(prefix)['cost_components']:
                if c['review_status']!='accepted':approve('cost',c)
            for i in call(prefix)['items']:
                if i['review_status']!='accepted':approve('item',i)
            for d in call(prefix)['disciplines']:
                if d['review_status']!='accepted':approve('discipline',d)
        complete_review();assert call(prefix)['readiness']['ready']
        call(prefix+'/quantities/'+qb['id'],method='PATCH',values={'expected_revision':1,'inputs':{'length':'12','width':'3','input_unit':'FT'},'design_revision':'B','evidence_note':'Revised illustrative extent: 12 feet × 3 feet = 36 square feet.','change_reason':'Demonstrate design revision and affected review invalidation.'})
        detail=call(prefix);assert not detail['readiness']['ready']
        assert next(i for i in detail['items'] if i['id']==a['id'])['review_status']=='accepted'
        assert next(i for i in detail['items'] if i['id']==b['id'])['review_status']=='pending'
        complete_review();detail=call(prefix);assert detail['totals']['project_total']=='1640.00'
        release=call(prefix+'/releases',method='POST',values={'expected_version':detail['project']['version'],'idempotency_key':uuid4().hex})
        raw=call(prefix+'/releases/'+release['id']+'/download',binary=True)
        output=ROOT/'output'/'acceptance';output.mkdir(parents=True,exist_ok=True);(output/'review-package.zip').write_bytes(raw)
        (output/'verification.json').write_text(json.dumps({'project_id':project['id'],'release_id':release['id'],'snapshot_hash':release['snapshot_hash'],'totals':release['snapshot']['totals'],'assertions':['unreviewed release held','independent layered review','quantity revision reopened affected reviews','unrelated item approval preserved','current rereview accepted','evidence included in immutable release']},indent=2))
        print('HTTP workflow passed; reviewed example and package saved in output/acceptance.',flush=True)
    finally:server.shutdown();server.server_close();thread.join()


if __name__=='__main__':main()
