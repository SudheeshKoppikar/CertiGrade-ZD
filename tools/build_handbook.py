"""Build the printable student manual from the maintained Markdown chapters."""
from pathlib import Path
import argparse
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',nargs='?',type=Path)
parser.add_argument('--catalogue',action='store_true',help='Build the separate full operational use-case catalogue')
args=parser.parse_args()
OUT=args.output or ROOT/'artifacts'/('CertiGrade_ZD_Use_Case_Catalogue.docx' if args.catalogue else 'CertiGrade_ZD_Student_Handbook.docx')
SOURCES=['USE_CASE_AUDIT.md'] if args.catalogue else ['STUDENT_HANDBOOK.md','GUI.md','INGESTION.md','ACADEMIC.md','WORKFLOW.md','INTEGRATIONS.md','DELIVERY.md','GOVERNANCE.md','SECURITY.md','MODEL_VALIDATION.md','EXPERIMENTS.md','OPERATIONS.md','ACCEPTANCE.md','REQUIREMENTS_TRACEABILITY.md','TEST_RESULTS.md']
doc=Document(); sec=doc.sections[0]
sec.page_width=Inches(8.5); sec.page_height=Inches(11)
sec.top_margin=Inches(.7); sec.bottom_margin=Inches(.9); sec.left_margin=sec.right_margin=Inches(.75)
normal=doc.styles['Normal']; normal.font.name='Times New Roman'; normal.font.size=Pt(12)
normal.paragraph_format.space_after=Pt(6); normal.paragraph_format.line_spacing=1.05
for name,size in [('Title',23),('Heading 1',17),('Heading 2',14),('Heading 3',12)]:
    st=doc.styles[name]; st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
    st.paragraph_format.space_before=Pt(12);st.paragraph_format.space_after=Pt(7)
    st.paragraph_format.keep_with_next=True
if 'Code' not in doc.styles: doc.styles.add_style('Code',1)
code=doc.styles['Code']; code.font.name='Courier New';code.font.size=Pt(8)
code.paragraph_format.space_after=Pt(2);code.paragraph_format.line_spacing=1
footer=sec.footer.paragraphs[0]; footer.alignment=2
run=footer.add_run('CertiGrade ZD | '); run.font.name='Times New Roman';run.font.size=Pt(9)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)

def inline(p,text):
    # Convert basic emphasis without leaking Markdown syntax to Word.
    text=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'\1 (\2)',text)
    for part in re.split(r'(\*\*.*?\*\*|`[^`]+`)',text):
        r=p.add_run(part[2:-2] if part.startswith('**') else part[1:-1] if part.startswith('`') else part)
        if part.startswith('**'): r.bold=True
        if part.startswith('`'): r.font.name='Courier New';r.font.size=Pt(9)

def table(lines):
    rows=[[c.strip() for c in l.strip().strip('|').split('|')] for l in lines]
    rows=[r for r in rows if not all(re.fullmatch(r'[:\- ]+',c) for c in r)]
    if not rows:return
    n=max(map(len,rows));t=doc.add_table(rows=0,cols=n);t.style='Table Grid';t.autofit=False
    widths=[7/n]*n
    if n==2: widths=[1.85,5.15]
    if n==2 and rows[0][1] in {'Executed tests','Cases'}: widths=[5.8,1.2]
    if n==3: widths=[1.8,2.6,2.6]
    if n==3 and rows[0][0] in {'ID','Case'}: widths=[.65,4.35,2.0]
    if n==3 and rows[0][0]=='Source ID': widths=[1.3,2.85,2.85]
    if n==4: widths=[.7,1.75,2.3,2.25]
    if n>=5: widths=[7/n]*n
    for j,width in enumerate(widths):
        t.columns[j].width=Inches(width)
    for rowindex,row in enumerate(rows):
        cells=t.add_row().cells
        keep=OxmlElement('w:cantSplit');t.rows[-1]._tr.get_or_add_trPr().append(keep)
        for j,c in enumerate(cells):
            c.width=Inches(widths[j]); p=c.paragraphs[0];inline(p,row[j] if j<len(row) else '')
            p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4)
            for r in p.runs:r.font.size=Pt(10);r.bold=(rowindex==0)
            tcpr=c._tc.get_or_add_tcPr();mar=OxmlElement('w:tcMar')
            for tag in ['top','left','bottom','right']:
                q=OxmlElement('w:'+tag);q.set(qn('w:w'),'80');q.set(qn('w:type'),'dxa');mar.append(q)
            tcpr.append(mar)
        if rowindex==0:
            h=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(h)
    doc.add_paragraph().paragraph_format.space_after=Pt(2)

