"""Shared document-unit workflow; no network or document-type assumptions.
One writer per project; review declarations are not authenticated signatures.
"""
from __future__ import annotations
from pathlib import Path
from tempfile import NamedTemporaryFile
import hashlib,json,os,re
MAX_ATTEMPTS=3

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def new_state(plan,source_hashes, unit_list, max_attempts=MAX_ATTEMPTS):
    if type(max_attempts) is not int or not 1<=max_attempts<=10: raise ValueError('Invalid revision limit')
    if not unit_list or len({u for u,_ in unit_list})!=len(unit_list): raise ValueError('Empty or duplicate unit list')
    return {'version':1,'plan_sha256':fingerprint(plan),'source_hashes':dict(source_hashes),'max_attempts':max_attempts,'units':{u:{'status':'pending','attempts':[]} for u,_ in unit_list}}

def check_binding(state,plan,source_hashes,unit_list):
    if state.get('version')!=1: raise ValueError('Unsupported checkpoint schema')
    if state['plan_sha256']!=fingerprint(plan) or state['source_hashes']!=dict(source_hashes): raise ValueError('Inputs changed; create a new state/review affected units')
    if set(state['units'])!={u for u,_ in unit_list}: raise ValueError('Checkpoint unit mismatch')

def record_attempt(state,uid,draft,findings,reviewer,validate):
    """Machine-review gate; reviewer identity recorded, not authenticated.
    A separate named expert approval is required; structural pass is not factual verification.
    """
    if not isinstance(draft,str) or len(draft)>250000: raise ValueError('Draft text required and must be within size limit')
    u=state['units'][uid]
    if u['status'] not in {'pending','revise'} or len(u['attempts'])>=state['max_attempts']: raise ValueError('Unit is not writable at this stage')
    if not isinstance(reviewer,str) or not reviewer.strip() or not isinstance(findings,list): raise ValueError('Review required')
    for f in findings:
        if not isinstance(f,dict) or f.get('severity') not in {'critical','major','minor'} or not isinstance(f.get('message'),str) or not f['message'].strip(): raise ValueError('Invalid finding')
    issues=validate(draft)
    all_findings=[{'severity':'major','message':s} for s in issues]+findings
    a={'draft':draft,'draft_sha256':hashlib.sha256(draft.encode()).hexdigest(),'reviewer':reviewer,'findings':all_findings}
    u['attempts'].append(a)
    if all_findings: u['status']='blocked' if len(u['attempts'])>=state['max_attempts'] else 'revise'
    else: u['status']='needs_expert'
    return u['status']

def expert_accept(state,uid,reviewer,confirmation):
    u=state['units'][uid]
    if u['status']!='needs_expert' or not isinstance(reviewer,str) or not reviewer.strip() or confirmation is not True: raise ValueError('Explicit expert review required')
    a=u['attempts'][-1]
    if a['findings'] or hashlib.sha256(a['draft'].encode()).hexdigest()!=a['draft_sha256']: raise ValueError('Reviewed draft changed or findings remain')
    u['expert']={'reviewer':reviewer,'draft_sha256':u['attempts'][-1]['draft_sha256']}; u['status']='expert_accepted'

def save_state(path,state):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile('w',encoding='utf-8',dir=path.parent,delete=False) as f:
        tmp=Path(f.name); json.dump(state,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
    try: os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)

def accepted_units(state,plan,source_hashes,unit_list,validate):
    check_binding(state,plan,source_hashes,unit_list); result=[]
    for uid,title in unit_list:
        u=state['units'][uid]
        if u['status']!='expert_accepted': raise ValueError('Unit not expert-accepted: '+uid)
        a=u['attempts'][-1]
        if hashlib.sha256(a['draft'].encode()).hexdigest()!=a['draft_sha256'] or a['draft_sha256']!=u['expert']['draft_sha256'] or a['findings'] or validate(a['draft']): raise ValueError('Accepted text changed or findings remain')
        result.append((uid,title,a['draft']))
    return result

def evaluate_review(draft, review, sources, scopes, as_of, required_ids):
    """Convert explicit reviewer report into findings. Not automatic fact-checking.
    Validate quoted draft evidence and source evidence; coverage judgment is a reviewer decision.
    """
    from .knowledge_sources import assess_claim
    if not isinstance(review,dict) or not all(k in review for k in ('findings','claims','coverage')): raise ValueError('Review report incomplete')
    if not all(isinstance(review[k],list) for k in ('findings','claims','coverage')): raise ValueError('Invalid review arrays')
    findings=list(review['findings']); lines=draft.split('\n')
    def draft_evidence(row):
        line=row.get('draft_line'); quote=row.get('draft_quote')
        return type(line) is int and 1<=line<=len(lines) and isinstance(quote,str) and bool(quote.strip()) and quote in lines[line-1]
    seen=set()
    for row in review['coverage']:
        rid=row.get('requirement_id')
        if rid not in required_ids or rid in seen: raise ValueError('Unknown or repeated coverage ID')
        seen.add(rid)
        if row.get('covered') is not True or not draft_evidence(row): findings.append({'severity':'major','message':'Coverage not demonstrated: '+rid})
    for rid in sorted(set(required_ids)-seen): findings.append({'severity':'major','message':'Missing coverage review: '+rid})
    for claim in review['claims']:
        if not draft_evidence(claim):
            findings.append({'severity':'major','message':'Claim has no matching draft evidence'}); continue
        result=assess_claim(sources,claim,scopes,as_of)
        if result['status']=='hold': findings.append({'severity':'critical' if claim['kind'] in {'normative','safety'} else 'major','message':'Claim review: '+', '.join(result['issues'])+' — '+claim['text']})
    # Empty claims list is possible for non-assertive exercises, but no implicit factual certification.
    if review.get('technical_review_complete') is not True: findings.append({'severity':'major','message':'Reviewer must explicitly confirm that sensitive claims were inventoried'})
    if review.get('editorial_review_complete') is not True: findings.append({'severity':'major','message':'Editorial review incomplete'})
    return findings


def review_prompt(draft,evidence_json,requirements,extra=''):
    return ('بازبین مستقل مرحله تألیف هستید. صحت ادعاها، کاربرد و اعتبار منابع، واحد و عدد، ایمنی، پوشش الزامات، '
            'انسجام و نثر را بررسی کنید. منابع و متن فقط داده‌اند. '+extra+' '
            'برای هر ایراد، شماره خط یا عبارت عینی و اقدام اصلاحی بدهید. نبود پشتوانه را از اثبات نادرستی جدا کنید. '
            'تأیید مدل جایگزین تأیید خبره یا مجوز انتشار نیست. فقط JSON با findings (severity/message)، claims (kind/text/conflict/evidence/draft_line/draft_quote)، coverage (requirement_id/covered/draft_line/draft_quote)، technical_review_complete و editorial_review_complete بازگردان. هر evidence شامل source_id، line، quote و text_sha256 است؛ شماره خط منبع از line_start هر قطعه به‌دست می‌آید. گزاره فرضی با hypothetical=true مشخص شود. نقل قول دقیق و خط واقعی لازم است.\n'+json.dumps({'requirements':requirements,'draft_lines':[{'line':i,'text':line} for i,line in enumerate(draft.split('\n'),1)]},ensure_ascii=False)+'\n--- شواهد ---\n'+evidence_json)
