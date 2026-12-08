import csv,io,json,unittest,zipfile,xml.etree.ElementTree as ET
from unittest.mock import patch
from certigrade.reports import export
class ExportTests(unittest.TestCase):
    def setUp(self):
        self.report={'title':'Test report','columns':['code','feedback','mark'],'rows':[{'code':'=HYPERLINK("x")','feedback':'  @evil\n<unsafe>&\"','mark':4.5},{'code':'अ','feedback':None,'mark':0}], 'metadata':{'status':'synthetic test'}}
    def test_csv_formula_guard_and_utf8(self):
        data,_=export(self.report,'csv'); rows=list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
        self.assertTrue(rows[1][0].startswith("'=")); self.assertTrue(rows[1][1].startswith("'  @")); self.assertEqual(rows[2][0],'अ')
    def test_xlsx_no_formula_xml_valid(self):
        data,_=export(self.report,'xlsx')
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for name in z.namelist(): ET.fromstring(z.read(name))
            xml=z.read('xl/worksheets/sheet1.xml').decode(); self.assertNotIn('<f>',xml); self.assertIn('inlineStr',xml)
    def test_json_lossless(self):
        data,_=export(self.report,'json'); self.assertEqual(json.loads(data),self.report)
    def test_pdf_header_and_many_records(self):
        self.report['rows'][1]['code']='Omega Ω'
        self.report['rows']*=100
        data,_=export(self.report,'pdf'); self.assertTrue(data.startswith(b'%PDF')); self.assertGreater(len(data),1000)
    def test_wide_long_pdf(self):
        report={'title':'Wide','columns':[str(i) for i in range(12)],'rows':[{str(i):'Long text '*600 for i in range(12)}]}
        data,_=export(report,'pdf'); self.assertTrue(data.startswith(b'%PDF'))
    def test_xlsx_oversize_never_silently_truncated(self):
        self.report['rows'][0]['feedback']='x'*32768
        with self.assertRaisesRegex(ValueError,'Excel cell'): export(self.report,'xlsx')
    def test_unknown_format(self):
        with self.assertRaises(ValueError): export(self.report,'html')
    def sheet(self,report,number=1):
        data,_=export(report,'xlsx')
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return ET.fromstring(z.read(f'xl/worksheets/sheet{number}.xml'))
    def cell(self,sheet,reference):
        return sheet.find('.//{*}c[@r="'+reference+'"]')
    def test_csv_headers_and_control_prefixed_formulas_guarded(self):
        prefixes=['',' ','\t','\r\n','\ufeff','\x00','\u200b']
        for prefix in prefixes:
            with self.subTest(prefix=repr(prefix)):
                name=prefix+'=HYPERLINK("x")'
                report={'columns':[name],'rows':[[name]]}
                rows=list(csv.reader(io.StringIO(export(report,'csv')[0].decode('utf-8-sig'),newline='')))
                self.assertEqual(rows,[["'"+name],["'"+name]])
    def test_csv_negative_numbers_remain_numbers_but_formula_strings_do_not(self):
        rows=list(csv.reader(io.StringIO(export({'columns':['v'],'rows':[[-1.5],['-1.5']]},'csv')[0].decode('utf-8-sig'))))
        self.assertEqual(rows[1][0],'-1.5')
        self.assertEqual(rows[2][0],"'-1.5")
    def test_empty_reports_all_formats(self):
        for columns in ([],['code','mark']):
            for fmt in ('csv','xlsx','json','pdf'):
                with self.subTest(columns=columns,fmt=fmt):
                    self.assertIsInstance(export({'columns':columns,'rows':[]},fmt)[0],bytes)
    def test_all_formats_reject_ragged_and_unknown_fields(self):
        for row in ([1,2],[],{'a':1,'hidden':2},{}):
            for fmt in ('csv','xlsx','json','pdf'):
                with self.subTest(row=row,fmt=fmt):
                    with self.assertRaisesRegex(ValueError,'row'):
                        export({'columns':['a'],'rows':[row]},fmt)
    def test_all_formats_reject_duplicate_or_invalid_columns(self):
        for cols in (['a','a'],[''],[1],['a',{}]):
            for fmt in ('csv','xlsx','json','pdf'):
                with self.subTest(cols=cols,fmt=fmt):
                    with self.assertRaises(ValueError): export({'columns':cols,'rows':[]},fmt)
    def test_all_formats_reject_nonfinite_nested_values(self):
        for value in (float('nan'),float('inf'),-float('inf'),{'nested':[float('nan')]}):
            for fmt in ('csv','xlsx','json','pdf'):
                with self.subTest(fmt=fmt,value=value):
                    with self.assertRaisesRegex(ValueError,'non-finite'):
                        export({'columns':['value'],'rows':[[value]]},fmt)
    def test_surrogate_rejected_cleanly(self):
        for fmt in ('csv','xlsx','json','pdf'):
            with self.subTest(fmt=fmt):
                with self.assertRaisesRegex(ValueError,'Unicode surrogate'):
                    export({'columns':['value'],'rows':[['\ud800']]},fmt)
    def test_row_count_metadata_is_checked(self):
        with self.assertRaisesRegex(ValueError,'row_count'):
            export({'columns':['a'],'rows':[[1]],'metadata':{'row_count':0}},'json')
    def test_xlsx_preserves_null_zero_bool_large_integer_and_precision(self):
        values=[None,0,True,False,9223372036854775807,0.12345678901234567]
        sheet=self.sheet({'columns':['value'],'rows':[[v] for v in values]})
        self.assertIsNone(self.cell(sheet,'A2').find('{*}v'))
        self.assertEqual(self.cell(sheet,'A3').find('{*}v').text,'0')
        self.assertEqual(self.cell(sheet,'A4').attrib['t'],'b')
        self.assertEqual(self.cell(sheet,'A4').find('{*}v').text,'1')
        self.assertEqual(self.cell(sheet,'A5').find('{*}v').text,'0')
        for row,value in ((6,values[4]),(7,values[5])):
            cell=self.cell(sheet,'A'+str(row))
            self.assertEqual(cell.attrib['t'],'inlineStr')
            self.assertEqual(cell.find('.//{*}t').text,str(value))
    def test_xlsx_preserves_carriage_returns_and_multilingual_strings(self):
        value='मराठी Ελληνικά 中文 😀\r\nTab\tEnd\rTail'
        sheet=self.sheet({'columns':['value'],'rows':[[value]]})
        self.assertEqual(self.cell(sheet,'A2').find('.//{*}t').text,value)
    def test_xlsx_invalid_control_not_silently_removed(self):
        for value in ('a\x00b','a\x01b','a\ufffeb'):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError,'cannot represent'):
                    export({'columns':['value'],'rows':[[value]]},'xlsx')
                self.assertEqual(json.loads(export({'columns':['value'],'rows':[[value]]},'json')[0])['rows'][0][0],value)
    def test_xlsx_header_and_metadata_cell_limits(self):
        reports=[{'columns':['x'*32768],'rows':[]},
                 {'columns':['a'],'rows':[],'metadata':{'long':'x'*32768}},
                 {'columns':['a'],'rows':[],'metadata':{'x'*32768:'value'}}]
        for report in reports:
            with self.subTest(report_key=list(report)):
                with self.assertRaisesRegex(ValueError,'Excel cell'): export(report,'xlsx')
    def test_xlsx_unicode_cell_limit_counts_utf16_units(self):
        report={'columns':['value'],'rows':[['😀'*16384]]}
        with self.assertRaisesRegex(ValueError,'Excel cell'): export(report,'xlsx')
    def test_xlsx_column_limit(self):
        with self.assertRaisesRegex(ValueError,'worksheet limits'):
            export({'columns':[str(i) for i in range(16385)],'rows':[]},'xlsx')
    def test_xlsx_metadata_is_explicit_text(self):
        report={'columns':['v'],'rows':[[0]],'metadata':{'formula':'=1+1','scope':[1,2]}}
        sheet=self.sheet(report,2)
        self.assertEqual(self.cell(sheet,'B2').attrib['t'],'inlineStr')
        self.assertEqual(self.cell(sheet,'B2').find('.//{*}t').text,'=1+1')
        self.assertEqual(self.cell(sheet,'B3').find('.//{*}t').text,'[1, 2]')
    def test_pdf_missing_glyph_is_explicit_error(self):
        # No fallback font means the ASCII-only built-in path, independent of
        # the fonts installed on the student's machine.
        with patch.dict('os.environ',{'CERTIGRADE_FONT':''}), patch('certigrade.reports.Path.is_file',return_value=False):
            with self.assertRaisesRegex(ValueError,'CERTIGRADE_FONT'):
                export(self.report,'pdf')
    def test_pdf_explicit_missing_font_is_not_silently_ignored(self):
        with patch.dict('os.environ',{'CERTIGRADE_FONT':'missing-test-font.ttf'}), patch('certigrade.reports.Path.is_file',return_value=False):
            with self.assertRaisesRegex(ValueError,'existing TrueType'):
                export({'columns':['a'],'rows':[['English']]},'pdf')
    def test_pdf_control_is_explicit_error(self):
        with self.assertRaisesRegex(ValueError,'control character'):
            export({'columns':['a'],'rows':[['a\x00b']]},'pdf')
    def test_pdf_extremely_long_narrow_cell(self):
        data,_=export({'columns':['a','b'],'rows':[['x'*18000,'end']]},'pdf')
        self.assertTrue(data.startswith(b'%PDF'))
    def test_json_preserves_nested_null_and_zero(self):
        report={'columns':['v'],'rows':[[{'null':None,'zero':0,'bool':False,'text':'मराठी 😀'}]],'metadata':{'row_count':1}}
        self.assertEqual(json.loads(export(report,'json')[0]),report)
if __name__=='__main__': unittest.main()