first=True
for filename in SOURCES:
    path=ROOT/'docs'/filename
    if not path.exists(): continue
    chapter_break = not first
    start_paragraph=len(doc.paragraphs)
    lines=path.read_text().splitlines();i=0;in_code=False;code_line=0
    while i<len(lines):
        line=lines[i]
        if line.startswith('```'):in_code=not in_code;code_line=0;i+=1;continue
        if in_code:
            # Wrap long shell commands without changing source: printable source remains separate.
            p=doc.add_paragraph(style='Code');p.add_run(line)
            following=lines[i+1] if i+1<len(lines) else '```'
            if not following.startswith('```') and (code_line<2 or line.startswith(('POST /','GET /')) or not line.strip()):
                p.paragraph_format.keep_with_next=True
            code_line+=1;i+=1;continue
        if not line.strip():i+=1;continue
        if line.startswith('|'):
            group=[]
            while i<len(lines) and lines[i].startswith('|'):group.append(lines[i]);i+=1
            table(group);continue
        if line.startswith('# '):
            title=re.sub(r'[^\w\s]', ' ', line[2:])
            p=doc.add_paragraph(title,style='Title' if first else 'Heading 1')
            p.paragraph_format.page_break_before = chapter_break
            chapter_break = False
            first=False;i+=1;continue
        if line.startswith('## '):doc.add_paragraph(re.sub(r'[^\w\s]', ' ', line[3:]),style='Heading 1');i+=1;continue
        if line.startswith('### '):doc.add_paragraph(re.sub(r'[^\w\s]', ' ', line[4:]),style='Heading 2');i+=1;continue
        if re.match(r'^\d+\. ',line):
            # Preserve the chapter's explicit numbering; Word's shared list style
            # otherwise continues every unrelated exercise through the whole book.
            p=doc.add_paragraph();inline(p,line);i+=1;continue
        if line.startswith('- '):
            p=doc.add_paragraph(style='List Bullet');inline(p,line[2:]);i+=1;continue
        p=doc.add_paragraph();inline(p,line)
        if line.strip('`').startswith(('POST /','GET /')):p.paragraph_format.keep_with_next=True
        i+=1
    if filename=='DELIVERY.md':
        # Avoid a lone closing paragraph without shrinking the body type.
        for p in doc.paragraphs[start_paragraph:]:
            if p.style.name in {'Normal','List Bullet'}:p.paragraph_format.space_after=Pt(4)
    
# Avoid paragraphs that inherit coloured theme accents.
for p in doc.paragraphs:
    for r in p.runs:
        r.font.color.rgb=RGBColor(0,0,0)
# Remove inherited decorative title rules and theme-font overrides.
for root in (doc.styles.element, doc.element):
    for border in list(root.xpath('.//w:pBdr')):
        border.getparent().remove(border)
    for fonts in root.xpath('.//w:rFonts'):
        for attr in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
            fonts.attrib.pop(qn('w:'+attr),None)
for name in ('List Bullet','List Number'):
    doc.styles[name].font.name='Times New Roman'
OUT.parent.mkdir(parents=True,exist_ok=True)
doc.core_properties.title='CertiGrade ZD operational use-case catalogue' if args.catalogue else 'CertiGrade ZD implementation and student laboratory handbook'
doc.core_properties.subject='VCET Group 03 supervised assessment implementation'
doc.core_properties.author='VCET CSE Data Science'
doc.save(OUT)
print(OUT)
