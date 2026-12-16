"""Only package a governed render. Never infer publication or expert approval."""
from collections import Counter
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .common import (ROOT, require, read, write, digest, encode, sha, filemap,
                     norm, substantial, inside)
from .intake import verify, config
from . import indexes, fields, workgroup
from .word import Word, W, A, R, style, txt, xml

MASTER=ROOT/'docs/MASTER-TEMPLATE-v1.0.1.json'
INTERNAL=re.compile(r'(?i)\b(?:DocNova|DocForge|Harness|SCID|DACUM|KB[01]|PD0|KB-\d+|S\d+-K\d+|GLOBAL-QA|SPGC-[A-Z]+)\b|هارنس|پیش نویس (?:مؤلف|نویسنده|اولیه|حق گو|حقگو|این کتابچه)|(?:فرایند|فرآیند) تولید (?:سند|کتابچه)|گزارش گیت|جایگاه تصویر|(?:پایگاه دانش|knowledge base) (?:پروژه|داخلی)|بازنویسی (?:پیش نویس|درفت)|نسخه (?:قابل بازبینی|بازبینی داخلی)|پیش نمایش قابل بازبینی|نامزد بررسی تخصصی|تطبیق با (?:درفت|پیش نویس)|Error! (?:Reference|Bookmark)')
def clean(text):
    match=INTERNAL.search(norm(text))
    require(not match,'Internal production text in learner output'+(': '+match[0] if match else ''))

def master():
    contract=read(MASTER)
    require(contract['template_version']=='1.0.1' and contract['native_config']==read(ROOT/'engine/booklet_config.json'),
            'Stale master template or renderer profile')
    for src in contract['reference']['authoritative_sources']:
        if 'sha256' in src:
            require(digest(ROOT/src['path'])==src['sha256'],'Changed design source '+src['path'])
    return contract

def reviewed(data,author):
    require(data['reviewer'].strip() and data['reviewer'].strip().casefold()!=author.strip().casefold(),
            'Independent reviewer required')
    require(data['findings']==[],'Resolve findings before continuing')

def precheck(run,md,job,state):
    master()
    cfg,_=config(run)
    p=run/'work/planning'
    decisions=read(p/'RECONCILIATION.json')
    reviewed(decisions,cfg['author'])
    workgroup.review_omissions(job,decisions)
    require(decisions['candidate_sha256']==sha(md.encode()),'Stale candidate reconciliation')
    clean(md)
    identity=md.split('## شناسنامه',1)[1].split('## پیش‌گفتار',1)[0]
    require(not re.search(r'^\s*\|',identity,re.M),'Identity must be paragraph text')
    require(all('**'+label+':'+'**' in identity for label in
            ('عنوان','نوع اثر','کد آموزشی','حرفه','مخاطب','سطح مهارت','ویرایش')),
            'Missing bold identity labels')
    require(cfg['code'] in identity and job.plan['task'] in identity and
            substantial(decisions['edition_reason']), 'Resolve title, code and edition against the master')
    require(isinstance(decisions['contributors'],list) and
            len(set(decisions['contributors']))==len(decisions['contributors']),'Declare verified contributor names')
    edition=re.findall(r'^\*\*ویرایش:\*\*\s*([^\n]+)',identity,re.M)
    require(len(edition)==1 and edition[0].strip() and '*' not in edition[0],'Missing resolved edition')
    if cfg['mode']=='revision':
        from .intake import BASE
        base=read(Path(cfg['content'])/BASE)['booklets'][cfg['code']]
        if base.get('version_check')=='resolve_before_delivery':
            require(decisions.get('edition_resolution')==dict(input_sha256=base['sha256'],
                    recorded=base['edition_text'],resolved=edition[0].strip()),'Resolve recorded edition discrepancy')
    for name in decisions['contributors']:
        require(norm(name) and norm(identity).count(norm(name))==1 and norm(md).count(norm(name))==1,
                'Credit a contributor once on the identity page')
    objects=read(p/'objects.json')
    require(set(decisions['objects'])==set(objects),'Missing source table or image decisions')
    for key,row in decisions['objects'].items():
        require(row['sha256']==objects[key] and substantial(row['reason']),'Weak disposition '+key)
        mode=row['action']
        require(mode in ('retain','redraw','merge','integrate','exclude'),'Unknown disposition '+key)
        if mode=='exclude':
            require(row['nonmaterial'] is True and row['verified'] is True,'Unresolved source omission '+key)
        elif mode=='integrate':
            require(substantial(row['target']) and row['target'] in md,'Missing integrated passage '+key)
        else:
            kind='tbl' if ':table:' in key else 'fig'
            require(re.fullmatch(kind+r':[A-Za-z0-9-]+',row['target']) and
                    '{#'+row['target']+'}' in md, 'Missing mapped target '+key)
    ctx=read(p/'KB0-CONTEXT.json')
    require(set(decisions['units'])==set(ctx['units']),'Missing unit disposition')
    for uid,row in decisions['units'].items():
        attempt=state['units'][uid]['attempts'][-1]
        require(row['draft_sha256']==attempt['draft_sha256'] and substantial(row['decision'])
                and row['technical_checked'] is True and row['privacy_checked'] is True
                and row['generalization_checked'] is True, 'Unit review missing '+uid)
        require(set(row['applications'])==set(ctx['units'][uid]['ids']),'KB source changed '+uid)
        for key,quote in row['applications'].items():
            require(substantial(quote) and quote in attempt['draft'] and
                    any(ev['source_id']==key and ev['draft_quote'] in quote
                        for ev in attempt['review_report']['source_use']),
                    'Unbound KB application '+uid+'/'+key)
    return decisions

