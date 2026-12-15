"""Assemble a review candidate from verified model-review states, without expert approval or publication."""
import argparse, hashlib, json, re, sys
from pathlib import Path
from docforge import harness, codex_quality as cq, quality23 as q23
from docforge.unit_workflow import fingerprint


def _compose(project, *, planning=False):
    p=Path(project).resolve(); config=json.loads(p.read_text(encoding='utf-8-sig'))
    # Model processing in this workflow is not local-only inference.
    if any(s.get('meta',{}).get('access')!='external_allowed' for s in config.get('sources',[])):
        raise ValueError('Codex candidate requires explicitly authorized model-processing sources; do not read local_only sources.')
    job=harness.load_job(p); state=json.loads((p.parent/'harness-state.json').read_text(encoding='utf-8')); job.check(state)
    sections={}; states={}
    for uid,title in job.units:
        u=state['units'][uid]; status=u['status']
        if status not in {'needs_expert','expert_accepted'}: raise ValueError(f'Unit not ready for review candidate: {uid}: {status}')
        a=u['attempts'][-1]
        if (p.parent/'run.json').is_file():
            from docnova.common import read, require
            from docforge.unit_workflow import evaluate_review
            author=read(p.parent/'run.json')['author']
            report=a['review_report']
            require(report['author']==author and author.casefold()!=a['reviewer'].strip().casefold(),
                    'Author/reviewer conflict: '+uid)
            require(not evaluate_review(a['draft'],report,job.sources,job.scopes,job.as_of,job.required(uid)),
                    'Unresolved unit review: '+uid)
        text=a['draft']; sha=hashlib.sha256(text.encode()).hexdigest()
        if a['findings'] or sha!=a['draft_sha256'] or job.validate(text): raise ValueError(f'Unit review binding failed: {uid}')
        if status=='expert_accepted' and u['expert']['draft_sha256']!=sha: raise ValueError(f'Expert approval binding failed: {uid}')
        if job.quality:
            quality_errors=cq.unit_issues(text,job.quality['research']['units'][uid])+[f['message'] for f in cq.review_issues(job,uid,text,a.get('review_report',{}))]
            if 'adequacy' in job.quality:
                spec=job.quality['adequacy']['units'][uid]
                quality_errors+=q23.unit_issues(text,spec)+[f['message'] for f in q23.review_issues(text,spec,a.get('review_report',{}))]
            if quality_errors: raise ValueError(f'Quality gate failed on recheck: {uid}: '+ '; '.join(quality_errors))
        sections[uid]=(title,text.strip()); states[uid]={'status':status,'draft_sha256':sha}
    extras={}
    def part(name,level):
        path=p.parent/'work/planning/assembly'/name
        text=path.read_text(encoding='utf-8-sig').strip()
        if not text or re.search(r'^#{1,'+str(level)+r'}\s',text,re.M): raise ValueError(f'Invalid assembly heading or empty content: {name}')
        if job.quality and name!='back.md':
            # Front matter and chapter introductions/summaries are expository, not exercise instructions.
            for line in text.splitlines():
                if line.lstrip().startswith(('>','**هشدار ایمنی**','هشدار ایمنی:')): continue
                if cq.IMPERATIVE.search(line): raise ValueError(f'Editorial gate: direct command in assembly part {name}; use explanatory Persian')
        extras[name]=hashlib.sha256(text.encode()).hexdigest(); return text
    if job.pack.manifest['adapter']=='competency':
        front=part('front.md',1); back=part('back.md',1)
        headings=lambda x: re.findall(r'^##\s+(.+)$',x,re.M)
        if headings(front)!=['شناسنامه','پیش‌گفتار']: raise ValueError('Front must contain only شناسنامه and پیش‌گفتار as H2 headings')
        if headings(back) not in (['منابع و مآخذ','واژه‌نامه'],['منابع و مآخذ','واژه‌نامه','پیوست‌ها']): raise ValueError('Invalid back matter headings')
        blocks=['# '+job.plan['task'],front]
        for i,step in enumerate(job.plan['steps'],1):
            intro=part(f'chapter-{i:02d}-intro.md',3); summary=part(f'chapter-{i:02d}-summary.md',3)
            if any(not re.search(r'^\*\*'+label+r'\*\*\s*$',intro,re.M) for label in ('هدف یادگیری','مقدمه','دانش‌ها')) or not re.search(r'^\*\*جمع‌بندی فصل\*\*\s*$',summary,re.M): raise ValueError(f'Chapter {i} front/summary labels missing')
            blocks.extend(['## '+step['title'],intro]);
            for j,_ in enumerate(step['knowledge'],1):
                title,text=sections[f'S{i:02d}-K{j:02d}']; blocks.extend(['### '+title,text])
            blocks.append(summary)
        blocks.append(back)
    else:
        blocks=['# '+job.plan['title']]
        for uid,_ in job.units:
            title,text=sections[uid]; blocks.extend(['## '+title,text])
    md='\n\n'.join(blocks)+'\n'
    if planning:
        return md
    if (p.parent/'run.json').is_file():
        from docnova.delivery import precheck
        precheck(p.parent,md,job,state)
    manifest={'status':'review_candidate_not_published','pack':job.pack.manifest['id'],'plan_sha256':state['plan_sha256'],'source_bindings':state['source_hashes'],'units':states,'assembly_part_hashes':extras,'candidate_sha256':hashlib.sha256(md.encode()).hexdigest(),'quality_gate':cq.VERSION if job.quality else None,'global_qa_complete':False,'publication_authorized':False}
    return md,manifest


def assemble(project):
    return _compose(project)


def verify_for_render(project, source):
    """Rebuild the approved-for-model-review candidate and compare its content before render."""
    source=Path(source).resolve(); project=Path(project).resolve()
    if not source.is_relative_to(project.parent/'output'): raise ValueError('Production candidate must be inside project output')
    actual=source.read_text(encoding='utf-8-sig'); recorded=json.loads(source.with_suffix('.assembly.json').read_text(encoding='utf-8'))
    expected, manifest=assemble(project)
    if recorded!=manifest or actual!=expected or manifest.get('quality_gate')!=cq.VERSION:
        raise ValueError('Candidate or gate changed; assemble a new verified model-review candidate before rendering')
    job=harness.load_job(project)
    if job.quality and 'adequacy' in job.quality:
        state=json.loads((project.parent/'harness-state.json').read_text(encoding='utf-8'))
        result=q23.global_check(project,job,source,actual,state)
        if result['issues']: raise ValueError('2.3 global quality gate: '+'; '.join(result['issues']))
        if result['pending_visuals'] and (project.parent/'run.json').is_file():
            raise ValueError('Unresolved visuals')
        if result['pending_visuals']: print('Review candidate has unresolved image slots; not publication-ready:',result['pending_visuals'])


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('project'); p.add_argument('--output',required=True); a=p.parse_args(argv)
    try:
        project=Path(a.project).resolve(); out=Path(a.output).resolve(); manifest=out.with_suffix('.assembly.json')
        if out.suffix.lower()!='.md' or not out.is_relative_to(project.parent/'output') or out.exists() or manifest.exists(): raise ValueError('Select a new Markdown path within the project output folder.')
        md,record=assemble(project); out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('x',encoding='utf-8') as f: f.write(md)
        with manifest.open('x',encoding='utf-8') as f: json.dump(record,f,ensure_ascii=False,indent=2)
        print('Review candidate only:',out); return 0
    except (ValueError,OSError,KeyError,TypeError) as e: print('Error:',e,file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
