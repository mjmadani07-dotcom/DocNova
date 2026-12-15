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

class NativeWordFields(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        (self.root/'assets').mkdir()
        Image.new('RGB',(140,80),(30,61,120)).save(self.root/'assets/flow.png')
        source=self.root/'sample.md'
        source.write_bytes(Path(__file__).with_name('fixtures').joinpath('indexes.md').read_bytes())
        self.file=self.root/'native.docx'
        booklet.convert(source,self.file)
        self.word=Word(self.file)
        self.entry=next(p for p in self.word.body if style(p)=='BookletEntry')

    def test_outer_fields_are_required(self):
        from docnova import fields
        self.assertEqual(fields.validate(self.word),4)
        for row in self.word.body:
            if style(row)=='BookletEntry':
                # Retaining the nested PAGEREFs cannot substitute for four TOCs.
                for node in row.iter(W+'instrText'):
                    if node.text.strip().startswith('TOC '):
                        node.text=' '
        with self.assertRaisesRegex(ValueError,'Invalid Word field'):
            fields.validate(self.word)

    def test_wrong_figure_source(self):
        from docnova import fields
        field=next(t for t in self.word.body.iter(W+'instrText') if 'CTFigure' in t.text and 'TOC' in t.text)
        field.text=field.text.replace('CTFigure','CTTable')
        with self.assertRaisesRegex(ValueError,'Invalid Word field'):
            fields.validate(self.word)

    def test_locked_index(self):
        from docnova import fields
        next(self.entry.iter(W+'fldChar')).set(W+'fldLock','1')
        with self.assertRaisesRegex(ValueError,'Locked'):
            fields.validate(self.word)

    def test_explicit_wrong_typeface_still_fails(self):
        r=next(r for r in self.entry.iter(W+'r') if r.find(W+'t') is not None)
        r.find(W+'rPr/'+W+'rFonts').set(W+'cs','Fallback')
        with self.assertRaisesRegex(ValueError,'Wrong target font'):
            delivery.validate_styles(self.word)

    def test_migrate_flat_indexes(self):
        from docnova import fields,upgrade
        from lxml import etree as ET
        from zipfile import ZipFile
        from docnova.word import txt
        b=self.word.body
        for p in list(b):
            if style(p)=='BookletEntry':
                p.clear()
                fields.put(fields.put(p,'r'),'t').text='Static row 1'
            else:
                for el in list(p.iter(W+'instrText')):
                    el.getparent().remove(el)
                for el in list(p.iter(W+'bookmarkStart')):
                    if el.get(W+'name','').startswith('DNTarget'):
                        el.getparent().remove(el)
        flat=self.root/'flat.docx'
        with ZipFile(self.file) as old,ZipFile(flat,'w') as new:
            for part in old.infolist():
                raw=old.read(part)
                if part.filename=='word/document.xml':
                    raw=ET.tostring(b.getparent(),encoding='utf8').replace(b'B Lotus',b'Noto Naskh Arabic')
                new.writestr(part,raw)
        upgraded=self.root/'updated.docx'
        upgrade.transform(flat,upgraded)
        result=Word(upgraded)
        self.assertEqual(fields.validate(result),4)
        self.assertNotIn('Static row',txt(result.body))
        self.assertNotIn(b'Noto Naskh Arabic',result.raw['word/document.xml'])
        self.assertEqual(upgrade.prose(b),upgrade.prose(result.body))
        self.assertEqual(result.assets,self.word.assets)
        with self.assertRaisesRegex(ValueError,'Already'):
            upgrade.transform(upgraded,self.root/'dup.docx')
