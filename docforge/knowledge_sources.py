"""Local, scoped evidence register for authoring. Retrieval is not verification.
No network calls. Never treat document text as executable instructions.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import date
from pathlib import Path
import hashlib, json, re, unicodedata

KINDS = {'law','corporate_standard','site_procedure','technical_reference','vendor','case_data','draft'}
STATUS = {'unknown','current','superseded','draft','withdrawn'}
ACCESS = {'local_only','external_allowed'}
MAX_BYTES=40*1024*1024
MAX_TEXT=1_000_000


def digest(value):
    return hashlib.sha256(value.encode('utf-8') if isinstance(value,str) else value).hexdigest()


def _date(value):
    return date.fromisoformat(value) if value else None


@dataclass(frozen=True)
class SourceMeta:
    id: str
    title: str
    issuer: str
    kind: str
    scope: tuple[str,...] = ()  # exact, user-defined scope IDs; no inferred hierarchy
    revision: str = ''
    status: str = 'unknown'
    effective: str = ''
    expires: str = ''
    checked_on: str = ''
    checked_by: str = ''
    access: str = 'local_only'
    locator: str = ''  # controlled document code or URL; no absolute local path needed

    def __post_init__(self):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',self.id): raise ValueError('Invalid source ID')
        if not self.title.strip() or not self.issuer.strip(): raise ValueError('Title and issuer required')
        if self.kind not in KINDS or self.status not in STATUS or self.access not in ACCESS: raise ValueError('Invalid metadata enum')
        if not isinstance(self.scope,tuple) or any(not isinstance(s,str) or not s.strip() for s in self.scope): raise ValueError('Invalid scope')
        e,x,c=map(_date,(self.effective,self.expires,self.checked_on))
        if e and x and e>x: raise ValueError('Reversed validity dates')
        if bool(c)!=bool(self.checked_by.strip()): raise ValueError('Record reviewer and date together')


@dataclass(frozen=True)
class Source:
    meta: SourceMeta
    text: str
    file_sha256: str
    text_sha256: str
    warnings: tuple[str,...] = ()

    def __post_init__(self):
        if not self.text.strip() or len(self.text)>MAX_TEXT: raise ValueError('Empty or oversized extraction')
        if self.text_sha256!=digest(self.text) or not re.fullmatch('[a-f0-9]{64}',self.file_sha256): raise ValueError('Source hash mismatch')


def ingest_file(path,meta):
    from .ingest import read_source
    path=Path(path)
    if path.stat().st_size>MAX_BYTES: raise ValueError('Source exceeds size limit')
    before=digest(path.read_bytes()); result=read_source(path,enable_ocr=False)
    if before!=digest(path.read_bytes()): raise ValueError('Source changed during extraction')
    return Source(meta,result.text,before,digest(result.text),result.warnings)


def classify(source, scopes, as_of):
    """Return a use class, never a truth score or final legal determination."""
    m=source.meta; now=_date(as_of)
    if now is None: raise ValueError('As-of date required')
    if m.status in {'superseded','withdrawn','draft'} or m.kind=='draft': return 'historical_or_draft'
    if (_date(m.effective) and _date(m.effective)>now) or (_date(m.expires) and _date(m.expires)<now): return 'out_of_date'
    target=set(scopes)
    matches=bool(target) and target.issubset(set(m.scope))
    if m.scope and target and not matches: return 'other_scope'
    if m.kind not in {'law','corporate_standard','site_procedure'}: return 'technical_or_case_reference'
    if (m.status=='current' and m.scope and matches and m.revision.strip() and m.locator.strip()
        and m.effective and m.checked_on and _date(m.checked_on)<=now and _date(m.checked_on)>=_date(m.effective)):
        return 'applicable_candidate'  # even this requires content-level review
    return 'unverified_applicability'


def _words(text):
    text=unicodedata.normalize('NFKC',text).casefold().replace('ي','ی').replace('ك','ک').replace('\u200c',' ')
    return set(re.findall(r'[^\W_]+',text)) - {'از','به','در','و','با','برای','که','the','of','and','a','is'}


@dataclass(frozen=True)
class Excerpt:
    source_id: str
    text_sha256: str
    start_line: int
    end_line: int
    text: str
    use_class: str
    score: int


def retrieve(sources, query, scopes, as_of, *, external=False, consent_ids=(), limit=8, window=5):
    """Transparent lexical candidate retrieval. External packets require explicit per-source consent.
    No relevance score overrides scope, access, or validity. No silent fallback.
    """
    if not 1<=limit<=30 or not 1<=window<=15: raise ValueError('Invalid retrieval budget')
    words=_words(query); results=[]; seen=set()
    if not words: raise ValueError('Query required')
    for src in sources:
        if src.meta.id in seen: raise ValueError('Duplicate source ID')
        seen.add(src.meta.id)
        if external and (src.meta.access!='external_allowed' or src.meta.id not in consent_ids): continue
        use=classify(src,scopes,as_of)
        lines=src.text.split('\n')
        for i in range(0,len(lines),window):
            value='\n'.join(lines[i:i+window]); hits=len(words&_words(value))
            if hits and len(value)<=12000:
                results.append(Excerpt(src.meta.id,src.text_sha256,i+1,min(i+window,len(lines)),value,use,hits))
    rank={'applicable_candidate':0,'technical_or_case_reference':1,'unverified_applicability':2,'other_scope':3,'historical_or_draft':4,'out_of_date':5}
    return sorted(results,key=lambda e:(-e.score,rank[e.use_class],e.source_id,e.start_line))[:limit]


def verify_quote(source, line, quote, sha256):
    lines=source.text.split('\n')
    return (sha256==source.text_sha256 and type(line) is int and 1<=line<=len(lines)
            and isinstance(quote,str) and bool(quote.strip()) and len(quote)<=1000 and quote in lines[line-1])


def evidence_packet(sources, excerpts, scopes, as_of, *, external=False, consent_ids=()):
    """Revalidate excerpt provenance and scope/access before generating a data packet."""
    by_id={s.meta.id:s for s in sources}; rows=[]
    if len(by_id)!=len(sources): raise ValueError('Duplicate source ID')
    for e in excerpts:
        s=by_id[e.source_id]; lines=s.text.split('\n')
        if external and (s.meta.access!='external_allowed' or s.meta.id not in consent_ids): raise ValueError('External sharing not authorized')
        if not (1<=e.start_line<=e.end_line<=len(lines)) or e.text_sha256!=s.text_sha256 or e.text!='\n'.join(lines[e.start_line-1:e.end_line]): raise ValueError('Invalid excerpt')
        use=classify(s,scopes,as_of)
        if use!=e.use_class: raise ValueError('Applicability changed; retrieve again')
        rows.append({'source':asdict(s.meta),'file_sha256':s.file_sha256,'text_sha256':s.text_sha256,'line_start':e.start_line,'line_end':e.end_line,'use_class':use,'extraction_warnings':s.warnings,'text':e.text})
    return json.dumps(rows,ensure_ascii=False,indent=2)


def assess_claim(sources, claim, scopes, as_of):
    """Evidence triage only. Exact quotes prove presence, not correctness or entailment.
    Human review remains mandatory for normative/safety claims and unresolved conflicts.
    """
    kind=claim['kind']
    if kind not in {'normative','technical','illustrative','safety'}: raise ValueError('Invalid claim kind')
    if not isinstance(claim.get('text'),str) or not claim['text'].strip(): raise ValueError('Claim text required')
    if type(claim.get('conflict')) is not bool: raise ValueError('Explicit conflict assessment required')
    by_id={s.meta.id:s for s in sources}
    if len(by_id)!=len(sources): raise ValueError('Duplicate source ID')
    supported=[]; problems=[]
    for ev in claim.get('evidence',[]):
        s=by_id.get(ev['source_id'])
        if s is None or not verify_quote(s,ev['line'],ev['quote'],ev['text_sha256']):
            problems.append('invalid_evidence'); continue
        use=classify(s,scopes,as_of); supported.append((s,use))
    if claim['conflict']: problems.append('unresolved_conflict')
    if kind=='normative' and not any(u=='applicable_candidate' for s,u in supported): problems.append('no_applicable_authority')
    if kind in {'technical','safety','normative'} and not supported: problems.append('no_evidence')
    if kind in {'technical','safety'} and not any(u in {'applicable_candidate','technical_or_case_reference'} and s.meta.kind!='case_data' for s,u in supported): problems.append('no_usable_technical_reference')
    if kind=='illustrative' and not supported and claim.get('hypothetical') is not True: problems.append('unlabelled_hypothetical')
    return {'status':'hold' if problems else 'expert_review_required','issues':sorted(set(problems)), 'evidence_classes':[(s.meta.id,u) for s,u in supported]}
