"""Write the package's original demonstration images to a fresh directory."""
import argparse
import base64
import json
from pathlib import Path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    a.output.mkdir()
    obj=json.loads(Path(__file__).with_name("fixture-images.json").read_text())
    for n in ("red.png","blue.jpeg","green.png"):
        with (a.output/n).open("xb") as f:
            f.write(base64.b64decode(obj[n],validate=True))
