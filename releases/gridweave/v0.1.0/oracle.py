"""Independently recompute table occupancy and verify primary reference cells."""
from pathlib import Path
from xml.etree import ElementTree as ET
import sys
root=ET.fromstring(Path(sys.argv[1]).read_bytes())
table=root.find('body/table')
assert table.findtext('caption')=='SI defining constants'
cells={}
for tag,first in [('thead',0),('tbody',2)]:
    for ri,row in enumerate(table.findall(tag+'/tr'),first):
        col=0
        for node in row:
            while (ri,col) in cells: col+=1
            for y in range(ri,ri+int(node.attrib.get('rowspan','1'))):
                for x in range(col,col+int(node.attrib.get('colspan','1'))):
                    assert (y,x) not in cells
                    cells[y,x]=node
            col+=1
assert set(cells)=={(r,c) for r in range(6) for c in range(3)}
assert cells[0,0] is cells[1,0] and cells[0,1] is cells[0,2]
assert [cells[r,1].text for r in range(2,6)]==['299792458','9192631770','1.602176634E-19','[formula omitted]']
assert cells[5,0].text=='Annotation <nominal> & exact'
ids={el.attrib.get('id') for el in table.iter('th')}
for el in table.iter('td'):
    headers=el.attrib['headers'].split()
    assert len(headers)==3 and set(headers)<ids
assert cells[2,1].attrib['headers']=='h-B1 h-B2 h-A3'
assert all(not el.attrib.get('href') for el in table.iter())
assert len(set(map(id,cells.values())))==16
print('Verified: 18 positions, 16 anchors, two spans, eight linked data cells and formula omission.')
