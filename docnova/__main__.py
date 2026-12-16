"""One entry point for competency training and revision."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from zipfile import BadZipFile
from lxml.etree import XMLSyntaxError
from codex_workspace import project_path
from . import VERSION
from .common import ROOT, read, require, write, digest, encode, sha, inside, stamp
from .intake import (BASE, ORDER, advance, start, verify, catalog, baseline, config,
                     receipt, standards, original)
from .word import inspect
from . import delivery

def inventory(repo):
    records=catalog(repo,False)
    results={}
    unit_map=read(repo/'booklets/unit-map.json')
    for code in read(repo/BASE)['booklets']:
        f,word=baseline(repo,code)
        results[code]=dict(inspect(f),requirements=len(unit_map[code]['requirements']))
    return {'booklets':results,'total_units':sum(r['units'] for r in results.values()),
            'mapped_requirements':sum(r['requirements'] for r in results.values()),'indexed':len(records),'status':'REVISION_INPUTS_ONLY'}

def progress(run):
    cfg,_=config(run)
    result={'project':run.name,'code':cfg['code'],'publication_authorized':False}
    for i,s in enumerate(ORDER):
        if not receipt(run,s).exists():
            if i: verify(run,ORDER[i-1])
            if s=='bind' and (run/'work/planning/DRAFT-SOURCE.json').exists():
                result['editorial_basis']='workgroup'
                result['draft_map']='work/planning/DRAFT-MAP.json'
            return dict(result,next=s)
    verify(run)
    state=run/'harness-state.json'
    if not state.exists():
        return dict(result,next='init')
    from docforge.harness import load_job
    job=load_job(run/'project.json')
    st=read(state)
    job.check(st)
    for uid,row in st['units'].items():
        if row['status'] not in ('needs_expert','expert_accepted'):
            status=row['status']
            out=run/'harness-work'/uid/f"attempt-{len(row['attempts'])+1}"
            task=('resolve' if status=='blocked' else 'review' if (out/'review-binding.json').exists()
                  else 'prepare-review' if (out/'author-prompt.txt').exists() else 'prepare')
            return dict(result,next=task,unit=uid,unit_state=status,attempts=len(row['attempts']))
    for path,stage in [('work/planning/RECONCILIATION.json','reconcile'),('output/candidate.md','assemble'),
                       ('qa/render.json','render'),('qa/pagination.json','paginate'),
                       ('qa/review.json','inspect-pages'),('handoff/receipt.json','package')]:
        if not (run/path).exists():
            if stage in ('paginate','inspect-pages','package'): delivery.proof(run)
            return dict(result,next=stage)
    data=delivery.package(run)
    if (run/'handoff/archive.json').exists():
        rec=read(run/'handoff/archive.json')
        require(rec['sha256']==data['sha256'],'Stale archive')
        data['archive']=rec
    return data

def archive(run,commit):
    import re
    cfg,repo=config(run)
    data=delivery.package(run)
    require(re.fullmatch('[a-f0-9]{40}',commit),'Provide immutable content commit')
    def git(*args):
        return subprocess.check_output(['git','-C',str(repo),*args],timeout=60)
    origin=git('remote','get-url','origin').decode().strip().removesuffix('.git')
    require(origin in ('https://github.com/mjmadani07-dotcom/DocNova-Content',
        'git@github.com:mjmadani07-dotcom/DocNova-Content'),'Wrong archive repository')
    git('fetch','--quiet','origin','main')
    git('merge-base','--is-ancestor',commit,'FETCH_HEAD')
    path='booklets/'+cfg['code']+'/output/'+data['artifact']
    require(sha(git('show',commit+':'+path))==data['sha256'],'Committed Word digest differs')
    rec=dict(commit=commit,path=path,sha256=data['sha256'],status='ARCHIVED_FOR_EXPERT')
    write(run/'handoff/archive.json',rec)
    return rec

def dispatch(a):
    if a.command=='doctor':
        import shutil
        from docforge.skill_packs import load_pack
        from engine import booklet
        from .common import engine_id
        import fitz
        cap={name:bool(shutil.which(name)) for name in ('node','pandoc','soffice')}
        fonts={n:'check_on_render' for n in ('B Lotus','Times New Roman')}
        if shutil.which('fc-list'):
            families=subprocess.check_output(['fc-list',':','family']).decode('utf8','replace').lower()
            fonts={n:('detected' if n.lower() in families else 'missing') for n in fonts}
        return dict(version=VERSION,engine=engine_id(),pack=load_pack('competency-training').manifest['version'],
                    template=delivery.master()['template_version'],tools=cap,toolchain_available=all(cap.values()),fonts=fonts,publication_authorized=False)
    if a.command=='index-copy':
        from .upgrade import review_copy
        return review_copy(a.content,a.code,a.output)
    if a.command=='inspect':
        return inspect(a.docx)
    if a.command=='inventory':
        return inventory(a.content)
    run=project_path(ROOT,a.run)
    action=a.command
    if action=='start':
        return start(run,a.content,a.code,a.competency,a.assessment,a.author,a.mode)
    require(run.is_dir(),'Unknown run')
    if action=='status':
        return progress(run)
    if action in ORDER:
        return {'sealed':advance(run,action,getattr(a,'draft',None))}
    if action=='draft-lines':
        from .workgroup import window
        verify(run,'import')
        return window(run,a.line,a.limit)
    if action in ('shortlist','source'):
        verify(run,'standards')
        cfg,repo=config(run)
        records=catalog(repo)
        if action=='source':
            require(a.permission.strip() and a.key in records,'Name an authorized source and basis')
            text=original(repo,records[a.key])
            lines=[x.strip() for x in text.splitlines() if x.strip()]
            require(a.line>=1 and a.line<=len(lines),'Line outside main story')
            write(run/'work/selections'/f'{a.key}.json',dict(permission=a.permission,blob=records[a.key]['blob']))
            return {'id':a.key,'first':a.line,'lines':lines[a.line-1:a.line+19],'total':len(lines)}
        return {k:[r['topic'],r['locator']] for k,r in records.items()
                if a.all or cfg['code'] in r['candidate_booklets']}
    verify(run)
    project=run/'project.json'
    plan=run/'work/planning'
    if action in ('prepare','prepare-review','review','init'):
        from docforge.harness_cli import main
        args=['job',str(project),action]
        for opt in ('unit','draft','report','reviewer'):
            if getattr(a,opt,None): args.extend(['--'+opt,getattr(a,opt)])
        sys.exit(main(args))
    if action=='reconcile':
        import codex_candidate
        md=codex_candidate._compose(project,planning=True)
        out=run/'qa/working.md'
        write(out,md.encode(),True)
        return dict(candidate_sha256=digest(out),working='qa/working.md',status='INTERNAL_ONLY')
    source=run/'output/candidate.md'
    if action=='assemble':
        import codex_candidate
        md,manifest=codex_candidate.assemble(project)
        write(source,md.encode(),True)
        write(source.with_suffix('.assembly.json'),manifest,True)
        return dict(status='GLOBAL_QA_REQUIRED',sha256=digest(source))
    if action=='render':
        return delivery.render(run,source,run/'qa/proof.docx')
    if action=='paginate':
        return delivery.paginate(run)
    if action=='package':
        return delivery.package(run)
    if action=='archive':
        return archive(run,a.commit)
    raise ValueError('Unknown stage')

def parser():
    root=argparse.ArgumentParser(description=__doc__)
    sub=root.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor')
    cp=sub.add_parser('index-copy',help='Make a separate editable Word copy of a pinned baseline')
    cp.add_argument('content',type=Path)
    cp.add_argument('code')
    cp.add_argument('output',type=Path)
    sub.add_parser('inspect').add_argument('docx',type=Path)
    sub.add_parser('inventory').add_argument('content',type=Path)
    for action in ['start','status',*ORDER,'shortlist','source','draft-lines','init','prepare','prepare-review',
                   'review','reconcile','assemble','render','paginate','package','archive']:
        p=sub.add_parser(action)
        p.add_argument('run')
        if action=='start':
            p.add_argument('--content',type=Path,required=True)
            p.add_argument('--mode',choices=['new','revision'],required=True)
            for arg in ('code','author','competency','assessment'):
                p.add_argument('--'+arg,required=True)
        if action=='draft-lines':
            p.add_argument('--line',type=int,default=1)
            p.add_argument('--limit',type=int,default=20)
        if action=='shortlist': p.add_argument('--all',action='store_true')
        if action=='source':
            p.add_argument('key')
            p.add_argument('--permission',required=True)
            p.add_argument('--line',type=int,default=1)
        if action=='import': p.add_argument('--draft')
        if action in ('prepare','prepare-review','review'): p.add_argument('--unit',required=True)
        if action in ('prepare-review','review'): p.add_argument('--draft',required=True)
        if action=='review':
            p.add_argument('--report',required=True)
            p.add_argument('--reviewer',required=True)
        if action=='archive': p.add_argument('--commit',required=True)
    return root

def main():
    args=parser().parse_args()
    try:
        out=dispatch(args)
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 1 if out.get('toolchain_available') is False or out.get('next')=='resolve' else 0
    except (ValueError,TypeError,OSError,KeyError,IndexError,AttributeError,RuntimeError,
            BadZipFile,XMLSyntaxError,subprocess.SubprocessError) as exc:
        print(json.dumps(dict(status='BLOCKED',stage=args.command,reason=str(exc),
                              publication_authorized=False),ensure_ascii=False),file=sys.stderr)
        return 2
if __name__=='__main__':
    sys.exit(main())
