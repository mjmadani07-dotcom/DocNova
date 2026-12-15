# -*- coding: utf-8 -*-
"""Professional competency booklet converter; booklet rendering adapter using DocForge canonical engine."""
from __future__ import annotations
import argparse, copy, json, os, re, sys, tempfile
from pathlib import Path
from collections import Counter
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from docx.shared import Cm, Pt, RGBColor
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree
from markdown_it import MarkdownIt
HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path: sys.path.insert(0,str(HERE.parent))
from engine import converter as base
SPYDER_INPUT_MD_PATH = r""
SPYDER_OUTPUT_DOCX_PATH = None
SPYDER_PROFILE = "competency_training"
SPYDER_CONFIG_PATH = None
SPYDER_PROCESSING_MODE = "fast"
SPYDER_USE_FILE_DIALOG = True
SPECIAL = {'شناسنامه','پیش‌گفتار','پیش گفتار','منابع و مآخذ','واژه‌نامه','واژه نامه','پیوست‌ها','پیوست ها'}
CAP = re.compile(r'^\s*(جدول|شکل)\s+\{#(tbl|fig):([A-Za-z0-9-]+)\}:\s*(\S.*?)\s*$')
REF = re.compile(r'\[@(tbl|fig):([A-Za-z0-9-]+)\]')
NOTE = re.compile(r'\[\^([A-Za-z0-9-]+)\]')
DEF = re.compile(r'^\[\^([A-Za-z0-9-]+)\]:\s*(\S.*?)\s*$')
MARK = re.compile(r'CTTOKEN\d{6}END')


def require(ok, msg):
    if not ok: raise ValueError(msg)


