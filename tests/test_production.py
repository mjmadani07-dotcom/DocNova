"""Synthetic controls. No reference, scientific judgment, or approval here is real."""
import copy
import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from docx import Document
import codex_candidate
from docforge import harness, harness_cli
from docnova import intake as gate
from docnova import delivery as finish
from docnova.common import ROOT, read, write, blob, sha, digest, stamp, norm
from docnova.word import Word
from docnova.__main__ import progress
import test_codex_quality as old

UID=old.UID
WHY='مدرک ساختگی صرفاً برای آزمون نرم افزار و کنترل کالیبراسیون تجهیز نمونه است.'
QUOTE='کنترل کالیبراسیون با ثبت محدوده تجهیز و گواهی انجام می‌شود.'

def doc(file,text):
    file.parent.mkdir(parents=True,exist_ok=True)
    d=Document()
    d.add_paragraph(text)
    d.save(file)

def data_gate(data,web=False):
    return {'units':{UID:data},'gaps':[],'prior_exposure':True}

class Production(unittest.TestCase):
    def setUp(self):
        (ROOT/'projects').mkdir(exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=ROOT/'projects')
        self.addCleanup(tmp.cleanup)
        from pathlib import Path
        self.run=Path(tmp.name)/'unit-test'
        self.repo=Path(tmp.name)/'content'
        self.code='D0T1'
        repo=self.repo
        inputs=repo/'booklets'/self.code/'inputs'
        doc(inputs/'CS.docx',WHY+' استاندارد شایستگی')
        doc(inputs/'AS.docx',WHY+' استاندارد ارزشیابی')
        doc(inputs/'draft.docx',QUOTE)
        kb='knowledge-base/inbox/one.docx'
        doc(repo/kb,QUOTE)
        kb_id=blob((repo/kb).read_bytes())
        entry=dict(id='KB-001',blob=kb_id,locator='p1',path=kb,topic='آزمون',
                   generalized_finding=WHY,candidate_booklets=[self.code],bytes=(repo/kb).stat().st_size)
        write(repo/gate.INDEX,{'records':[entry]})
        write(repo/gate.CAT,('source_id,relative_path,notes\nKB-001,'+kb+','+kb_id+'\n').encode())
        plan=read(ROOT/'examples/harness/competency-training/plan.json')
        test=Document()
        test.add_heading(plan['steps'][0]['title'],1)
        test.add_heading(plan['steps'][0]['knowledge'][0],2)
        test.add_paragraph('محتوای نسخه مبنا برای مقایسه')
        test.add_table(1,1).cell(0,0).text='داده آموزشی جدول'
        (inputs.parent/'output').mkdir()
        base=inputs.parent/'output/base.docx'
        test.save(base)
        write(repo/gate.BASE,{'booklets':{self.code:dict(status='revision_input',units=1,
              path=base.relative_to(repo).as_posix(),sha256=digest(base))}})
        lock=dict(count=1,files={n:digest(repo/n) for n in (gate.INDEX,gate.CAT,gate.BASE)})
        manager=patch.object(gate,'LOCK',lock)
        manager.start()
        self.addCleanup(manager.stop)
        self.run=Path(tmp.name)
        self.run=ROOT/'projects'/(self.run.name+'-test')
        self.addCleanup(shutil.rmtree,self.run,True)
        r=self.run
        gate.start(r,repo,self.code,'CS.docx','AS.docx','writer','revision')
        self.p=p=r/'work/planning'
        write(r/'plan.json',plan)
        write(r/'allocation.json',read(ROOT/'examples/harness/competency-training/allocation.json'))
        write(r/'questions.json',{UID:WHY})
        write(p/'INDEPENDENT-ANALYSIS.md',(WHY*4).encode())
        self.kb=dict(data_gate(dict(ids=['KB-001'],application=WHY)),selected={'KB-001':dict(
            permitted=True,generalized_only=True,permission_basis=WHY,excerpt=QUOTE,
            title='Test',edition='1',owner='fixture',scope='SITE',locator='p1',
            finding=QUOTE,limits=WHY)},excluded={})
        self.f=old.StrictQualityTests()
        self.f.setUp()
        self.addCleanup(self.f.tearDown)

    def until(self,stage='bind',extra_reference=False):
        r=self.run
        p=self.p
        gate.advance(r,'standards')
        if stage=='standards': return
        write(p/'KB0-CONTEXT.json',self.kb)
        gate.advance(r,'kb0')
        if stage=='kb0': return
        web=r/'inputs/references/REF.md'
        write(web,QUOTE.encode())
        self.web=data_gate([dict(id='REF',public_query='instrument calibration',issuer='Test',
            edition='1',locator='p1',url='https://example.org/test',verified=True,applicability=WHY,
            evidence=QUOTE,sha256=digest(web),accessed_at=stamp())])
        if extra_reference:
            extra=web.with_name('EXTRA.md')
            write(extra,WHY.encode())
            self.web['units'][UID].append(dict(self.web['units'][UID][0],id='EXTRA',
                url='https://example.org/extra',evidence=WHY,sha256=digest(extra)))
        write(p/'PRE-DRAFT-RESEARCH.json',self.web)
        gate.advance(r,'pd0')
        if stage=='pd0':return
        gate.advance(r,'import','draft.docx')
        if stage=='import': return
        fake=self.f
        sources=[]
        rows=[]
        for sid,path,kind in [('CS','competency/CS.docx','technical_reference'),
             ('AS','assessment/AS.docx','technical_reference'),('DR','draft/draft.docx','draft'),
             ('REF','references/REF.md','technical_reference'),('KB-001','references/KB-001.md','case_data')]:
            sources.append(dict(path='inputs/'+path,meta=dict(id=sid,title=sid,issuer='test',kind=kind,
                           scope=['SITE'],access='external_allowed')))
            rows.append(dict(origin='project',path='inputs/'+path,source_id=sid,decision='use',
                        reason=WHY,codex_processing_authorized=True,authorization_basis=WHY))
        if extra_reference:
            rows.append(dict(origin='project',path='inputs/references/EXTRA.md',decision='exclude',reason=WHY))
        write(r/'project.json',dict(fake.cfg,sources=sources))
        write(p/'SOURCE-DISPOSITION.json',dict(schema=1,files=rows))
        write(p/'DRAFT-AUDIT.md',(WHY*3).encode())
        write(p/'ADEQUACY-2.3.json',dict(schema=1,units={UID:fake.adequacy}))
        write(p/'RESEARCH-PLAN.json',dict(schema=1,units={UID:dict(fake.spec,source_ids=['REF','KB-001'])}))
        from docnova import workgroup as wg
        write(r/wg.MAP,dict(schema=1,source_id='DR',text_sha256=read(r/wg.SOURCE)['text_sha256'],
                            spans={'T1':dict(start=1,end=1,units=[UID])},gaps={}))
        gate.advance(r,'bind')

    def candidate(self):
        r=self.run
        self.until()
        project=r/'project.json'
        args=['job',str(project)]
        def cli(*a):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(harness_cli.main(args+list(a)),0)
        cli('init')
        self.assertEqual(progress(r)['next'],'prepare')
        cli('prepare','--unit',UID)
        packet=r/'harness-work'/UID/'attempt-1/author-prompt.txt'
        self.assertIn('محتوای نسخه مبنا',packet.read_text(encoding='utf8'))
        self.assertLess(packet.stat().st_size,20000)
        job=harness.load_job(project)
        draft=self.f.draft()
        write(r/'unit.md',draft.encode())
        cli('prepare-review','--unit',UID,'--draft',str(r/'unit.md'))
        report=self.f.report(job,draft)
        report['author']='writer'
        kb=next(s for s in job.sources if s.meta.id=='KB-001')
        report['source_use'].append(dict(report['source_use'][0],source_id='KB-001',text_sha256=kb.text_sha256))
        for use in report['source_use']:
            use.update(role='verify' if use['source_id']=='REF' else 'support',span='T1',contribution=WHY)
        report['workgroup']=dict(mode='primary',balance_reason=WHY,items={'T1':dict(
            action='keep',source_line=1,source_quote=QUOTE,draft_line=2,draft_quote=QUOTE,reason=WHY)})
        write(r/'unit.json',report)
        cli('review','--unit',UID,'--draft',str(r/'unit.md'),'--reviewer','reviewer','--report',str(r/'unit.json'))
        folder=self.p/'assembly'
        for part,body in {
            'front':('## شناسنامه\n\n**عنوان:** '+job.plan['task']+'\n\n**نوع اثر:** کتابچه آموزشی\n\n**کد آموزشی:** D0T1\n\n**حرفه:** کارشناس\n\n**مخاطب:** فراگیران\n\n**سطح مهارت:** ۱\n\n**ویرایش:** ۲\n\n## پیش‌گفتار\n\nمتن آزمون.'),
            'chapter-01-intro':'**هدف یادگیری**\n\nهدف.\n\n**مقدمه**\n\nمقدمه.\n\n**دانش‌ها**\n\n- اصول کنترل کالیبراسیون',
            'chapter-01-summary':'**جمع‌بندی فصل**\n\nمرور.',
            'back':'## منابع و مآخذ\n\nSynthetic fixture reference\n\n## واژه‌نامه\n\nنمونه.\n\n[^testref]: Synthetic reference, page 1'
        }.items():write(folder/(part+'.md'),body.encode())
        md=codex_candidate._compose(project,planning=True)
        self.f.d=self.p
        self.f.global_records(md)
        qa=self.p/'GLOBAL-QA-2.3.json'
        write(qa,dict(read(qa),reviewer='reviewer',findings=[]),True)
        self.rec=dict(candidate_sha256=sha(md.encode()),reviewer='reviewer',findings=[],edition_reason=WHY,
            contributors=[],objects={k:dict(sha256=v,action='exclude',nonmaterial=True,verified=True,reason=WHY)
            for k,v in read(self.p/'objects.json').items()},units={UID:dict(draft_sha256=sha(draft.encode()),
            decision=WHY,technical_checked=True,privacy_checked=True,generalization_checked=True,
            applications={'KB-001':QUOTE})})
        write(self.p/'RECONCILIATION.json',self.rec)
        md,m=codex_candidate.assemble(project)
        self.source=r/'output/candidate.md'
        write(self.source,md.encode())
        write(self.source.with_suffix('.assembly.json'),m)
        self.proof=r/'qa/proof.docx'

    def test_E01_inbox(self):
        (self.repo/'knowledge-base/inbox/one.docx').unlink()
        with self.assertRaisesRegex(ValueError,'inbox'):gate.catalog(self.repo)

    def test_missing_requirement_even_if_plan_is_internally_complete(self):
        inputs={'S01-K01':WHY}
        expected={'S01-K01':sha(norm(WHY).encode()),'S01-SK01':sha(norm(QUOTE).encode())}
        with self.assertRaisesRegex(ValueError,'S01-SK01'):
            gate.reconcile_standards(self.run,inputs,expected,'writer')
        self.assertEqual(gate.reconcile_standards(self.run,dict(inputs,**{'S01-SK01':QUOTE}),expected,'writer'),[])

    def test_E02_zero_source(self):
        self.kb['selected']={}
        with self.assertRaisesRegex(ValueError,'permitted'):self.until('kb0')

    def test_E03_order(self):
        with self.assertRaises(FileNotFoundError):gate.advance(self.run,'import','draft.docx')
        self.assertFalse((self.run/'inputs/draft/draft.docx').exists())

    def test_E04_E05_omitted_objects(self):
        self.candidate()
        path=self.p/'RECONCILIATION.json'
        self.rec['objects']={}
        write(path,self.rec,True)
        with self.assertRaisesRegex(ValueError,'source table'):codex_candidate.assemble(self.run/'project.json')

    def test_E06_internal(self):
        for text in ['پیش‌نویس مؤلف','پیش‌نویس حق‌گو','KB-023','کنترل DocNova','گزارش Harness']:
            with self.assertRaises(ValueError):finish.clean(text)
        finish.clean('منابع علمی و ارزیابی عملکرد محیط زیستی')

    def test_content_relative_checkout(self):
        self.assertIn('KB-001',gate.catalog(self.repo.relative_to(ROOT),full=True))

    def test_E07_table_style(self):
        # Use the real template validator on an injected unstyled table.
        from docnova.word import W
        from lxml import etree
        self.candidate()
        finish.render(self.run,self.source,self.proof)
        word=Word(self.proof)
        etree.SubElement(word.body,W+'tbl')
        with self.assertRaisesRegex(ValueError,'RTL table'):finish.validate_styles(word)

    def test_equal_size_source_mutation(self):
        f=self.repo/'knowledge-base/inbox/one.docx'
        f.write_bytes(b'X'+f.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError,'byte'):gate.catalog(self.repo,full=True)

    def test_conflicting_drafts(self):
        self.until('pd0')
        doc(self.repo/'booklets/D0T1/inputs/second.docx',WHY)
        with self.assertRaisesRegex(ValueError,'duplicate'):gate.advance(self.run,'import','draft.docx')

    def test_cold_start(self):
        import subprocess,sys,json
        self.until('standards')
        state=subprocess.check_output([sys.executable,'-m','docnova','status',self.run.name],cwd=ROOT)
        self.assertEqual(json.loads(state)['next'],'kb0')

    def test_E08_missing_fonts(self):
        self.assertTrue(finish.layout_status(['LiberationSerif'])['requires_word_repagination'])
        self.assertFalse(finish.layout_status(['ABCDEF+BLotus','TimesNewRomanPSMT'])['requires_word_repagination'])
        self.assertEqual(finish.layout_status(['BLotus'])['target_fonts_not_seen'],['Times New Roman'])
        with self.assertRaisesRegex(ValueError,'page'):
            finish.final_pages(dict(word_sha256='a',pdf_sha256='x',fonts=['Fallback'],pages={}),
                            dict(word_sha256='a',pdf_sha256='x',reviewer='b',findings=[]),'a')

    def test_E09_changed_source(self):
        self.until()
        (self.run/'inputs/references/REF.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'Stale'):gate.verify(self.run)

    def test_E10_E11_blocked_pending(self):
        self.until()
        job=harness.load_job(self.run/'project.json')
        for status in ('pending','revise','blocked'):
            st=job.start()
            st['units'][UID]['status']=status
            write(self.run/'harness-state.json',st,True)
            with self.assertRaisesRegex(ValueError,'not ready'):codex_candidate.assemble(self.run/'project.json')

    def test_E12_invalid_locator(self):
        self.kb['selected']['KB-001']['excerpt']=WHY
        with self.assertRaisesRegex(ValueError,'not found'):self.until('kb0')

    def test_E13_incomplete_pages(self):
        info=dict(word_sha256='a',pdf_sha256='x',fonts=['BLotus','TimesNewRomanPSMT'],pages={'1':'h'})
        review=dict(word_sha256='a',pdf_sha256='x',reviewer='b',findings=[],pages={})
        with self.assertRaisesRegex(ValueError,'page'):finish.final_pages(info,review,'a')

    def test_E14_no_preview_promotion(self):
        self.until()
        doc(self.run/'qa/proof.docx',WHY)
        with self.assertRaises(FileNotFoundError):finish.package(self.run)

    def test_E15_resume(self):
        self.until('kb0')
        self.assertEqual(progress(self.run)['next'],'pd0')
        self.assertFalse((self.run/'work/revision-baselines/input.docx').exists())

    def test_reviewed_pages(self):
        checks='rights position readability rtl indexes legal_and_scientific edition privacy'.split()
        info=dict(word_sha256='a',pdf_sha256='x',fonts=['BLotus','TimesNewRomanPSMT'],
             pages={'1':'h1','2':'h2'},targets={'b':'title'},
             resolved={'b':dict(label='title',actual=2,listed=2,index_page=1)})
        report=dict(word_sha256='a',pdf_sha256='x',reviewer='checker',findings=[],
             pages={k:{'pass':True,'observation':WHY,'sha256':v} for k,v in info['pages'].items()},
             index=copy.deepcopy(info['resolved']),checks=dict.fromkeys(checks,True))
        finish.final_pages(info,report,'writer')
        report['index']['b'].update(actual=1,listed=1,index_page=2)
        with self.assertRaisesRegex(ValueError,'Incorrect'):finish.final_pages(info,report,'writer')

    def test_unregistered_contributor(self):
        self.candidate()
        path=self.p/'RECONCILIATION.json'
        self.rec['contributors']=['نام ثبت نشده']
        write(path,self.rec,True)
        with self.assertRaisesRegex(ValueError,'Credit'):codex_candidate.assemble(self.run/'project.json')

    def test_render_revision(self):
        self.candidate()
        finish.render(self.run,self.source,self.proof)
        f,w=finish.proof(self.run)
        self.assertIn(norm(QUOTE),norm(w.unit_body(UID)))
        if shutil.which('soffice'):
            self.assertGreater(finish.paginate(self.run)['pages'],0)
        with self.assertRaises(FileNotFoundError):finish.package(self.run)
        info=read(self.run/'qa/pagination.json')
        checks='rights position readability rtl indexes legal_and_scientific edition privacy'.split()
        review=dict(word_sha256=info['word_sha256'],pdf_sha256=info['pdf_sha256'],
            reviewer='test-checker',findings=[],checks=dict.fromkeys(checks,True),
            pages={k:{'pass':True,'observation':WHY,'sha256':v} for k,v in info['pages'].items()},
            index=info['resolved'])
        write(self.run/'qa/review.json',review)
        receipt=finish.package(self.run)
        self.assertFalse(receipt['publication_authorized'])
        self.assertEqual(receipt['editorial_basis']['source_sha256'],digest(self.run/'inputs/draft/draft.docx'))
        self.assertEqual(receipt['layout'],finish.layout_status(info['fonts']))
        self.assertEqual((self.run/'handoff'/receipt['artifact']).read_bytes(),self.proof.read_bytes())
        with self.proof.open('ab') as stream: stream.write(b'!')
        with self.assertRaisesRegex(ValueError,'changed'):finish.proof(self.run)
