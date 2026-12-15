from pathlib import Path
import json,sys,hashlib
from PIL import Image
folder=Path(sys.argv[1])
p=json.loads((folder/'receipt.json').read_bytes())
expected={'wide-region':('A',(34,13,181,88),'wide.png'),
          'tall-region':('B',(5,29,35,85),'tall.png')}
assert p['crop_count']==2
for r in p['crops']:
    label, (x,y,u,v), f=expected.pop(r['id'])
    assert (r['panel'],tuple(r['source_rect']))==(label,(x,y,u,v))
    path=folder/r['crop']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==r['crop_sha256']
    with Image.open(f) as im,Image.open(path) as cropped:
        a=im.convert('RGBA')
        assert cropped.size==(u-x,v-y)
        assert list(cropped.get_flattened_data())==[a.getpixel((i,j)) for j in range(y,v) for i in range(x,u)]
assert not expected
print('Two source crops: A (34,13)–(181,88), B (5,29)–(35,85); all 12,705 RGBA pixels independently match.')