def preflight(raw, source):
    issues=base.inspect_markdown_source(raw)
    require(not issues, base.format_preflight_issues(issues))
    require(not MARK.search(raw), 'نشانگر داخلی در منبع مجاز نیست')
    lines=raw.splitlines(); first=next((i for i,l in enumerate(lines) if l.strip()),-1)
    require(first>=0 and re.match(r'^#\s+\S',lines[first]),'سطر نخست باید عنوان دقیق با # باشد')
    title=lines[first][2:].strip(); meta={}; notes={}; caps={}; tokens={}; out=[]
    def marker(kind,value):
        key=f'CTTOKEN{len(tokens)+1:06}END'; tokens[key]=(kind,value); return key
    def neighbor(i,d):
        j=i+d
        while 0<=j<len(lines) and not lines[j].strip(): j+=d
        return lines[j].strip() if 0<=j<len(lines) else ''
    fenced=False; fence=''; chapters=0; appendix=0; area=''; seen=[]; started=False
    for i,line in enumerate(lines):
        if i<=first: continue
        s=line.strip(); fm=re.match(r'^\s*(`{3,}|~{3,})',line)
        if fm:
            if not fenced: fenced=True; fence=fm[1][0]
            elif fm[1][0]==fence: fenced=False
            out.append(line); continue
        if fenced: out.append(line); continue
        if not started and not s: continue
        if not started and re.match(r'^\*\*[^*]+:\*\*\s*.+$',s):
            k,v=s.split(':**',1); meta[k[2:].strip()]=v.strip(); continue
        started=True
        d=DEF.fullmatch(line)
        if d:
            require(d[1] not in notes, f'پانویس تکراری: {d[1]}'); notes[d[1]]=d[2]; continue
        if s.startswith('[^') and ']:' in s: raise ValueError(f'تعریف پانویس نامعتبر در خط {i+1}')
        h=re.match(r'^(#{1,6})\s+(.+)$',line)
        if h:
            level=len(h[1]); name=h[2].strip()
            require(2<=level<=4,f'سطح عنوان نامعتبر در خط {i+1}')
            if level==2:
                area=name; seen.append(name)
                if name not in SPECIAL: chapters+=1
            elif area in {'پیوست‌ها','پیوست ها'} and level==3: appendix+=1
            elif area in SPECIAL: require(level==3 and area in {'پیوست‌ها','پیوست ها'},f'عنوان فرعی نامعتبر در {area}')
            out.append('#'*(level-1)+' '+name); continue
        c=CAP.fullmatch(line)
        if c:
            kind, typ, ident, desc=c.groups(); key=f'{typ}:{ident}'
            require((kind=='جدول')==(typ=='tbl'),f'نوع عنوان ناسازگار: {key}')
            require(key not in caps,f'شناسه تکراری: {key}')
            require(neighbor(i,1).startswith('|') if typ=='tbl' else bool(re.match(r'^!\[.*\]\(',neighbor(i,-1))),f'عنوان بدون عنصر: {key}')
            caps[key]=(kind,typ,desc,chapters if area not in SPECIAL else 0,appendix if area in {'پیوست‌ها','پیوست ها'} else 0)
            out.extend(['',marker('caption',key),'']); continue
        require('{#tbl:' not in s and '{#fig:' not in s,f'عنوان نامعتبر در خط {i+1}')
        # A REF result already contains its Persian type label. Normalize only the matching literal prefix.
        line=re.sub(r'(?<![\w\u200c])جدول[ \t\u00a0]+(?=\[@tbl:)', '', line)
        line=re.sub(r'(?<![\w\u200c])شکل[ \t\u00a0]+(?=\[@fig:)', '', line)
        line=REF.sub(lambda m: marker('ref',f'{m[1]}:{m[2]}'),line)
        line=NOTE.sub(lambda m: marker('note',m[1]),line)
        require('[@tbl:' not in line and '[@fig:' not in line and '[^' not in line,f'ارجاع نامعتبر در خط {i+1}')
        out.append(line)
    require(not fenced,'بلوک کد بسته نشده است')
    require(seen and seen[0]=='شناسنامه','شناسنامه باید نخستین بخش باشد')
    require(len(seen)>1 and seen[1] in {'پیش‌گفتار','پیش گفتار'},'پیش‌گفتار باید پس از شناسنامه باشد')
    require(chapters>0,'فصل آموزشی یافت نشد')
    require(len(seen)==len(set(seen)),'عنوان اصلی تکراری است')
    for kind,key in tokens.values():
        if kind=='ref': require(key in caps,f'ارجاع حل‌نشده: {key}')
        if kind=='note': require(key in notes,f'پانویس تعریف نشده: {key}')
    used={v for k,v in tokens.values() if k=='note'}
    require(set(notes)==used,'پانویس بدون ارجاع: '+', '.join(set(notes)-used))
    body='\n'.join(out)+'\n'
    md=MarkdownIt('commonmark',{'html':True}).enable(['table','strikethrough'])
    parsed=md.parse(body); table_count=sum(t.type=='table_open' for t in parsed); imgs=[]
    for t in parsed:
        for child in t.children or []:
            if child.type=='image':
                src=child.attrGet('src'); p=Path(src)
                require(not p.is_absolute() and p.parts and '..' not in p.parts, f'مسیر تصویر باید نسبی و در پوشه منبع باشد: {src}')
                require((source.parent/p).is_file(),f'تصویر مفقود: {src}'); imgs.append(src)
    require(table_count==sum(v[1]=='tbl' for v in caps.values()),'همه جدول‌ها باید عنوان و شناسه داشته باشند')
    require(len(imgs)==sum(v[1]=='fig' for v in caps.values()),'همه تصاویر باید عنوان و شناسه داشته باشند')
    return title,meta,body,notes,caps,tokens


def el(tag, **attrs):
    x=OxmlElement('w:'+tag)
    for k,v in attrs.items(): x.set(qn('w:'+k),str(v))
    return x


def add_field(p, instruction, cached=''):
    for child in (el('fldChar',fldCharType='begin'),el('instrText'),el('fldChar',fldCharType='separate')):
        if child.tag==qn('w:instrText'): child.text=' '+instruction+' '; child.set(qn('xml:space'),'preserve')
        p.add_run()._r.append(child)
    if cached: p.add_run(cached)
    p.add_run()._r.append(el('fldChar',fldCharType='end'))


