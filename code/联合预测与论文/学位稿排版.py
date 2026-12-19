"""从合订 Markdown 生成可编辑 Word，公式写为 Word 原生 OMML。另依赖 python-docx、latex2mathml 和 Office Math XSLT。"""
from pathlib import Path
from 编附录 import STEM,TIT,SUB,PAPER,TOP
import os,re,sys,copy,math
if '--课程稿' in sys.argv:
    from 编课程稿 import SHORT
    STEM=Path(SHORT).stem
from PIL import Image
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement as OX
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT as TA, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.enum.style import WD_STYLE_TYPE as ST
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from latex2mathml.converter import convert
from lxml import etree as ET
BASE=Path(os.environ.get('PAPER_OUT',str(PAPER)))
BASE.mkdir(exist_ok=True,parents=True)
xsl=Path(os.environ.get('MML2OMML_XSL',r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'))
trans=ET.XSLT(ET.parse(str(xsl)))
MNS='http://schemas.openxmlformats.org/officeDocument/2006/math'
FAMILY='Times New Roman';SONG='SimSun'
W=16.0
DOC=Document()
sec=DOC.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.left_margin=Cm(2.65);sec.right_margin=Cm(2.35)
sec.top_margin=Cm(2.45);sec.bottom_margin=Cm(2.3);sec.header_distance=Cm(1.3);sec.footer_distance=Cm(1.18)
def elem(tag,**kw):
    t=OX('w:'+tag)
    for k,v in kw.items():t.set(qn('w:'+k),str(v))
    return t
def setone(q,tag,**kw):
    child=q.find(qn('w:'+tag))
    if child is None:child=elem(tag);q.append(child)
    for k,v in kw.items():child.set(qn('w:'+k),str(v))
    return child
def signfonts(x,pt,zh=SONG,bold=False,latin=FAMILY,italic=False,color='111111'):
    x.font.name=latin;x.font.size=Pt(pt);x.font.bold=bold;x.font.italic=italic;x.font.color.rgb=RGBColor.from_string(color)
    rp=x._element.get_or_add_rPr()
    f=setone(rp,'rFonts',ascii=latin,hAnsi=latin,eastAsia=zh,cs=latin)
    for k in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
        f.attrib.pop(qn('w:'+k),None)
    setone(rp,'lang',val='en-US',eastAsia='zh-CN');setone(rp,'snapToGrid',val='0')
    return x
def addrun(p,t,pt,b=False,i=False,c='111111',zh=SONG):
    return signfonts(p.add_run(t),pt,zh=zh,bold=b,italic=i,color=c)
def para(p,align=A.JUSTIFY,pt=12,gap=1.34,before=0,after=2,first=0,keep=False,nextp=False):
    f=p.paragraph_format;f.space_after=Pt(after);f.space_before=Pt(before);f.line_spacing=gap;f.first_line_indent=Pt(first)
    f.alignment=align;f.keep_together=keep;f.keep_with_next=nextp;f.widow_control=True
    pp=p._p.get_or_add_pPr()
    for k in ['snapToGrid','autoSpaceDE','autoSpaceDN','adjustRightInd']:
        setone(pp,k,val='0')
    setone(pp,'suppressAutoHyphens',val='1')
    return p
def link(p,label,url,pt):
    if not url.startswith(('http://','https://')):
        return addrun(p,label,pt)
    node=OX('w:hyperlink');node.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    node.set(qn('w:history'),'1')
    r=addrun(p,label,pt,c='173D5C');node.append(r._r);p._p.append(node)
def decorate(p,s,pt,b=False,ref=False):
    patt=r'\[([^\]]+)\]\(([^)]+)\)|\*\*(.+?)\*\*|\*([^*]+)\*|\[([0-9,\-]+)\]'
    end=0
    for m in re.finditer(patt,s):
        if m.start()>end:addrun(p,s[end:m.start()],pt,b)
        if m.group(1):link(p,m[1],m[2],pt)
        elif m.group(3):addrun(p,m[3],pt,True)
        elif m.group(4):addrun(p,m[4],pt,b,True)
        else:
            r=addrun(p,m[0],pt,b)
            if not ref:r.font.superscript=True
        end=m.end()
    if end<len(s):addrun(p,s[end:],pt,b)
def init():
    d=DOC
    d.core_properties.title=TIT+'——'+SUB
    d.core_properties.subject='第三至第六章、参考文献及附录'
    d.core_properties.author='';d.core_properties.last_modified_by='';d.core_properties.comments=''
    root=sec._sectPr
    for docgrid in root.findall(qn('w:docGrid')):root.remove(docgrid)
    prefs=d.settings.element
    setone(prefs,'doNotAutoCompressPictures')
    setone(prefs,'characterSpacingControl',val='doNotCompress')
    n=d.styles['Normal'];signfonts(n,12)
    n.paragraph_format.space_after=Pt(0);n.paragraph_format.line_spacing=1.32
    for name,pt,b in [('Heading 1',17,1),('Heading 2',14,1),('Heading 3',12.5,1),('Caption',10.5,1),('ThesisNote',10,0),('ThesisRef',10.5,0),('ThesisTable',10,0),('ThesisMath',12,0)]:
        s=d.styles[name]if name in d.styles else d.styles.add_style(name,ST.PARAGRAPH)
        s.base_style=n;signfonts(s,pt,bold=bool(b))
        s.paragraph_format.space_after=Pt(0);s.paragraph_format.space_before=Pt(0)
    p=para(sec.header.paragraphs[0],A.CENTER,gap=1,after=4)
    addrun(p,TIT,9.5,c='3D4A51')
    line=setone(p._p.get_or_add_pPr(),'pBdr')
    line.append(elem('bottom',val='single',sz='5',space='5',color='687780'))
    p=para(sec.footer.paragraphs[0],A.CENTER,gap=1,after=0)
    r=addrun(p,'',10)
    r._r.append(elem('fldChar',fldCharType='begin'))
    it=elem('instrText');it.set('{http://www.w3.org/XML/1998/namespace}space','preserve');it.text=' PAGE '
    r._r.append(it);r._r.append(elem('fldChar',fldCharType='separate'));addrun(p,'1',10)
    addrun(p,'',10)._r.append(elem('fldChar',fldCharType='end'))
def setboard(c,tag,sz=0,col='262F32'):
    b=setone(c._tc.get_or_add_tcPr(),'tcBorders')
    setone(b,tag,val='single' if sz else 'nil',sz=str(sz),color=col)
def maket(rows,widths,vm=38,hm=50):
    t=DOC.add_table(rows=rows,cols=len(widths))
    t.alignment=TA.CENTER;t.autofit=False
    dims=[W*x/sum(widths) for x in widths]
    for col,sz in zip(t.columns,dims):col.width=Cm(sz)
    q=t._tbl.tblPr;setone(q,'tblW',w=round(W*1440/2.54),type='dxa')
    b=setone(q,'tblBorders')
    for s in ['top','left','bottom','right','insideH','insideV']:setone(b,s,val='nil')
    mar=setone(q,'tblCellMar')
    for k,sz in [('left',hm),('right',hm),('top',vm),('bottom',vm)]:setone(mar,k,w=sz,type='dxa')
    for row in t.rows:
        row._tr.get_or_add_trPr().append(elem('cantSplit'))
        for i,cell in enumerate(row.cells):
            cell.width=Cm(dims[i])
            cell.vertical_alignment=VA.CENTER
    return t
# 按中文列名和数值精度分配版心。所有行高由内容自动确定。
WIDTHS={
'3-1':[2.7,2.8,1.75,8.75],'3-2':[1.05,4.5,4.7,2.05,3.70],
'3-3':[2.58,2.6,1.88,1.95,1.95,2.52,2.52],'3-4':[4.35,9.2,2.45],
'3-5':[4.12,2.01,2.01,1.58,1.86,1.86,1.28,1.28],'3-6':[4.12,2.01,2.01,1.58,1.86,1.86,1.28,1.28],
'3-7':[6.04,3.08,3.75,3.13],
'4-1':[1.28,2,1.97,2,1.97,2.45,2.29,2.04],'4-2':[3,2.6,3.2,3.6,3.6],
'4-3':[2.62,2.43,2.69,3.19,2.36,2.71],'4-4':[2.21,3.17,3.17,3.17,3.17,1.11],
'4-5':[4.3,2.36,2.78,2.32,1.37,2.87],'4-6':[2.15,2.45,2.59,2.10,3.14,3.57],'4-7':[3.65,2.52,2.4,2.4,2.91,2.12],
'5-1':[3.3,3.08,3.28,3.15,3.19],'5-2':[3.93,2.18,2.54,2.49,2.53,2.33],
'5-3':[6.8,4.6,4.6],'5-4':[5.9,4.1,6.0],
'5-5':[3.8,3.1,3.65,5.45],'5-6':[6.1,4.7,5.2],
'5-7':[4.0,2.9,3.6,2.9,2.6],'5-8':[3.1]+[2.15]*6,
'6-1':[5.55,3.52,3.52,3.41],
'A-1':[1.66,4.04,2.68,2.86,4.76],'A-2':[3.74,2.58,3.08,2.58,4.02],
'B-1':[1.83,2.30,1.36,2.33,1.30,2.31,2.30,2.27],
'C-1':[1.84,1.46,2.29,2.38,2.32,2.3,1.71,1.7],'C-2':[6.16,3.48,3.15,3.21],
'D-1':[2.47]+[2.255]*6,'D-2':[2.43,2.32,1.23,1.23,2.95,2.95,2.89],
'E-1':[2.42,3.99,9.59],'E-2':[5.62,2.04,2.94,2.94,2.46]}
def table(id,s):
    mat=[[a.strip() for a in row.strip().strip('|').split('|')] for row in s.splitlines()]
    align=mat.pop(1)
    assert all(len(q)==len(WIDTHS[id]) for q in mat),id
    pt=9.5 if id in ['3-2','3-5','3-6','4-1','4-4','5-4','C-1','B-1','5-3','5-5','4-6','D-2']else 10.0
    if id=='A-1':pt=9.5
    mar={'A-1':27,'A-2':35,'B-1':52,'C-1':54,'C-2':58,'D-1':48,'D-2':53,'E-1':60,'E-2':55}.get(id,48)
    t=maket(len(mat),WIDTHS[id],vm=mar,hm=37)
    setone(t.rows[0]._tr.get_or_add_trPr(),'tblHeader')
    for ri,values in enumerate(mat):
        for j,(c,v)in enumerate(zip(t.rows[ri].cells,values)):
            if ri==0:
                setboard(c,'top',10);setboard(c,'bottom',5,'3E4B50')
                setone(c._tc.get_or_add_tcPr(),'shd',fill='EFF3F5',val='clear')
            elif ri==len(mat)-1:setboard(c,'bottom',10)
            elif (id,ri) in [('5-3',1),('5-7',1),('D-1',5),('3-3',2),('3-3',4),('4-4',2)]:setboard(c,'bottom',4,'BCC6CA')
            elif ri%2==0 and id in ['A-1','B-1','C-1','E-1']:setone(c._tc.get_or_add_tcPr(),'shd',fill='F6F8F9')
            a=A.CENTER if ri==0 or align[j].startswith(':')and align[j].endswith(':')else A.RIGHT if align[j].endswith(':')else A.LEFT
            if id.startswith(('B-','C-','A-')) and j>0 or id=='3-1' and j==2:a=A.CENTER
            p=c.paragraphs[0];p.style='ThesisTable'
            para(p,a,gap=1.06 if id!='E-1' else 1.18,after=0,keep=True,nextp=True)
            decorate(p,v,pt if ri else min(pt,9.5),ri==0,True)


def formula(s,pt):
    s=s.replace(r'\widehat',r'\hat').replace(r'\tfrac12',r'\frac{1}{2}').replace(r'\displaystyle','')
    s=s.replace(r'\arg\min',r'\mathrm{arg\,min}').replace(r'\min',r'\mathrm{min}').replace(r'\max',r'\mathrm{max}')
    s=s.replace(r'\operatorname{median}',r'\mathrm{median}').replace(r'\operatorname{MAE}',r'\mathrm{MAE}')
    s=s.replace(r'\qquad',r'\text{ }').replace(r'\quad',r'\text{ }').replace(r'\,',r'\text{ }')
    s=s.replace(r'\mathbf 1',r'\mathbf{1}').replace(r'\mathbb R','ℝ').replace(r'\mathcal R','ℛ').replace(r'\mathcal T','𝒯').replace(r'\mathcal V','𝒱').replace(r'\mathcal J','𝒥')
    s=s.replace(r'\varnothing','∅').replace(r'\|','‖').replace(r'\setminus','∖')
    mml=ET.fromstring(convert(s).encode())
    assert '\\'not in ''.join(mml.itertext()),(s,''.join(mml.itertext()))
    # Avoid headless converters treating the accent as a second variable.
    node=trans(mml).getroot()
    for r in node.iter('{%s}r'%MNS):
        rp=elem('rPr');rp.append(elem('rFonts',ascii='Cambria Math',hAnsi='Cambria Math',eastAsia=SONG))
        rp.append(elem('sz',val=round(2*pt)))
        pos=1 if len(r) and r[0].tag=='{%s}rPr'%MNS else 0
        r.insert(pos,rp)
    return copy.deepcopy(node)
def eq(block):
    b=block.strip('$\n ')
    tag=re.search(r'\\tag\{([^}]+)\}',b)[1]
    b=b[:b.find(r'\tag')].replace(r'\begin{aligned}','').replace(r'\end{aligned}','').replace('&','').strip()
    if tag=='3-10':b=b.replace(r'\qquad',r'\\',1)
    b=b.replace('\n',' ')
    rows=[re.sub(r' +',' ',j.strip()) for j in b.split(r'\\')if j.strip()]
    size={'3-3':10.5,'3-4':11.0,'3-5':11,'3-8':11,'3-9':10.5,'3-12':10.5,'4-4':11,'4-9':11,'5-3':11,'5-6':11,'5-7':10.5,'5-9':11,'5-11':11}.get(tag,11.5)
    t=maket(1,[1.26,13.48,1.26],vm=54,hm=3)
    cleft,cm,cr=t.rows[0].cells
    para(cleft.paragraphs[0],A.CENTER,gap=1,after=0)
    for i,line in enumerate(rows):
        p=cm.paragraphs[0] if i==0 else cm.add_paragraph()
        p.style='ThesisMath'
        para(p,A.CENTER,gap=1.04,before=1.5 if i else 0,after=0,keep=True)
        n=formula(line,size)
        if n.tag=='{%s}oMathPara'%MNS:
            for val in n.findall('{%s}oMath'%MNS):p._p.append(val)
        else:p._p.append(n)
    p=para(cr.paragraphs[0],A.RIGHT,gap=1,after=0)
    addrun(p,'('+tag+')',10.5)
def art(s):
    img=PAPER/re.search(r'\]\(([^)]+)\)',s)[1]
    p=para(DOC.add_paragraph(),A.CENTER,gap=1.0,before=3,after=2,keep=True,nextp=True)
    width={'3-1':15.6,'3-2':15.75,'3-3':14.85,'3-4':14.6,'3-5':15.00,'4-1':15.55,'4-2':15.5,'4-3':15.55,'4-4':15.8,'5-1':15.55,'5-2':15.75,'5-3':15.55,'5-4':15.5}.get(img.stem,15.5)
    a=p.add_run().add_picture(str(img),width=Cm(width))
    a._inline.docPr.set('descr',s.split(']')[0][2:])
def heading(block,one):
    level=len(block)-len(block.lstrip('#'))
    s=block[level:].strip()
    p=DOC.add_paragraph(style='Heading '+str(level))
    para(p,A.CENTER if level==1 else A.LEFT,gap=1.18,before=[0,0,11.5,8][level],after=[0,13,6,4][level],keep=True,nextp=True)
    addrun(p,s,[0,17,14,12.5][level],True)
    p.paragraph_format.page_break_before=level==1 and not one
    return p
def refs(s):
    match=re.match(r'\[(\d+)\] (.*)',s)
    assert match
    p=DOC.add_paragraph(style='ThesisRef')
    para(p,A.LEFT,gap=1.285,first=-23,before=2.3,after=7.5,keep=True)
    p.paragraph_format.left_indent=Pt(23)
    p.paragraph_format.tab_stops.add_tab_stop(Pt(23))
    addrun(p,'['+match[1]+']\t',11.0)
    decorate(p,match[2],11,ref=True)
    return p
def compose(src):
    init()
    blocks=[v.strip()for v in re.split(r'\n\s*\n',src)if v.strip()]
    bib=False;app=False;id=None;section6=False
    for i,s in enumerate(blocks):
        nxt=blocks[i+1]if i+1<len(blocks)else ''
        if s.startswith('#'):
            if s=='# 参考文献':bib=True;section6=False
            if s.startswith('# 第6章'):section6=True
            if s.startswith('# 附录'):app=True;bib=False
            heading(s,i==0);continue
        if bib:refs(s);continue
        if s.startswith('$$'):eq(s);continue
        if s.startswith('!['):art(s);continue
        if s.startswith('|'):table(id,s);continue
        if s.startswith(('**图 ','**表 ')):
            typ=s[2];id=s[4:].split('\u3000')[0]
            p=DOC.add_paragraph(style='Caption')
            para(p,A.CENTER,gap=1.12,before=4.5 if typ=='表' else 1.5,after=4.5 if typ=='表' else 2.8,keep=True,nextp=True)
            addrun(p,s.strip('*'),10.5,True)
            continue
        if s.startswith('注　'):
            p=DOC.add_paragraph(style='ThesisNote')
            para(p,A.JUSTIFY,gap=1.17,before=3,after=4.5,keep=True)
            addrun(p,'注　',9.5,True)
            decorate(p,s[2:],9.5);continue
        keep=bool(nxt and nxt.startswith('$$')and len(s)<148)
        p=DOC.add_paragraph()
        para(p,A.JUSTIFY,gap=(1.27 if section6 else 1.305) if not app else 1.22,before=0,after=2.6 if not app else 3.5,first=24 if not app else 21,nextp=keep)
        decorate(p,s,12 if not app else 10.5)
    name=BASE/(STEM+'.docx')
    DOC.save(name)
    print(name.name,'paragraphs',len(DOC.paragraphs),'tables',len(DOC.tables),'figures',len(DOC.inline_shapes),name.stat().st_size)
if __name__=='__main__':compose((PAPER/(STEM+'.md')).read_text('utf-8-sig'))

