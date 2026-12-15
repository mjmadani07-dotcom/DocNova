import json, tempfile, shutil, unittest
from pathlib import Path
import codex_workspace as ws
import codex_candidate as candidate
from docforge import harness,unit_workflow as wf
ROOT=Path(__file__).resolve().parents[1]
GOOD='**محتوای نظری و فنی**\nشرح روش.\n\n**مثال‌ها**\nمثال آموزشی.\n\n**تمرین با راهنما**\n**تمرین هدایت‌شده ۱**\nمسئله و راهنما.\n\n**تمرین مستقل**\nصورت مسئله.'
class WorkspaceTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
 def tearDown(self): self.tmp.cleanup()
 def test_create_resume_no_overwrite(self):
    shutil.copytree(ROOT/'plugins/docforge/skills',self.root/'plugins/docforge/skills'); p=ws.create(self.root,'D2T2','competency-training'); (p/'inputs/competency'/'sample.md').write_text('test content',encoding='utf-8'); self.assertEqual(ws.inventory(self.root,'D2T2')['inputs']['competency'],['inputs/competency/sample.md']); self.assertEqual(json.loads((p/'BRIEF.json').read_text())['target_pages'],80)
    with self.assertRaises(FileExistsError): ws.create(self.root,'D2T2','competency-training')
    self.assertTrue((p/'inputs/competency/sample.md').exists())
    with self.assertRaises(ValueError): ws.create(self.root,'../escape','competency-training')
 def fixture(self,pack):
    p=self.root/pack; shutil.copytree(ROOT/'examples/harness'/pack,p); cfg=json.loads((p/'project.json').read_text());
    for row in cfg['sources']: row['meta']['access']='external_allowed' # synthetic source, only for software test
    (p/'project.json').write_text(json.dumps(cfg,ensure_ascii=False),encoding='utf-8'); job=harness.load_job(p/'project.json'); state=job.start()
    for uid,_ in job.units:
        text=GOOD if pack=='competency-training' else 'شرح فرضی بخش گزارش.'; line=2 if text==GOOD else 1
        report={'findings':[],'claims':[],'coverage':[{'requirement_id':x,'covered':True,'draft_line':line,'draft_quote':text.splitlines()[line-1]} for x in job.required(uid)],'technical_review_complete':True,'editorial_review_complete':True}
        self.assertEqual(job.review(state,uid,text,report,'synthetic-test-reviewer'),'needs_expert')
    wf.save_state(p/'harness-state.json',state); return p,state
 def test_ordered_candidate_without_expert_approval(self):
    p,s=self.fixture('engineering-report'); text,record=candidate.assemble(p/'project.json'); self.assertIn('## داده‌ها و تحلیل',text); self.assertFalse(record['publication_authorized']); self.assertTrue(all(x['status']=='needs_expert' for x in record['units'].values()))
    self.assertEqual(json.loads((p/'harness-state.json').read_text()),s)
 def test_booklet_assembly(self):
    p,s=self.fixture('competency-training'); d=p/'work/planning/assembly'; d.mkdir(parents=True)
    (d/'front.md').write_text('## شناسنامه\n\nنمونه.\n\n## پیش‌گفتار\n\nمتن.',encoding='utf-8'); (d/'back.md').write_text('## منابع و مآخذ\n\nنمونه.\n\n## واژه‌نامه\n\nنمونه.',encoding='utf-8'); (d/'chapter-01-intro.md').write_text('**هدف یادگیری**\n\nهدف.\n\n**مقدمه**\n\nمتن.\n\n**دانش‌ها**\n\n- اصول کنترل کالیبراسیون',encoding='utf-8'); (d/'chapter-01-summary.md').write_text('**جمع‌بندی فصل**\n\nمرور.',encoding='utf-8')
    text,record=candidate.assemble(p/'project.json'); self.assertIn('### اصول کنترل کالیبراسیون',text); self.assertFalse(record['global_qa_complete']); self.assertEqual(len(record['assembly_part_hashes']),4)
 def test_blocked_unit_refuses_candidate(self):
    p,s=self.fixture('engineering-report'); s['units']['purpose']['status']='blocked'; wf.save_state(p/'harness-state.json',s)
    with self.assertRaises(ValueError): candidate.assemble(p/'project.json')
 def test_private_source_refuses_candidate(self):
    p,s=self.fixture('engineering-report'); cfg=json.loads((p/'project.json').read_text()); cfg['sources'][0]['meta']['access']='local_only'; (p/'project.json').write_text(json.dumps(cfg),encoding='utf-8')
    with self.assertRaisesRegex(ValueError,'local_only'): candidate.assemble(p/'project.json')
 def test_tampered_unit_refuses_candidate(self):
    p,s=self.fixture('engineering-report'); s['units']['purpose']['attempts'][0]['draft']+='تغییر'; wf.save_state(p/'harness-state.json',s)
    with self.assertRaisesRegex(ValueError,'binding'): candidate.assemble(p/'project.json')
if __name__=='__main__': unittest.main()
