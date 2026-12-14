from html.parser import HTMLParser
from pathlib import Path
import sys
class Parse(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
        self.cells=[]
        self.current=None
    def handle_starttag(self,t,attrs):
        self.tags.append(t)
        if t=="section":
            self.current=[]
            self.cells.append((dict(attrs)["data-cell"],self.current))
    def handle_endtag(self,t):
        if t=="section": self.current=None
    def handle_data(self,text):
        if self.current is not None: self.current.append(text)
p=Parse()
html=Path(sys.argv[1]).read_text()
p.feed(html)
assert [k for k,_ in p.cells]==["decision","intro"]
assert "Use the color key <draft>" in "".join(p.cells[0][1])
assert "Keep the original sheet number" in "".join(p.cells[1][1])
assert not set(p.tags)&{"a","img","script","object","iframe","link","draft"}
assert "program-only" not in html and "rough note" not in html
print("Accepted portable HTML: selected order, literal markup, inert links, code/output omitted.")
