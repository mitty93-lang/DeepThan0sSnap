"""Review a batch of known-layout OCR tables and export only accepted records."""
import argparse,csv,hashlib,html,io,json,re,sys
from pathlib import Path
from cellframe import calc
KEY=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}\Z")
INT=re.compile(r"-?(?:0|[1-9][0-9]{0,19})\Z")
def read(p,limit):
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("file exceeds workflow input size")
    return b
def file(root,name):
    if type(name) is not str or not KEY.fullmatch(name):
        raise ValueError("provide a simple filename in the manifest directory")
    p=root/name
    if p.is_symlink() or not p.is_file():raise ValueError("missing regular file or link excluded")
    return p
def process(manifest):
    raw=read(manifest,65536); m=json.loads(raw); root=manifest.parent
    if type(m) is not dict or set(m)!={"columns","pages"}:
        raise ValueError("manifest requires columns and pages")
    cols,pages=m["columns"],m["pages"]
    if type(cols) is not list or not 1<=len(cols)<=20 or type(pages) is not list or not 1<=len(pages)<=30:
        raise ValueError("invalid column or page count")
    keys=[]
    for c in cols:
        if type(c) is not dict or set(c)!={"name","type","required"} or type(c["name"]) is not str or not KEY.fullmatch(c["name"]) or c["type"] not in ("text","integer") or type(c["required"]) is not bool or c["name"] in keys:
            raise ValueError("invalid column definition")
        keys.append(c["name"])
    seen=set(); received=0; report=[]; accepted=[]; flags=0
    for page in pages:
        if type(page) is not dict or set(page)!={"id","tsv","grid"} or type(page["id"]) is not str or not KEY.fullmatch(page["id"]) or page["id"] in seen:
            raise ValueError("duplicate or invalid page record")
        ident=page["id"]; seen.add(ident)
        t=read(file(root,page["tsv"]),2**20); received+=len(t)
        if received>4*2**20:raise ValueError("batch OCR volume exceeds 4 MiB")
        layout=read(file(root,page["grid"]),16384)
        result=calc(t,json.loads(layout)); body=result["table"]; review=result["review"]
        grouped={}
        global_count=0
        for issue in review:
            if "row" in issue:
                grouped.setdefault(issue["row"],[]).append(issue)
            else:
                global_count+=1
        state={"id":ident,"tsv_sha256":result["input_sha256"],"grid_sha256":hashlib.sha256(layout).hexdigest(),"ocr_issues":review,"rows":[]}
        if body[0]!=keys or 0 in grouped or global_count:
            state["status"]="review_page"
            state["reasons"]=(["header_mismatch"] if body[0]!=keys else [])+(["uncertain_header"] if 0 in grouped else [])+(["unmapped_words"] if global_count else [])
            flags+=1
        else:
            state["status"]="review_rows" if grouped else "processed"
            for idx,cells in enumerate(body[1:],1):
                if not any(cells) and idx not in grouped:continue
                values={}; reasons=[]
                for c,v in zip(cols,cells):
                    k=c["name"]
                    if not v:
                        if c["required"]:reasons.append(k+":required")
                        values[k]=None
                    elif c["type"]=="integer":
                        if not INT.fullmatch(v):reasons.append(k+":not_integer")
                        else:values[k]=int(v)
                    else:values[k]=v
                if idx in grouped:reasons.append("low_confidence")
                if reasons:
                    state["status"]="review_rows"
                    state["rows"].append({"grid_row":idx+1,"status":"held","reasons":reasons})
                    flags+=1
                else:
                    state["rows"].append({"grid_row":idx+1,"status":"accepted"})
                    accepted.append({"page":ident,"grid_row":idx+1,"values":values})
        report.append(state)
    return {"manifest_sha256":hashlib.sha256(raw).hexdigest(),"columns":keys,"held_count":flags,"pages":report,"accepted":accepted}
def safe_text(v):
    if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")):
        return "'"+v
    return v
def export(r,fmt):
    if fmt=="json":return json.dumps(r,ensure_ascii=True,indent=2)+"\n"
    headers=["page","grid_row",*r["columns"]]
    rows=[[o["page"],o["grid_row"],*(o["values"][k] for k in r["columns"])] for o in r["accepted"]]
    if fmt=="csv":
        stream=io.StringIO(newline="");w=csv.writer(stream,lineterminator="\n");w.writerow(headers);w.writerows([safe_text(v) for v in row] for row in rows);return stream.getvalue()
    h=lambda v:html.escape("" if v is None else str(v))
    body="".join("<tr>"+"".join("<td>"+h(v)+"</td>" for v in row)+"</tr>\n" for row in rows)
    return "<!doctype html><html lang='en'><meta charset='utf-8'><title>ScanPack review</title><h1>Accepted scan rows</h1><p>Held for review: "+str(r["held_count"])+"</p><table><caption>Accepted rows only</caption><thead><tr>"+"".join("<th scope='col'>"+h(v)+"</th>" for v in headers)+"</tr></thead><tbody>"+body+"</tbody></table></html>\n"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("--format",choices=("json","csv","html"),default="json");a=p.parse_args()
    try:
        result=process(a.manifest)
        sys.stdout.write(export(result,a.format))
        return int(bool(result["held_count"]))
    except (OSError,ValueError,TypeError,RecursionError,csv.Error):
        print("invalid scan batch or unreadable local input",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