def validate_styles(word):
    c=master()
    for sec in word.body.iter(W+'sectPr'):
        size=sec.find(W+'pgSz')
        mar=sec.find(W+'pgMar')
        for block,values in [(size,{'w':11906,'h':16838}),(mar,dict(left=1417,right=1417,top=1417,bottom=1417,header=680,footer=680))]:
            require(block is not None and all(abs(int(block.get(W+k,'0'))-n)<=2 for k,n in values.items()),'A4 or margins changed')
    require(word.body.find(W+'sectPr') is not None,'Missing page layout')
    identity=False
    for element in word.body:
        if style(element)=='BookletFront' and norm(txt(element))=='شناسنامه':
            identity=True
        if style(element)=='BookletIndex':
            identity=False
        if identity and element.tag==W+'tbl':
            raise ValueError('Table in identity')
    for table in word.body.iter(W+'tbl'):
        props=table.find(W+'tblPr')
        require(props is not None and props.find(W+'bidiVisual') is not None,'RTL table required')
        for kind,edges,expected in [('tblBorders',('top','bottom','left','right','insideV','insideH'),'808080'),
                                    ('tblCellMar',('top','bottom','start','end'),None)]:
            for e in edges:
                spec=props.find(W+kind+'/'+W+e)
                require(spec is not None and (spec.get(W+'color')==expected and spec.get(W+'sz')=='4'
                        if expected else int(spec.get(W+'w'))==c['table']['cell_padding_twips'][e]),'Table style drift')
        rows=table.findall(W+'tr')
        require(rows and rows[0].find(W+'trPr/'+W+'tblHeader') is not None,'Repeating header required')
        for i,row in enumerate(rows):
            require(row.find(W+'trPr/'+W+'cantSplit') is not None,'Table row splitting')
            for cell in row.findall(W+'tc'):
                sh=cell.find(W+'tcPr/'+W+'shd')
                fill='D9E2F3' if i==0 else ('F5F7FA' if i%2==0 else 'FFFFFF')
                require(sh is not None and sh.get(W+'fill')==fill,'Table shading drift')
    started=False
    for paragraph in word.body.iter(W+'p'):
        st=style(paragraph)
        if st=='BookletFront': started=True
        is_table=any(x.tag==W+'tc' for x in paragraph.iterancestors())
        role={'Heading1':18,'Heading2':15,'Heading3':13,'BookletFront':16,
              'BookletAppendix':15,'BookletIndex':16,'Caption':11}.get(st)
        if is_table: role=11
        for r in paragraph.iter(W+'r'):
            if not re.search('[آ-یA-Za-z]',txt(r)): continue
            fonts=r.find(W+'rPr/'+W+'rFonts')
            require(fonts is not None and (not re.search('[آ-ی]',txt(r)) or fonts.get(W+'cs')=='B Lotus') and
                    fonts.get(W+'ascii')=='Times New Roman','Wrong target font')
            size=r.find(W+'rPr/'+W+'sz')
            expected=role
            if started and not st and not role and paragraph.find(W+'pPr/'+W+'numPr') is None:
                expected=13 if re.search('[آ-ی]',txt(r)) else 11
            if expected:
                require(size is not None and int(size.get(W+'val'))==2*expected,'Style size drift: '+st)
                cs=r.find(W+'rPr/'+W+'szCs')
                if re.search('[آ-ی]',txt(r)) and cs is not None:
                    require(int(cs.get(W+'val'))==2*expected,'Complex-script size drift')
    for story in [word.body,*word.other.values()]:
        clean('\n'.join(txt(p) for p in story.iter(W+'p')))
    require(not any('comments' in n for n in word.other) and not any(
        e.tag in {W+'del',W+'ins',W+'altChunk'} for e in word.body.iter()),'Remove revision markup and comments')
    fields.validate(word)
    require(any('PAGE' in (e.text or '') for n,x in word.other.items()
            if 'footer' in n for e in x.iter(W+'instrText')), 'Dynamic page fields missing')

