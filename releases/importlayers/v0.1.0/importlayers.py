"""Read explicit Python source files as syntax and explain local dependency order."""
import argparse,ast,hashlib,json,re,sys
from pathlib import Path

MODULE=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}(?:\.[A-Za-z_][A-Za-z0-9_]{0,63}){0,7}")
def unique(items):
 d={}
 for k,v in items:
  if k in d:raise ValueError('duplicate field')
  d[k]=v
 return d
def graph(tree,r,names):
 found=set()
 def add(m):
  if m in names:found.add(m)
 for x in ast.walk(tree):
  if isinstance(x,ast.Import):
   for i in x.names:add(i.name)
  elif isinstance(x,ast.ImportFrom):
   pkg=r.split('.') if names[r] else r.split('.')[:-1]
   if x.level>len(pkg):continue
   prefix='.'.join(pkg[:len(pkg)-x.level+1]) if x.level else ''
   base='.'.join(v for v in (prefix,x.module) if v)
   add(base)
   for i in x.names:add('.'.join(v for v in (base,i.name) if v))
 return found
def report(spec,root):
 if not isinstance(spec,dict)or set(spec)!={'modules'}or not isinstance(spec['modules'],dict)or not 1<=len(spec['modules'])<=128:raise ValueError('expected 1–128 modules')
 names=spec['modules']
 if any(not MODULE.fullmatch(n)or type(v)is not bool or n.split('.')[-1]=='__init__'for n,v in names.items()):raise ValueError('expected module name and package boolean')
 sources={}
 for n,is_package in sorted(names.items()):
  rel=n.replace('.','/')+('/__init__.py' if is_package else '.py')
  p=root
  for part in rel.split('/'):
   p=p/part
   if p.is_symlink():raise ValueError('source path symlink rejected')
  if not p.is_file():raise ValueError(f'missing source for {n}')
  with p.open('rb')as f:raw=f.read((256<<10)+1)
  if len(raw)>256<<10:raise ValueError('source too large')
  text=raw.decode('utf-8-sig')
  try:tree=ast.parse(text,filename=rel)
  except SyntaxError:raise ValueError(f'malformed Python syntax in {rel}')from None
  sources[n]=dict(path=rel,sha256=hashlib.sha256(raw).hexdigest(),depends_on=sorted(graph(tree,n,names)))
 g={n:set(s['depends_on'])for n,s in sources.items()}
 todo=set(g);layers=[]
 while todo:
  ready=sorted(n for n in todo if not g[n]&todo)
  if not ready:break
  layers.append(ready);todo.difference_update(ready)
 # Small graph: use reachability intersections to find cycle components exactly.
 def reaches(start):
  visited=set();front=list(g[start])
  while front:
   k=front.pop()
   if k in visited:continue
   visited.add(k);front.extend(g[k]-visited)
  return visited
 reach={n:reaches(n)for n in todo};cycle=[];visited=set()
 for n in sorted(todo):
  if n not in reach[n]or n in visited:continue
  comp=sorted(k for k in reach[n]&todo if n in reach[k]);cycle.append(comp);visited.update(comp)
 return dict(schema='deepthan0ssnap.import-layers.v1',sources=sources,dependency_first_layers=layers,
             cyclic_components=cycle,blocked_by_cycles=sorted(todo-visited))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('source_root',type=Path);a=p.parse_args()
 try:
  with a.manifest.open('rb')as f:raw=f.read(65537)
  if len(raw)>65536:raise ValueError('manifest too large')
  r=report(json.loads(raw.decode(),object_pairs_hook=unique),a.source_root)
  r['manifest_sha256']=hashlib.sha256(raw).hexdigest()
 except (OSError,ValueError,RecursionError)as e:
  print(f'Cannot map module structure: {e}',file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return int(bool(r['cyclic_components']))
if __name__=='__main__':sys.exit(main())
