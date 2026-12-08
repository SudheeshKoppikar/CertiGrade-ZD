"""Build the student procedure from reviewed Markdown chapters."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs'
OUT.mkdir(exist_ok=True)
SOURCES = ['docs/STUDENT_IMPLEMENTATION_V14.md']
base='CertiGrade_ZD_Student_Implementation_v1_4'
combined='\n\n'.join((ROOT/f).read_text().strip() for f in SOURCES)+'\n'
(OUT/(base+'.md')).write_text(combined)
doc=Document(); sec=doc.sections[0]
sec.page_width=Inches(8.5); sec.page_height=Inches(11)
sec.top_margin=Inches(.7);sec.bottom_margin=Inches(.75)
sec.left_margin=sec.right_margin=Inches(.75)
sec.header_distance=Inches(.25);sec.footer_distance=Inches(.3)
normal=doc.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(12)
normal.paragraph_format.space_after=Pt(6);normal.paragraph_format.line_spacing=1.05
normal.paragraph_format.widow_control=True
for name,size in [('Title',23),('Heading 1',18),('Heading 2',14),('Heading 3',12)]:
    st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
    st.paragraph_format.space_before=Pt(12);st.paragraph_format.space_after=Pt(7)
    st.paragraph_format.keep_with_next=True
for name in ['List Bullet','List Number']:
    doc.styles[name].font.name='Times New Roman';doc.styles[name].font.size=Pt(12)
if 'Code' not in doc.styles:doc.styles.add_style('Code',1)
code=doc.styles['Code'];code.font.name='Courier New';code.font.size=Pt(8.5)
code.paragraph_format.space_after=Pt(2);code.paragraph_format.line_spacing=1
code.paragraph_format.widow_control=True
head=sec.header.paragraphs[0];head.add_run('CertiGrade ZD  |  Student procedure  |  Release 1.4').font.size=Pt(9)
foot=sec.footer.paragraphs[0];foot.alignment=2
foot.add_run('Student procedure  |  ').font.size=Pt(9)
f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),'PAGE');foot._p.append(f)

def inline(p,text):
    pattern=r'(\*\*.*?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))'
    for part in re.split(pattern,text):
        if not part:continue
        link=re.fullmatch(r'\[([^\]]+)\]\(([^)]+)\)',part)
        if link:
            h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(link[2],RT.HYPERLINK,is_external=True))
            r=OxmlElement('w:r');props=OxmlElement('w:rPr');u=OxmlElement('w:u');u.set(qn('w:val'),'single');props.append(u)
            color=OxmlElement('w:color');color.set(qn('w:val'),'000000');props.append(color);r.append(props)
            t=OxmlElement('w:t');t.text=link[1];r.append(t);h.append(r);p._p.append(h)
        else:
            is_bold=part.startswith('**');is_code=part.startswith('`')
            r=p.add_run(part[2:-2].replace('`','') if is_bold else part[1:-1] if is_code else part)
            r.bold=is_bold
            if is_code:r.font.name='Courier New';r.font.size=Pt(9)

def add_table(lines):
    rows=[[c.strip() for c in line.strip().strip('|').split('|')] for line in lines]
    rows=[r for r in rows if not all(re.fullmatch(r'[:\- ]+',c) for c in r)]
    n=max(map(len,rows));head=rows[0];compact=head==['Symptom','Next action']
    widths=[7/n]*n
    if n==2:widths=[2.0,5.0]
    if n==3:widths=[1.4,2.8,2.8]
    if n==3 and head[0]=='Part':widths=[1.5,2.8,2.7]
    if n==3 and head[0]=='Report key':widths=[1.95,3.95,1.1]
    if n==4:widths=[1.2,3.2,.65,1.95]
    if n==5:widths=[.85,2.6,.8,1.05,1.7]
    if n==6:widths=[.8,.45,.45,.45,1.1,3.75]
    if n==6 and head[0]=='Answer':widths=[.6,.4,.4,.4,1.4,3.8]
    t=doc.add_table(rows=0,cols=n);t.style='Table Grid';t.autofit=False
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
    t._tbl.tblPr.append(borders)
    for j,w in enumerate(widths):t.columns[j].width=Inches(w)
    for index,row in enumerate(rows):
        cells=t.add_row().cells
        trpr=t.rows[-1]._tr.get_or_add_trPr();ns=OxmlElement('w:cantSplit');trpr.append(ns)
        for j,c in enumerate(cells):
            c.width=Inches(widths[j]);p=c.paragraphs[0];cell_text=row[j] if j<len(row) else ''
            if index==0 and cell_text=='Maximum marks':cell_text='Max. marks'
            inline(p,cell_text)
            p.paragraph_format.space_before=Pt(1 if compact else 4);p.paragraph_format.space_after=Pt(1 if compact else 4)
            for r in p.runs:r.font.size=Pt(10);r.bold=index==0 or r.bold
            mar=OxmlElement('w:tcMar')
            for tag in ['top','left','bottom','right']:
                m=OxmlElement('w:'+tag);m.set(qn('w:w'),'60' if compact and tag in ('top','bottom') else '80');m.set(qn('w:type'),'dxa');mar.append(m)
            c._tc.get_or_add_tcPr().append(mar)
            if index==0:
                fill=OxmlElement('w:shd');fill.set(qn('w:fill'),'E7E7E7');c._tc.get_or_add_tcPr().append(fill)
        if index==0:
            repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
    doc.add_paragraph().paragraph_format.space_after=Pt(2)

first=True
for source in SOURCES:
    chapter_start=len(doc.paragraphs)
    lines=(ROOT/source).read_text().splitlines();i=0;in_code=False;code_line=0;keep_code=False
    while i<len(lines):
        line=lines[i]
        if line.startswith('```'):
            in_code=not in_code;code_line=0
            if in_code:
                end=next((j for j in range(i+1,len(lines)) if lines[j].startswith('```')),len(lines))
                keep_code=end-i-1<=18
            i+=1;continue
        if in_code:
            p=doc.add_paragraph(style='Code');p.add_run(line)
            nextline=lines[i+1] if i+1<len(lines) else '```'
            if not nextline.startswith('```') and (keep_code or code_line<2):p.paragraph_format.keep_with_next=True
            code_line+=1;i+=1;continue
        if not line.strip():i+=1;continue
        if line.startswith('|'):
            group=[]
            while i<len(lines) and lines[i].startswith('|'):group.append(lines[i]);i+=1
            add_table(group);continue
        heading=re.match(r'^(#{1,3}) (.*)',line)
        if heading:
            level=len(heading[1]);title=re.sub(r'[^\w\s]',' ',heading[2]);title=' '.join(title.split())
            p=doc.add_paragraph(title,style='Title' if first and level==1 else f'Heading {level}')
            if level==1 and not first:p.paragraph_format.page_break_before=True
            first=False;i+=1;continue
        if line.startswith('- '):p=doc.add_paragraph(style='List Bullet');inline(p,line[2:])
        elif line.startswith('> '):
            p=doc.add_paragraph();p.paragraph_format.left_indent=Inches(.18);inline(p,line[2:])
        else:p=doc.add_paragraph();inline(p,line)
        if line.rstrip().endswith(':'):
            following=next((x for x in lines[i+1:] if x.strip()),'')
            if following.startswith('```'):p.paragraph_format.keep_with_next=True
        i+=1
    if source in ('gui_labs.md','validation_pilot.md','verification_note.md'):
        for p in doc.paragraphs[chapter_start:]:
            if p.style.name in ('Normal','List Bullet'):p.paragraph_format.space_after=Pt(4)
for p in doc.paragraphs:
    for r in p.runs:r.font.color.rgb=RGBColor(0,0,0)
for root in (doc.styles.element,doc.element):
    for border in list(root.xpath('.//w:pBdr')):border.getparent().remove(border)
    for fonts in root.xpath('.//w:rFonts'):
        for a in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):fonts.attrib.pop(qn('w:'+a),None)
doc.core_properties.title='CertiGrade ZD student implementation guide version 1 4'
doc.core_properties.subject='Installation GUI database reports verification research and supervised VCET pilot'
doc.core_properties.author='Student laboratory guide'
doc.save(OUT/(base+'.docx'))
print(OUT/(base+'.docx'))
print('Words',len(combined.split()))
