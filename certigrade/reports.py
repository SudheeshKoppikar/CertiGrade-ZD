"""Validated report exports.

JSON is the canonical, lossless representation. CSV is a flat, formula-safe
projection (null becomes blank); PDF is a human-readable rendering. Neither
format is a replacement for the JSON record. XLSX retains a metadata sheet.
"""
from __future__ import annotations
import csv
import io
import json
import math
import os
import hashlib
import unicodedata
import zipfile
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


def scalar(value):
    if value is None:
        return ''
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return str(value)


def safe_cell(value):
    text = scalar(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return text
    # Spreadsheet importers can ignore leading whitespace/control characters.
    visible = text
    while visible and (visible[0].isspace() or unicodedata.category(visible[0])[0] in 'CZ'):
        visible = visible[1:]
    if visible.startswith(('=', '+', '-', '@')):
        text = "'" + text
    return text


def xml_text(value):
    text = scalar(value)
    # Never silently delete data. XML 1.0 cannot represent these characters.
    for c in text:
        n = ord(c)
        if not (n in (9, 10, 13) or 32 <= n <= 0xd7ff or 0xe000 <= n <= 0xfffd or 0x10000 <= n <= 0x10ffff):
            raise ValueError(f'Excel cannot represent control character U+{n:04X}; use JSON or CSV')
    # A literal CR otherwise becomes LF during XML parsing.
    return xml_escape(text).replace('\r', '&#13;')


def normalize(report):
    if not isinstance(report, dict):
        raise ValueError('Report must be an object')
    columns = report.get('columns', [])
    if not isinstance(columns, list) or not isinstance(report.get('rows', []), list):
        raise ValueError('Report columns and rows must be lists')
    names = [c if isinstance(c, str) else c.get('key', c.get('name', '')) if isinstance(c, dict) else None for c in columns]
    if any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names):
        raise ValueError('Report column names must be nonempty, unique strings')
    if not isinstance(report.get('title', ''), str) or not isinstance(report.get('metadata', {}), dict):
        raise ValueError('Report title must be text and metadata must be an object')
    def validate(value):
        if isinstance(value, str):
            try:
                value.encode('utf-8')
            except UnicodeEncodeError as exc:
                raise ValueError('Report contains an invalid Unicode surrogate') from exc
        elif value is None or isinstance(value, (bool, int)):
            pass
        elif isinstance(value, float):
            if not math.isfinite(value):
                raise ValueError('Report contains a non-finite number')
        elif isinstance(value, list):
            for item in value: validate(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                if not isinstance(key, str):
                    raise ValueError('Report object keys must be strings')
                validate(key); validate(item)
        else:
            raise ValueError('Report values must be JSON-compatible')
    validate(report)
    rows = []
    for row in report.get('rows', []):
        if isinstance(row, dict):
            if set(row) != set(names):
                raise ValueError('Report row keys must match its columns exactly')
            rows.append([row[n] for n in names])
        elif isinstance(row, list) and len(row) == len(names):
            rows.append(row)
        else:
            raise ValueError('Report row width must match its columns')
    if rows and not names:
        raise ValueError('Report rows require at least one column')
    if 'row_count' in report.get('metadata', {}) and report['metadata']['row_count'] != len(rows):
        raise ValueError('Report metadata row_count does not match the records')
    return names, rows


def xlsx_bytes(report):
    columns, rows = normalize(report)
    if len(rows) > 1048575 or len(columns) > 16384:
        raise ValueError('Report exceeds Excel worksheet limits; use CSV or JSON')
    def col_name(n):
        s = ''
        while n:
            n, r = divmod(n - 1, 26)
            s = chr(65+r) + s
        return s
    sheets = [('Records', [columns] + rows), ('Metadata', [['key', 'value']] + [[k, scalar(v)] for k,v in report.get('metadata',{}).items()])]
    for _, values in sheets:
        if len(values) > 1048576:
            raise ValueError('Report exceeds Excel worksheet limits; use CSV or JSON')
        for row in values:
            for value in row:
                # Count UTF-16 code units, as used by Excel, including astral text.
                if len(scalar(value).encode('utf-16-le')) // 2 > 32767:
                    raise ValueError('A report value exceeds Excel cell limits; use JSON or CSV for lossless export')
                xml_text(value)
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>' + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,3)) + '</Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'+''.join(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>' for i,(name,_) in enumerate(sheets,1))+'</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,3))+'</Relationships>')
        for i,(_, values) in enumerate(sheets,1):
            parts=['<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><sheetData>']
            for rn, row in enumerate(values,1):
                parts.append(f'<row r="{rn}">')
                for cn,v in enumerate(row,1):
                    ref=f'{col_name(cn)}{rn}'
                    if v is None:
                        parts.append(f'<c r="{ref}"/>')
                    elif isinstance(v, bool):
                        parts.append(f'<c r="{ref}" t="b"><v>{int(v)}</v></c>')
                    elif isinstance(v,(int,float)) and len(str(v).replace('-', '').replace('.', '').split('e')[0]) <= 15:
                        # Excel has 15 significant digits. Larger exact values
                        # are text so identifiers and precision are not rounded.
                        parts.append(f'<c r="{ref}"><v>{v}</v></c>')
                    else:
                        parts.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{xml_text(v)}</t></is></c>')
                parts.append('</row>')
            parts.append('</sheetData></worksheet>')
            z.writestr(f'xl/worksheets/sheet{i}.xml',''.join(parts))
    return out.getvalue()


