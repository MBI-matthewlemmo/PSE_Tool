"""Generate an internal immutable release package from its stored snapshot."""
import hashlib
import json
import os
import subprocess
import shutil
import threading
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parent.parent
RUNTIME=Path(os.environ.get('USERPROFILE',str(Path.home())))/'.cache/codex-runtimes/codex-primary-runtime/dependencies'
_package_lock=threading.Lock()


def _workbook(release,folder):
    node=RUNTIME/'node/bin/node.exe';packages=RUNTIME/'node/node_modules'
    local=ROOT/'scripts/node_modules'
    if not local.exists() and packages.exists():
        if os.name=='nt':
            # A junction exposes bundled read-only dependencies; does not modify them.
            subprocess.run(['cmd','/c','mklink','/J',str(local),str(packages)],check=True,capture_output=True)
        else:local.symlink_to(packages,target_is_directory=True)
    inp=folder/'release.json';inp.write_text(json.dumps(release),encoding='utf-8')
    output=folder/'quantities-estimate.xlsx'
    if node.exists() and packages.exists():
        result=subprocess.run([str(node),str(ROOT/'scripts/export-xlsx.mjs'),str(inp),str(output)],capture_output=True,text=True,timeout=120)
        if result.returncode:raise RuntimeError('XLSX export failed: '+result.stderr[-1500:])
    else:
        raise RuntimeError('XLSX export requires bundled @oai/artifact-tool runtime. See README setup.')
    return output


def _specifications(release,folder):
    from docx import Document
    from docx.shared import Inches,Pt,RGBColor
    doc=Document();section=doc.sections[0];section.page_width=Inches(8.5);section.page_height=Inches(11)
    section.top_margin=section.bottom_margin=Inches(.8)
    for name in ('Normal','Title','Heading 1','Heading 2'):
        doc.styles[name].font.name='Aptos';doc.styles[name].font.color.rgb=RGBColor(0,0,0)
    doc.styles['Normal'].font.size=Pt(11)
    snapshot=release['snapshot'];doc.add_heading(snapshot['project']['name']+' Item Specifications',0)
    doc.add_paragraph('Issued estimate revision '+str(release['version'])+'. Item specifications, source references, and engineering justifications accompany the accepted quantity and cost records.')
    for n,item in enumerate(snapshot['items']):
        if n:doc.add_page_break()
        doc.add_heading(item['item_code']+' '+item['description'],1)
        doc.add_paragraph('Classification: '+item.get('classification','Standard')+' | Unit: '+item['unit'])
        doc.add_heading('Specification reference',2);doc.add_paragraph(item.get('specification_source',''))
        doc.add_heading('Specification',2)
        for paragraph in item.get('specification','').split('\n'):doc.add_paragraph(paragraph)
        justification=item.get('justification') or {}
        if justification:
            doc.add_heading('Engineering justification',2)
            for key,value in (justification.items() if isinstance(justification,dict) else [('basis',justification)]):
                doc.add_paragraph(key.replace('_',' ').capitalize()+': '+str(value))
        decisions=[f for f in snapshot.get('findings',[]) if f.get('item_id')==item['id']]
        if decisions:
            doc.add_heading('Reviewed scope and applicability decisions',2)
            for finding in decisions:
                disposition=finding.get('disposition') or {}
                doc.add_paragraph(finding['title']+' — '+disposition.get('decision',''))
                doc.add_paragraph('Reason: '+disposition.get('reason',''))
                doc.add_paragraph('Evidence: '+disposition.get('evidence',''))
    out=folder/'specifications.docx';doc.save(out);return out


def _summary(release,folder):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
    snapshot=release['snapshot'];styles=getSampleStyleSheet()
    elements=[Paragraph(escape(snapshot['project']['name']),styles['Title']),Paragraph('Quantity and estimate review package',styles['Heading2']),Paragraph('Issued revision '+str(release['version'])+' | '+escape(release['created']),styles['Normal']),Spacer(1,.2*inch)]
    rows=[['Estimate component','Amount USD']]+[[key.replace('_',' ').title(),value] for key,value in snapshot['totals'].items()]
    table=Table(rows,colWidths=[4.4*inch,1.6*inch]);table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17334D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.5,colors.HexColor('#D9D9D9')),('ALIGN',(1,1),(1,-1),'RIGHT'),('PADDING',(0,0),(-1,-1),9)]));elements.append(table)
    elements.extend([Spacer(1,.2*inch),Paragraph('Review acceptance',styles['Heading2'])])
    for d in snapshot.get('disciplines',[]):elements.append(Paragraph(escape(d['name'])+': '+escape(d.get('review_status','')),styles['Normal']))
    elements.append(Paragraph('The enclosed schedules preserve calculation inputs, source revisions, specification references, decisions, and evidence links for this issued estimate.',styles['Normal']))
    for item in snapshot['items']:
        elements.append(Spacer(1,.12*inch));elements.append(Paragraph(escape(item['item_code']+' '+item['description']),styles['Heading3']))
        elements.append(Paragraph(escape(item['quantity']+' '+item['unit']+' | $'+item['extended_cost']),styles['Normal']))
        elements.append(Paragraph('Source: '+escape(item.get('specification_source','')),styles['Normal']))
    out=folder/'review-summary.pdf';SimpleDocTemplate(str(out),pagesize=(8.5*inch,11*inch),leftMargin=.75*inch,rightMargin=.75*inch,topMargin=.75*inch,bottomMargin=.75*inch).build(elements);return out