def add_numbering(doc):
    root=doc.part.numbering_part.element
    aid=max([int(n.get(qn('w:abstractNumId'))) for n in root.findall(qn('w:abstractNum'))]+[-1])+1
    nid=max([int(n.get(qn('w:numId'))) for n in root.findall(qn('w:num'))]+[0])+1
    abstract=el('abstractNum',abstractNumId=aid); abstract.append(el('multiLevelType',val='multilevel'))
    for i in range(3):
        lvl=el('lvl',ilvl=i); lvl.append(el('start',val=1)); lvl.append(el('numFmt',val='decimal'))
        lvl.append(el('pStyle',val=doc.styles[f'Heading {i+1}'].style_id)); lvl.append(el('suff',val='space'))
        lvl.append(el('lvlText',val=('فصل %1' if i==0 else '-'.join('%'+str(j+1) for j in range(i+1)))+'\u00a0'))
        lvl.append(el('lvlJc',val='right')); abstract.append(lvl)
    pos=next((i for i,x in enumerate(root) if x.tag==qn('w:num')),len(root)); root.insert(pos,abstract)
    num=el('num',numId=nid); num.append(el('abstractNumId',val=aid)); root.append(num)
    for i in range(3):
        doc.styles[f'Heading {i+1}'].font.color.rgb=RGBColor.from_string('222222')
        np=doc.styles[f'Heading {i+1}']._element.get_or_add_pPr().get_or_add_numPr(); np.get_or_add_ilvl().val=i; np.get_or_add_numId().val=nid
    return nid


def set_num(p,nid,level):
    np=p._p.get_or_add_pPr().get_or_add_numPr(); np.get_or_add_ilvl().val=level; np.get_or_add_numId().val=nid


def font(p,cfg,size,bold=False):
    for run in p.runs:
        if run._r.xpath('.//w:drawing'): continue
        rtl=bool(re.search(r'[\u0600-\u06ff]',run.text)) or bool(run._r.xpath('./w:rPr/w:rtl[@w:val="1"]'))
        base.set_run_font(run,font_name=cfg['persian_font'] if rtl else cfg['latin_font'],size=size if rtl or size!=cfg['body_size'] else cfg['latin_body_size'],rtl=rtl,bold=True if bold else None,color='222222')


def paragraph_style(doc,name,size,cfg):
    s=doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH) if name not in doc.styles else doc.styles[name]
    s.base_style=doc.styles['Normal']; s.font.name=cfg['persian_font']; s.font.size=Pt(size); s.font.bold=True
    s.paragraph_format.keep_with_next=True; s.paragraph_format.space_after=Pt(6)
    s.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    s.font.color.rgb=RGBColor.from_string('222222')
    base._get_or_add(s._element.get_or_add_pPr(),'w:bidi').set(qn('w:val'),'1')
    return s


def make_notes(doc, note_items, cfg):
    if not note_items: return
    root=OxmlElement('w:footnotes')
    for nid,typ in [(-1,'separator'),(0,'continuationSeparator')]:
        n=el('footnote',id=nid,type=typ); p=el('p'); r=el('r'); r.append(el(typ)); p.append(r); n.append(p); root.append(n)
    for nid,txt in note_items:
        n=el('footnote',id=nid); p=el('p'); ppr=el('pPr'); ppr.append(el('pStyle',val='FootnoteText')); ppr.append(el('bidi',val=1)); p.append(ppr)
        r=el('r'); rpr=el('rPr'); rpr.append(el('rStyle',val='FootnoteReference')); r.append(rpr); r.append(el('footnoteRef')); p.append(r)
        r=el('r'); rpr=el('rPr'); rpr.append(el('rFonts',ascii=cfg['latin_font'],hAnsi=cfg['latin_font'],cs=cfg['persian_font'])); rpr.append(el('sz',val=round(2*cfg['footnote_size']))); rpr.append(el('szCs',val=round(2*cfg['footnote_size']))); r.append(rpr); t=el('t'); t.set(qn('xml:space'),'preserve'); t.text=' '+txt; r.append(t); p.append(r); n.append(p); root.append(n)
    for name,typ in [('Footnote Text',WD_STYLE_TYPE.PARAGRAPH),('Footnote Reference',WD_STYLE_TYPE.CHARACTER)]:
        s=doc.styles.add_style(name,typ) if name not in doc.styles else doc.styles[name]
        s.font.name=cfg['persian_font']; s.font.size=Pt(cfg['footnote_size']);
        if typ==WD_STYLE_TYPE.CHARACTER: s.font.superscript=True
    part=Part(PackURI('/word/footnotes.xml'),'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml',etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True),doc.part.package)
    doc.part.relate_to(part,RT.FOOTNOTES)


