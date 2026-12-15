"""Declarative content packs; never load executable code from a manifest."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json,re
from .unit_workflow import fingerprint
from .runtime import root

ID=re.compile(r'[a-z][a-z0-9-]{0,79}')
RENDERERS={'general','technical','formal','academic','tender','competency_training'}
MAX_REF=300_000

def contained(folder, name):
    p=Path(name)
    if p.is_absolute() or '..' in p.parts: raise ValueError('Pack paths must remain inside pack')
    result=(folder/p).resolve()
    if not result.is_relative_to(folder.resolve()): raise ValueError('Pack path escapes its folder')
    return result

def read_json(path):
    if path.stat().st_size>MAX_REF: raise ValueError('Manifest too large')
    return json.loads(path.read_text(encoding='utf-8-sig'))

@dataclass(frozen=True)
class Pack:
    manifest: dict
    references: tuple[tuple[str,str],...]
    @property
    def sha256(self): return fingerprint([self.manifest,self.references])
    @property
    def policy(self): return '\n\n'.join('--- '+name+' ---\n'+text for name,text in self.references)

def load_pack(pack_id, directory=None):
    if not isinstance(pack_id,str) or not ID.fullmatch(pack_id): raise ValueError('Invalid pack ID')
    base=Path(directory) if directory is not None else root()/'plugins/docforge/skills'
    folder=contained(base,pack_id); m=read_json(contained(folder,'pack.json'))
    fields={'schema','id','version','title','adapter','renderer','references','sections','unit_labels','target_average_pages'}
    if not isinstance(m,dict) or set(m)!=fields or m['schema']!=1 or m['id']!=pack_id or m['adapter'] not in {'ordered','competency'} or m['renderer'] not in RENDERERS: raise ValueError('Invalid pack manifest')
    for key in ('version','title'):
        if not isinstance(m[key],str) or not m[key].strip() or len(m[key])>200 or '\n' in m[key]: raise ValueError('Invalid pack identity')
    if not isinstance(m['references'],list) or not 1<=len(m['references'])<=15 or any(not isinstance(x,str) or not x.endswith('.md') for x in m['references']) or len(set(m['references']))!=len(m['references']): raise ValueError('Invalid reference list')
    refs=[]; size=0
    for name in m['references']:
        p=contained(folder,name); size+=p.stat().st_size
        if size>MAX_REF: raise ValueError('Pack references exceed size limit')
        refs.append((name,p.read_text(encoding='utf-8-sig')))
    secs=m['sections']; labels=m['unit_labels']; pages=m['target_average_pages']
    if not isinstance(secs,list) or len(secs)>100 or not isinstance(labels,list) or any(not isinstance(x,str) or not x.strip() or '\n' in x for x in labels) or len(set(labels))!=len(labels): raise ValueError('Invalid sections or labels')
    if pages is not None and (type(pages) is not int or not 1<=pages<=10000): raise ValueError('Invalid page target')
    if (m['adapter']=='ordered')!=bool(secs): raise ValueError('Ordered packs require fixed sections; competency sections come from project')
    ids=set()
    for item in secs:
        if not isinstance(item,dict) or set(item)!={'id','title'} or not isinstance(item['id'],str) or not ID.fullmatch(item['id']) or item['id'] in ids or not isinstance(item['title'],str) or not item['title'].strip() or '\n' in item['title']: raise ValueError('Invalid section')
        ids.add(item['id'])
    return Pack(m,tuple(refs))

def list_packs(directory=None):
    base=Path(directory) if directory is not None else root()/'plugins/docforge/skills'
    return [load_pack(p.parent.name,base) for p in sorted(base.glob('*/pack.json'))]
