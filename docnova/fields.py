"""Native Word fields. A cached result is always enclosed by the editable TOC field."""
from lxml import etree as ET
from .common import require
from .word import W, xml, txt, style

CONTENTS='فهرست مطالب'
TABLES='فهرست جداول'
FIGURES='فهرست شکل‌ها'
APPENDICES='فهرست پیوست‌ها'
LABELS=[CONTENTS,TABLES,FIGURES,APPENDICES]
SEQUENCES={TABLES:'CTTable',FIGURES:'CTFigure'}
CAPTION_STYLES={TABLES:('DNTableCaption','DN Table Caption'),
                FIGURES:('DNFigureCaption','DN Figure Caption')}
FRONTS=('BookletFront','Heading1','Heading2')
ENTRY='BookletEntry'
XML_SPACE='{http://www.w3.org/XML/1998/namespace}space'

def put(parent,tag,**attrs):
    return ET.SubElement(parent,W+tag,{W+k:str(v) for k,v in attrs.items()})

def enable(settings):
    for field in list(settings.findall(W+'updateFields')):
        settings.remove(field)
    item=put(settings,'updateFields',val='true')
    # CT_Settings order puts updateFields before compatibility and proofing data.
    after=next((node for node in settings if node.tag in
        {W+k for k in ('compat','footnotePr','endnotePr','rsids','docVars','mathPr','themeFontLang')}),None)
    if after is not None:
        after.addprevious(item)

def run_format(r,size):
    props=put(r,'rPr')
    put(props,'rFonts',ascii='Times New Roman',hAnsi='Times New Roman',cs='B Lotus',eastAsia='B Lotus')
    put(props,'color',val='222222')
    put(props,'sz',val=size)
    put(props,'szCs',val=size)
    put(props,'rtl',val='1')
    put(props,'lang',val='fa-IR',bidi='fa-IR')

def paragraph_format(props):
    tabs=put(props,'tabs')
    put(tabs,'tab',val='right',leader='dot',pos='8900')
    put(props,'bidi',val='1')
    put(props,'spacing',before='0',after='60',line='240',lineRule='auto')
    put(props,'jc',val='right')

def index_styles(styles,legacy):
    for key,name,size in [(ENTRY,'Booklet Entry',23),('TOC1','toc 1',23),
                          ('TOC2','toc 2',23),('TOC3','toc 3',23),
                          ('TableofFigures','table of figures',22)]:
        st=next((v for v in styles.findall(W+'style') if v.get(W+'styleId')==key),None)
        if st is None:
            st=put(styles,'style',type='paragraph',styleId=key)
            put(st,'name',val=name)
            put(st,'basedOn',val='Normal')
        for k in ('pPr','rPr'):
            old=st.find(W+k)
            if old is not None: st.remove(old)
        paragraph_format(put(st,'pPr'))
        run_format(st,size)
    if legacy:
        for key,name in CAPTION_STYLES.values():
            require(not any(x.get(W+'styleId')==key for x in styles.findall(W+'style')),'Duplicate caption style')
            st=put(styles,'style',type='paragraph',customStyle='1',styleId=key)
            put(st,'name',val=name)
            put(st,'basedOn',val='Caption')
            put(st,'next',val='Normal')

def instruction(label,legacy,depth):
    if label==CONTENTS:
        return rf'TOC \o "1-{depth}" \t "Booklet Front,1" \h \z'
    if label==APPENDICES:
        return r'TOC \t "Booklet Appendix,1" \h \z'
    if legacy:
        return rf'TOC \t "{CAPTION_STYLES[label][1]},1" \h \z'
    return rf'TOC \c "{SEQUENCES[label]}" \h \z'

def begin(p,code):
    put(put(p,'r'),'fldChar',fldCharType='begin',dirty='true',fldLock='false')
    field=put(put(p,'r'),'instrText')
    field.set(XML_SPACE,'preserve')
    field.text=' '+code+' '
    put(put(p,'r'),'fldChar',fldCharType='separate')

def end(p):
    put(put(p,'r'),'fldChar',fldCharType='end')

def entry(label,code,mark,title,number,first,last):
    p=ET.Element(W+'p')
    props=put(p,'pPr')
    put(props,'pStyle',val=ENTRY)
    put(props,'keepLines',val='1')
    paragraph_format(props)
    if first:
        begin(p,code)
    put(p,'bookmarkStart',id=number,name='DNEntry'+mark[8:])
    link=put(p,'hyperlink',anchor=mark,history='1')
    r=put(link,'r')
    size=21 if label==TABLES else 23
    run_format(r,size)
    put(r,'t').text=title
    put(put(p,'r'),'tab')
    begin(p,'PAGEREF '+mark+r' \h')
    r=put(p,'r')
    run_format(r,size)
    put(r,'t').text='?'
    end(p)
    put(p,'bookmarkEnd',id=number)
    if last:
        end(p)
    return p

