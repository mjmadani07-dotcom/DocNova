"""Diagnostic for learner DOCX. Reports metrics and warnings; never certifies release."""
from __future__ import annotations
import argparse,json,re,zipfile,hashlib
from pathlib import Path
from lxml import etree
from docforge.codex_quality import word_count,IMPERATIVE
from docforge.competency import LABELS
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','a':'http://schemas.openxmlformats.org/drawingml/2006/main','ep':'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'}

def inspect(path):
    p=Path(path); result={'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'release_approved':False,'notes':['Word page metadata is cached, not independently verified pagination.','Regex and structural metrics do not prove scientific accuracy, completeness or style.']}
    with zipfile.ZipFile(p) as z:
        d=etree.fromstring(z.read('word/document.xml')); names=z.namelist(); app=etree.fromstring(z.read('docProps/app.xml')) if 'docProps/app.xml' in names else None
        result['cached_word_pages']=app.findtext('ep:Pages',namespaces=NS) if app is not None else None
        paragraphs=[]; theory=[]; active=False; current=''; units=[]; unit=None; commands=[]
        for par in d.xpath('/w:document/w:body/w:p',namespaces=NS):
            t=''.join(par.xpath('.//w:t/text()',namespaces=NS)).strip(); style=par.xpath('./w:pPr/w:pStyle/@w:val',namespaces=NS); style=style[0] if style else ''; paragraphs.append(t)
            if style=='Heading2': current=t; unit={'title':t,'theory_words':0,'imperatives':[]}; units.append(unit); active=False
            elif style in {'Heading1','BookletFront','BookletAppendix','BookletIndex'}: active=False; unit=None
            if t==LABELS[0]: active=True; continue
            if t in LABELS[1:] or t=='جمع‌بندی فصل': active=False
            if active and t:
                theory.append(t)
                if unit: unit['theory_words']+=word_count(t)
                if not t.startswith(('هشدار ایمنی:','هشدار ایمنی','«')) and style!='Caption' and IMPERATIVE.search(t):
                    row={'unit':current,'text':t[:350]}; commands.append(row)
                    if unit: unit['imperatives'].append(t[:350])
        fields=d.xpath('//w:instrText/text()',namespaces=NS); alltext='\n'.join(paragraphs)
        result.update({'body_word_count_including_tables':word_count(' '.join(d.xpath('//w:t/text()',namespaces=NS))),'chapter_heading_count':len(d.xpath('/w:document/w:body/w:p[w:pPr/w:pStyle/@w:val="Heading1"]',namespaces=NS)),'knowledge_units':units,'theory_words':word_count(' '.join(theory)),'theory_imperative_paragraphs':commands,'tables':len(d.xpath('//w:tbl',namespaces=NS)),'drawings':len(d.xpath('//w:drawing',namespaces=NS)),'equations':len(d.xpath('//m:oMath',namespaces=NS)),'native_footnote_references':len(d.xpath('//w:footnoteReference',namespaces=NS)),'ref_fields':sum(f.strip().startswith('REF ') for f in fields),'toc_fields':sum(f.strip().startswith('TOC ') for f in fields),'repetitive_example_openings':alltext.count('در این مثال آموزشی'),'possible_broken_section_references':re.findall(r'[^.\n]{0,80}(?:بخش ششم|بخش پنجم|بخش هفتم)[^.\n]{0,80}',alltext)})
        result['duplicate_reference_labels']=re.findall(r'(?:جدول\s+جدول|شکل\s+شکل)',alltext)
        result['tables_without_repeating_header']=sum(not bool(t.xpath('./w:tr[1]/w:trPr/w:tblHeader[not(@w:val) or @w:val="1" or @w:val="true" or @w:val="on"]',namespaces=NS)) for t in d.xpath('//w:tbl',namespaces=NS))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('docx'); parser.add_argument('--output'); a=parser.parse_args(); r=inspect(a.docx); text=json.dumps(r,ensure_ascii=False,indent=2)
    if a.output:
        p=Path(a.output); p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf-8') as f: f.write(text+'\n')
    else: print(text)
if __name__=='__main__': main()
