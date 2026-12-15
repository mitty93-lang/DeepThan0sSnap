"""Resolve explicit normalized contact-sheet boxes to original upright pixels."""
import argparse,hashlib,io,json,re,sys
from pathlib import Path
from PIL import Image,ImageOps

S=1_000_000
CAP=8*1024*1024
def read(p,cap):
    with p.open('rb') as f: b=f.read(cap+1)
    if len(b)>cap: raise ValueError('input exceeds size limit')
    return b
def sha(b):return hashlib.sha256(b).hexdigest()
def size(a):
    if not isinstance(a,list) or len(a)!=2 or any(type(x) is not int or not 1<=x<=4096 for x in a):
        raise ValueError('invalid image dimensions')
    return tuple(a)
def box(a,lim):
    if not isinstance(a,list) or len(a)!=4 or any(type(x) is not int for x in a):
        raise ValueError('boxes must contain four integer edges')
    x,y,u,v=a
    if not 0<=x<u<=lim[0] or not 0<=y<v<=lim[1]:raise ValueError('box is empty, reversed, or outside its coordinate domain')
    return tuple(a)
def contains(a,b):return a[0]<=b[0]<b[2]<=a[2] and a[1]<=b[1]<b[3]<=a[3]
def intersects(a,b):return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])
def decode(b):
    with Image.open(io.BytesIO(b),formats=['PNG','JPEG']) as im:
        size(list(im.size))
        if im.width*im.height>8_000_000 or getattr(im,'n_frames',1)!=1:raise ValueError('requires one still image within size limits')
        raw_size=im.size
        norm=ImageOps.exif_transpose(im).convert('RGBA')
        norm.info.clear()
    return raw_size,norm
def plain_json(b):
    def fields(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=fields)
def png(im):
    out=io.BytesIO(); im.save(out,'PNG',compress_level=9,optimize=False); return out.getvalue()
def annotate(sheet_raw,layout_raw,answers_raw,source_bytes):
    a=plain_json(answers_raw); l=plain_json(layout_raw)
    if (a['schema']!='deepthan0ssnap.pixellocate.answers.v1' or a['sheet_sha256']!=sha(sheet_raw)
        or a['layout_sha256']!=sha(layout_raw) or l['output_sha256']!=sha(sheet_raw)):
        raise ValueError('answer, layout and sheet pins do not agree')
    dim=size(l['size']); source_dim,sheet=decode(sheet_raw)
    if dim!=source_dim or dim!=sheet.size or l['coordinate_format']!='left, top, right-exclusive, bottom-exclusive':
        raise ValueError('sheet metadata does not match actual pixels')
    ps=l['panels']; panels={}
    if not isinstance(ps,list) or not 1<=len(ps)<=4 or len(ps)!=len(source_bytes):raise ValueError('supply original source images in panel order')
    for i,(item,b) in enumerate(zip(ps,source_bytes)):
        mark=item['panel']; rect=box(item['panel_rect'],dim); fill=box(item['content_rect'],dim)
        if mark!='ABCD'[i] or not contains(rect,fill) or any(intersects(rect,v[0]) for v in panels.values()):
            raise ValueError('invalid panel map geometry')
        if sha(b)!=item['source_sha256'] or len(b)!=item['source_bytes']:raise ValueError('source image does not match its original panel')
        raw_sz,im=decode(b)
        if raw_sz!=size(item['encoded_size']) or im.size!=size(item['oriented_size']) or fill[2]-fill[0]>im.width or fill[3]-fill[1]>im.height:
            raise ValueError('source image dimensions or panel scale differ')
        panels[mark]=(rect,fill,im)
    cases=a['boxes']
    if not isinstance(cases,list) or not 1<=len(cases)<=64:raise ValueError('supply 1–64 boxes')
    entries=[]; crops={};seen=set();pixels=0;bundle_bytes=0
    for q in cases:
        ident=q['id']
        if not isinstance(ident,str) or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,31}',ident) or ident in seen:
            raise ValueError('invalid or repeated box ID')
        seen.add(ident)
        bx=box(q['edges_ppm'],(S,S))
        scaled=tuple(v*dim[i%2] for i,v in enumerate(bx))
        matched=[(m,f,im) for m,(_,f,im) in panels.items() if contains(tuple(v*S for v in f),scaled)]
        if len(matched)!=1:raise ValueError(f'{ident}: box touches padding or multiple images')
        m,f,im=matched[0]
        output=[]
        for i,v in enumerate(scaled):
            j=i%2
            n=(v-f[j]*S)*im.size[j]; den=(f[j+2]-f[j])*S
            result,rem=divmod(n,den)
            output.append(result+int(i>=2 and rem!=0))
        result=box(output,im.size)
        pixels+=(result[2]-result[0])*(result[3]-result[1])
        if pixels>8_000_000:raise ValueError('total cropped pixel budget exceeded')
        b=png(im.crop(result));bundle_bytes+=len(b)
        if bundle_bytes>24*1024*1024:raise ValueError('total crop byte budget exceeded')
        name=ident+'.png'; crops[name]=b
        entries.append({'id':ident,'panel':m,'normalized_edges_ppm':list(bx),'source_rect':output,
                        'source_size':list(im.size),'crop':name,'crop_sha256':sha(b)})
    return {'schema':'deepthan0ssnap.pixellocate.receipt.v1',
            'sheet_sha256':sha(sheet_raw),'layout_sha256':sha(layout_raw),
            'coordinate_frame':'source raster after EXIF orientation; integer half-open pixel edges',
            'crop_count':len(entries),'crops':entries,
            'attribution':'Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'},crops
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('sheet',type=Path);p.add_argument('layout',type=Path);p.add_argument('answers',type=Path)
    p.add_argument('out',type=Path);p.add_argument('images',type=Path,nargs='+')
    a=p.parse_args()
    try:
        if not 1<=len(a.images)<=4:raise ValueError('provide 1–4 original images')
        report,crops=annotate(read(a.sheet,CAP),read(a.layout,128_000),read(a.answers,128_000),[read(x,CAP) for x in a.images])
        a.out.mkdir()
        outputs=dict(crops)
        outputs['receipt.json']=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
        for n,b in outputs.items():
            with (a.out/n).open('xb') as f:f.write(b)
    except (ValueError,OSError,KeyError,TypeError,AttributeError,Image.DecompressionBombError) as e:
        print(f'PixelLocate: {e}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
