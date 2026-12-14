import io
from pathlib import Path
import unittest
from zipfile import ZipFile
from gridweave import export, point

SHEET='Defining constants'
RAW=Path(__file__).with_name('SI-constants.xlsx').read_bytes()

def run(raw=RAW,cells='A1:C6',rows=2,sheet=SHEET):
    return export(raw,sheet,cells,rows,True,'SI defining constants')

def change(old,new):
    f=io.BytesIO()
    with ZipFile(io.BytesIO(RAW)) as original, ZipFile(f,'w') as out:
        for ent in original.infolist():
            b=original.read(ent)
            if ent.filename=='xl/worksheets/sheet1.xml':
                assert b.count(old)==1
                b=b.replace(old,new)
            out.writestr(ent.filename,b)
    return f.getvalue()

class GridWeaveTests(unittest.TestCase):
    def test_exact_snapshot(self):
        self.assertEqual(run(),Path(__file__).with_name('sample.html').read_bytes())

    def test_spans_and_formula_omission(self):
        out=run().decode()
        for term in ('rowspan="2"', 'colspan="2"', 'headers="h-B1 h-B2 h-A3"', '299792458',
                     'Annotation &lt;nominal&gt; &amp; exact','[formula omitted]'):
            self.assertIn(term,out)
        self.assertNotIn('1+1',out)

    def test_range_cannot_split_merge(self):
        with self.assertRaisesRegex(ValueError,'cuts through'):
            run(cells='A1:B6')

    def test_boundary_cannot_split_merge(self):
        with self.assertRaisesRegex(ValueError,'header/body'):
            run(rows=1)

    def test_unknown_sheet_and_address(self):
        with self.assertRaisesRegex(ValueError,'visible worksheet'):
            run(sheet='Not a sheet')
        self.assertEqual(point('XFD1048576'),(1048576,16384))
        with self.assertRaisesRegex(ValueError,'bounds'):
            point('XFE1048576')

    def test_hidden_rows_stay_unexported(self):
        raw=change(b'<row r="3"',b'<row r="3" hidden="1"')
        with self.assertRaisesRegex(ValueError,'hidden row'):
            run(raw=raw)

    def test_no_hidden_columns(self):
        raw=change(b'<sheetData>',b'<cols><col min="2" max="2" hidden="1"/></cols><sheetData>')
        with self.assertRaisesRegex(ValueError,'hidden column'):
            run(raw=raw)