def rendered(run,docx,md,job):
    word=Word(docx)
    word.mapping(job.units)
    workgroup.check_word(job,read(run/'harness-state.json'),word)
    require([norm(t) for t in word.chapters]==[norm(x['title']) for x in job.plan['steps']],'Chapter mismatch')
    validate_styles(word)
    rec=read(run/'work/planning/RECONCILIATION.json')
    for uid,row in rec['units'].items():
        for quote in row['applications'].values():
            require(norm(quote) in norm(word.unit_body(uid)),'KB1 text missing in Word '+uid)
    for name in rec['contributors']:
        require(norm('\n'.join(v for _,v in word.paras)).count(norm(name))==1
                and not any(norm(name) in norm(txt(x)) for x in word.other.values()),
                'Contributor in learner text')
    require(len(list(word.body.iter(W+'tbl')))==len(re.findall(r'^جدول \{#tbl:',md,re.M)),'Table lost in render')
    rels={e.get('Id'):e.get('Target') for e in xml(word.raw['word/_rels/document.xml.rels'])}
    assets=[word.assets['word/'+rels[e.get(R+'embed')]] for e in word.body.iter(A+'blip')]
    expected=[r['sha256'] for r in read(run/'work/planning/VISUAL-REGISTER-2.3.json')['items']
              if r['mode']!='none']
    require(Counter(assets)==Counter(expected),'Embedded image changed or missing')
    return word

def evidence(run,source):
    from docforge import harness
    import codex_candidate
    previous=verify(run)
    project=run/'project.json'
    codex_candidate.verify_for_render(project,source)
    job=harness.load_job(project)
    planning=run/'work/planning'
    global_qa=read(planning/'GLOBAL-QA-2.3.json')
    reviewed(global_qa,read(run/'run.json')['author'])
    hashes=filemap(run,['harness-state.json',source.relative_to(run),source.with_suffix('.assembly.json').relative_to(run),
              *['work/planning/'+f for f in ('REFERENCES-2.3.json','VISUAL-REGISTER-2.3.json',
                                            'GLOBAL-QA-2.3.json','RECONCILIATION.json')]])
    return {'chain':previous,'bound':hashes,'master':digest(MASTER)},job

def render(run,source,output):
    from engine import booklet
    require(source.parent==run/'output' and output==run/'qa/proof.docx','Use the internal qa/proof.docx path')
    receipt,job=evidence(run,source)
    md=source.read_text(encoding='utf-8-sig')
    with tempfile.TemporaryDirectory(dir=run/'qa') as temp:
        proof=Path(temp)/'proof.docx'
        booklet.convert(source,proof)
        indexes.populate(proof)
        rendered(run,proof,md,job)
        receipt.update(source=source.name,word_sha256=digest(proof),status='INTERNAL_PROOF')
        write(output,proof.read_bytes(),True)
        write(run/'qa/render.json',receipt,True)
    return receipt

def proof(run):
    qa=run/'qa'
    rec=read(qa/'render.json')
    source=inside(run/'output',rec['source'])
    proof_file=qa/'proof.docx'
    require(digest(proof_file)==rec['word_sha256'],'Word changed after render')
    current,job=evidence(run,source)
    require(all(rec[k]==v for k,v in current.items()),'Stale rendering')
    word=rendered(run,proof_file,source.read_text(encoding='utf-8-sig'),job)
    return proof_file,word

def page_hash(page):
    return sha(page.get_pixmap(matrix=__import__('fitz').Matrix(1.5,1.5)).samples)

def pdf_info(path):
    import fitz
    with fitz.open(path) as pdf:
        require(pdf.page_count>0,'Empty proof')
        fonts=sorted({f[3].split('+')[-1] for page in pdf for f in page.get_fonts()})
        return {'pdf_sha256':digest(path),'fonts':fonts,
                'pages':{str(n+1):page_hash(p) for n,p in enumerate(pdf)}}

