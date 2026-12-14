from html.parser import HTMLParser
from pathlib import Path
import sys
class Readback(HTMLParser):
    def __init__(self):
        super().__init__();self.tags=[];self.text=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag)
    def handle_data(self,text):
        self.text.append(text)
raw=Path(sys.argv[1]).read_text()
p=Readback();p.feed(raw)
txt="".join(p.text)
assert "Café archive notice" in txt
assert "The café opens <draft> on Monday." in txt
assert "Attachment parts omitted: 1" in txt
assert not set(p.tags)&{"a","script","img","iframe","draft"}
assert all(s not in raw for s in ("ATTACHMENT_NOT_EXPORTED","ALTERNATIVE_NOT_EXPORTED","private.txt","@example.invalid"))
print("Independent HTML readback: decoded subject/body, one attachment omitted, remote HTML and sender/recipient excluded.")
