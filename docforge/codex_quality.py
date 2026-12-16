"""Codex-first production quality gates. No model or network calls.
Checks evidence presence, bindings and measurable adequacy; semantic truth remains a review task.
"""
from __future__ import annotations
import json, re
from pathlib import Path
from collections import Counter
from . import knowledge_sources as ks, unit_workflow as wf
from .competency import LABELS
VERSION = 'codex-quality-2.3.0'
ROLES = ('competency','assessment','draft','references','other')
SUPPORTED = {'.md','.txt','.docx','.pdf','.xlsx','.xls','.csv','.json','.pptx','.html','.htm','.rtf','.odt','.tsv'}


def files_under(folder):
    if not folder.exists(): return []
    if folder.is_symlink(): raise ValueError(f'Symlinked source directory: {folder}')
    results=[]
    for p in sorted(folder.rglob('*')):
        if p.is_symlink(): raise ValueError(f'Symlinked source path: {p}')
        if p.is_file() and p.name not in {'.gitkeep','.DS_Store','Thumbs.db'} and not (p==folder/'README.md' and folder.name=='knowledge-base') and not p.name.startswith('~$'):
            results.append(p)
    return results


def inventory(workspace, project):
    """Names only; no contents, no hash and no authorization inferred."""
    workspace=Path(workspace).resolve(); project=Path(project).resolve()
    rows=[]
    for role in ROLES:
        for p in files_under(project/'inputs'/role): rows.append({'origin':'project','path':p.relative_to(project).as_posix(),'role':role,'supported_hint':p.suffix.lower() in SUPPORTED})
    # Isolated production uses a separately locked catalogue and approved project extracts.
    if (project/'run.json').is_file():
        return rows
    for p in files_under(workspace/'knowledge-base'):
        rows.append({'origin':'knowledge-base','path':p.relative_to(workspace).as_posix(),'role':'references','supported_hint':p.suffix.lower() in SUPPORTED})
    return rows


