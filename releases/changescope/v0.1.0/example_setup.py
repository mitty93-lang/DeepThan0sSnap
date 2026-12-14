"""Generate two original, never-executed Python source fixtures."""
import json
from pathlib import Path
import sys

def fixture(root):
    root.mkdir()
    sources={"before":{"readings":"VALUE = 30\n","dashboard":"import readings\n","consumer":"import dashboard\n","retired":"VALUE = 8\n","note":"import retired\n"},
             "after":{"readings":"VALUE = 31\n","dashboard":"import readings\n","consumer":"import dashboard\n","note":"NOTE = 'static'\n"}}
    p={"review_tests":{"readings":["test.reading"],"dashboard":["test.screen"],"consumer":["test.handoff"],"retired":["test.old-path"],"note":["test.notes"]}}
    for version,tree in sources.items():
        folder=root/version;folder.mkdir()
        for name,data in tree.items():(folder/(name+".py")).write_text(data)
        p[version]={"modules":{n:False for n in tree}}
    raw=(json.dumps(p,indent=2)+"\n").encode()
    (root/"plan.json").write_bytes(raw);return raw,root/"before",root/"after"
if __name__=="__main__":fixture(Path(sys.argv[1]))
