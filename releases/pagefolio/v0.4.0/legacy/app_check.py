"""Synthetic real OCR and exact HTTP form workflow, across process restart."""
import io,json,re,subprocess,sys,tempfile,urllib.request,urllib.parse
from pathlib import Path
from hashlib import sha256
from PIL import Image,ImageDraw,ImageFont
from check import pdf
with tempfile.TemporaryDirectory() as t:
    d=Path(t);db=d/"library.sqlite";embedded=d/"embedded.pdf";embedded.write_bytes(pdf("Embedded harbor"))
    canvas=Image.new("RGB",(900,260),"white");font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",54)
    ImageDraw.Draw(canvas).text((30,60),"Winter Harbor 42",font=font,fill="black")
    scan=d/"scan.pdf";canvas.save(scan,"PDF");img=d/"scan.png";canvas.save(img)
    def start():
        s=subprocess.Popen([sys.executable,"-B","folio.py","--db",str(db)],stdout=subprocess.PIPE,text=True)
        return s,"http://127.0.0.1:"+str(json.loads(s.stdout.readline())["port"])
    def stop(s):s.terminate();s.wait(10)
    s,url=start()
    try:
        def get(path="/"):return urllib.request.urlopen(url+path,timeout=40).read().decode()
        def post(path,kv):return urllib.request.urlopen(urllib.request.Request(url+path,data=urllib.parse.urlencode(kv).encode()),timeout=100).read().decode()
        token=re.search('name=token value="([^"]+)"',get()).group(1)
        h=lambda p:sha256(p.read_bytes()).hexdigest()
        for p,title in ((embedded,"Embedded"),(scan,"Scanned"),(img,"Image")):
            assert "Saved." in post("/import",dict(token=token,path=p,pin=h(p),title=title))
        result=get("/?q=Winter+Harbor")
        assert "Scanned" in result and "Image" in result and result.count("Normalized region:")==2
        post("/note",dict(token=token,doc=h(scan),page=1,start=0,end=2,note="Verify fictional title"))
    finally:stop(s)
    s,url=start()
    try:
        rows=json.loads(get("/export.json"));assert len(rows)==1 and rows[0]["method"]=="ocr" and rows[0]["note"]=="Verify fictional title"
        assert "Winter" in get("/export.csv") and "Verify fictional title" in get()
        try:post("/note",dict(token="wrong",doc=h(scan),page=1,start=0,end=2,note="bad"));raise AssertionError()
        except urllib.error.HTTPError as e:assert e.code==400
        assert len(json.loads(get("/export.json")))==1
    finally:stop(s)
    print("PASS: real native embedded PDF, scanned PDF OCR, PNG OCR; actual loopback HTML forms, region note, restart, JSON/CSV, forged token held")
