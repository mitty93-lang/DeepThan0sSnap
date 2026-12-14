"""Reproduce the independently written sample XLSX using XlsxWriter 3.3.5."""
import datetime
from pathlib import Path
import sys
import xlsxwriter

p=Path(sys.argv[1])
if p.exists(): raise SystemExit('destination exists')
with xlsxwriter.Workbook(p,{'strings_to_formulas':False,'strings_to_urls':False}) as w:
    w.set_properties({'created':datetime.datetime(2026,12,14,0,0,tzinfo=datetime.timezone.utc),'author':'Synthicsoft Labs LLC'})
    s=w.add_worksheet('Defining constants'); b=w.add_format({'bold':True})
    s.merge_range('A1:A2','Quantity',b)
    s.merge_range('B1:C1','Exact SI definition',b)
    s.write_row('B2',['Number','Unit'])
    s.write_row('A3',['Speed of light in vacuum',299792458,'m/s'])
    s.write_row('A4',['Caesium hyperfine transition',9192631770,'Hz'])
    s.write_row('A5',['Elementary charge',1.602176634e-19,'C'])
    s.write_string('A6','Annotation <nominal> & exact')
    s.write_formula('B6','=1+1',None,2)
    s.write_string('C6','fixture-only formula')
