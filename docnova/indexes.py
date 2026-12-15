"""Resolve cached Word indexes from real PDF named destinations until stable."""
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile
from lxml import etree
from .common import require, write
from . import fields
from .word import Word, W, txt, style

def export(docx,folder):
    binary=shutil.which('soffice') or shutil.which('libreoffice')
    require(binary,'LibreOffice needed for the page proof')
    profile=(folder/'profile').resolve().as_uri()
    options='pdf:writer_pdf_Export:{"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"}}'
    pdf=folder/(docx.stem+'.pdf')
    pdf.unlink(missing_ok=True)
    subprocess.run([binary,'-env:UserInstallation='+profile,'--headless','--convert-to',options,
                    '--outdir',str(folder.resolve()),str(docx.resolve())],check=True,timeout=240,capture_output=True)
    require(pdf.is_file(),'PDF not produced')
    return pdf

def anchors(word):
    result={}
    fields.validate(word)
    for element in word.body:
        if any(e.get(W+'name','').startswith('DNTarget') for e in element.iter(W+'bookmarkStart')):
            keys=[b.get(W+'name') for b in element.iter(W+'bookmarkStart')
                  if (b.get(W+'name') or '').startswith('DNTarget')]
            require(len(keys)==1 and keys[0] not in result,'Missing or duplicate page anchor')
            result[keys[0]]=txt(element)
    require(result,'Missing index targets')
    return result

def locate(word,pdf,refresh=False):
    import fitz
    with fitz.open(pdf) as document:
        names=document.resolve_names()
        count=document.page_count
    labels=anchors(word)
    pages={}
    for p in word.body:
        if style(p)!='BookletEntry':
            continue
        link=p.find(W+'hyperlink')
        key=link.get(W+'anchor') if link is not None else None
        require(key in labels and key not in pages and txt(link).strip(' …')==labels[key].strip(' …'),
                'Incorrect or duplicate index label')
        entry='DNEntry'+key[8:]
        require(key in names and entry in names,'Missing PDF bookmarks. Check LibreOffice export.')
        target=names[key]['page']+1
        index=names[entry]['page']+1
        require(1<=target<=count and 1<=index<=count and target!=index,'Invalid page destination')
        codes=[t for t in p.iter(W+'instrText') if 'PAGEREF' in (t.text or '')]
        require(len(codes)==1 and codes[0].text.split()[1]==key,'Word and PDF anchors disagree')
        cached=p.findall(W+'r/'+W+'t')
        require(len(cached)==1,'Expected one cached destination')
        if refresh:
            cached[0].text=str(target)
        require(cached[0].text==str(target),'Stale page number for '+key)
        pages[key]=dict(actual=target,index_page=index,listed=target,label=labels[key])
    require(set(labels)==set(pages),'Incomplete rendered indexes')
    return pages

def populate(docx):
    with tempfile.TemporaryDirectory(dir=docx.parent) as tmp:
        folder=Path(tmp)
        for attempt in range(5):
            pdf=export(docx,folder)
            word=Word(docx)
            pages=locate(word,pdf,refresh=True)
            if attempt and pages==last:
                locate(Word(docx),pdf)
                return
            last=pages
            tree=word.body.getroottree()
            data=etree.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
            tmpfile=folder/'indexed.docx'
            with ZipFile(docx) as old, ZipFile(tmpfile,'w') as new:
                for entry in old.infolist():
                    new.writestr(entry,data if entry.filename=='word/document.xml' else old.read(entry))
            write(docx,tmpfile.read_bytes(),True)
    raise ValueError('Index pagination did not stabilize')
