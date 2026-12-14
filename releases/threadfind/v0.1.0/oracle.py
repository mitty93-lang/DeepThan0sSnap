from pathlib import Path
import json,sys
positive,metadata=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
base={"thread":"public-exhibit","exchange":1,"role":"assistant"}
assert positive=={"status":"matches","matches":[dict(base,text="The maps are on the glass exhibit panel.")]}
assert metadata=={"status":"matches","matches":[base]}
for r in (positive,metadata):
    assert "Restricted" not in json.dumps(r)
print("Verified exact authorized matching message and one-based pointer; excluded pair and unrelated thread did not appear.")
