"""Build the original worked presentation with python-pptx 1.0.2."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from pptx import Presentation
from pptx.util import Inches

r=Presentation()
r.core_properties.title='Reading room orientation'
first=r.slides.add_slide(r.slide_layouts[5]);first.shapes.title.text='West & East'
group=first.shapes.add_group_shape()
t=group.shapes.add_textbox(Inches(1),Inches(2),Inches(5),Inches(1))
t.text_frame.text='Read the <quiet hours> notice.'
first.notes_slide.notes_text_frame.text='Private rehearsal note for the west room.'
second=r.slides.add_slide(r.slide_layouts[5]);second.shapes.title.text='Study hours'
second._element.set('show','0')
tbl=second.shapes.add_table(2,2,Inches(1),Inches(2),Inches(5),Inches(1)).table
for i,row in enumerate([('Room','Start'),('West','09:00')]):
    for j,value in enumerate(row):
        tbl.cell(i,j).text=value
# Reorder presentation relationships independently of the numeric part filenames.
ids=r.slides._sldIdLst
second_id=ids[1]
ids.remove(second_id)
ids.insert(0,second_id)
buf=BytesIO()
r.save(buf)
with ZipFile(buf) as src, ZipFile(Path('orientation.pptx'),'w') as out:
    for name in sorted(src.namelist()):
        info=ZipInfo(name,(2026,12,15,0,0,0))
        info.create_system=3
        info.external_attr=0o100644<<16
        out.writestr(info,src.read(name),compress_type=ZIP_DEFLATED,compresslevel=9)