def build_package(release,output_root,service=None):
    rid=str(release['id'])
    if not __import__('re').fullmatch(r'[A-Za-z0-9_-]+',rid):raise ValueError('Invalid release identifier')
    output=Path(output_root).resolve();folder=output/rid
    with _package_lock:
        folder.mkdir(parents=True,exist_ok=True);package=folder/'review-package.zip'
        if package.exists():
            with zipfile.ZipFile(package) as archive:
                if archive.testzip() is not None:raise RuntimeError('Cached package checksum failed')
                cached=json.loads(archive.read('release-snapshot.json'))
                if cached!=release:raise RuntimeError('Release identity already has different snapshot contents')
            return package
        staging=output/('.building-'+uuid.uuid4().hex);staging.mkdir()
        try:
            files=[_workbook(release,staging),_specifications(release,staging),_summary(release,staging)]
            snapshot=release['snapshot'];evidence=[];attachments=[]
            sources={s['id']:s for s in snapshot.get('sources',[])}
            referenced=set()
            for q in snapshot.get('quantities',[]):
                linked=list(q.get('evidence_ids') or [])
                linked.extend(v for v in (q.get('source_id'),q.get('source_import_id') or q.get('import_id')) if v in sources)
                referenced.update(linked)
                evidence.append({'quantity_id':q['id'],'design_revision':q.get('design_revision'),
                    'source_import_id':q.get('source_import_id') or q.get('import_id'),'source_hash':q.get('source_hash'),
                    'evidence_ids':linked,'evidence_note':q.get('evidence_note')})
            for sid in sorted(referenced):
                source=sources.get(sid)
                if not source:raise RuntimeError('Referenced evidence is absent from the release source registry')
                raw=None;name=source.get('name','evidence')
                if source.get('import_id') and service:
                    original=service.import_original(snapshot['project']['id'],source['import_id']);raw=original['bytes'];name=original['filename']
                elif source.get('path') or source.get('local_path'):
                    path=(ROOT/(source.get('path') or source['local_path'])).resolve()
                    if not path.is_relative_to(ROOT):raise RuntimeError('Evidence path is outside the workspace')
                    if not path.is_file():raise RuntimeError('Release evidence file is missing')
                    raw=path.read_bytes()
                if raw is None:
                    attachments.append({'source_id':sid,'included':False,'reference':source.get('url'),'reason':'Source is a registry reference; retained file unavailable to this export'})
                    continue
                digest=hashlib.sha256(raw).hexdigest();expected=source.get('sha256') or source.get('source_hash')
                if expected and expected!=digest:raise RuntimeError('Release evidence changed since its source was registered')
                safe=__import__('re').sub(r'[^A-Za-z0-9_.-]','_',Path(name).name)
                member='evidence/'+sid+'-'+safe
                attachments.append({'source_id':sid,'included':True,'member':member,'sha256':digest,'size':len(raw)})
                attachments[-1]['_bytes']=raw
            manifest={'release_id':rid,'snapshot_hash':release.get('snapshot_hash'),'project':snapshot['project'],
                'version':release['version'],'issued':release['created'],'totals':snapshot['totals'],
                'documents':[{'name':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files],
                'evidence':evidence,'attachments':[{k:v for k,v in a.items() if k!='_bytes'} for a in attachments],
                'source_package':snapshot.get('sources',[])}
            path=staging/'manifest.json';path.write_text(json.dumps(manifest,indent=2),encoding='utf-8');files.append(path)
            pending=staging/'review-package.zip'
            with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED) as archive:
                for f in files:archive.write(f,f.name)
                for attachment in attachments:
                    if attachment.get('included'):archive.writestr(attachment['member'],attachment['_bytes'])
                archive.writestr('release-snapshot.json',json.dumps(release,indent=2))
            with zipfile.ZipFile(pending) as archive:
                if archive.testzip() is not None:raise RuntimeError('Package verification failed')
            for f in staging.iterdir():
                if f.name!='review-package.zip':shutil.copyfile(f,folder/f.name)
            os.replace(pending,package)
            return package
        finally:shutil.rmtree(staging)
