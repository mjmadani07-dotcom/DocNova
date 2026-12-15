import tempfile,unittest,json
from pathlib import Path
from docforge import revision23 as r
class RevisionTests(unittest.TestCase):
 def setUp(self):
    self.t=tempfile.TemporaryDirectory(); self.p=Path(self.t.name); self.project=self.p/'project.json'; self.project.write_text('{}'); (self.p/'output').mkdir(); self.b=self.p/'output/v.md'; self.b.write_text('# title\n## chapter\n### knowledge\nprior text\n## پیوست‌ها\n### knowledge\nanswer',encoding='utf-8')
 def tearDown(self): self.t.cleanup()
 def test_explicit_revision(self):
    rec=r.start(self.project,'revision','output/v.md','requested by user',True); self.assertEqual(r.load(self.project,[('S01-K01','knowledge')])['units']['S01-K01'],'prior text'); self.assertTrue(self.b.exists()); self.assertEqual(rec['baseline']['sha256'],r.sha(self.b))
 def test_no_silent_restart(self):
    self.assertRaisesRegex(ValueError,'Prior outputs',r.start,self.project,'new',reason='new'); self.assertRaisesRegex(ValueError,'permission',r.start,self.project,'revision','output/v.md','reason',False)
 def test_pdf_not_baseline(self):
    f=self.p/'output/only.pdf'; f.write_bytes(b'PDF'); self.assertRaisesRegex(ValueError,'Markdown',r.start,self.project,'revision','output/only.pdf','reason',True)
 def test_asset_binding(self):
    a=self.p/'output/assets'; a.mkdir(); (a/'a.png').write_bytes(b'synthetic asset'); self.b.write_text('# title\n## chapter\n### knowledge\n![image](assets/a.png)',encoding='utf-8'); rec=r.start(self.project,'revision','output/v.md','reason',True); s=self.p/rec['baseline']['snapshot']; (s.parent/'assets/a.png').write_bytes(b'changed'); self.assertRaisesRegex(ValueError,'asset changed',r.load,self.project,[('S01-K01','knowledge')])
 def test_archive_preserves_outputs(self):
    r.start(self.project,'revision','output/v.md','reason',True); (self.p/'harness-state.json').write_text('prior state'); (self.p/'harness-work').mkdir(); (self.p/'harness-work/old.txt').write_text('prior work'); dest=r.archive_checkpoint(self.project,True); self.assertEqual((dest/'harness-state.json').read_text(),'prior state'); self.assertTrue((dest/'harness-work/old.txt').exists()); self.assertTrue(self.b.exists()); self.assertFalse((self.p/'harness-state.json').exists())
 def test_wrong_mapping_rejected(self):
    r.start(self.project,'revision','output/v.md','reason',True); self.assertRaises(ValueError,r.load,self.project,[('S01-K01','different title')])
if __name__=='__main__': unittest.main()
