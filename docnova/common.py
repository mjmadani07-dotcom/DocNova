"""Shared integrity checks. A receipt certifies a transition, never human approval."""
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def require(ok, diagnostic):
    if not ok:
        raise ValueError(diagnostic)

def norm(text):
    s = unicodedata.normalize('NFKC', text).replace('ي','ی').replace('ك','ک')
    return ' '.join(re.sub('[\u200b-\u200f\ufeff]', ' ', s).split())

def substantial(text, n=24):
    return (isinstance(text, str) and len(norm(text)) >= n and
            len(set(norm(text).casefold().split())) >= 4 and
            not re.search(r'\b(TODO|TBD|PLACEHOLDER)\b', text, re.I))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(path):
    return sha(path.read_bytes())

def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'Duplicate field {key}')
        result[key] = value
    return result

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)

def inside(root, name):
    root = root.resolve()
    rel = Path(name)
    require(not rel.is_absolute() and '..' not in rel.parts and rel.parts, 'Unsafe path')
    out = root / rel
    require(out.resolve().is_relative_to(root) and not any(
        p.is_symlink() for p in [out,*out.parents] if p.is_relative_to(root)), 'Untrusted link')
    return out

def write(path, data, replace=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = data if isinstance(data, bytes) else encode(data)
    if not replace and path.exists():
        require(path.read_bytes()==raw, f'Conflicting snapshot {path.name}. Start a new run.')
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        out.write(raw)
        tmp = Path(out.name)
    try:
        if replace:
            os.replace(tmp,path)
        else:
            os.link(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def stamp():
    return datetime.now(timezone.utc).isoformat()

def dated(value):
    d = datetime.fromisoformat(value.replace('Z','+00:00'))
    require(d.tzinfo and d <= datetime.now(timezone.utc),'Invalid or future timestamp')
    return d

def filemap(root, paths):
    return {str(p):digest(inside(root,p)) for p in sorted(paths,key=str)}

def engine_id():
    paths = [p.relative_to(ROOT) for pattern in (
        'engine/*.py','docforge/*.py','docnova/*.py','docnova/*.mjs','docnova/*.json',
        'codex_*.py','engine/booklet_config.json','docs/MASTER-TEMPLATE-*.json',
        'plugins/docforge/skills/competency-training/pack.json',
        'plugins/docforge/skills/competency-training/references/**/*.md',
        'resources/Markdown_Generation_Guideline.md') for p in ROOT.glob(pattern)]
    return sha(encode(filemap(ROOT,paths)))
