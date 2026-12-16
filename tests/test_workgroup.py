"""Synthetic controls for manuscript continuity and independent corroboration."""
import json
from types import SimpleNamespace
import unittest
import codex_candidate
import test_production as base
from docnova import workgroup as wg, intake
from docnova.common import read, write
from docforge import harness, codex_quality as quality

U=base.UID
Q=base.QUOTE
WHY=base.WHY
OTHER='S01-K02'

class WorkgroupPolicy(unittest.TestCase):
    def setUp(self):
        self.fixture=base.Production('test_render_revision')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.run=self.fixture.run
        self.project=self.run/'project.json'

    def reviewed(self):
        self.fixture.candidate()
        self.job=harness.load_job(self.project)
        self.draft=(self.run/'unit.md').read_text(encoding='utf8')
        self.report=read(self.run/'unit.json')

    def issues(self):
        return quality.review_issues(self.job,U,self.draft,self.report)

    def test_first_source_and_scoped_context(self):
        self.fixture.until()
        job=harness.load_job(self.project)
        ev=job.evidence(U)
        packet=json.loads(ev)
        self.assertEqual(packet[0]['source']['id'],'DR')
        self.assertEqual(packet[0]['spans'][0]['text'],Q)
        self.assertNotIn('DR',job.quality['technical_ids'])
        for prompt in [job.author(job.start(),U,ev),job.reviewer_prompt(U,'demo',ev)]:
            self.assertIn('مبنای تألیف',prompt)
            self.assertLess(prompt.index('primary_editorial_source'),prompt.index('"id": "REF"'))
        self.assertEqual(wg.window(self.run,1)['lines'][0],Q)

    def test_redundant_research_can_be_left_out_with_reason(self):
        with self.assertRaisesRegex(ValueError,'reason for unneeded research'):
            self.fixture.until(extra_reference=True)
        path=self.fixture.p/'RESEARCH-PLAN.json'
        plan=read(path)
        plan['units'][U]['not_used']={'EXTRA':WHY}
        write(path,plan,True)
        intake.advance(self.run,'bind')
        job=harness.load_job(self.project)
        self.assertNotIn('EXTRA',[s.meta.id for s in job.sources])
        self.assertNotIn('EXTRA',job.evidence(U))

    def test_no_omitted_or_reused_lines(self):
        x=dict(schema=1,spans={'a':dict(start=1,end=1,units=[U])},gaps={})
        with self.assertRaisesRegex(ValueError,'Unmapped'):
            wg.validate_map(x,[Q,'',WHY],[U])
        x['spans']['b']=dict(start=1,end=3,units=[U])
        with self.assertRaisesRegex(ValueError,'overlapping'):
            wg.validate_map(x,[Q,'',WHY],[U])
        x['spans']['b']=dict(start=3,end=3,exclude='research_better',reason=WHY)
        with self.assertRaisesRegex(ValueError,'Unjustified'):
            wg.validate_map(x,[Q,'',WHY],[U])

    def test_declared_absence_per_unit_only(self):
        x=dict(schema=1,spans={'a':dict(start=1,end=1,units=[U])},gaps={})
        with self.assertRaisesRegex(ValueError,'Justify'):
            wg.validate_map(x,[Q],[U,OTHER])
        x['gaps']={OTHER:WHY}
        spec=wg.validate_map(x,[Q],[U,OTHER])
        self.assertEqual(spec['by_unit'][OTHER],[])
        x['spans']['a']=dict(start=1,end=1,exclude='out_of_scope',reason=WHY)
        with self.assertRaisesRegex(ValueError,'wholesale'):
            wg.validate_map(x,[Q],[U,OTHER])

    def test_independent_review_of_exclusions(self):
        x=dict(schema=1,spans={'a':dict(start=1,end=1,units=[U]),
               'b':dict(start=2,end=2,exclude='duplicate',of='a',reason=WHY)},gaps={})
        job=SimpleNamespace(quality={'workgroup':wg.validate_map(x,[Q,Q],[U])})
        with self.assertRaisesRegex(ValueError,'exclusions'):wg.review_omissions(job,{})
        wg.review_omissions(job,{'omissions':{'b':dict(confirmed=True,reason=WHY)}})

    def test_generated_word_cannot_impersonate_original(self):
        self.fixture.until('pd0')
        path=self.fixture.repo/'booklets/D0T1'
        (path/'inputs/draft.docx').write_bytes((path/'output/base.docx').read_bytes())
        with self.assertRaisesRegex(ValueError,'substitute'):intake.advance(self.run,'import','draft.docx')

    def test_research_alone_does_not_pass(self):
        self.reviewed()
        self.assertFalse(self.issues())
        self.report.pop('workgroup')
        self.assertEqual(self.job.review(self.job.start(),U,self.draft,self.report,'reviewer'),'revise')
        state=read(self.run/'harness-state.json')
        state['units'][U]['attempts'][-1]['review_report']=self.report
        write(self.run/'harness-state.json',state,True)
        with self.assertRaisesRegex(ValueError,'workgroup primacy'):codex_candidate.assemble(self.project)

    def test_unlinked_research_and_substitution(self):
        self.reviewed()
        use=self.report['source_use'][0]
        use['span']='unmapped'
        self.assertTrue(self.issues())
        use.update(span='T1',role='replace')
        self.assertTrue(self.issues())

    def test_unverified_edit(self):
        self.reviewed()
        item=self.report['workgroup']['items']['T1']
        item['action']='edit'
        self.assertTrue(self.issues())
        item['meaning_preserved']=True
        self.assertFalse(self.issues())
        item['source_quote']='unrelated source text'
        self.assertTrue(self.issues())

    def test_material_error_needs_a_checked_claim(self):
        self.reviewed()
        item=self.report['workgroup']['items']['T1']
        item.update(action='correct',material_error=WHY)
        use=self.report['source_use'][0]
        use['role']='correct'
        self.assertTrue(self.issues())  # claiming to correct an unchanged passage
        from dataclasses import replace
        from docforge.knowledge_sources import digest
        old='در این نمونهٔ ساختگی، ثبت محدودهٔ تجهیز لازم نیست.'
        src=wg.source(self.job)
        self.job.sources[self.job.sources.index(src)]=replace(src,text=old,text_sha256=digest(old))
        self.job.quality['workgroup']['text_sha256']=digest(old)
        item['source_quote']=old
        self.assertFalse(self.issues())
        item['material_error']=''
        self.assertTrue(self.issues())
        item['material_error']=WHY
        self.report['claims'][0]['conflict']=True
        self.assertTrue(self.issues())
        self.report['claims'][0]['conflict']=False
        use['role']='verify'
        self.report['source_use'][1]['role']='correct'
        self.assertTrue(self.issues())

    def test_changed_map_and_changed_unit_are_blocked(self):
        self.reviewed()
        state=read(self.run/'harness-state.json')
        with self.assertRaisesRegex(ValueError,'lost in Word'):
            wg.check_word(self.job,state,SimpleNamespace(unit_body=lambda uid:WHY))
        write(self.run/wg.MAP,{},True)
        with self.assertRaisesRegex(ValueError,'Stale bind'):intake.verify(self.run)

    def test_no_draft_is_a_separate_path(self):
        self.fixture.until('pd0')
        (self.fixture.repo/'booklets/D0T1/inputs/draft.docx').unlink()
        intake.advance(self.run,'import')
        self.assertIsNone(wg.binding(self.run,{'sources':[]},[U]))
        self.assertEqual(wg.packet(SimpleNamespace(quality={}),U),[])

    def test_draft_cannot_be_declared_unused(self):
        self.fixture.until('import')
        with self.assertRaisesRegex(ValueError,'exact imported'):
            wg.binding(self.run,{'sources':[]},[U])

    def test_research_only_for_an_actual_gap(self):
        self.reviewed()
        spec=self.job.quality['workgroup']
        spec['by_unit'][U]=[]
        spec['gaps'][U]=WHY
        self.assertEqual(wg.packet(self.job,U)[0]['role'],'documented_gap')
        self.report['workgroup'].update(mode='gap',items={})
        for use in self.report['source_use']:use.update(role='complete',span='gap')
        self.assertFalse(self.issues())
        self.report['source_use'][0]['role']='correct'
        self.assertTrue(self.issues())

    def test_long_sections_are_scoped(self):
        self.fixture.until('import')
        from docforge.knowledge_sources import ingest_file,SourceMeta
        text='داده آموزشی برای بازبینی '*420
        doc=self.run/'fixture.docx'
        base.doc(doc,text)
        src=ingest_file(doc,SourceMeta('DR','Fixture','Synthetic','draft',access='external_allowed'))
        spec=dict(source_id='DR',text_sha256=src.text_sha256,by_unit={U:['A']},
                  spans={'A':dict(start=1,end=1),'B':dict(start=5,end=10)})
        job=SimpleNamespace(quality={'workgroup':spec},sources=[src])
        parts=wg.packet(job,U)[0]['spans']
        self.assertEqual([p['id'] for p in parts],['A'])
        self.assertTrue(parts[0]['truncated'])
        self.assertLessEqual(len(parts[0]['text']),7200)

    def test_map_required_before_binding(self):
        self.fixture.until('import')
        src={'sources':[dict(path='inputs/draft/draft.docx',meta=dict(id='DR',kind='draft'))]}
        with self.assertRaises(FileNotFoundError):wg.binding(self.run,src,[U])
        write(self.run/wg.MAP,dict(schema=1,source_id='DR',text_sha256='incorrect',spans={},gaps={}))
        with self.assertRaisesRegex(ValueError,'Wrong committee'):wg.binding(self.run,src,[U])
