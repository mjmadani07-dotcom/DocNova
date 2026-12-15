"""Non-destructive format migration of a registered, pre-field Word input."""
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from lxml import etree as ET

from . import fields, indexes
from .common import require, digest, write
from .intake import baseline
from .word import W, Word, style, txt, xml

def prose(body):
    keep=[]
    in_list=False
    for p in body:
        if style(p)=='BookletIndex': in_list=True
        if style(p)=='BookletFront': in_list=False
        if not in_list: keep.append((p.tag,txt(p)))
    return keep

def apply_fonts(root):
    names={'Liberation Serif':'Times New Roman','Noto Naskh Arabic':'B Lotus'}
    for props in root.iter(W+'rFonts'):
        for key,value in list(props.attrib.items()):
            if value in names:
                props.set(key,names[value])
            if key in (W+'asciiTheme',W+'hAnsiTheme',W+'cstheme',W+'eastAsiaTheme') and (
                props.get(W+'cs') in names.values() or props.get(W+'ascii') in names.values()):
                props.attrib.pop(key,None)

def transform(source,dest):
    word=Word(source)
    original=prose(word.body)
    b=list(word.body)
    heads=[i for i,p in enumerate(b) if style(p)=='BookletIndex']
    require([txt(b[i]) for i in heads]==fields.LABELS,'Only the four-index input layout is supported')
    require(not any((f.text or '').strip().startswith('TOC ') for f in word.body.iter(W+'instrText')),
            'Already has an outer TOC field')
    preface=next(i for i in range(heads[-1]+1,len(b)) if style(b[i])=='BookletFront')
    require(txt(b[preface]).replace('\u200c','')=='پیشگفتار','Unexpected index boundary')
    for ix in range(heads[0],preface):
        if ix in heads: continue
        row=b[ix]
        require(row.tag==W+'p' and not style(row) and not any(
            t.tag in (W+'drawing',W+'sectPr',W+'object',W+'pict',W+'footnoteReference') for t in row.iter()),
            'Unexpected object inside index')
        word.body.remove(row)
    native=any((n.text or '').strip().startswith('SEQ ') for n in word.body.iter(W+'instrText'))
    changed={'word/document.xml':word.body.getparent()}
    for path,data in word.raw.items():
        if re.fullmatch(r'word/(?:styles|settings|header\d+|footer\d+|footnotes|endnotes|numbering)\.xml',path):
            changed[path]=xml(data)
    fields.build(word.body,changed['word/settings.xml'],changed['word/styles.xml'],depth=2,legacy=not native)
    for root in changed.values():
        apply_fonts(root)
    buf=BytesIO()
    with ZipFile(source) as src,ZipFile(buf,'w') as dst:
        for part in src.infolist():
            name=part.filename
            new=ET.tostring(changed[name],encoding='UTF-8',xml_declaration=True,standalone=True) if name in changed else src.read(part)
            dst.writestr(part,new)
    write(dest,buf.getvalue())
    result=Word(dest)
    require(original==prose(result.body) and word.assets==result.assets,'Unexpected text or media change')
    fields.validate(result)

def review_copy(content,code,out):
    source,base=baseline(content,code)
    require(out.suffix.lower()=='.docx' and not out.exists() and out.resolve()!=source.resolve(),
            'Supply a new DOCX path. Never overwrite the registered source.')
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        temp=Path(tmp)/'copy.docx'
        transform(source,temp)
        indexes.populate(temp)
        result=Word(temp)
        require(prose(base.body)==prose(result.body) and base.assets==result.assets and
                list(base.units)==list(result.units),'Unexpected learning content change')
        total=fields.validate(result)
        write(out,temp.read_bytes())
    return dict(code=code,source_sha256=digest(source),sha256=digest(out),indexes=total,
                entries=len(indexes.anchors(result)),publication_authorized=False,status='FORMAT_REVIEW_COPY')
