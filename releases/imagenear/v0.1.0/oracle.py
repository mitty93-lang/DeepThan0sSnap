from pathlib import Path
import json
import sys
x=json.loads(Path(sys.argv[1]).read_text())
assert x=={"examined":3,"status":"matches","matches":[
    {"file":"same.png","status":"byte_exact","distance":0},
    {"file":"large.png","status":"visual_candidate","distance":0}]}
print("Independent archive oracle accepted exact copy and scaled visual, excluded different chart.")