def replace_markers(doc, tokens, targets, notes, cfg):
    count=Counter(); note_items=[]
    for t in list(doc._element.xpath('.//w:t')):
        text=t.text or ''
        if not MARK.search(text): continue
        r=t.getparent(); p=r.getparent()
        require(r.tag==qn('w:r') and p.tag==qn('w:p'),'نشانگر در ساختار پشتیبانی‌نشده')
        pos=p.index(r); props=r.find(qn('w:rPr')); parts=[]; last=0
        for m in MARK.finditer(text):
            def text_run(s):
                rr=el('r');
                if props is not None: rr.append(copy.deepcopy(props))
                tt=el('t'); tt.set(qn('xml:space'),'preserve'); tt.text=s; rr.append(tt); return rr
            if m.start()>last: parts.append(text_run(text[last:m.start()]))
            k,v=tokens[m[0]]; count[m[0]]+=1
            if k=='ref':
                bm, label=targets[v]; tmp=doc.add_paragraph(); add_field(tmp,'REF '+bm+' \\h',label); font(tmp,cfg,cfg['body_size']); parts.extend(x for x in list(tmp._p) if x.tag==qn('w:r')); tmp._p.getparent().remove(tmp._p)
            elif k=='note':
                nid=len(note_items)+1; note_items.append((nid,notes[v])); rr=el('r'); rp=el('rPr'); rp.append(el('rStyle',val='FootnoteReference')); rr.append(rp); rr.append(el('footnoteReference',id=nid)); parts.append(rr)
            else: raise ValueError('عنوان عنصر در محل نامعتبر')
            last=m.end()
        if last<len(text): parts.append(text_run(text[last:]))
        p.remove(r)
        for j,part in enumerate(parts): p.insert(pos+j,part)
    for marker,(k,v) in tokens.items():
        if k!='caption': require(count[marker]==1,f'نشانگر {marker} به‌درستی تبدیل نشد')
    make_notes(doc,note_items,cfg)


