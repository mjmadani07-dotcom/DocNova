"""Versioned revision baseline for Codex. Local files only; never promotes old approval."""
from pathlib import Path
import hashlib,json,re,shutil,os,tempfile
from datetime import datetime
from .unit_workflow import fingerprint
from .codex_quality import files_under

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8') as f: json.dump(x,f,ensure_ascii=False,indent=2)
def safe(root,path):
    root=Path(root).resolve(); rel=Path(path)
    if rel.is_absolute() or '..' in rel.parts: raise ValueError('Unsafe relative path')
    p=root/rel
    if not p.resolve().is_relative_to(root) or any(t.is_symlink() for t in (p,*p.parents) if t!=root.parent): raise ValueError('Unsafe project path')
    return p
IMG=re.compile(r'!\[[^\]\n]*\]\(([^\s)]+)\)')
def start(project,mode,baseline=None,reason='',authorized=False):
    root=Path(project).resolve().parent
    if not (root/'project.json').is_file(): raise ValueError('Existing project.json required')
    if mode not in {'new','revision'} or not reason.strip(): raise ValueError('Explicit mode and reason required')
    planning=root/'work/planning'; active=planning/'REVISION-2.3.json'
    if active.exists(): raise ValueError('Active revision already exists; preserve it and explicitly archive before another run')
    if mode=='new' and baseline: raise ValueError('New production has no selected baseline')
    outputs=[p.relative_to(root).as_posix() for p in files_under(root/'output') if p.suffix.lower() in {'.md','.docx','.pdf'}]
    if mode=='new' and outputs and not authorized: raise ValueError('Prior outputs exist: explicitly authorize fresh production or select revision')
    record={'schema':1,'mode':mode,'reason':reason,'previous_outputs':outputs,'baseline':None}
    if mode=='revision':
        if not authorized: raise ValueError('Explicit permission to reuse prior content required')
        if not baseline: raise ValueError('Select the actual previous Markdown output; never silently use draft')
        src=safe(root,baseline)
        if not src.is_relative_to(root/'output') or src.suffix.lower()!='.md' or not src.is_file(): raise ValueError('Baseline must be an existing Markdown in output; recover original Markdown if only PDF/DOCX exists')
        # Preserve referenced local assets, no URL or path traversal. No modifications to output.
        text=src.read_text(encoding='utf-8-sig'); assets={}
        for path in IMG.findall(text):
            a=safe(src.parent,path)
            if not a.is_file(): raise ValueError('Missing baseline asset: '+path)
            assets[path]=sha(a)
        stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f'); dest=root/'work/revision-baselines'/stamp; dest.mkdir(parents=True,exist_ok=False)
        shutil.copy2(src,dest/'baseline.md')
        for path,digest in assets.items():
            target=safe(dest,path); target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(safe(src.parent,path),target)
            if sha(target)!=digest: raise ValueError('Asset changed during snapshot')
        side=src.with_suffix('.assembly.json')
        if side.is_file() and not side.is_symlink(): shutil.copy2(side,dest/'previous.assembly.json')
        record['baseline']={'original':baseline,'snapshot':(dest/'baseline.md').relative_to(root).as_posix(),'sha256':sha(dest/'baseline.md'),'assets':assets,'reuse_authorized':True}
        if sha(src)!=record['baseline']['sha256']: raise ValueError('Baseline changed during snapshot')
    write(active,record); return record

def normalize(t): return ' '.join(t.replace('\u200c',' ').split())
def split_units(text,units):
    # Match exact normalized source-derived knowledge headings, not ordinal guesses.
    heads=list(re.finditer(r'^#{2,3}\s+(.+?)\s*$',text,re.M)); expected={normalize(t):uid for uid,t in units}
    if len(expected)!=len(units): raise ValueError('Ambiguous duplicate knowledge titles: map manually before revision')
    found={}; area=''; chapter=0
    special={normalize(x) for x in ('شناسنامه','پیش‌گفتار','پیش گفتار','منابع و مآخذ','واژه‌نامه','واژه نامه','پیوست‌ها','پیوست ها','فهرست مطالب','فهرست جداول','فهرست شکل‌ها','فهرست پیوست‌ها')}
    for i,h in enumerate(heads):
        if h.group(0).startswith('## '):
            area=normalize(h[1]); chapter+=area not in special; continue
        if area in special or not h.group(0).startswith('### '): continue
        uid=expected.get(normalize(h[1]))
        if uid is None: continue
        if uid.startswith('S') and uid.split('-')[0]!=f'S{chapter:02d}': raise ValueError('Baseline unit in wrong chapter: '+uid)
        if uid in found: raise ValueError('Ambiguous baseline heading: '+uid)
        body=text[h.end():heads[i+1].start() if i+1<len(heads) else len(text)]
        body=re.split(r'^\*\*جمع‌بندی فصل\*\*\s*$',body,maxsplit=1,flags=re.M)[0].strip()
        if not body: raise ValueError('Empty baseline unit: '+uid)
        found[uid]=body
    if list(found)!=[u for u,_ in units]: raise ValueError('Baseline cannot be mapped to all current units; recover source or document a verified mapping, do not restart from draft: '+str(sorted(set(dict(units))-set(found))))
    return found

def load(project,units):
    root=Path(project).resolve().parent; rec=read(root/'work/planning/REVISION-2.3.json')
    if rec.get('schema')!=1 or rec.get('mode') not in {'new','revision'} or not rec.get('reason'): raise ValueError('Revision mode record invalid')
    if rec['mode']=='new':
        if rec.get('baseline') is not None: raise ValueError('Unexpected baseline in new production')
        return {'record':rec,'units':{}}
    b=rec['baseline']; p=safe(root,b['snapshot'])
    if not p.is_relative_to(root/'work/revision-baselines') or b.get('reuse_authorized') is not True or sha(p)!=b['sha256']: raise ValueError('Baseline snapshot changed or not authorized')
    for path,digest in b['assets'].items():
        if sha(safe(p.parent,path))!=digest: raise ValueError('Baseline asset changed: '+path)
    return {'record':rec,'units':split_units(p.read_text(encoding='utf-8-sig'),units)}

def archive_checkpoint(project,confirm=False):
    root=Path(project).resolve().parent
    if not confirm: raise ValueError('Explicit archive authorization required')
    if not (root/'work/planning/REVISION-2.3.json').is_file(): raise ValueError('Set production/revision mode first')
    names=['harness-state.json','harness-work','harness-accepted-units.json','assembled-candidate.md']
    paths=[root/n for n in names if (root/n).exists()]
    if not paths: return None
    if any(p.is_symlink() for p in paths): raise ValueError('Symlink checkpoint is not supported')
    dest=root/'work/revision-history'/datetime.now().strftime('%Y%m%d-%H%M%S-%f'); dest.mkdir(parents=True,exist_ok=False)
    moved=[]
    try:
        for name in ('work/planning','qa'):
            folder=root/name
            if folder.exists():
                files_under(folder) # refuse symlinks before copying
                shutil.copytree(folder,dest/('previous-planning' if name.endswith('planning') else 'previous-qa'))
        for p in paths: shutil.move(str(p),str(dest/p.name)); moved.append(p)
    except Exception:
        for p in reversed(moved): shutil.move(str(dest/p.name),str(p))
        raise
    return dest
