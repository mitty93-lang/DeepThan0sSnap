"""Reconstruct a declared table grid from native Tesseract TSV."""
import argparse,bisect,csv,hashlib,io,json,math,sys
from pathlib import Path
HEAD="level page_num block_num par_num line_num word_num left top width height conf text".split()
def cuts(seq):
    if type(seq) is not list or not 2<=len(seq)<=101 or any(type(v) is not int or not 0<=v<=100000 for v in seq) or any(a>=b for a,b in zip(seq,seq[1:])):
        raise ValueError("grid cuts must be increasing nonnegative pixel integers")
    return seq
def calc(tsv,layout):
    if type(layout) is not dict or set(layout)!={"x_cuts","y_cuts","page","min_confidence"}:
        raise ValueError("grid definition missing or has extra fields")
    x,y=cuts(layout["x_cuts"]),cuts(layout["y_cuts"])
    page=layout["page"]; minimum=layout["min_confidence"]
    if type(page) is not int or page<1 or type(minimum) not in (int,float) or not 0<=minimum<=100:
        raise ValueError("invalid page or confidence")
    words=csv.reader(io.StringIO(tsv.decode("utf-8-sig"),newline=""),delimiter="\t",quoting=csv.QUOTE_NONE)
    if next(words,None)!=HEAD:
        raise ValueError("not native Tesseract TSV")
    grid=[[[] for _ in x[1:]] for _ in y[1:]]
    flags=[]
    observed=False
    for i,row in enumerate(words,2):
        if len(row)!=len(HEAD):
            raise ValueError("invalid TSV row")
        level,p=map(int,row[:2])
        if p!=page:continue
        observed=True
        if level!=5:continue
        l,t,w,h=map(int,row[6:10]); c=float(row[10]); token=row[11].strip()
        if min(l,t)<0 or min(w,h)<=0 or not math.isfinite(c) or not 0<=c<=100:
            raise ValueError("invalid TSV word geometry or confidence")
        if not token:continue
        col=bisect.bisect_right(x,l)-1; r=bisect.bisect_right(y,t)-1
        if not (0<=col<len(x)-1 and 0<=r<len(y)-1 and l+w<=x[col+1] and t+h<=y[r+1]):
            flags.append({"tsv_row":i,"reason":"outside_or_crosses_grid"})
        elif c<minimum:
            flags.append({"tsv_row":i,"reason":"low_confidence","row":r,"column":col})
        else:
            grid[r][col].append((t,l,i,token))
    if not observed:raise ValueError("requested page absent")
    table=[[" ".join(z[3] for z in sorted(col,key=lambda v:(v[1],v[0],v[2]))) for col in row] for row in grid]
    return {"page":page,"input_sha256":hashlib.sha256(tsv).hexdigest(),"table":table,"review":flags}
def read(path,limit):
    with path.open("rb") as f: b=f.read(limit+1)
    if len(b)>limit:raise ValueError("input too large")
    return b
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tsv",type=Path);p.add_argument("grid",type=Path);a=p.parse_args()
    try:
        r=calc(read(a.tsv,8*1024*1024),json.loads(read(a.grid,16384)))
        print(json.dumps(r,indent=2,ensure_ascii=True));return int(bool(r["review"]))
    except (ValueError,OSError,OverflowError,RecursionError,csv.Error):
        print("invalid native TSV or grid",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
