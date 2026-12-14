"""Fetch the two exact upstream files into a local dedicated model directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.request import Request, urlopen

def file_ok(path, spec):
    if not path.is_file() or path.is_symlink() or path.stat().st_size!=spec["bytes"]: return False
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()==spec["sha256"]

def run(dest):
    records=json.loads(Path(__file__).with_name("model-lock.json").read_text())["files"]
    dest.mkdir(parents=True,exist_ok=True)
    for name,spec in records.items():
        target=dest/name
        if file_ok(target,spec):
            print(f"Already verified: {target}",flush=True);continue
        if target.exists() or target.is_symlink():
            raise ValueError(f"Refusing to overwrite existing different file: {target}")
        with tempfile.NamedTemporaryFile(dir=dest,prefix=".localember-",delete=False) as tf:
            temporary=Path(tf.name)
            try:
                with urlopen(Request(spec["url"],headers={"User-Agent":"LocalEmber/0.1.0"}),timeout=30) as stream:
                    digest=hashlib.sha256()
                    count=0
                    while block:=stream.read(1024*1024):
                        count+=len(block)
                        if count>spec["bytes"]: raise ValueError(f"Download exceeds expected size: {name}")
                        digest.update(block);tf.write(block)
                if count!=spec["bytes"] or digest.hexdigest()!=spec["sha256"]: raise ValueError(f"Download did not match pinned model: {name}")
                tf.flush()
                os.fsync(tf.fileno())
            except BaseException:
                tf.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            os.link(temporary,target)
            print(f"Verified {count} bytes: {target}",flush=True)
        finally: temporary.unlink(missing_ok=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    a=p.parse_args()
    try: run(a.destination)
    except (OSError,ValueError) as e:
        print(f"fetch_model: {e}",file=sys.stderr);sys.exit(1)