def paginate(run):
    qa=run/'qa'
    docx,word=proof(run)
    with tempfile.TemporaryDirectory(dir=qa) as d:
        pdf=indexes.export(docx,Path(d))
        data=pagination(docx,word,pdf)
        write(qa/'proof.pdf',pdf.read_bytes(),True)
        write(qa/'pagination.json',data,True)
    return {'pages':len(data['pages']),'fonts':data['fonts'],'status':'AWAITING_PAGE_REVIEW',
            'layout':layout_status(data['fonts'])}

def layout_status(fonts):
    names=[re.sub('[^a-z]','',f.split('+')[-1].lower()) for f in fonts]
    missing=[font for font in ('B Lotus','Times New Roman')
             if not any(n.startswith(font.lower().replace(' ','')) for n in names)]
    return dict(target_fonts_not_seen=missing,requires_word_repagination=bool(missing),
                scope='PROVISIONAL_FONT_FALLBACK' if missing else 'RENDERED_PROOF',
                warning='Update entire Word indexes and recheck pagination on the target system.' if missing else None)

def pagination(docx,word,pdf):
    return dict(pdf_info(pdf),word_sha256=digest(docx),targets=indexes.anchors(word),
                resolved=indexes.locate(word,pdf))

def final_pages(info,report,author):
    reviewed(report,author)
    require(report['word_sha256']==info['word_sha256'] and report['pdf_sha256']==info['pdf_sha256'],
            'Wrong Word or PDF review')
    require(info['pages'] and set(report['pages'])==set(info['pages']),'Full page inspection required')
    for n,key in info['pages'].items():
        row=report['pages'][n]
        require(row['sha256']==key and row['pass'] is True and substantial(row['observation']),
                'Page review incomplete: '+n)
    require(info['targets'] and set(report['index'])==set(info['targets']),'Incomplete indexes')
    for key,label in info['targets'].items():
        row=report['index'][key]
        require(row==info['resolved'][key] and row['label']==label and str(row['actual']) in info['pages'] and
                row['actual']==row['listed'] and str(row['index_page']) in info['pages']
                and row['index_page']!=row['actual'],'Incorrect page reference '+key)
    for name in ('rights','position','readability','rtl','indexes','legal_and_scientific','edition','privacy'):
        require(report['checks'][name] is True, 'Unresolved review: '+name)
    return layout_status(info['fonts'])

def package(run):
    qa=run/'qa'
    cfg,_=config(run)
    docx,word=proof(run)
    info=read(qa/'pagination.json')
    require(info==pagination(docx,word,qa/'proof.pdf'),'Stale pagination')
    report=read(qa/'review.json')
    layout=final_pages(info,report,cfg['author'])
    name=cfg['code']+'-'+run.name+'-expert-review.docx'
    path=inside(run,'handoff/'+name)
    receipt=dict(status='READY_FOR_EXPERT',layout=layout,publication_authorized=False,booklet=cfg['code'],
                 artifact=name,sha256=digest(docx),pages=len(info['pages']),pdf_sha256=info['pdf_sha256'],
                 render=digest(qa/'render.json'),review=digest(qa/'review.json'),archive='PENDING')
    from .intake import snapshot
    template=master()
    if (run/workgroup.MAP).exists():
        receipt['editorial_basis']=dict(kind='workgroup',source_sha256=read(run/workgroup.SOURCE)['file_sha256'],
                mapping_sha256=digest(run/workgroup.MAP),review_state_sha256=digest(run/'harness-state.json'))
    receipt['template_review']=dict(template_id=template['template_id'],template_version=template['template_version'],
            contract_commit=snapshot(ROOT),reference_or_master_sha256=digest(MASTER),
            resolved_renderer_config_sha256=digest(ROOT/'engine/booklet_config.json'),font_availability=info['fonts'],
            structural_and_style_audit=digest(qa/'render.json'),rendered_artifact_sha256=digest(docx),
            index_validation=digest(qa/'pagination.json'),page_inspection=digest(qa/'review.json'),
            exceptions=[layout['scope']] if layout['requires_word_repagination'] else [],
            gate_status='PASS_FOR_EXPERT_REVIEW')
    require(set(receipt['template_review'])==set(template['required_evidence']),'Missing template evidence')
    write(path,docx.read_bytes())
    require(digest(path)==receipt['sha256'],'Copy mismatch')
    write(path.parent/'receipt.json',receipt)
    return receipt