def postprocess(doc,title,meta,caps,tokens,notes,cfg):
    n=add_numbering(doc); chapter=0; area=''; appidx=0; preface=None; appendix_count=0; heading_sizes={1:18,2:15,3:13}
    for name,size in [('Booklet Front',16),('Booklet Appendix',15),('Booklet Index',16)]: paragraph_style(doc,name,size,cfg)
    normal=doc.styles['Normal']; normal.paragraph_format.line_spacing=cfg['line_spacing']; normal.paragraph_format.space_after=Pt(cfg['paragraph_after']); normal.paragraph_format.widow_control=True
    for p in list(doc.paragraphs):
        style=p.style.name; txt=p.text.strip()
        if style=='Heading 1':
            area=txt
            if txt in SPECIAL:
                p.style='Booklet Front'; p.paragraph_format.page_break_before=True; font(p,cfg,16,True)
                if txt in {'پیش‌گفتار','پیش گفتار'}: preface=p
            else:
                chapter+=1; set_num(p,n,0); p.paragraph_format.page_break_before=True; font(p,cfg,18,True)
        elif style in {'Heading 2','Heading 3'}:
            if area in {'پیوست‌ها','پیوست ها'}:
                p.style='Booklet Appendix'; appendix_count+=1; font(p,cfg,15,True)
            else:
                level=int(style[-1]); set_num(p,n,level-1); font(p,cfg,heading_sizes[level],True)
        elif txt and not MARK.fullmatch(txt) and not p._p.xpath('.//w:drawing | .//m:oMath | ./w:pPr/w:numPr'):
            base.set_paragraph_alignment(p,WD_ALIGN_PARAGRAPH.JUSTIFY,rtl=True); p.paragraph_format.line_spacing=cfg['line_spacing']; p.paragraph_format.space_before=Pt(0); p.paragraph_format.space_after=Pt(cfg['paragraph_after']); p.paragraph_format.first_line_indent=Cm(0 if all(r.bold for r in p.runs) else cfg['first_line_cm']); font(p,cfg,cfg['body_size'])
    require(preface is not None,'پیش‌گفتار در خروجی یافت نشد')
    counters=Counter(); targets={}; found=set()
    for p in list(doc.paragraphs):
        tok=p.text.strip()
        if tok not in tokens or tokens[tok][0]!='caption': continue
        key=tokens[tok][1]; kind,typ,desc,chapter,app=caps[key]; found.add(key)
        scope=('chapter',chapter) if chapter else ('appendix',app) if app else ('front',0)
        counters[(scope,typ)]+=1; value=counters[(scope,typ)]; prefix=str(chapter) if chapter else 'پ'+str(app) if app else 'آ'
        label=f'{kind} {prefix}-{value}'; bm='CT_'+str(len(targets)+1); targets[key]=(bm,label)
        # Verify adjacency to actual rendered object; blank paragraphs allowed.
        sibling=p._p.getnext() if typ=='tbl' else p._p.getprevious()
        while sibling is not None and sibling.tag==qn('w:p') and not sibling.xpath('.//w:t[normalize-space()] | .//w:drawing | .//m:oMath'):
            sibling=sibling.getnext() if typ=='tbl' else sibling.getprevious()
        require(sibling is not None and (sibling.tag==qn('w:tbl') if typ=='tbl' else bool(sibling.xpath('.//w:drawing'))),f'عنصر واقعی کنار عنوان پیدا نشد: {key}')
        p.clear(); p.style='Caption'; p.paragraph_format.space_before=Pt(4); p.paragraph_format.space_after=Pt(4); p.paragraph_format.first_line_indent=Cm(0); p.paragraph_format.keep_with_next=(typ=='tbl'); p.paragraph_format.keep_together=True
        if typ=='fig':
            from docx.text.paragraph import Paragraph
            Paragraph(sibling,p._parent).paragraph_format.keep_with_next=True
        bid=str(10000+len(targets)); p._p.append(el('bookmarkStart',id=bid,name=bm)); p.add_run(kind+' ')
        if chapter: add_field(p,'STYLEREF 1 \\s',str(chapter))
        else: p.add_run(prefix)
        p.add_run('-'); seq='CTTable' if typ=='tbl' else 'CTFigure'; add_field(p,'SEQ '+seq+(' \\s 1' if chapter else ' \\r 1' if value==1 else ''),str(value)); p._p.append(el('bookmarkEnd',id=bid)); p.add_run(': '+desc); font(p,cfg,cfg['caption_size'],True)
    require(found==set(caps),'بعضی عنوان‌ها در تبدیل حفظ نشده‌اند')
    replace_markers(doc,tokens,targets,notes,cfg)
    # Cover and front indexes: no fabricated page numbers.
    first=doc.paragraphs[0]
    for txt,size in [(cfg['cover_type'],18),(title,24)]+[(k+': '+v,13) for k,v in meta.items()]:
        p=first.insert_paragraph_before(txt); base.set_paragraph_alignment(p,WD_ALIGN_PARAGRAPH.CENTER,rtl=True); p.paragraph_format.space_before=Pt(28 if size==24 else 12); font(p,cfg,size,True)
    indexes=[('فهرست مطالب','TOC \\o "1-3" \\t "Booklet Front,1,Booklet Appendix,2" \\h \\z')]
    if any(v[1]=='tbl' for v in caps.values()): indexes.append(('فهرست جداول','TOC \\c "CTTable" \\h \\z'))
    if any(v[1]=='fig' for v in caps.values()): indexes.append(('فهرست شکل‌ها','TOC \\c "CTFigure" \\h \\z'))
    if appendix_count: indexes.append(('فهرست پیوست‌ها','TOC \\t "Booklet Appendix,1" \\h \\z'))
    # Build navigable results as well as dynamic fields for readers that
    # do not refresh empty Word tables of contents when opening a document.
    groups={label:[] for label,_ in indexes}
    for idx,par in enumerate(doc.paragraphs):
        name=par.style.name
        if name=='Caption':
            label='فهرست جداول' if par.text.startswith('جدول') else 'فهرست شکل‌ها'
        elif name=='Booklet Appendix':
            label='فهرست پیوست‌ها'
        elif name in ('Heading 1','Heading 2','Heading 3','Booklet Front'):
            label='فهرست مطالب'
        else:
            continue
        mark=f'DNTarget{idx}'
        bookmark=el('bookmarkStart',id=30000+idx,name=mark)
        par._p.insert(1 if par._p.pPr is not None else 0,bookmark)
        par._p.append(el('bookmarkEnd',id=30000+idx))
        groups[label].append((mark,par.text.strip()))
    paragraph_style(doc,'Booklet Entry',11.5,cfg)
    for label,field in indexes:
        p=preface.insert_paragraph_before(label,style='Booklet Index'); p.paragraph_format.page_break_before=True; base.set_paragraph_alignment(p,WD_ALIGN_PARAGRAPH.RIGHT,rtl=True); font(p,cfg,16,True)
        items=groups[label]
        require(items,'Empty index '+label)
        for ix,(mark,display) in enumerate(items):
            p=preface.insert_paragraph_before(style='Booklet Entry')
            base.set_paragraph_alignment(p,WD_ALIGN_PARAGRAPH.RIGHT,rtl=True)
            p.paragraph_format.keep_together=True
            p.paragraph_format.space_after=Pt(4)
            if ix==0:
                add_field(p,field)
                end=p._p[-1]
                p._p.remove(end)
            p._p.append(el('bookmarkStart',id=40000+int(mark[8:]),name='DNEntry'+mark[8:]))
            entry=p.add_run(display+'  …  ')
            link=el('hyperlink',anchor=mark)
            add_field(p,'PAGEREF '+mark+' \\h','?')
            p._p.append(el('bookmarkEnd',id=40000+int(mark[8:])))
            if ix==len(items)-1:
                p._p.append(end)
            font(p,cfg,10.5 if label=='فهرست جداول' else 11.5)
            entry._r.addprevious(link)
            link.append(entry._r)
    for tab in doc.tables:
        tab.alignment = 1
        pr=tab._tbl.tblPr
        if pr.find(qn('w:bidiVisual')) is None:
            pr.append(el('bidiVisual',val=1))
        for key in ('tblBorders','tblCellMar'):
            for old in pr.findall(qn('w:'+key)): pr.remove(old)
        borders=el('tblBorders')
        for edge in ('top','bottom','left','right','insideH','insideV'):
            borders.append(el(edge,val='single',sz=4,color='808080'))
        pr.append(borders)
        margins=el('tblCellMar')
        for edge in ('top','bottom','start','end'):
            margins.append(el(edge,w=70 if edge in ('top','bottom') else 90,type='dxa'))
        pr.append(margins)
        for i,row in enumerate(tab.rows):
            for cell in row.cells:
                props=cell._tc.get_or_add_tcPr()
                for old in props.findall(qn('w:shd')): props.remove(old)
                props.append(el('shd',fill='D9E2F3' if i==0 else ('F5F7FA' if i%2==0 else 'FFFFFF')))
                for par in cell.paragraphs:
                    base.set_paragraph_rtl(par,True)
                    par.paragraph_format.line_spacing=1.0
                    font(par,cfg,cfg['table_size'],i==0)
        if tab.rows:
            trpr=tab.rows[0]._tr.get_or_add_trPr()
            header=trpr.find(qn('w:tblHeader'))
            if header is None: trpr.append(el('tblHeader',val=1))
            else: header.set(qn('w:val'),'1')
        for row in tab.rows:
            trpr=row._tr.get_or_add_trPr()
            if trpr.find(qn('w:cantSplit')) is None: trpr.append(el('cantSplit'))
    for section in doc.sections:
        section.header_distance=Cm(cfg['header_distance_cm']); section.footer_distance=Cm(cfg['footer_distance_cm']); section.different_first_page_header_footer=True
        if cfg['duplex']:
            section.right_margin=Cm(cfg['inner_margin_cm']); section.left_margin=Cm(cfg['margin_cm']); section._sectPr.append(el('bidi')); section._sectPr.append(el('rtlGutter'))
        h=section.header.paragraphs[0]; h.clear(); h.add_run(cfg.get('short_title') or title); base.set_paragraph_alignment(h,WD_ALIGN_PARAGRAPH.RIGHT,rtl=True); font(h,cfg,10)
        f=section.footer.paragraphs[0]; f.clear(); f.add_run('  |  '.join([cfg['cover_type']]+[k+': '+v for k,v in meta.items() if k in {'ویرایش','شماره ویرایش','تاریخ'}])+'  |  '); add_field(f,'PAGE'); base.set_paragraph_alignment(f,WD_ALIGN_PARAGRAPH.CENTER,rtl=True); font(f,cfg,10)
    if cfg['duplex']: doc.settings._element.append(el('mirrorMargins'))
    doc.core_properties.title=title; doc.core_properties.subject=cfg['cover_type']; doc.core_properties.keywords=''; doc.core_properties.author=''
    return len(indexes),len(targets)


