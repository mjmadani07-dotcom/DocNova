"""Run deterministic 2.3 whole-document checks before the normal render gate."""
import argparse,json,sys
from pathlib import Path
from docforge import harness,quality23
import codex_candidate

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('project'); p.add_argument('candidate'); a=p.parse_args()
    try:
        project=Path(a.project).resolve(); src=Path(a.candidate).resolve(); job=harness.load_job(project)
        if not src.is_relative_to(project.parent/'output') or not job.quality or 'adequacy' not in job.quality: raise ValueError('2.3 competency candidate within project output required')
        expected,manifest=codex_candidate.assemble(project); md=src.read_text(encoding='utf-8-sig'); recorded=json.loads(src.with_suffix('.assembly.json').read_text(encoding='utf-8'))
        if md!=expected or recorded!=manifest: raise ValueError('Candidate changed since assembly')
        state=json.loads((project.parent/'harness-state.json').read_text(encoding='utf-8')); r=quality23.global_check(project,job,src,md,state); print(json.dumps(r,ensure_ascii=False,indent=2)); return 1 if r['issues'] else 0
    except (ValueError,TypeError,KeyError,OSError) as exc: print('Error:',exc,file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
