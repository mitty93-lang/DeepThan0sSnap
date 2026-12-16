"""Read local XLSX formula dependencies without evaluating formulas."""
import argparse,hashlib,io,json,re,sys,zipfile
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.formula import Tokenizer
from openpyxl.utils.cell import range_boundaries,get_column_letter
ADDRESS=r'\$?[A-Z]{1,3}\$?[1-9][0-9]{0,5}'
TOKEN=re.compile(rf"(?:(?:'((?:[^']|'')+)'|([A-Za-z_][\w. ]*))!)?({ADDRESS})(?::({ADDRESS}))?\Z")
def load(p):
 with p.open('rb') as f:b=f.read(8_000_001)
 if len(b)>8_000_000 or p.suffix.lower()!='.xlsx':raise ValueError('expected bounded local XLSX')
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  m=z.infolist(); names=[x.filename for x in m]
  if len(m)>512 or len(set(names))!=len(names) or sum(x.file_size for x in m)>32_000_000:raise ValueError('unsafe package sizes or names')
  if any(x.startswith(('/','\\')) or '\\' in x or '..' in x.split('/') for x in names):raise ValueError('unsafe package name')
  if any('vbaproject' in x.lower() for x in names):raise ValueError('macro-bearing package not accepted')
 return load_workbook(io.BytesIO(b),read_only=True,data_only=False,keep_links=False),hashlib.sha256(b).hexdigest()
def graph(w,sheet,address):
 if sheet not in w.sheetnames or not re.fullmatch(ADDRESS,address):raise ValueError('invalid requested worksheet or cell')
 sheets={name:w[name] for name in w.sheetnames}
 if len(sheets)>16 or any((s.max_row or 0)>2000 or (s.max_column or 0)>128 for s in sheets.values()):raise ValueError('worksheet dimensions exceed bounds')
 maps={s:{c.coordinate:c for row in page.iter_rows() for c in row if c.value is not None} for s,page in sheets.items()}
 work=[(sheet,address.replace('$',''))];seen=set();rows=[]
 while work:
  name,addr=work.pop(0)
  if (name,addr) in seen:continue
  if len(seen)>=512 or len(work)>1024:raise ValueError('dependency graph exceeds bound')
  seen.add((name,addr));c=maps[name].get(addr)
  if c is None:rows.append(dict(sheet=name,cell=addr,status='blank'));continue
  if c.data_type!='f':rows.append(dict(sheet=name,cell=addr,status='input'));continue
  deps=[];held=[]
  if not isinstance(c.value,str):held.append('special-formula')
  else:
   for item in Tokenizer(c.value).items:
    if (item.type,item.subtype)!=('OPERAND','RANGE'):continue
    m=TOKEN.fullmatch(item.value)
    if not m:held.append('nonlocal-or-named-reference');continue
    to=(m[1].replace("''","'") if m[1] else m[2]) or name
    if to not in maps:held.append('worksheet-not-found');continue
    a=m[3].replace('$','');b=(m[4] or m[3]).replace('$','')
    x,y,u,v=range_boundaries(a+':'+b)
    if not (1<=x<=u<=128 and 1<=y<=v<=2000) or (u-x+1)*(v-y+1)>128:held.append('range-outside-supported-bounds');continue
    deps.extend((to,f'{get_column_letter(i)}{j}') for j in range(y,v+1) for i in range(x,u+1))
  deps=list(dict.fromkeys(deps));work.extend(deps)
  rows.append(dict(sheet=name,cell=addr,status='partial' if held else 'formula',references=[dict(sheet=a,cell=b) for a,b in deps],held=held))
 active=set();complete=set();loops=set()
 edges={(r['sheet'],r['cell']):[(x['sheet'],x['cell']) for x in r.get('references',[])] for r in rows}
 def visit(node):
  if node in active:loops.add(node);return
  if node in complete:return
  active.add(node)
  for child in edges.get(node,[]):visit(child)
  active.remove(node);complete.add(node)
 visit((sheet,address.replace('$','')))
 return dict(root=dict(sheet=sheet,cell=address),nodes=rows,cycle_detected=bool(loops),complete=not any(r['status']=='partial' for r in rows))
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('workbook',type=Path);a.add_argument('sheet');a.add_argument('cell');q=a.parse_args()
 w,d=load(q.workbook)
 try:out=graph(w,q.sheet,q.cell);out['workbook_sha256']=d
 finally:w.close()
 print(json.dumps(out,sort_keys=True,indent=2))
 return 0 if out['complete'] else 1
if __name__=='__main__':
 try:raise SystemExit(main())
 except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile) as e:print(f'CellLine: {e}',file=sys.stderr);raise SystemExit(2)
