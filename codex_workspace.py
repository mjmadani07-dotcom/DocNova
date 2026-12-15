"""Create and inspect a private DocForge production workspace, without reading source contents or calling an API."""
from pathlib import Path
import argparse, csv, json, re, sys
from docforge import codex_quality as cq
ROOT = Path(__file__).resolve().parent
ROLES = ('competency','assessment','draft','references','other')
WORK = ('work/planning','work/units','work/reviews','qa','output')
PACKS = ROOT/'plugins/docforge/skills'


def packs(root=ROOT):
    return sorted(p.parent.name for p in (root/'plugins/docforge/skills').glob('*/pack.json'))


def project_path(root, job):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', job):
        raise ValueError('Use a project ID of 1–64 letters, digits, hyphens or underscores.')
    parent = root/'projects'
    p = parent/job
    if parent.is_symlink() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError('Unsafe project path.')
    return p


def create(root, job, pack):
    if pack not in packs(root): raise ValueError('Unknown skill pack.')
    p=project_path(root,job)
    p.mkdir(parents=True,exist_ok=False)
    for sub in [*(f'inputs/{r}' for r in ROLES), *WORK]:
        (p/sub).mkdir(parents=True)
        (p/sub/'.gitkeep').touch()
    brief={'project_id':job,'pack':pack,'title':None,'audience':None,'scopes':[],'target_pages':80 if pack=='competency-training' else None,'max_attempts':3,'stage':'awaiting_inputs','publication_authorized':False}
    (p/'BRIEF.json').write_text(json.dumps(brief,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (p/'PROGRESS.md').write_text('# وضعیت پروژه\n\n- وضعیت: در انتظار ورودی‌ها و مجوز پردازش\n- آخرین مرحله: ایجاد پوشه\n- مرحله بعد: شناسایی فایل‌ها و تعیین دامنه و مجوز استفاده\n- هیچ محتوا یا تأیید تخصصی ثبت نشده است.\n',encoding='utf-8')
    with (p/'work/SOURCE-REGISTER.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f).writerow(['source_id','relative_path','role','title','issuer','revision','status','effective','expires','scope','locator','checked_on','checked_by','access','codex_processing_authorized','authorization_basis','notes'])
    (p/'qa/README.md').write_text('مستندات کنترل کیفیت، ردیابی و پذیرش انسانی در این پوشه نگهداری شوند. هیچ فایل این پوشه جزو متن مخاطب نیست.\n',encoding='utf-8')
    return p


def inventory(root,job):
    p=project_path(root,job)
    if not p.is_dir(): raise ValueError('Project does not exist. Create it first.')
    found={}
    for r in ROLES:
        d=p/'inputs'/r
        if d.is_symlink(): raise ValueError('Symlinked input directory is not supported.')
        found[r]=[f.relative_to(p).as_posix() for f in cq.files_under(d)]
    brief=json.loads((p/'BRIEF.json').read_text(encoding='utf-8'))
    return {'project':job,'pack':brief['pack'],'stage':brief['stage'],'inputs':found,'knowledge_base':[r['path'] for r in cq.inventory(root,p) if r['origin']=='knowledge-base'],'previous_outputs':[f.relative_to(p).as_posix() for f in cq.files_under(p/'output') if f.suffix.lower() in {'.md','.docx','.pdf'}],'revision_mode_file': 'work/planning/REVISION-2.3.json' if (p/'work/planning/REVISION-2.3.json').is_file() else None,'progress_file':f'projects/{job}/PROGRESS.md','note':'Names only, no source content read. Authorization still required.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('packs'); new=sub.add_parser('new'); new.add_argument('id'); new.add_argument('--pack',required=True); stat=sub.add_parser('status'); stat.add_argument('id'); inv=sub.add_parser('inventory'); inv.add_argument('id')
    args=p.parse_args(argv)
    try:
        if args.command=='packs': print('\n'.join(packs()))
        elif args.command=='new': print(create(ROOT,args.id,args.pack))
        elif args.command=='inventory': print(json.dumps(cq.inventory(ROOT,project_path(ROOT,args.id)),ensure_ascii=False,indent=2))
        else: print(json.dumps(inventory(ROOT,args.id),ensure_ascii=False,indent=2))
        return 0
    except (ValueError,OSError) as exc: print(f'Error: {exc}',file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
