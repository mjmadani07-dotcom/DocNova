"""Read Word stories without executing macros. Preserve the original OPC package."""
import re
import zipfile
from lxml import etree as ET
from .common import require, sha, norm

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def xml(data):
    return ET.fromstring(data,parser=ET.XMLParser(resolve_entities=False,no_network=True))

def txt(elem):
    return ''.join(t.text or '' for t in elem.iter(W+'t'))

def style(p):
    e = p.find(W+'pPr/'+W+'pStyle')
    return '' if e is None else e.get(W+'val','')

class Word:
    def __init__(self,path):
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            require(len(set(names))==len(names) and sum(i.file_size for i in z.infolist())<180_000_000,
                    'Ambiguous or oversized Word package')
            require(z.testzip() is None and not any('vbaproject' in n.lower() for n in names),'Damaged or macro-enabled Word')
            self.raw = {n:z.read(n) for n in names if n.startswith('word/')}
        self.body = xml(self.raw['word/document.xml']).find(W+'body')
        self.assets = {n:sha(v) for n,v in self.raw.items() if n.startswith('word/media/')}
        self.other = {}
        for n,b in self.raw.items():
            if re.fullmatch(r'word/(?:footer\d+|header\d+|footnotes|endnotes|comments\d*)\.xml',n):
                self.other[n] = xml(b)
        self.units = {}
        self.chapters = []
        self.objects = {}
        self.paras = []
        current = 'front'
        j = 0
        for block in self.body:
            paragraph = block.tag==W+'p'
            plain = txt(block)
            if paragraph and style(block)=='Heading1':
                self.chapters.append(plain)
                j = 0
                current = 'chapter'
            if paragraph and style(block)=='Heading2':
                j += 1
                current = f'S{len(self.chapters):02d}-K{j:02d}'
                self.units[current] = {'title':plain,'paragraphs':[]}
            if paragraph and (style(block) in ('BookletFront','BookletAppendix','BookletIndex') or
                    norm(plain) in ['منابع و مآخذ','واژه نامه','پیوست ها']):
                current = 'outside'
            if plain:
                self.paras.append((current,plain))
            if current in self.units:
                if block.tag==W+'tbl':
                    rows=[' | '.join(txt(c) for c in r.findall(W+'tc')) for r in block.findall(W+'tr')]
                    self.units[current]['paragraphs'].extend(rows)
                elif plain and style(block)!='Heading2':
                    self.units[current]['paragraphs'].append(plain)
        for i,t in enumerate(self.body.iter(W+'tbl'),1):
            self.objects[f'table:{i}']=sha(ET.tostring(t))
        for n,h in self.assets.items():
            self.objects['media:'+n.split('/')[-1]]=h

    def unit_body(self,uid):
        return '\n'.join(self.units[uid]['paragraphs'])

    def mapping(self,units,aliases=None):
        require(list(self.units)==[uid for uid,_ in units],'Unit count or chapter mismatch')
        for uid,title in units:
            actual=norm(self.units[uid]['title'])
            if norm(title)!=actual:
                pair=(aliases or {}).get(uid,{})
                require(actual==norm(pair.get('docx','')) and norm(title)==norm(pair.get('plan','')),
                        f'Heading differs from standard: {uid}')
            require(self.unit_body(uid).strip(),f'Missing unit body {uid}')
        return {uid:self.unit_body(uid) for uid,_ in units}

def inspect(path):
    word=Word(path)
    editions=[p[:85] for _,p in word.paras[:28] if p.startswith('ویرایش')]
    toc_count=sum((n.text or '').strip().startswith('TOC ') for n in word.body.iter(W+'instrText'))
    return dict(toc_fields=toc_count,sha256=sha(path.read_bytes()),chapters=len(word.chapters),units=len(word.units),
                tables=len(list(word.body.iter(W+'tbl'))),media=len(word.assets),
                editions=editions,status='REVISION_INPUT',publication_authorized=False)