def convert(source,output,cfg_path=None,preflight_only=False):
    cfg=json.loads((HERE/'booklet_config.json').read_text(encoding='utf-8'))
    if cfg_path: cfg.update(json.loads(Path(cfg_path).read_text(encoding='utf-8')))
    source=Path(source).resolve(); output=Path(output).resolve()
    require(source!=output,'مسیر ورودی و خروجی نباید یکسان باشد')
    require(source.is_file(),'فایل منبع موجود نیست')
    raw=source.read_text(encoding='utf-8-sig'); title,meta,body,notes,caps,tokens=preflight(raw,source)
    if preflight_only: return {'preflight':'pass','captions':len(caps),'notes':len(notes)}
    base.BASE_DIR=source.parent; base.MD_FILE=source; base.STRICT_MATH_MODE=True
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        td=Path(td); conf=td/'config.json'; intermediate=td/'body.docx'
        conf.write_text(json.dumps({'profiles':{'general':{'page':{'margins_cm':{x:cfg['margin_cm'] for x in ['left','right','top','bottom']}},'fonts':{'persian':cfg['persian_font'],'latin':cfg['latin_font'],'body_size_pt':cfg['body_size'],'table_size_pt':cfg['table_size']},'heading_styles':{'1':{'size_pt':18},'2':{'size_pt':15},'3':{'size_pt':13}}}}}),encoding='utf-8')
        base.convert_markdown_to_docx(source,intermediate,semantic_layout=False,markdown_source=body,profile='general',config_path=conf)
        doc=Document(intermediate); indexes, nc=postprocess(doc,title,meta,caps,tokens,notes,cfg)
        require(not MARK.search(''.join(t.text or '' for t in doc._element.xpath('.//w:t'))),'نشانگر داخلی در خروجی باقی مانده')
        output.parent.mkdir(parents=True,exist_ok=True); final=td/'final.docx'; doc.save(final); base._patch_docx_persian_sentence_periods(final); stats=base.validate_docx_structure(final); os.replace(final,output)
    return {'preflight':'pass','captions':nc,'indexes':indexes,**stats}


