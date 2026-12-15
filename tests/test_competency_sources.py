import unittest, tempfile, json
from dataclasses import replace
from pathlib import Path
from docforge import knowledge_sources as ks, competency as ct

TODAY='2026-12-03'
TEXT='کنترل کالیبراسیون تجهیز\nتناوب فرضی کنترل: ماهانه\nثبت داده خام'

def source(id='A',scope=('SPGC:R5',),**kwargs):
    m=ks.SourceMeta(id,'نمونه آموزشی','واحد فرضی','site_procedure',scope,revision='2',status='current',effective='2025-01-01',checked_on='2026-11-30',checked_by='reviewer',locator='TEST-01',**kwargs)
    return ks.Source(m,TEXT,ks.digest(b'source'),ks.digest(TEXT))

PLAN={'profession':'کارشناس','task':'پایش','steps':[{'title':'آماده‌سازی','knowledge':['کنترل تجهیز','ثبت داده']}]}
GOOD='**محتوای نظری و فنی**\nشرح روش.\n\n**مثال‌ها**\nمثال آموزشی.\n\n**تمرین با راهنما**\n**تمرین هدایت‌شده ۱**\nمسئله و راهنما.\n\n**تمرین مستقل**\nصورت مسئله.'

class SourcesTest(unittest.TestCase):
    def test_scope_and_expiry(self):
        s=source(); self.assertEqual(ks.classify(s,['SPGC:R5'],TODAY),'applicable_candidate'); self.assertEqual(ks.classify(s,['NIGC'],TODAY),'other_scope'); self.assertEqual(ks.classify(s,['SPGC:R5','NIGC'],TODAY),'other_scope'); self.assertEqual(ks.classify(replace(s,meta=replace(s.meta,expires='2026-01-01')),['SPGC:R5'],TODAY),'out_of_date')
    def test_unknown_status(self):
        s=source(); self.assertEqual(ks.classify(replace(s,meta=replace(s.meta,status='unknown')),['SPGC:R5'],TODAY),'unverified_applicability')
    def test_unscoped_not_authority(self):
        s=source(scope=()); self.assertEqual(ks.classify(s,['SPGC:R5'],TODAY),'unverified_applicability')
    def test_external_consent_both_conditions(self):
        s=source(); t=source('B',access='external_allowed'); self.assertEqual(ks.retrieve([s,t],'کالیبراسیون',['SPGC:R5'],TODAY,external=True,consent_ids=['A']),[]); self.assertEqual([x.source_id for x in ks.retrieve([s,t],'کالیبراسیون',['SPGC:R5'],TODAY,external=True,consent_ids=['B'])],['B'])
    def test_packet_rechecks(self):
        s=source(); e=ks.retrieve([s],'کالیبراسیون',['SPGC:R5'],TODAY); self.assertEqual(len(json.loads(ks.evidence_packet([s],e,['SPGC:R5'],TODAY))),1)
        with self.assertRaises(ValueError): ks.evidence_packet([s],e,['NIGC'],TODAY)
        with self.assertRaises(ValueError): ks.evidence_packet([s],e,['SPGC:R5'],TODAY,external=True,consent_ids=['A'])
        with self.assertRaises(ValueError): ks.evidence_packet([s],[replace(e[0],text='tampered')],['SPGC:R5'],TODAY)
    def test_claim_conflict_and_scope(self):
        s=source(); claim={'kind':'normative','text':'تناوب ماهانه','conflict':False,'evidence':[{'source_id':'A','line':2,'quote':'ماهانه','text_sha256':s.text_sha256}]}
        self.assertEqual(ks.assess_claim([s],claim,['SPGC:R5'],TODAY)['status'],'expert_review_required'); self.assertIn('no_applicable_authority',ks.assess_claim([s],claim,['NIGC'],TODAY)['issues']); self.assertEqual(ks.assess_claim([s],dict(claim,conflict=True),['SPGC:R5'],TODAY)['status'],'hold')
        claim['evidence'][0]['quote']='سالانه'; self.assertIn('invalid_evidence',ks.assess_claim([s],claim,['SPGC:R5'],TODAY)['issues'])
    def test_hypothetical(self):
        self.assertEqual(ks.assess_claim([],{'kind':'illustrative','text':'سناریو','conflict':False,'hypothetical':True},[],TODAY)['status'],'expert_review_required')
        self.assertEqual(ks.assess_claim([],{'kind':'illustrative','text':'سناریو','conflict':False},[],TODAY)['status'],'hold')
    def test_read_source(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.md'; p.write_text(TEXT,encoding='utf-8'); s=ks.ingest_file(p,source().meta); self.assertEqual(s.text_sha256,ks.digest(s.text)); self.assertEqual(s.file_sha256,ks.digest(p.read_bytes()))
    def test_invalid_dates(self):
        with self.assertRaises(ValueError): replace(source().meta,effective='2027-01-01',expires='2026-01-01')
    def test_hash_tamper(self):
        with self.assertRaises(ValueError): replace(source(),text='altered')

class WorkflowTest(unittest.TestCase):
    def test_structure(self):
        self.assertFalse(ct.structural_issues(GOOD)); self.assertTrue(ct.structural_issues(GOOD+'\nSCID')); self.assertTrue(ct.structural_issues(GOOD.replace('**تمرین مستقل**',''))); self.assertTrue(ct.structural_issues(GOOD.replace('مسئله و راهنما.','**تمرین هدایت‌شده ۳**\nمسئله.')))
    def test_retry_and_stop(self):
        s=ct.new_state(PLAN,{'A':'hash'},2); f=[{'severity':'critical','message':'تعارض'}]; self.assertEqual(ct.record_attempt(s,'S01-K01',GOOD,f,'reviewer'),'revise'); self.assertEqual(ct.record_attempt(s,'S01-K01',GOOD,f,'reviewer'),'blocked');
        with self.assertRaises(ValueError): ct.record_attempt(s,'S01-K01',GOOD,[],'reviewer')
    def test_explicit_approval_and_tamper(self):
        s=ct.new_state(PLAN,{});
        for uid,_ in ct.units(PLAN):
            self.assertEqual(ct.record_attempt(s,uid,GOOD,[],'reviewer'),'needs_expert');
            with self.assertRaises(ValueError): ct.expert_accept(s,uid,'expert',False)
            ct.expert_accept(s,uid,'expert',True)
        self.assertEqual(len(ct.accepted_units(s,PLAN,{})),2)
        s['units']['S01-K01']['attempts'][0]['draft']+=' tamper'
        with self.assertRaises(ValueError): ct.accepted_units(s,PLAN,{})
    def test_resume_binding(self):
        s=ct.new_state(PLAN,{'A':'hash'});
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json'; ct.save_state(p,s); restored=json.loads(p.read_text()); ct.check_binding(restored,PLAN,{'A':'hash'})
            with self.assertRaises(ValueError): ct.check_binding(restored,PLAN,{'A':'changed'})
    def test_multi_chapter_synthetic_plans(self):
        for count in (14,11):
            steps=[dict(title=f'chapter {i}', knowledge=[f'unit {j}' for j in range(i,count,4)],
                        skills=['observe'], performance=['measure','record','verify']) for i in range(4)]
            plan=dict(profession='example',task='test',steps=steps)
            self.assertEqual(len(ct.units(plan)),count)
            self.assertEqual(len(steps),4)
            self.assertEqual(sum(len(s['performance']) for s in steps),12)
    def test_allocation_requires_every_requirement(self):
        p={'profession':'a','task':'b','steps':[{'title':'c','knowledge':['k'],'skills':['sk'],'performance':['pi']}], 'common_requirements':{'attitude':['at']}}
        a={'S01-K01':['S01-K01','S01-SK01','S01-PI01','C01-01']}; self.assertEqual(len(ct.validate_allocation(p,a)),4)
        with self.assertRaises(ValueError): ct.validate_allocation(p,{'S01-K01':['S01-K01']})
    def test_review_coverage_and_scope_hold(self):
        s=source(); row={'kind':'normative','text':'تناوب','draft_line':2,'draft_quote':'شرح روش.','conflict':False,'evidence':[{'source_id':'A','line':2,'quote':'ماهانه','text_sha256':s.text_sha256}]}
        r={'findings':[],'claims':[row],'coverage':[{'requirement_id':'S01-K01','covered':True,'draft_line':2,'draft_quote':'شرح روش.'}],'technical_review_complete':True,'editorial_review_complete':True}
        self.assertFalse(ct.evaluate_review(GOOD,r,[s],['SPGC:R5'],TODAY,['S01-K01']))
        self.assertEqual(ct.evaluate_review(GOOD,r,[s],['NIGC'],TODAY,['S01-K01'])[0]['severity'],'critical')
        self.assertTrue(ct.evaluate_review(GOOD,dict(r,coverage=[]),[s],['SPGC:R5'],TODAY,['S01-K01']))
    def test_author_prompt(self):
        text=ct.author_prompt(PLAN,'S01-K01','[]',['کنترل تجهیز']); self.assertIn('صنعت گاز ایران',text); self.assertIn('کنترل تجهیز',text)

if __name__=='__main__': unittest.main()
