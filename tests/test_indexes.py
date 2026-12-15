"""Word and PDF checks using a synthetic booklet with four indexes."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from engine import booklet
from docnova import indexes, delivery
from docnova.word import Word, style, W

class RenderTests(unittest.TestCase):
    def test_dynamic_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'assets').mkdir()
            Image.new('RGB',(140,80),(30,61,120)).save(root/'assets/flow.png')
            source=root/'sample.md'
            source.write_bytes(Path(__file__).with_name('fixtures').joinpath('indexes.md').read_bytes())
            output=root/'proof.docx'
            booklet.convert(source,output)
            indexes.populate(output)
            word=Word(output)
            delivery.validate_styles(word)
            pdf=indexes.export(output,root)
            targets=indexes.locate(word,pdf)
            self.assertEqual(len(targets),16)
            self.assertEqual(sum(style(p)=='BookletIndex' for p in word.body),4)
            entry=next(p for p in word.body if style(p)=='BookletEntry')
            entry.find(W+'r/'+W+'t').text='999'
            with self.assertRaisesRegex(ValueError,'Stale page'):
                indexes.locate(word,pdf)