def word_worker(path):
    import win32com.client
    app=win32com.client.DispatchEx('Word.Application'); app.Visible=False; app.DisplayAlerts=0
    doc=None
    try:
        doc=app.Documents.Open(str(Path(path).resolve()),ReadOnly=False,AddToRecentFiles=False)
        for prefix in ('STYLEREF','SEQ','REF'):
            for i in range(1,doc.Fields.Count+1):
                f=doc.Fields.Item(i)
                if f.Code.Text.strip().upper().startswith(prefix+' '): f.Update()
        for collection in (doc.TablesOfContents,doc.TablesOfFigures):
            for i in range(1,collection.Count+1): collection.Item(i).Update()
        doc.Repaginate()
        for collection in (doc.TablesOfContents,doc.TablesOfFigures):
            for i in range(1,collection.Count+1): collection.Item(i).Update()
        doc.Save()
    finally:
        if doc is not None: doc.Close(False)
        app.Quit()


def update_word_fields(output,timeout):
    import subprocess,shutil
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged=Path(temp)/output.name; shutil.copy2(output,staged)
        subprocess.run([sys.executable,str(Path(__file__).resolve()),'--word-worker',str(staged)],check=True,timeout=timeout)
        before=base.validate_docx_structure(output); after=base.validate_docx_structure(staged)
        for k in ('omml_equations','tables','inline_images'):
            require(before[k]==after[k],f'Word تغییر غیرمنتظره در {k} ایجاد کرد')
        os.replace(staged,output)