def group(p,depth):
    key=style(p)
    if key in FRONTS or (depth==3 and key=='Heading3'):return CONTENTS
    if key=='BookletAppendix':return APPENDICES
    if key in ('Caption','DNTableCaption','DNFigureCaption'):
        label=txt(p).strip().split()[0]
        require(label in ('جدول','شکل'),'Unclassified caption '+label)
        return TABLES if label=='جدول' else FIGURES
    return None

def build(body,settings,styles,depth=3,legacy=False):
    enable(settings)
    index_styles(styles,legacy)
    headings=[p for p in body if style(p)=='BookletIndex']
    groups={k:[] for k in LABELS}
    number=max((int(e.get(W+'id')) for e in body.iter(W+'bookmarkStart')),default=0)+1
    for ix,p in enumerate(list(body)):
        kind=group(p,depth)
        if kind is None:continue
        if legacy and kind in CAPTION_STYLES:
            p.find(W+'pPr/'+W+'pStyle').set(W+'val',CAPTION_STYLES[kind][0])
        mark=f'DNTarget{ix}'
        start=put(p,'bookmarkStart',id=number,name=mark)
        p.insert(int(p.find(W+'pPr') is not None),start)
        put(p,'bookmarkEnd',id=number)
        number+=1
        groups[kind].append((mark,txt(p).strip()))
    require([txt(p) for p in headings]==[k for k in LABELS if groups[k]],'Missing or unused index heading')
    for heading in headings:
        label=txt(heading)
        rows=groups[label]
        previous=heading
        for i,(mark,title) in enumerate(rows):
            item=entry(label,instruction(label,legacy,depth),mark,title,number,i==0,i+1==len(rows))
            previous.addnext(item)
            previous=item
            number+=1

def validate(word):
    """Fail on plain rows, page-only links, partial fields, locked or misdirected indexes."""
    settings=xml(word.raw['word/settings.xml'])
    flags=settings.findall(W+'updateFields')
    require(len(flags)==1 and flags[0].get(W+'val','true') in ('1','true','on'),'Request Word field update on open')
    styles=xml(word.raw['word/styles.xml'])
    named={s.get(W+'styleId'):s.find(W+'name').get(W+'val') for s in styles.findall(W+'style')
           if s.find(W+'name') is not None}
    legacy=any(style(p) in ('DNTableCaption','DNFigureCaption') for p in word.body)
    require(named.get('BookletFront')=='Booklet Front','Unknown front matter style')
    headings=[p for p in word.body if style(p)=='BookletIndex']
    require(headings and txt(headings[0])==CONTENTS,'Missing automatic contents')
    first=headings[0].getnext()
    require(first is not None and style(first)==ENTRY,'Static or empty index')
    depth=2 if any('1-2' in (f.text or '') for f in first.iter(W+'instrText')) else 3
    wanted={k:[] for k in LABELS}
    for p in word.body:
        label=group(p,depth)
        if not label:continue
        if label==APPENDICES:
            require(named.get('BookletAppendix')=='Booklet Appendix','Unknown appendix style')
        if label in SEQUENCES:
            if legacy:
                sid,name=CAPTION_STYLES[label]
                require(style(p)==sid and named.get(sid)==name,'Invalid caption source style')
            else:
                codes=[t.text.split() for t in p.iter(W+'instrText') if t.text]
                require(any(c[:2]==['SEQ',SEQUENCES[label]] for c in codes),'Missing caption sequence')
        marks=[x.get(W+'name') for x in p.iter(W+'bookmarkStart') if x.get(W+'name','').startswith('DNTarget')]
        require(len(marks)==1,'Broken index destination')
        wanted[label].append(marks[0])
    require([txt(p) for p in headings]==[k for k in LABELS if wanted[k]],'Missing required index')
    seen=0
    for heading in headings:
        label=txt(heading)
        code=instruction(label,legacy,depth)
        p=heading.getnext()
        for i,mark in enumerate(wanted[label]):
            require(p is not None and style(p)==ENTRY,'Static or incomplete index')
            tokens=[]
            for node in p.iter():
                if node.tag==W+'fldChar':
                    op=node.get(W+'fldCharType')
                    if op=='begin':
                        require(node.get(W+'fldLock','false') not in ('1','true','on'),'Locked index field')
                        require(node.get(W+'dirty') in ('1','true','on'),'Field update flag missing')
                    tokens.append(op)
                elif node.tag==W+'instrText':
                    tokens.append((node.text or '').strip())
                elif node.tag==W+'hyperlink':
                    tokens.append(node.get(W+'anchor'))
                elif node.tag==W+'t':tokens.append('text')
            expected=(['begin',code,'separate'] if i==0 else []) + [mark,'text','begin',r'PAGEREF '+mark+r' \h','separate','text','end']
            if i==len(wanted[label])-1:expected.append('end')
            require(tokens==expected,'Invalid Word field or static row in '+label)
            seen+=1
            p=p.getnext()
        require(p is not None and style(p) in ('BookletIndex','BookletFront'),'Stray static index row')
    require(seen==sum(style(p)==ENTRY for p in word.body),'Orphan index entries')
    return len(headings)
