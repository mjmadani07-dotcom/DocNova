"""Mandatory ordered acquisition. Bind each stage to its evidence before draft import."""
import csv
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from docforge import competency as ct
from .common import (ROOT, require, read, write, inside, digest, blob, sha, encode, filemap,
                     stamp, dated, engine_id, substantial, norm)
from .word import Word

INDEX = 'knowledge-base/review/KB-EVIDENCE-INDEX-v3.json'
CAT = 'knowledge-base/catalog.csv'
BASE = 'booklets/baselines.json'
LOCK = read(ROOT/'docnova/collection.json')
ORDER = ['standards','kb0','pd0','import','bind']
def catalog(repo, verify_files=True, full=False):
    repo=repo.resolve()
    for name,expected in LOCK['files'].items():
        require(digest(inside(repo,name))==expected, f'Collection lock mismatch: {name}')
    with inside(repo,CAT).open(encoding='utf-8-sig', newline='') as stream:
        rows=list(csv.DictReader(stream))
    entries=read(inside(repo,INDEX))['records']
    records={r['id']:r for r in entries}
    require(len(records)==len(entries)==len(rows)==len({r['source_id'] for r in rows})==LOCK['count']>0,
            'Duplicate, missing or unexpected catalogue ID')
    paths=set()
    for r in rows:
        rec=records[r['source_id']]
        key=rec['path']
        require(key==r['relative_path'] and key.startswith('knowledge-base/inbox/') and
                rec['blob'] in r['notes'] and rec['locator'] and rec['generalized_finding'] and
                key not in paths, 'Catalogue/index disagreement: '+rec['id'])
        paths.add(key)
    if verify_files:
        inbox=inside(repo,'knowledge-base/inbox')
        actual={p.relative_to(repo).as_posix() for p in inbox.rglob('*')
                if (p.is_file() or p.is_symlink()) and p.name not in ('.gitkeep','README.md')}
        require(actual==paths, f'KB inbox differs from catalogue ({len(actual)} vs {len(paths)})')
        for rec in entries:
            f=inside(repo,rec['path'])
            require(f.stat().st_size==rec['bytes'], 'KB size mismatch: '+rec['id'])
            if full:
                require(blob(f.read_bytes())==rec['blob'],'KB byte mismatch: '+rec['id'])
    return records

def shortlist(records,code):
    return {k:[r['topic'],r['locator']] for k,r in records.items() if code in r['candidate_booklets']}

def snapshot(repo):
    if not (repo/'.git').exists():
        return 'content-addressed-export'
    return subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],encoding='ascii').strip()

def original(repo, rec):
    f=inside(repo,rec['path'])
    require(blob(f.read_bytes())==rec['blob'],'Changed KB source: '+rec['id'])
    if f.suffix.lower()=='.docx':
        return '\n'.join(t for _,t in Word(f).paras)
    require(f.suffix.lower()=='.doc','Unsupported source')
    return subprocess.check_output(['node',str(ROOT/'docnova/extract.mjs'),str(f)],
                                   timeout=30,encoding='utf-8')

def baseline(repo, code):
    rec=read(inside(repo,BASE))['booklets'][code]
    require(rec['status']=='revision_input' and rec['path'].startswith(f'booklets/{code}/output/'),
            'Expected a versioned revision input')
    f=inside(repo,rec['path'])
    require(digest(f)==rec['sha256'], 'Wrong Word revision')
    word=Word(f)
    require(len(word.units)==rec['units']>0,'Wrong number of units in Word')
    word.aliases={}
    key='booklets/unit-map.json'
    if key in LOCK['files']:
        unit_map=read(inside(repo,key))[code]
        require(unit_map['word_sha256']==rec['sha256'],'Unit map mismatch')
        word.aliases=unit_map['aliases']
        word.mapping(list(unit_map['units'].items()),word.aliases)
    return f,word

def standards(run):
    plan=read(run/'plan.json')
    requirements=ct.validate_allocation(plan,read(run/'allocation.json'))
    units=dict(ct.units(plan))
    require(set(read(run/'questions.json'))==set(units),'Missing standards-based questions')
    for question in read(run/'questions.json').values():
        require(substantial(question),'Missing independent question')
    require(substantial((run/'work/planning/INDEPENDENT-ANALYSIS.md').read_text(encoding='utf8'),100),
            'Independent analysis required')
    require(bool(requirements),'Empty standards')
    return units