def main():
    p=argparse.ArgumentParser(); p.add_argument('input',nargs='?'); p.add_argument('-o','--output'); p.add_argument('--profile',default=SPYDER_PROFILE); p.add_argument('--config',default=SPYDER_CONFIG_PATH); p.add_argument('--preflight-only',action='store_true'); p.add_argument('--processing-mode',choices=['fast','balanced','publication'],default=SPYDER_PROCESSING_MODE)
    args,extra=p.parse_known_args()
    if args.profile!='competency_training':
        import subprocess
        cmd=[sys.executable,str(HERE/'converter.py'),*sys.argv[1:]]
        if not any(x=='--profile' or x.startswith('--profile=') for x in sys.argv[1:]): cmd.extend(['--profile',args.profile])
        if not args.input and SPYDER_INPUT_MD_PATH: cmd.append(SPYDER_INPUT_MD_PATH)
        if not args.output and SPYDER_OUTPUT_DOCX_PATH: cmd.extend(['-o',SPYDER_OUTPUT_DOCX_PATH])
        if not args.config and SPYDER_CONFIG_PATH: cmd.extend(['--config',SPYDER_CONFIG_PATH])
        return subprocess.call(cmd)
    if extra: p.error('آرگومان ناشناخته: '+str(extra))
    source=args.input or SPYDER_INPUT_MD_PATH
    if not source and SPYDER_USE_FILE_DIALOG:
        from tkinter import Tk,filedialog
        root=Tk(); root.withdraw(); source=filedialog.askopenfilename(filetypes=[('Markdown','*.md')]); root.destroy()
    if not source: p.error('مسیر منبع تعیین نشده است')
    source=Path(source).expanduser().resolve(); output=Path(args.output or SPYDER_OUTPUT_DOCX_PATH or source.with_suffix('.docx')).expanduser().resolve()
    try:
        require(source!=output,'مسیر ورودی و خروجی نباید یکسان باشد')
        if not args.preflight_only and (not output.name.endswith('.preview.docx') or output.exists()
                                        or output.is_relative_to(HERE.parent/'projects')):
            raise ValueError('Standalone output must be a new *.preview.docx outside projects. Use python -m docnova render for production.')
        result=convert(source,output,args.config,args.preflight_only); print(json.dumps(result,ensure_ascii=False,indent=2))
        if not args.preflight_only and args.processing_mode!='fast':
            require(sys.platform=='win32','پردازش Word فقط در ویندوز؛ فایل اولیه حفظ شده است')
            update_word_fields(output,timeout=900 if args.processing_mode=='publication' else 180)
        if not args.preflight_only: print('خروجی:',output,'؛ فیلدهای پویا را در Word به‌روز کنید.')
        return 0
    except Exception as e: print('خطا:',e,file=sys.stderr); return 1

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--word-worker': word_worker(sys.argv[2])
    else: raise SystemExit(main())