def read_json(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def gate_enabled(project, cfg, workspace):
    # A real Codex workspace job cannot disable the stricter gate through its config.
    return cfg.get('pack')=='competency-training' and (Path(project).resolve().parent.is_relative_to(Path(workspace).resolve()/'projects') or cfg.get('codex_quality') is True)


def load_plan(workspace, project, cfg, units):
    """Before content extraction: reconcile all files, consent and source selections.
    Only selected, explicitly authorized sources may be hashed/read by the harness.
    """
    project=Path(project).resolve(); folder=project.parent; workspace=Path(workspace).resolve()
    expected={(r['origin'],r['path']):r for r in inventory(workspace,folder)}
    manifest=read_json(folder/'work/planning/SOURCE-DISPOSITION.json')
    if manifest.get('schema')!=1 or not isinstance(manifest.get('files'),list): raise ValueError('SOURCE-DISPOSITION.json schema 1 required')
    rows={}; registered={s['meta']['id']:s for s in cfg['sources']}; selected={}; kb_ids=set(); role_ids={r:set() for r in ROLES}
    if len(registered)!=len(cfg['sources']): raise ValueError('Duplicate source ID')
    for r in manifest['files']:
        key=(r.get('origin'),r.get('path'))
        if key in rows or key not in expected: raise ValueError(f'Unknown or repeated inventory path: {key}')
        rows[key]=r
        decision=r.get('decision'); reason=r.get('reason')
        if decision not in {'use','exclude','restricted'} or not isinstance(reason,str) or not reason.strip(): raise ValueError(f'Unresolved source disposition: {key}')
        if decision!='use': continue
        sid=r.get('source_id'); s=registered.get(sid)
        if not s or r.get('codex_processing_authorized') is not True or not str(r.get('authorization_basis','')).strip() or s['meta'].get('access')!='external_allowed': raise ValueError(f'Explicit source permission required: {key}')
        rel=s['path']; target=(folder/rel).resolve()
        if Path(rel).is_absolute() or not target.is_relative_to(folder/'inputs') or not target.is_file() or (folder/rel).is_symlink(): raise ValueError(f'Invalid project source path: {sid}')
        if key[0]=='project':
            if key[1]!=rel: raise ValueError(f'Project inventory path mismatch: {sid}')
            role=expected[key]['role']; role_ids[role].add(sid)
            if sid in selected: raise ValueError(f'Repeated source registration: {sid}')
            selected[sid]=r
        else:
            if not target.is_relative_to(folder/'inputs/references'): raise ValueError('KB copy must be in inputs/references')
            # Both original and copy are explicitly authorized in the disposition table.
            # Actual bytes checked after matching both rows below.
            if sid in kb_ids: raise ValueError('Duplicate KB source mapping')
            kb_ids.add(sid)
    if set(rows)!=set(expected): raise ValueError('Source inventory incomplete (including knowledge-base): '+str(sorted(set(expected)-set(rows))))
    if set(selected)!=set(registered): raise ValueError('Every configured source must have a selected, authorized project inventory row')
    if not role_ids['competency'] or not role_ids['assessment']: raise ValueError('Actual competency and assessment standards must be authorized and registered')
    if any(registered[s]['meta']['kind']!='draft' for s in role_ids['draft']): raise ValueError('Draft sources must have kind=draft')
    if any(registered[s]['meta']['kind']=='draft' for s in role_ids['references']): raise ValueError('Technical references cannot be registered as drafts')
    for (origin,path),r in rows.items():
        if origin=='knowledge-base' and r['decision']=='use':
            sid=r['source_id']; ref=folder/registered[sid]['path']
            if sid not in selected: raise ValueError('KB source copy must also be authorized in project inventory')
            if (workspace/path).stat().st_size>ks.MAX_BYTES or ref.stat().st_size>ks.MAX_BYTES: raise ValueError(f'KB file exceeds extraction limit: {path}')
            if ks.digest((workspace/path).read_bytes())!=ks.digest(ref.read_bytes()): raise ValueError(f'KB copy changed: {path}')
    rp=read_json(folder/'work/planning/RESEARCH-PLAN.json')
    if rp.get('schema')!=1 or not isinstance(rp.get('units'),dict) or set(rp['units'])!=set(dict(units)): raise ValueError('Research plan must cover every unit')
    # Independent extraction artifact is required; chronology is checked by workflow, not claimed by code.
    analysis=folder/'work/planning/INDEPENDENT-ANALYSIS.md'
    if not analysis.is_file() or len(analysis.read_text(encoding='utf-8-sig').strip())<100: raise ValueError('Independent standards analysis is missing')
    draft_audit=folder/'work/planning/DRAFT-AUDIT.md'
    if not draft_audit.is_file() or len(draft_audit.read_text(encoding='utf-8-sig').strip())<80: raise ValueError('Draft audit (or documented absence) is missing')
    all_used=set()
    for uid,u in rp['units'].items():
        ids=u.get('source_ids'); queries=u.get('queries'); topics=u.get('topics'); visual=u.get('visual'); formula=u.get('formula'); budget=u.get('theory_word_target')
        if not isinstance(ids,list) or not ids or len(ids)!=len(set(ids)) or not set(ids)<=set(registered): raise ValueError(f'Invalid unit source selection: {uid}')
        if not any(s in role_ids['references'] and registered[s]['meta']['kind'] in {'law','corporate_standard','site_procedure','technical_reference','vendor'} for s in ids): raise ValueError(f'Independent technical reference missing (draft/competency not sufficient): {uid}')
        if not isinstance(queries,list) or not 1<=len(queries)<=6 or any(not isinstance(q,str) or not q.strip() for q in queries): raise ValueError(f'Research queries missing: {uid}')
        if not isinstance(topics,list) or len(topics)<3 or len(topics)!=len(set(topics)) or any(not isinstance(t,str) or not t.strip() for t in topics): raise ValueError(f'At least three distinct depth topics needed: {uid}')
        if type(budget) is not int or not 400<=budget<=5000: raise ValueError(f'Theory word target 400–5000 required: {uid}')
        for key,x in [('visual',visual),('formula',formula)]:
            if not isinstance(x,dict) or type(x.get('required')) is not bool or not str(x.get('reason','')).strip(): raise ValueError(f'Explicit {key} need assessment: {uid}')
        all_used.update(ids)
    if not kb_ids<=all_used: raise ValueError('Selected KB source not allocated to any unit: '+str(sorted(kb_ids-all_used)))
    return {'version':VERSION,'manifest':manifest,'research':rp,'kb_ids':sorted(kb_ids),'technical_ids':sorted(i for i in role_ids['references'] if registered[i]['meta']['kind']!='case_data'),'analysis_hash':ks.digest(analysis.read_bytes()),'draft_audit_hash':ks.digest(draft_audit.read_bytes())}


def packet(job, uid):
    u=job.quality['research']['units'][uid]; sources={s.meta.id:s for s in job.sources}; excerpts=[]; seen=set()
    for sid in u['source_ids']:
        s=sources[sid]; matches=[]
        for q in u['queries']:
            matches.extend(ks.retrieve([s],q,job.scopes,job.as_of,external=True,consent_ids=[sid],limit=3))
        matches.sort(key=lambda e:-e.score)
        if not matches: raise ValueError(f'No relevant excerpt retrieved for {uid}/{sid}; revise queries or source selection, do not fall back to draft')
        for e in matches:
            key=(e.source_id,e.start_line,e.end_line)
            if key not in seen: excerpts.append(e); seen.add(key)
            if sum(x.source_id==sid for x in excerpts)>=4: break
    from docnova import workgroup
    research=ks.evidence_packet(job.sources,excerpts,job.scopes,job.as_of,external=True,consent_ids=u['source_ids'])
    first=workgroup.packet(job,uid)
    return json.dumps(first+json.loads(research),ensure_ascii=False,indent=2) if first else research


def word_count(text):
    return len(re.findall(r'[\w]+(?:\u200c[\w]+)*',text,re.UNICODE))


def sections(text):
    parts={}; current=None
    for line in text.splitlines():
        label=line.strip().strip('*')
        if label in LABELS and line.strip()==f'**{label}**': current=label; parts[current]=[]
        elif current: parts[current].append(line)
    return {k:'\n'.join(v) for k,v in parts.items()}

# Deliberately conservative flags: phrases in theoretical text, not exercises.
IMPERATIVE=re.compile(r'(?<![\w\u200c])(?:کنید|نکنید|بکنید|بنویسید|ننویسید|بگیرید|نگیرید|بگذارید|نگذارید|بسنجید|ببینید|بردارید|نپذیرید|بپذیرید|بپرسید|بخوانید|بدهید|ندهید|بکشید|بزنید|نزنید|بشناسید|بیابید|بخواهید|نخواهید|بمانید|نمانید|بروید|برگردید|بفهمید|نگه\s+دارید)(?![\w\u200c])')


def unit_issues(text, spec):
    parts=sections(text); issues=[]
    if set(parts)!=set(LABELS): return ['Quality gate: missing section']
    theory='\n'.join(l for l in parts[LABELS[0]].splitlines() if not l.lstrip().startswith(('|','![','جدول {#','شکل {#','```','$$')))
    # Practical minimum is a signal, not proof of depth. No length padding allowed.
    min_theory=max(350,round(.8*spec['theory_word_target']))
    for key,min_words,body in [(LABELS[0],min_theory,theory),(LABELS[1],80,parts[LABELS[1]]),(LABELS[2],60,parts[LABELS[2]]),(LABELS[3],40,parts[LABELS[3]])]:
        n=word_count(body)
        if n<min_words: issues.append(f'Quality gate: {key} has {n} words, below planning floor {min_words}; add substantive teaching, not filler')
    # Quoted operational instructions and explicit safety warning paragraphs can contain direct wording.
    for name,body in [('theoretical prose',theory),('worked example',parts[LABELS[1]])]:
        for line in body.splitlines():
            if line.lstrip().startswith(('>','**هشدار ایمنی**','هشدار ایمنی:')): continue
            m=IMPERATIVE.search(line)
            if m: issues.append(f'Editorial gate: second-person imperative in {name} ({m.group(0)}); rewrite in explanatory Persian or isolate necessary safety warning')
    if spec['visual']['required'] and not (re.search(r'!\[[^\]]*\]\([^\n)]+\)|^```(?:mermaid|diagram)',text,re.M) or (spec['visual'].get('allow_placeholder') is True and re.search(r'^>\s*جایگاه تصویر\s+\[[A-Za-z0-9-]+\]:\s*\S',text,re.M))): issues.append('Planned visual missing; create a meaningful figure or diagram with caption and source')
    if spec['formula']['required'] and not re.search(r'\$[^$\n]+\$|\$\$[\s\S]+?\$\$',text): issues.append('Planned mathematical expression missing')
    if len(re.findall(r'در این مثال آموزشی',text))>1: issues.append('Repetitive formulaic example opening')
    return issues


DIMENSIONS=('technical_depth','worked_example','guided_exercise','independent_exercise','industrial_relevance','technical_sources','editorial_register','visual_fit','coverage_performance')


def review_issues(job,uid,draft,report):
    spec=job.quality['research']['units'][uid]; lines=draft.split('\n'); errors=[]
    def fail(msg): errors.append({'severity':'major','message':msg})
    def passage(row):
        n=row.get('draft_line'); q=row.get('draft_quote')
        return type(n) is int and 1<=n<=len(lines) and isinstance(q,str) and len(q.strip())>=12 and q in lines[n-1]
    actual={s.meta.id:s for s in job.sources}; packets=json.loads(packet(job,uid)); used=set(); usable=set()
    for ev in report.get('source_use',[]):
        sid=ev.get('source_id'); s=actual.get(sid); line=ev.get('line')
        if not s or sid not in spec['source_ids'] or not passage(ev) or not ks.verify_quote(s,line,ev.get('quote'),ev.get('text_sha256')) or not any(p['source']['id']==sid and p['line_start']<=line<=p['line_end'] for p in packets) or not str(ev.get('contribution','')).strip():
            fail('Source-use evidence invalid or not in retrieved packet'); continue
        used.add(sid)
        if sid in job.quality['technical_ids'] and s.meta.kind in {'law','corporate_standard','site_procedure','technical_reference','vendor'} and ks.classify(s,job.scopes,job.as_of) in {'applicable_candidate','technical_or_case_reference'}: usable.add(sid)
    if not usable: fail('No usable independent technical source linked to actual authored passage')
    for sid in set(spec['source_ids'])-used: fail('Planned source not used with traceable contribution: '+sid+'; revise content or document and rebind research plan')
    topics=report.get('depth_topics',[]); reviewed={}
    for r in topics:
        k=r.get('topic')
        if k in reviewed or k not in spec['topics'] or r.get('adequate') is not True or not passage(r) or len(str(r.get('reason','')).strip())<25: fail('Depth topic not demonstrated: '+str(k))
        reviewed[k]=r
    if set(reviewed)!=set(spec['topics']): fail('Missing review of planned depth topics')
    dims=report.get('quality_dimensions',{} )
    for k in DIMENSIONS:
        r=dims.get(k,{}) if isinstance(dims,dict) else {}
        if r.get('adequate') is not True or not passage(r) or len(str(r.get('reason','')).strip())<25: fail('Quality dimension not demonstrated: '+k)
    if not any(c.get('kind') in {'technical','normative','safety'} and c.get('evidence') for c in report.get('claims',[])): fail('No technical claim-level evidence; factual training unit requires explicit checked claims')
    from docnova import workgroup
    return errors+workgroup.review_issues(job,uid,draft,report)


def prompt_rules(spec):
    return '\n--- الزامات سخت‌گیرانه نسخه ۲.۲ ---\n'+json.dumps(spec,ensure_ascii=False,indent=2)+'''\nپس از تحلیل مستقل، در صورت وجود پیش‌نویس کارگروه، تألیف را از آن آغاز کن. راستی‌آزمایی مطلب صحیح به افزودن متن تازه نیاز ندارد. نثر نظری تشریحی و سوم‌شخص باشد؛ از خطاب مستقیم و فعل امر در متن نظری پرهیز شود. تمرین یا هشدار واقعی ایمنی استثناست. مثال حل‌شده شامل زمینه، ورودی، استدلال، نتیجه و تفسیر است. تمرین هدایت‌شده شامل داده و گام‌های راهنمایی است، نه تکرار مثال؛ تمرین مستقل دارای داده، خروجی مورد انتظار و معیار خودکنترلی باشد. استناد علمی را به همان مطلب مرتبط متصل کن. یافتهٔ نامرتبط را برای افزایش حجم وارد متن نکن. عناصر بصری و فرمول‌های برنامه‌ریزی‌شده تولید و به متن متصل شوند. حد واژه صرفاً آستانه تشخیص کم‌عمقی است؛ متن را با مطلب تکراری پر نکنید.\n'''


def reviewer_rules(spec):
    return prompt_rules(spec)+'''\nدر JSON بازبینی علاوه بر فیلدهای قبلی، source_use (آرایه با source_id,line,quote,text_sha256,draft_line,draft_quote,contribution)، depth_topics (برای هر topic برنامه: topic,adequate,draft_line,draft_quote,reason)، quality_dimensions (شیء با کلیدهای '''+', '.join(DIMENSIONS)+'''؛ برای هر کلید adequate,draft_line,draft_quote,reason) را اضافه کنید. reason باید استدلال مشخص و قابل ارزیابی باشد. یک نقل قول تنها پوشش واقعی را ثابت نمی‌کند؛ همه یافته‌های کم‌عمقی، تمرین بی‌داده، مثال سطحی، منبع نامربوط و لحن دستوری را صریحاً در findings ثبت کنید. اگر معیار برآورده نیست adequate=false. گزارش صوری ممنوع.\n'''