def pdf_bytes(report):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    font='Helvetica'; cmap=None
    configured_font=os.environ.get('CERTIGRADE_FONT','')
    if configured_font and not Path(configured_font).is_file():
        raise ValueError('CERTIGRADE_FONT does not name an existing TrueType font file')
    candidates=[configured_font, '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/arial.ttf']
    for f in candidates:
        if f and Path(f).is_file():
            # Configuration may change between requests; do not reuse a font
            # previously registered from a different file.
            identity=str(Path(f).resolve())+':'+str(Path(f).stat().st_mtime_ns)
            font='CertiGrade_'+hashlib.sha256(identity.encode()).hexdigest()[:16]
            if font not in pdfmetrics.getRegisteredFontNames():
                try:
                    pdfmetrics.registerFont(TTFont(font,f))
                except Exception as exc:
                    raise ValueError('Unable to load PDF TrueType font; check CERTIGRADE_FONT') from exc
            cmap=pdfmetrics.getFont(font).face.charToGlyph
            break
    out=io.BytesIO(); columns, rows=normalize(report)
    styles=getSampleStyleSheet()
    for name in ['Normal','Title','Heading2']:
        styles[name].fontName=font
    styles['Normal'].fontSize=8; styles['Normal'].leading=11
    can_shape=bool(getattr(pdfmetrics.getFont(font),'shapable',False))
    for name in ['Normal','Title','Heading2']:
        styles[name].shaping=int(can_shape)
    small=ParagraphStyle('Small',parent=styles['Normal'],splitLongWords=True)
    def checked_text(x):
        text=scalar(x)
        for c in text:
            if c in '\n\r\t': continue
            n=ord(c)
            if n < 32 or n == 127:
                raise ValueError(f'PDF cannot display control character U+{n:04X}; use JSON or CSV')
            if (cmap is not None and not cmap.get(n)) or (cmap is None and not 32 <= n <= 126):
                raise ValueError(f'PDF font does not support U+{n:04X}; configure CERTIGRADE_FONT with a matching TrueType font, or use JSON, CSV or XLSX')
            # A font's glyph coverage alone does not make complex-script text
            # legible. Reject rather than emit disconnected Indic characters.
            if 0x900 <= n <= 0x109f and not can_shape:
                raise ValueError('PDF complex-script text requires a matching CERTIGRADE_FONT and uharfbuzz shaping support; use JSON, CSV or XLSX')
            if unicodedata.bidirectional(c) in ('R','AL','RLE','RLO','RLI'):
                raise ValueError('PDF right-to-left layout is not supported by this exporter; use JSON, CSV or XLSX')
        return text
    def para(x): return Paragraph(escape(checked_text(x)).replace('\r\n','\n').replace('\r','\n').replace('\n','<br/>'),small)
    story=[Paragraph(escape(checked_text(report.get('title','CertiGrade report'))), styles['Title']),Paragraph('VCET CSE Data Science | Controlled assessment record',styles['Normal']),Spacer(1,10)]
    for k,v in report.get('metadata',{}).items():
        story.append(para(f'{k}: {scalar(v)}'))
    story.append(Spacer(1,12))
    width,height=A4
    if columns and len(columns)<=6:
        table=LongTable([[para(c) for c in columns]]+[[para(c) for c in row] for row in rows],colWidths=[(width-80)/max(1,len(columns))]*len(columns),repeatRows=1,splitInRow=1)
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eeeeee')),('GRID',(0,0),(-1,-1),.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        story.append(table)
    else:
        for index,row in enumerate(rows,1):
            story.append(Paragraph(f'Record {index}',styles['Heading2']))
            for k,v in zip(columns,row):
                # Each record field may span pages without a huge unbreakable row.
                story.append(para(f'{k}: {scalar(v)}'))
            story.append(Spacer(1,8))
    if not rows: story.append(para('No records match the authorized scope and report conditions.'))
    def footer(c,doc):
        c.saveState(); c.setFont(font,8); c.drawString(40,23,'Confidential | '+datetime.now(timezone.utc).strftime('%Y-%m-%d UTC')); c.drawRightString(width-40,23,f'Page {doc.page}'); c.restoreState()
    SimpleDocTemplate(out,pagesize=A4,leftMargin=40,rightMargin=40,topMargin=40,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
    return out.getvalue()


def export(report, fmt):
    normalize(report)
    if fmt=='json':
        return json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False).encode(), 'application/json; charset=utf-8'
    if fmt=='csv':
        cols,rows=normalize(report); out=io.StringIO(newline=''); w=csv.writer(out); w.writerow([safe_cell(c) for c in cols])
        w.writerows([[safe_cell(v) for v in r] for r in rows])
        return ('\ufeff'+out.getvalue()).encode('utf-8'),'text/csv; charset=utf-8'
    if fmt=='xlsx': return xlsx_bytes(report),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    if fmt=='pdf': return pdf_bytes(report),'application/pdf'
    raise ValueError('Export format must be csv, xlsx, pdf, or json')