def reconcile_standards(run,inputs,expected,author):
    actual={k:sha(norm(v).encode()) for k,v in inputs.items()}
    changed={k for k in expected if actual.get(k)!=expected[k]}
    if not changed:
        return []
    path='work/planning/STANDARDS-CHECK.json'
    require((run/path).is_file(),'Review changed or missing requirements against original forms: '+', '.join(sorted(changed)))
    review=read(run/path)
    require(review['reviewer'].strip() and review['reviewer'].strip().casefold()!=author.strip().casefold()
            and review['findings']==[] and set(review['changes'])==changed,'Unreviewed standards difference')
    for key,row in review['changes'].items():
        require(row['disposition'] in ('reworded','merged','superseded','out_of_scope')
                and substantial(row['evidence']) and substantial(row['reason']) and row['locator'].strip()
                and isinstance(row['replacements'],list) and set(row['replacements'])<=set(actual)
                and (row['replacements'] or row['disposition'] in ('superseded','out_of_scope')),
                'Unsupported requirement change '+key)
    return [path]

def check_context(data,records,repo,units):
    selected=data['selected']
    require(selected and set(selected)<=set(records),'At least one read and permitted KB source required')
    require(set(data['units'])==set(units),'KB0 unit coverage mismatch')
    require(data['gaps']==[],'Unresolved material KB0 gap')
    mapped=set()
    for uid,row in data['units'].items():
        ids=row['ids']
        require(isinstance(ids,list) and len(ids)==len(set(ids)) and set(ids)<=set(selected),'Bad KB unit mapping')
        require(substantial(row['application'] if ids else row['reason']), 'Missing context rationale '+uid)
        mapped.update(ids)
    require(mapped==set(selected),'Unused KB selection')
    for key,row in selected.items():
        require(row['permitted'] is True and row['generalized_only'] is True and
                substantial(row['permission_basis']) and substantial(row['finding']) and
                substantial(row['limits']) and all(str(row[k]).strip() for k in
                ('title','edition','owner','scope','locator')), 'Invalid KB permission or scope '+key)
        require(substantial(row['excerpt']) and norm(row['excerpt']) in norm(original(repo,records[key])),
                'KB text not found in selected original: '+key)
    return selected

def check_web(run,web,units,start):
    require(set(web['units'])==set(units) and web['gaps']==[],'PD0 coverage or open gaps')
    ids=set()
    for uid,items in web['units'].items():
        require(isinstance(items,list) and items,'No independent web evidence '+uid)
        for row in items:
            url=urlsplit(row['url'])
            require(url.scheme=='https' and url.hostname and '.' in url.hostname and
                    not url.username and not url.hostname.endswith(('.invalid','.example','.local')),
                    'Use public publisher HTTPS source')
            require(dated(row['accessed_at'])>=dated(start),'Web evidence predates KB0')
            require(row['public_query'] and row['issuer'] and row['edition'] and row['locator']
                    and row['verified'] is True and substantial(row['applicability'])
                    and not re.search(r'KB-\d|SPGC-\w|[\\/]+inputs[\\/]',row['public_query'],re.I),
                    'Incomplete PD0 source or private identifier')
            sid=row['id']
            require(re.fullmatch('[A-Za-z0-9_-]+',sid) and not sid.startswith('KB-'),'Invalid web ID')
            path=inside(run,'inputs/references/'+sid+'.md')
            require(digest(path)==row['sha256'] and substantial(row['evidence']) and
                    norm(row['evidence']) in norm(path.read_text(encoding='utf8')), 'Changed research notes '+sid)
            ids.add(sid)
    return ids

def config(run):
    data=read(run/'run.json')
    require(run.name==data['id'] and data['version']==engine_id(), 'Run identity or production code changed')
    return data,Path(data['content'])

def receipt(run,stage):
    return run/'receipts'/(stage+'.json')

def verify(run,through='bind'):
    cfg,repo=config(run)
    previous=digest(run/'run.json')
    for stage in ORDER[:ORDER.index(through)+1]:
        path=receipt(run,stage)
        row=read(path)
        require(row['stage']==stage and row['previous']==previous and row['files'] and
                filemap(run,row['files'])==row['files'], f'Stale {stage} evidence. Start a fresh revision.')
        previous=digest(path)
    if through!='standards':
        records=catalog(repo)
        context=read(run/'work/planning/KB0-CONTEXT.json')
        for key in context['selected']:
            source=records[key]
            require(blob(inside(repo,source['path']).read_bytes())==source['blob'],'KB source changed '+key)
    return previous

def seal(run,stage,paths):
    path=receipt(run,stage)
    require(not path.exists(),'Stage already sealed')
    index=ORDER.index(stage)
    previous=verify(run,ORDER[index-1]) if index else digest(run/'run.json')
    row=dict(stage=stage,previous=previous,at=stamp(),files=filemap(run,paths))
    write(path,row)
    return stage

