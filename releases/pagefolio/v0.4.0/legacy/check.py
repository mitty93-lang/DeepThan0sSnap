from hashlib import sha256
from pathlib import Path
import tempfile,subprocess,sys,json
def pdf(text):
    c=f"BT /F1 12 Tf 25 120 Td ({text}) Tj ET".encode()
    entries=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 150] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Length "+str(len(c)).encode()+b" >>\nstream\n"+c+b"\nendstream"]
    d=bytearray(b"%PDF-1.4\n"); offsets=[]
    for i,v in enumerate(entries,1):offsets.append(len(d));d.extend(f"{i} 0 obj\n".encode()+v+b"\nendobj\n")
    start=len(d);d.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for o in offsets:d.extend(f"{o:010} 00000 n \n".encode())
    d.extend(f"trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n{start}\n%%EOF\n".encode());return bytes(d)
with tempfile.TemporaryDirectory() as d:
    root=Path(d);db=root/"notes.sqlite";a=root/"a.pdf";b=root/"b.pdf";out=root/"review.html"
    old=pdf("Harbor document phrase");next=pdf("Different harbor note");a.write_bytes(old);b.write_bytes(next)
    h=lambda b:sha256(b).hexdigest()
    def run(*args,ok=True):
        r=subprocess.run([sys.executable,"-B","pagefolio.py","--db",str(db),*map(str,args)],capture_output=True,text=True)
        assert (r.returncode==0)==ok,r.stderr
        return json.loads(r.stdout) if ok else None
    run("add",a,"--sha256","0"*64,"--title","First",ok=False)
    for path,raw,title in [(a,old,"First"),(b,next,"Second")]:assert run("add",path,"--sha256",h(raw),"--title",title)["indexed_pages"]==1
    rows=run("search","HARBOR");assert [(x["title"],x["page"]) for x in rows]==[("First",1),("Second",1)]
    run("note",h(old),1,"absent","no",ok=False);run("note",h(old),2,"harbor","no",ok=False)
    run("note",h(old),1,"harbor","<review>");assert run("list")[0]["note"]=="<review>"
    assert run("export",out)["exported"]==1 and "&lt;review&gt;" in out.read_text() and h(old) in out.read_text()
    run("export",out,ok=False);assert a.read_bytes()==old and b.read_bytes()==next
    print("PASS: 2 native PDFs, persistent cross-process notes, exact page-bound quote, standalone escaped HTML, 4 negative cases")
