"""Synthetic software fixtures only; no source or training content is validated by these tests."""
import tempfile,unittest,shutil,json
from pathlib import Path
from unittest.mock import patch
from docforge import codex_quality as q,harness as h,knowledge_sources as ks, quality23 as q23, revision23 as rv
ROOT=Path(__file__).resolve().parents[1]
UID='S01-K01'

class StrictQualityTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.p=self.root/'projects/test'; self.p.mkdir(parents=True); self.project=self.p/'project.json'; self.d=self.p/'work/planning'; self.d.mkdir(parents=True)
    (self.root/'resources').mkdir(); shutil.copy(ROOT/'resources/Markdown_Generation_Guideline.md',self.root/'resources')
    for name in ('plan.json','allocation.json'): shutil.copy(ROOT/'examples/harness/competency-training'/name,self.p/name)
    self.cfg={'pack':'competency-training','plan':'plan.json','allocation':'allocation.json','scopes':['SITE'],'as_of':'2026-12-03','sources':[]}
    self.rows=[]
    for role,sid,kind,content in [('competency','CS','technical_reference','کنترل کالیبراسیون و ثبت وضعیت تجهیز در فرم ساختگی.'),('assessment','AS','technical_reference','کنترل و ثبت شواهد اعتبار تجهیز در فرم ساختگی.'),('draft','DR','draft','درفت ساختگی کنترل کالیبراسیون.'),('references','REF','technical_reference','کنترل کالیبراسیون با ثبت محدوده تجهیز و گواهی انجام می‌شود.')]:
        rel=f'inputs/{role}/{sid}.md'; path=self.p/rel; path.parent.mkdir(parents=True); path.write_text(content,encoding='utf-8'); self.cfg['sources'].append({'path':rel,'meta':{'id':sid,'title':sid,'issuer':'synthetic fixture','kind':kind,'scope':['SITE'],'access':'external_allowed'}})
        self.rows.append({'origin':'project','path':rel,'decision':'use','reason':'synthetic test','source_id':sid,'codex_processing_authorized':True,'authorization_basis':'synthetic test only'})
    kb=self.root/'knowledge-base/NIGC'; kb.mkdir(parents=True); shutil.copy(self.p/'inputs/references/REF.md',kb/'REF.md'); (kb/'restricted.md').write_text('must not read',encoding='utf-8')
    self.rows.extend([{'origin':'knowledge-base','path':'knowledge-base/NIGC/REF.md','decision':'use','reason':'synthetic KB','source_id':'REF','codex_processing_authorized':True,'authorization_basis':'synthetic test only'},{'origin':'knowledge-base','path':'knowledge-base/NIGC/restricted.md','decision':'restricted','reason':'no consent'}])
    self.spec={'source_ids':['REF'],'queries':['کنترل کالیبراسیون تجهیز'],'topics':['موضوع مبانی','موضوع روش','موضوع عملکرد'],'theory_word_target':400,'visual':{'required':False,'reason':'synthetic case'},'formula':{'required':False,'reason':'synthetic case'}}
    (self.d/'INDEPENDENT-ANALYSIS.md').write_text('synthetic independent plan ' * 10,encoding='utf-8'); (self.d/'DRAFT-AUDIT.md').write_text('synthetic draft audit '*10,encoding='utf-8'); self.save(); rv.start(self.project,'new',reason='synthetic first production'); self.adequacy={'scope':{k:{'applicable':True,'reason':'synthetic scope rationale only'} for k in q23.SCOPE},'source_diversity_reason':'synthetic source selection rationale for fixture','integration_plan':'synthetic integration plan for test fixture','visual_ids':['none-01']}; (self.d/'ADEQUACY-2.3.json').write_text(json.dumps({'schema':1,'units':{UID:self.adequacy}}),encoding='utf-8')
 def tearDown(self): self.tmp.cleanup()
 def save(self):
    self.project.write_text(json.dumps(self.cfg),encoding='utf-8'); (self.d/'SOURCE-DISPOSITION.json').write_text(json.dumps({'schema':1,'files':self.rows}),encoding='utf-8'); (self.d/'RESEARCH-PLAN.json').write_text(json.dumps({'schema':1,'units':{UID:self.spec}}),encoding='utf-8')
 def load(self):
    with patch('docforge.runtime.root',return_value=self.root): return h.load_job(self.project,ROOT/'plugins/docforge/skills')
 def draft(self,imperative=False):
    # Repeated synthetic tokens deliberately test numeric limits, not educational adequacy.
    paragraph='کنترل کالیبراسیون با ثبت محدوده تجهیز و گواهی انجام می‌شود.'
    theory=' '.join([str(i)+' '+paragraph for i in range(50)])+'[^testref]'+ (' محدوده را بررسی کنید.' if imperative else '')
    return '**محتوای نظری و فنی**\n'+theory+'\n\n**مثال‌ها**\n'+(paragraph+' ')*10+'\n\n**تمرین با راهنما**\n**تمرین هدایت‌شده ۱**\n'+(paragraph+' ')*8+'\n\n**تمرین مستقل**\n'+(paragraph+' ')*5
 def report(self,job,draft):
    s=next(s for s in job.sources if s.meta.id=='REF'); quote=s.text.splitlines()[0]; passage='کنترل کالیبراسیون با ثبت محدوده تجهیز و گواهی انجام می‌شود.'; base={'draft_line':2,'draft_quote':passage}; ev={'source_id':'REF','line':1,'quote':quote,'text_sha256':s.text_sha256}; why='synthetic test reason, not a real quality judgment'
    return {'findings':[],'claims':[dict(base,kind='technical',text=passage,conflict=False,evidence=[ev])],'coverage':[dict(base,requirement_id=x,covered=True) for x in job.required(UID)],'technical_review_complete':True,'editorial_review_complete':True,'source_use':[dict(base,**ev,contribution=why)],'depth_topics':[dict(base,topic=t,adequate=True,reason=why) for t in self.spec['topics']],'quality_dimensions':{k:dict(base,adequate=True,reason=why) for k in q.DIMENSIONS},'scope_review':{k:dict(base,adequate=True,reason=why) for k in q23.SCOPE},'quality23_dimensions':{k:dict(base,adequate=True,reason=why) for k in q23.DIMENSIONS}}
 def test_inventory_includes_nested_kb(self): self.assertIn('knowledge-base/NIGC/REF.md',[x['path'] for x in q.inventory(self.root,self.p)])
 def test_omitted_kb_fails(self):
    self.rows.pop(); self.save()
    with self.assertRaisesRegex(ValueError,'inventory incomplete'): self.load()
 def test_draft_only_fails(self):
    self.spec['source_ids']=['DR']; self.save()
    with self.assertRaisesRegex(ValueError,'Independent technical reference missing'): self.load()
 def test_permission_required(self):
    self.rows[4]['codex_processing_authorized']=False; self.save()
    with self.assertRaisesRegex(ValueError,'permission'): self.load()
 def test_kb_copy_hash_checked(self):
    (self.root/'knowledge-base/NIGC/REF.md').write_text('changed')
    with self.assertRaisesRegex(ValueError,'KB copy changed'): self.load()
 def test_restricted_file_not_ingested(self):
    job=self.load(); self.assertNotIn('restricted',[s.meta.id for s in job.sources]); self.assertEqual(job.quality['kb_ids'],['REF']); self.assertIn('REF',job.evidence(UID)); self.assertNotIn('must not read',job.evidence(UID))
 def test_query_no_silent_fallback(self):
    self.spec['queries']=['zzzzzzzzzzzz']; self.save(); job=self.load()
    with self.assertRaisesRegex(ValueError,'No relevant excerpt'): job.evidence(UID)
 def test_source_use_mandatory(self):
    job=self.load(); draft=self.draft(); report=self.report(job,draft); report['source_use']=[]; state=job.start(); self.assertEqual(job.review(state,UID,draft,report,'test'),'revise'); self.assertTrue(any('No usable independent' in f['message'] for f in state['units'][UID]['attempts'][-1]['findings']))
 def test_depth_review_mandatory(self):
    job=self.load(); draft=self.draft(); report=self.report(job,draft); report['depth_topics']=[]; self.assertEqual(job.review(job.start(),UID,draft,report,'test'),'revise')
 def test_imperative_blocks_even_with_model_pass(self):
    job=self.load(); draft=self.draft(True); self.assertEqual(job.review(job.start(),UID,draft,self.report(job,draft),'test'),'revise'); self.assertTrue(any('imperative' in x for x in q.unit_issues(draft,self.spec)))
 def test_short_content_rejected(self):
    text='**محتوای نظری و فنی**\nکوتاه است.\n**مثال‌ها**\nنمونه.\n**تمرین با راهنما**\n**تمرین هدایت‌شده ۱**\nتمرین.\n**تمرین مستقل**\nتمرین.'; self.assertGreaterEqual(len(q.unit_issues(text,self.spec)),4)
 def test_visual_and_formula_gate(self):
    self.spec['visual']['required']=True; self.spec['formula']['required']=True; issues=q.unit_issues(self.draft(),self.spec); self.assertTrue(any('visual missing' in v for v in issues)); self.assertTrue(any('mathematical' in v for v in issues))
 def test_valid_synthetic_report_needs_expert_not_approved(self):
    job=self.load(); draft=self.draft(); state=job.start(); self.assertEqual(job.review(state,UID,draft,self.report(job,draft),'synthetic reviewer'),'needs_expert'); self.assertNotEqual(state['units'][UID]['status'],'expert_accepted')
 def test_changed_plan_invalidates_checkpoint(self):
    state=self.load().start(); self.spec['theory_word_target']=600; self.save()
    with self.assertRaisesRegex(ValueError,'Inputs changed'): self.load().check(state)
 def test_render_gate_rechecks_candidate(self):
    import codex_candidate as c
    from docforge import unit_workflow as wf
    job=self.load(); draft=self.draft(); state=job.start(); self.assertEqual(job.review(state,UID,draft,self.report(job,draft),'synthetic reviewer'),'needs_expert'); wf.save_state(self.p/'harness-state.json',state)
    a=self.d/'assembly'; a.mkdir(); (a/'front.md').write_text('## شناسنامه\nمتن.\n## پیش‌گفتار\nمتن.',encoding='utf-8'); (a/'back.md').write_text('## منابع و مآخذ\nSynthetic fixture reference\n## واژه‌نامه\nنمونه.\n\n[^testref]: Synthetic reference, page 1',encoding='utf-8'); (a/'chapter-01-intro.md').write_text('**هدف یادگیری**\nهدف.\n**مقدمه**\nمقدمه.\n**دانش‌ها**\n- اصول کنترل کالیبراسیون',encoding='utf-8'); (a/'chapter-01-summary.md').write_text('**جمع‌بندی فصل**\nمرور.',encoding='utf-8'); out=self.p/'output/candidate.md'; out.parent.mkdir()
    with patch('docforge.runtime.root',return_value=self.root):
        md,manifest=c.assemble(self.project); out.write_text(md,encoding='utf-8'); out.with_suffix('.assembly.json').write_text(json.dumps(manifest),encoding='utf-8'); self.global_records(md); c.verify_for_render(self.project,out); out.write_text(md+'تغییر',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Candidate or gate changed'): c.verify_for_render(self.project,out)
 def global_records(self,md):
    refs={'schema':1,'entries':{'REF':'Synthetic fixture reference'},'notes':{'testref':{'kind':'source','source_id':'REF','locator':'page 1','citation_label':'Synthetic reference'}}}
    vis={'schema':1,'items':[{'id':'none-01','unit':UID,'mode':'none','purpose':'synthetic visual decision for test','reason':'not applicable to this synthetic fixture'}]}
    self.write_global(md,refs,vis)
 def write_global(self,md,refs,vis):
    import hashlib
    rp=self.d/'REFERENCES-2.3.json'; vp=self.d/'VISUAL-REGISTER-2.3.json'; rp.write_text(json.dumps(refs),encoding='utf-8'); vp.write_text(json.dumps(vis),encoding='utf-8'); qa={'schema':1,'candidate_sha256':hashlib.sha256(md.encode()).hexdigest(),'references_sha256':rv.sha(rp),'visuals_sha256':rv.sha(vp),'checks':{k:{'pass':True,'reason':'Synthetic review declaration for this software fixture only'} for k in ('cross_chapter_coherence','scientific_review','repetition','answers','terminology','internal_references','visual_review')}}; (self.d/'GLOBAL-QA-2.3.json').write_text(json.dumps(qa),encoding='utf-8')
 def test_new_scope_review_required(self):
    job=self.load(); draft=self.draft(); report=self.report(job,draft); report['scope_review']={}; self.assertEqual(job.review(job.start(),UID,draft,report,'test'),'revise')
 def test_duplicate_sentences_flagged(self):
    sentence='شرح فنی درباره انتخاب و کنترل ابزار در شرایط کار مشخص می‌شود.'
    self.assertTrue(q23.unit_issues('**محتوای نظری و فنی**\n'+sentence+'\n'+sentence,self.adequacy))
 def test_revision_author_uses_baseline(self):
    (self.d/'REVISION-2.3.json').unlink(); out=self.p/'output'; out.mkdir(); previous=out/'v22.md'; previous.write_text('# نمونه\n## مرحله\n### '+dict(self.load_units())[UID]+'\nمتن نسخه قبلی با محتوای ویژه.\n## پیوست‌ها\n### '+dict(self.load_units())[UID]+'\nپاسخ تمرین',encoding='utf-8'); rv.start(self.project,'revision','output/v22.md','synthetic revision',True); job=self.load(); self.assertIn('متن نسخه قبلی با محتوای ویژه',job.author(job.start(),UID,job.evidence(UID))); self.assertNotIn('پاسخ تمرین',job.quality['revision']['units'][UID]); self.assertTrue(previous.exists())
 def load_units(self):
    from docforge import competency as ct
    return ct.units(json.loads((self.p/'plan.json').read_text(encoding='utf-8')))
 def test_global_bibliography_and_stale_hash(self):
    job=self.load(); draft=self.draft(); state=job.start(); self.assertEqual(job.review(state,UID,draft,self.report(job,draft),'test'),'needs_expert'); out=self.p/'output'; out.mkdir(); md=draft+'\n## منابع و مآخذ\nSynthetic fixture reference\n## واژه‌نامه\nنمونه.\n[^testref]: Synthetic reference, page 1'; self.global_records(md); self.assertFalse(q23.global_check(self.project,job,out/'v.md',md,state)['issues']); self.assertTrue(q23.global_check(self.project,job,out/'v.md',md+'تغییر',state)['issues']); refs=rv.read(self.d/'REFERENCES-2.3.json'); vis=rv.read(self.d/'VISUAL-REGISTER-2.3.json'); refs['entries']={}; self.write_global(md,refs,vis); self.assertTrue(q23.global_check(self.project,job,out/'v.md',md,state)['issues'])
 def test_placeholder_is_not_expert_acceptance(self):
    self.spec['visual']={'required':True,'reason':'synthetic image','allow_placeholder':True}; self.save(); job=self.load(); draft=self.draft()+'\n> جایگاه تصویر [none-01]: نمای نمونه'; state=job.start(); self.assertEqual(job.review(state,UID,draft,self.report(job,draft),'test'),'needs_expert'); self.assertRaisesRegex(ValueError,'image slot',job.accept,state,UID,'human',True)
 def visual_fixture(self,mode):
    job=self.load(); draft=self.draft(); out=self.p/'output'; out.mkdir(); asset=out/'assets'; asset.mkdir(); im=asset/'example.png'; __import__('PIL.Image',fromlist=['Image']).new('RGB',(32,20),'navy').save(im)
    row={'id':'none-01','unit':UID,'mode':mode,'purpose':'synthetic visual decision for test','reason':'synthetic reason for asset in the unit'}
    if mode=='placeholder': draft+='\n> جایگاه تصویر [none-01]: نمای نمونه'; row['requested_view']='synthetic requested view for the fixture'
    else:
        draft+='\n![synthetic image](assets/example.png)\nشکل {#fig:example}: تصویرسازی آموزشی - Synthetic attribution'; row.update({'path':'assets/example.png','sha256':rv.sha(im),'rights_status':'cleared','rights_basis':'synthetic self-created test fixture','provenance':'synthetic test source','attribution':'Synthetic attribution','technical_review':{'pass':True,'reason':'Synthetic review declaration for the fixture'},'source_url':'https://example.org/image','illustrative_only':True,'safety_critical':False,'data_or_design_basis':'synthetic test image only'})
    state=job.start(); self.assertEqual(job.review(state,UID,draft,self.report(job,draft),'test'),'needs_expert'); md=draft+'\n## منابع و مآخذ\nSynthetic fixture reference\n## واژه‌نامه\nنمونه.\n[^testref]: Synthetic reference, page 1'; self.global_records(md); refs=rv.read(self.d/'REFERENCES-2.3.json'); vis={'schema':1,'items':[row]}; self.write_global(md,refs,vis); return job,state,out,md,refs,vis
 def test_visual_registry_valid_and_changed_asset(self):
    job,state,out,md,refs,vis=self.visual_fixture('engineered_diagram'); self.assertFalse(q23.global_check(self.project,job,out/'v.md',md,state)['issues']); (out/'assets/example.png').write_bytes(b'changed'); self.assertTrue(q23.global_check(self.project,job,out/'v.md',md,state)['issues'])
 def test_web_image_needs_rights(self):
    job,state,out,md,refs,vis=self.visual_fixture('web_photo'); self.assertFalse(q23.global_check(self.project,job,out/'v.md',md,state)['issues']); vis['items'][0]['rights_status']='unknown'; self.write_global(md,refs,vis); self.assertTrue(q23.global_check(self.project,job,out/'v.md',md,state)['issues'])
 def test_ai_image_safety_rejected(self):
    job,state,out,md,refs,vis=self.visual_fixture('ai_illustration'); self.assertFalse(q23.global_check(self.project,job,out/'v.md',md,state)['issues']); vis['items'][0]['safety_critical']=True; self.write_global(md,refs,vis); self.assertTrue(q23.global_check(self.project,job,out/'v.md',md,state)['issues'])
 def test_reserved_visual_pending(self):
    job,state,out,md,refs,vis=self.visual_fixture('placeholder'); result=q23.global_check(self.project,job,out/'v.md',md,state); self.assertFalse(result['issues']); self.assertEqual(result['pending_visuals'],['none-01']); self.assertFalse(result['publication_authorized'])
 def test_invalid_claims_block(self):
    job=self.load(); draft=self.draft(); report=self.report(job,draft); report['claims']=[]; self.assertEqual(job.review(job.start(),UID,draft,report,'test'),'revise')
if __name__=='__main__': unittest.main()
