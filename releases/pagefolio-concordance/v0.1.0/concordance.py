"""PageFolio Concordance Desk: a local evidence matrix of explicit phrases."""
import argparse,html,io,json,re,zipfile
from pathlib import Path
import reading_packet as p
SCHEMA='pagefolio.concordance.v1'
CHANNELS={'embedded','ocr'}
def compile_matrix(parent,expected,raw):
 r=p.parent_record(parent,expected); req=p.dec(raw);p.keys(req,'title documents phrases channels')
 title,docs,phrases,chans=(req[k]for k in ('title','documents','phrases','channels'))
 if type(title)is not str or not 1<=len(title)<=100 or title.strip()!=title or not title.isprintable():raise ValueError('invalid title')
 if type(docs)is not list or not 2<=len(docs)<=12 or len(set(map(p.pin,docs)))!=len(docs):raise ValueError('choose 2–12 different source hashes')
 if type(chans)is not list or not chans or any(type(x)is not str or x not in CHANNELS for x in chans)or len(set(chans))!=len(chans):raise ValueError('choose explicit supported channels')
 if type(phrases)is not list or not 1<=len(phrases)<=12:raise ValueError('choose 1–12 phrases')
 normalized=[]
 for q in phrases:
  if type(q)is not str or not 1<=len(q)<=80 or q.strip()!=q or not q.isprintable()or not 1<=len(q.split())<=8:raise ValueError('invalid phrase')
  normalized.append(tuple(q.casefold().split()))
 if len(set(normalized))!=len(normalized):raise ValueError('duplicate normalized phrase')
 native=p.native();columns=[];cells=[]
 for d in docs:
  sections=[s for s in r['sections']if s['doc']==d]
  if not sections:raise ValueError('selected source not found')
  sections.sort(key=lambda s:s['section'])
  titles={s['title']for s in sections}
  if len(titles)!=1:raise ValueError('inconsistent document title')
  columns.append({'doc':d,'title':sections[0]['title'],'sections':len(sections)})
  eligible=[(s,reg)for s in sections for reg in s['regions']if reg['channel']in chans]
  for phrase in phrases:
   hits=[]
   for s,reg in eligible:
    for a,b in native.matches(reg['words'],phrase):
     if len(hits)>=256:raise ValueError('cell match bound exceeded; narrow phrase')
     hits.append({'section':s['section'],'label':s['label'],'section_sha256':s['sha256'],'region':reg['id'],'region_sha256':reg['sha256'],'channel':reg['channel'],'path':reg['path'],'start':a,'end':b,'text':' '.join(w['text']for w in reg['words'][a:b])})
   cells.append({'doc':d,'phrase':phrase,'status':'matches'if hits else 'no_match_in_selected_regions'if eligible else 'no_selected_channel_regions','eligible_regions':len(eligible),'count':len(hits),'citations':hits})
 if sum(c['count']for c in cells)>2048:raise ValueError('matrix match bound exceeded')
 return {'schema':SCHEMA,'credit':p.CREDIT,'title':title,'parent_sha256':expected,'request_sha256':p.sha(raw),'documents':columns,'phrases':phrases,'channels':chans,'cells':cells,'notes_included':False}
def output(parent,expected,request):
 r=compile_matrix(parent,expected,p.read(request,64000));data=p.enc(r);esc=lambda x:html.escape(str(x),quote=True)
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>'+esc(r['title'])+'</title><style>body{font:16px system-ui;max-width:1000px;margin:auto;padding:1em}table{border-collapse:collapse}th,td{border:1px solid #aaa;padding:.55em;vertical-align:top}small{overflow-wrap:anywhere}article{margin:1em 0}</style></head><body><main><h1>'+esc(r['title'])+'</h1><p>'+esc(p.CREDIT)+'</p><p>Counts of exact casefolded contiguous native words, within selected regions only. Zero does not prove absence from the physical original. OCR may be wrong. No notes included.</p><table><caption>Selected phrase evidence counts</caption><thead><tr><th scope="col">Phrase</th>']
 for d in r['documents']:h.append('<th scope="col">'+esc(d['title'])+'</th>')
 h.append('</tr></thead><tbody>')
 for q in r['phrases']:
  h.append('<tr><th scope="row">'+esc(q)+'</th>')
  for d in r['documents']:
   c=next(x for x in r['cells']if x['phrase']==q and x['doc']==d['doc']);h.append('<td>'+esc(c['count'])+'<br>'+esc(c['status'])+'</td>')
  h.append('</tr>')
 h.append('</tbody></table><h2>Exact citation evidence</h2>')
 for c in r['cells']:
  if not c['citations']:continue
  h.append('<article><h3>'+esc(c['phrase'])+'</h3><small>Source '+esc(c['doc'])+'</small><ul>')
  for x in c['citations']:
   h.append('<li>'+esc(x['text'])+' — '+esc(x['label'])+' · '+esc(x['channel'])+' · region '+esc(x['region'])+' · words '+esc(x['start'])+'–'+esc(x['end'])+' (end exclusive)<br><small>Section '+esc(x['section_sha256'])+'<br>Region '+esc(x['region_sha256'])+'</small></li>')
  h.append('</ul></article>')
 h.append('</main></body></html>')
 files={'matrix.json':data,'concordance.html':''.join(h).encode()};files['SHA256SUMS']=''.join(f'{p.sha(v)}  {k}\n'for k,v in sorted(files.items())).encode()
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w')as z:
  for k,v in sorted(files.items()):
   zi=zipfile.ZipInfo(k,(2020,1,1,0,0,0));zi.create_system=3;zi.external_attr=0o100600<<16;z.writestr(zi,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return r,p.sha(data),b.getvalue()
def main():
 ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='mode',required=True)
 for mode in ('preview','export','verify'):
  q=sub.add_parser(mode)
  for f in ('parent','parent_sha256','request'):q.add_argument(f)
  if mode=='export':q.add_argument('confirmation');q.add_argument('output')
  if mode=='verify':q.add_argument('output')
 a=ap.parse_args()
 try:
  r,c,b=output(a.parent,a.parent_sha256,a.request)
  if a.mode=='preview':o={'confirmation':c,'matrix':r}
  else:
   if a.mode=='export':
    if p.pin(a.confirmation)!=c:raise ValueError('confirmation mismatch')
    p.write(a.output,b)
   elif p.read(a.output,16_000_000)!=b:raise ValueError('exact concordance replay mismatch')
   o={'status':'verified','sha256':p.sha(b),'bytes':len(b),'cells':len(r['cells']),'matches':sum(x['count']for x in r['cells'])}
  print(json.dumps(o,indent=2,ensure_ascii=True));return 0
 except (ValueError,TypeError,KeyError,UnicodeError,OSError,ArithmeticError,RecursionError,zipfile.BadZipFile,RuntimeError)as e:ap.exit(2,'Held: '+ascii(str(e))+'\n')
if __name__=='__main__':raise SystemExit(main())