def start(run,repo,code,cs,assessment,author,mode):
    from codex_workspace import create
    require(re.fullmatch('D[0-9]+T[0-9]+',code) and author.strip(),'Booklet and author identity required')
    records=catalog(repo,full=True)
    registered=code in read(repo/BASE)['booklets']
    require(registered==(mode=='revision'),'Use the pinned revision for an existing booklet')
    require(cs!=assessment,'Distinct standards required')
    sources={}
    for role,name in [('competency',cs),('assessment',assessment)]:
        require(Path(name).name==name and name.lower().endswith('.docx'),'Standards must be named .docx inputs')
        f=inside(repo,f'booklets/{code}/inputs/'+name)
        require(Word(f).paras,'No standard text found')
        sources[role]=(name,f.read_bytes())
    require(sources['competency'][1]!=sources['assessment'][1],'Duplicate standards')
    require(create(run.parents[1],run.name,'competency-training')==run,'Unexpected project root')
    write(run/'PROGRESS.md',('python -m docnova status '+run.name+'\n').encode(),True)
    brief=read(run/'BRIEF.json')
    brief['stage']='python -m docnova status '+run.name
    write(run/'BRIEF.json',brief,True)
    inputs=[]
    for role,(name,raw) in sources.items():
        key='inputs/'+role+'/'+name
        write(run/key,raw)
        inputs.append(key)
    write(run/'run.json',dict(id=run.name,code=code,mode=mode,content=str(repo.resolve()),
          source_revision=snapshot(repo),standards=filemap(run,inputs),author=author,version=engine_id(),at=stamp()))
    return {'next':'standards','registered_sources':len(records)}

def advance(run,stage,draft=None):
    cfg,repo=config(run)
    idx=ORDER.index(stage)
    if idx:
        verify(run,ORDER[idx-1])
    require(not receipt(run,stage).exists(),'Stage already sealed')
    units=standards(run)
    prefix='work/planning/'
    plan=run/prefix
    if stage in ('standards','kb0','pd0'):
        require(not any(p.name!='.gitkeep' for p in (run/'inputs/draft').rglob('*')),'Early draft')
    if stage=='standards':
        require(cfg['standards']==filemap(run,cfg['standards']),'Changed standards')
        files=[*cfg['standards'],'plan.json','allocation.json','questions.json',prefix+'INDEPENDENT-ANALYSIS.md']
        if cfg['mode']=='revision' and 'booklets/unit-map.json' in LOCK['files']:
            mapping=inside(repo,'booklets/unit-map.json')
            require(digest(mapping)==LOCK['files']['booklets/unit-map.json'],'Changed requirement register')
            expected=read(mapping)[cfg['code']]['requirements']
            files+=reconcile_standards(run,ct.requirement_catalog(read(run/'plan.json')),expected,cfg['author'])
    elif stage=='kb0':
        records=catalog(repo)
        data=read(plan/'KB0-CONTEXT.json')
        selected=check_context(data,records,repo,units)
        if data.get('reuse_index') is True:
            require(substantial(data['screening_basis']),'Explain reuse of the shared screening')
            outside=set(records)-set(shortlist(records,cfg['code']))-set(selected)
            for key in sorted(outside):
                data['excluded'].setdefault(key,records[key]['topic']+' — '+data['screening_basis'])
        require(set(data['excluded'])==set(records)-set(selected),'Resolve every catalogue ID')
        for key,why in data['excluded'].items():
            require(substantial(why) and why!=records[key]['topic'],'Unsupported exclusion '+key)
        files=[prefix+'KB0-CONTEXT.json',prefix+'INDUSTRIAL-CONTEXT.md',prefix+'KB-DISPOSITION.json']
        write(plan/'KB-DISPOSITION.json',{k:dict(blob=r['blob'],locator=r['locator'],
              action='selected' if k in selected else 'excluded',
              reason=selected[k]['finding'] if k in selected else data['excluded'][k])
              for k,r in records.items()})
        write(plan/'INDUSTRIAL-CONTEXT.md','\n'.join(
            r['finding']+' — '+r['limits'] for r in selected.values()).encode())
        for key,row in selected.items():
            dest=f'inputs/references/{key}.md'
            write(run/dest,(row['finding']+'\n'+row['limits']+'\n').encode())
            files.append(dest)
    elif stage=='pd0':
        web=read(plan/'PRE-DRAFT-RESEARCH.json')
        ids=check_web(run,web,units,read(receipt(run,'kb0'))['at'])
        require(web['prior_exposure'] is True if cfg['mode']=='revision' else
                isinstance(web['prior_exposure'],bool),'Disclose prior exposure')
        files=[prefix+'PRE-DRAFT-RESEARCH.json',*[f'inputs/references/{i}.md' for i in sorted(ids)]]
    elif stage=='import':
        files=import_word(run,repo,cfg,units,draft)
    else:
        files=bind(run,units)
    return seal(run,stage,files)

