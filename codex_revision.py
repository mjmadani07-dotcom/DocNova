"""Explicitly select prior output and preserve the old checkpoint for a new review cycle."""
import argparse,json,sys
from docforge import revision23 as r

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('project'); s=p.add_subparsers(dest='action',required=True); a=s.add_parser('start'); a.add_argument('--mode',choices=['new','revision'],required=True); a.add_argument('--baseline'); a.add_argument('--reason',required=True); a.add_argument('--confirm-reuse',action='store_true'); a=s.add_parser('archive-checkpoint'); a.add_argument('--confirm',action='store_true'); a=s.add_parser('archive-mode'); a.add_argument('--confirm',action='store_true'); args=p.parse_args()
    try:
        if args.action=='start': print(json.dumps(r.start(args.project,args.mode,args.baseline,args.reason,args.confirm_reuse),ensure_ascii=False,indent=2))
        elif args.action=='archive-checkpoint': print(r.archive_checkpoint(args.project,args.confirm))
        else:
            from pathlib import Path
            from datetime import datetime
            if not args.confirm: raise ValueError('Explicit archive authorization required')
            root=Path(args.project).resolve().parent; src=root/'work/planning/REVISION-2.3.json'; dest=root/'work/revision-history'/datetime.now().strftime('%Y%m%d-%H%M%S-%f'); dest.mkdir(parents=True,exist_ok=False); src.rename(dest/src.name); print(dest)
        return 0
    except (ValueError,OSError,KeyError,TypeError) as e: print('Error:',e,file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
