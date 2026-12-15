"""Common CLI for declarative packs, local author/review packets, and unit export."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from . import harness,skill_packs,unit_workflow as wf

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--pack-directory'); sub=p.add_subparsers(dest='command',required=True); sub.add_parser('packs');
    r=sub.add_parser('render'); r.add_argument('pack'); r.add_argument('source'); r.add_argument('output'); r.add_argument('--config');
    j=sub.add_parser('job'); j.add_argument('project'); j.add_argument('action',choices=['init','status','prepare','prepare-review','review','accept','export-units','assemble-candidate']); j.add_argument('--unit'); j.add_argument('--draft'); j.add_argument('--report'); j.add_argument('--reviewer'); j.add_argument('--confirm-expert',action='store_true'); a=p.parse_args(argv)
    try:
        if a.command=='packs': print(json.dumps([{'id':x.manifest['id'],'version':x.manifest['version'],'title':x.manifest['title'],'renderer':x.manifest['renderer']} for x in skill_packs.list_packs(a.pack_directory)],ensure_ascii=False,indent=2)); return 0
        if a.command=='render':
            import subprocess
            from .runtime import root as app_root
            pack=skill_packs.load_pack(a.pack,a.pack_directory); profile=pack.manifest['renderer']; source=Path(a.source).resolve(); output=Path(a.output).resolve()
            if not source.is_file() or source.suffix.lower() not in {'.md','.markdown'} or output.suffix.lower()!='.docx' or source==output or output.exists(): raise ValueError('Choose a valid Markdown and a new DOCX output')
            if profile=='competency_training':
                if a.config or a.pack_directory or not source.is_relative_to(app_root().resolve()/'projects'):
                    raise ValueError('Render only a governed competency project with the pinned template')
                import codex_candidate
                rel=source.relative_to(app_root().resolve()/'projects')
                project=app_root().resolve()/'projects'/rel.parts[0]/'project.json'
                from docnova.delivery import render
                render(project.parent,source,output)
                print('Internal proof only. Complete DOCX and page checks before handoff.')
                return 0
            output.parent.mkdir(parents=True,exist_ok=True)
            if profile=='competency_training': args=[sys.executable,str(app_root()/'engine/booklet.py'),str(source),'-o',str(output),'--profile',profile,'--processing-mode','fast']
            else: args=[sys.executable,str(app_root()/'engine/converter.py'),str(source),'-o',str(output),'--profile',profile,'--no-word-postprocess']
            if a.config: args+=['--config',a.config]
            result=subprocess.run(args,check=False)
            if result.returncode==0: print('Rendering only; not a publication or content approval.')
            return result.returncode
        root=Path(a.project).resolve().parent
        if skill_packs.read_json(Path(a.project))['pack']=='competency-training':
            from docnova.intake import verify
            from docnova.common import ROOT
            if root.parent != ROOT/'projects': raise ValueError('Run must live in projects/')
            verify(root)
        job=harness.load_job(a.project,a.pack_directory); path=root/'harness-state.json'
        if a.action=='init':
            if path.exists(): raise ValueError('Checkpoint already exists')
            wf.save_state(path,job.start()); return 0
        state=json.loads(path.read_text(encoding='utf-8')); job.check(state)
        if a.action=='status': print(json.dumps({u:x['status'] for u,x in state['units'].items()},ensure_ascii=False,indent=2)); return 0
        if a.action=='export-units':
            out=root/'harness-accepted-units.json'
            if out.exists(): raise ValueError('Output exists')
            wf.save_state(out,job.export(state)); print('Accepted units only; not a published document'); return 0
        if a.action=='assemble-candidate':
            candidate=job.assemble_ordered(state)
            with (root/'assembled-candidate.md').open('x',encoding='utf-8') as f: f.write(candidate)
            print('Candidate for global review; not a published document'); return 0
        if a.unit not in job.allocation: raise ValueError('Specify valid --unit')
        uid=a.unit; unit=state['units'][uid]; out=root/'harness-work'/uid/f'attempt-{len(unit["attempts"])+1}'
        if a.action=='prepare':
            packet=job.evidence(uid); prompt=job.author(state,uid,packet); out.mkdir(parents=True,exist_ok=False); (out/'evidence.json').write_text(packet,encoding='utf-8'); (out/'author-prompt.txt').write_text(prompt,encoding='utf-8'); print('Local confidential packet:',out.relative_to(root)); return 0
        if a.action=='prepare-review':
            if not a.draft or unit['status'] not in {'pending','revise'}: raise ValueError('Draft required for active unit')
            draft=Path(a.draft).read_text(encoding='utf-8-sig'); packet=(out/'evidence.json').read_text(encoding='utf-8'); target=out/'review-prompt.txt'
            if packet!=job.evidence(uid): raise ValueError('Evidence packet changed; create a new verified attempt')
            prompt=job.reviewer_prompt(uid,draft,packet)
            with target.open('x',encoding='utf-8') as f: f.write(prompt)
            wf.save_state(out/'review-binding.json',{'draft':wf.fingerprint(draft),'packet':wf.fingerprint(packet),'prompt':wf.fingerprint(prompt)})
            return 0
        if a.action=='review':
            if not (a.draft and a.report and a.reviewer): raise ValueError('Draft, review JSON and reviewer required')
            draft=Path(a.draft).read_text(encoding='utf-8-sig'); report=skill_packs.read_json(Path(a.report)); packet=(out/'evidence.json').read_text(encoding='utf-8'); prompt=(out/'review-prompt.txt').read_text(encoding='utf-8'); binding=skill_packs.read_json(out/'review-binding.json')
            if packet!=job.evidence(uid) or prompt!=job.reviewer_prompt(uid,draft,packet) or binding!={'draft':wf.fingerprint(draft),'packet':wf.fingerprint(packet),'prompt':wf.fingerprint(prompt)}: raise ValueError('Draft or review evidence changed; do not record stale review')
            if (root/'run.json').exists():
                from docnova.common import read
                if report.get('author')!=read(root/'run.json')['author']:
                    raise ValueError('Reviewer report must name the registered author')
            status=job.review(state,uid,draft,report,a.reviewer)
            print(status)
            wf.save_state(path,state)
            return 0 if status in ('needs_expert','expert_accepted') else 3
        if a.action=='accept': job.accept(state,uid,a.reviewer,a.confirm_expert); wf.save_state(path,state); return 0
    except (ValueError,TypeError,KeyError,OSError) as exc: print('Error:',exc,file=sys.stderr); return 1
    return 1
if __name__=='__main__': raise SystemExit(main())