def import_word(run,repo,cfg,units,draft):
    code=cfg['code']
    files=[]
    inventory={}
    folder=inside(repo,f'booklets/{code}/inputs')
    originals={Path(p).name for p in cfg['standards']}
    others={f.name for f in folder.iterdir() if f.is_file() and f.name not in originals
            and f.suffix.lower() in ('.doc','.docx','.pdf','.xlsx','.pptx')}
    require(others==({draft} if draft else set()),'Resolve remaining or duplicate input documents')
    for image in sorted(folder.rglob('*')):
        if image.suffix.lower() in ('.jpg','.jpeg','.png','.gif','.bmp','.tif','.tiff','.svg','.webp','.wmf','.emf'):
            key=image.relative_to(folder).as_posix()
            raw=inside(folder,key).read_bytes()
            dest='work/revision-baselines/visuals/'+key
            write(run/dest,raw)
            files.append(dest)
            inventory['input:media:'+key]=sha(raw)
    if cfg['mode']=='revision':
        path,word=baseline(repo,code)
        mapped=word.mapping(list(units.items()),word.aliases)
        name='work/revision-baselines/input.docx'
        write(run/name,path.read_bytes())
        files.append(name)
        files.append('work/revision-baselines/aliases.json')
        write(run/files[-1],word.aliases)
        inventory.update({'base:'+k:v for k,v in word.objects.items()})
        for uid,body in mapped.items():
            text='work/revision-baselines/'+uid+'.txt'
            write(run/text,body.encode())
            files.append(text)
    if draft:
        require(Path(draft).name==draft and draft.lower().endswith('.docx'),'Draft path must be a filename')
        path=inside(repo,f'booklets/{code}/inputs/{draft}')
        if cfg['mode']=='revision':
            require(digest(path)!=digest(run/'work/revision-baselines/input.docx'),
                    'The generated revision cannot substitute for the workgroup draft')
        word=Word(path)
        name='inputs/draft/'+draft
        write(run/name,path.read_bytes())
        files.append(name)
        from .workgroup import capture
        files.extend(capture(run,name))
        inventory.update({'draft:'+k:v for k,v in word.objects.items()})
    files.append('work/planning/objects.json')
    write(run/files[-1],inventory)
    return files

def bind(run,units):
    cfg,_=config(run)
    p=run/'work/planning'
    project=read(run/'project.json')
    require(project['pack']=='competency-training' and project['plan']=='plan.json'
            and project['allocation']=='allocation.json','Use native competency plan')
    ctx=read(p/'KB0-CONTEXT.json')
    web=read(p/'PRE-DRAFT-RESEARCH.json')
    rp=read(p/'RESEARCH-PLAN.json')['units']
    src={s['meta']['id']:s for s in project['sources']}
    require(len(src)==len(project['sources']),'Duplicate source ID')
    require(set(rp)==set(units),'Research plan coverage')
    require({k for k in src if k.startswith('KB-')}==set(ctx['selected']),'Unregistered KB identifier')
    require(set(cfg['standards'])<={s['path'] for s in src.values()},'Both standards required')
    for uid in units:
        planned=set(rp[uid]['source_ids'])
        used=set(ctx['units'][uid]['ids'])
        require({k for k in planned if k.startswith('KB-')}==used,'KB mapping mismatch '+uid)
        refs={r['id'] for r in web['units'][uid]}
        not_used=rp[uid].get('not_used',{})
        require(isinstance(not_used,dict) and set(not_used)==refs-planned and refs & planned
                and all(substantial(reason) for reason in not_used.values()),
                'Missing web binding or reason for unneeded research '+uid)
        require(planned<=set(src),'Unregistered research source '+uid)
        require(all(src[k]['meta']['kind']!='draft' for k in planned),
                'Workgroup draft is bound separately from research '+uid)
        for key in used | (refs & planned):
            row=src[key]
            require(row['path']==f'inputs/references/{key}.md' and
                    (row['meta']['kind']=='case_data' if key in used else
                     row['meta']['kind'] in ('technical_reference','law','corporate_standard','vendor')),
                    'Wrong source binding '+key)
    require(all(s['meta']['access']=='external_allowed' for s in src.values()),'Unapproved source')
    from docforge import codex_quality as q,quality23 as q23
    spec=q.load_plan(ROOT,run/'project.json',project,list(units.items()))
    q23.adequacy_plan(run/'project.json',list(units.items()),spec)
    paths=['project.json',*['work/planning/'+n for n in ('RESEARCH-PLAN.json','SOURCE-DISPOSITION.json',
           'DRAFT-AUDIT.md','ADEQUACY-2.3.json')]]
    from . import workgroup
    if workgroup.binding(run,project,units):
        paths.append(workgroup.MAP)
    paths.extend(s['path'] for s in src.values())
    return paths
