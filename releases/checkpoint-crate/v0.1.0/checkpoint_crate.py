"""CheckpointCrate: verify and stage an offline open-weight CPU distribution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import os
import shutil
import stat
import tempfile
from zipfile import ZipFile,ZipInfo,ZIP_STORED,BadZipFile

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
WEIGHTS="https://huggingface.co/karpathy/tinyllamas/resolve/0bd21da7698eaf29a0d7de3992de8a46ef624add/stories260K/"
RUN="https://raw.githubusercontent.com/karpathy/llama2.c/350e04fe35433e6d2941dce5a1f53308f87058eb/"
PINS={
"stories260K.bin":(1056540,"b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696",WEIGHTS+"stories260K.bin"),
"tok512.bin":(6227,"037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312",WEIGHTS+"tok512.bin"),
"run.c":(38545,"9c4f2d5c6ae01b71726d1cc37530d71e60bff0ec7cc012565f16a43c1ca658bd",RUN+"run.c"),
"UPSTREAM-LICENSE":(1063,"e87b912002f04cdfa837eaf7f70548ab79b9cb62a285495edf575f3da875aec4",RUN+"LICENSE")}
META="checkpoint.json"
ATTRS={"model":"stories260K","model_license":"MIT","upstream":"Andrej Karpathy and llama2.c contributors",
       "recipe":"llama2.c float32 CPU with pinned tokenizer","attribution":ATTR,
       "files":{k:{"bytes":s,"sha256":d,"source":u} for k,(s,d,u) in PINS.items()}}


def doc():
    return (json.dumps(ATTRS,sort_keys=True,indent=2)+"\n").encode()


def check_item(name,data):
    n,d,_=PINS[name]
    if len(data)!=n or sha256(data).hexdigest()!=d:
        raise ValueError(f"Checkpoint size or hash mismatch: {name}.")


def file_set(root):
    root=Path(root)
    result={}
    for name,(n,_,__) in PINS.items():
        p=root/name
        if p.is_symlink() or not p.is_file():
            raise ValueError(f"Missing regular distribution file: {name}.")
        with p.open("rb") as f:b=f.read(n+1)
        check_item(name,b)
        result[name]=b
    return result


def archive(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>2_000_000:
        raise ValueError("Invalid distribution archive or size.")
    with ZipFile(path) as z:
        members=z.infolist(); expected=set(PINS)|{META}
        if len(members)!=len(expected) or {x.filename for x in members}!=expected:
            raise ValueError("Wrong, duplicate or missing archive members.")
        data={}
        for x in members:
            n=PINS[x.filename][0] if x.filename!=META else len(doc())
            if (x.file_size!=n or x.is_dir() or stat.S_ISLNK(x.external_attr>>16) or
                x.compress_type!=ZIP_STORED or x.flag_bits&1):
                raise ValueError(f"Unexpected ZIP size, member type or compression: {x.filename}.")
            data[x.filename]=z.read(x)
    if data.pop(META)!=doc():raise ValueError("Checkpoint manifest differs from the pinned recipe.")
    for k,b in data.items():check_item(k,b)
    return data


def build(source,target):
    data=file_set(source);data[META]=doc();p=Path(target).absolute()
    with tempfile.TemporaryDirectory(prefix=".checkpointcrate-",dir=p.parent) as t:
        staged=Path(t)/"bundle"
        with ZipFile(staged,"x") as z:
            for k,v in sorted(data.items()):
                i=ZipInfo(k,(2026,12,13,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
                z.writestr(i,v,compress_type=ZIP_STORED)
        archive(staged)
        os.link(staged,p)


def install(path,target):
    data=archive(path);data[META]=doc()
    p=Path(target).absolute()
    p.mkdir(mode=0o700)
    try:
        for k,b in data.items():
            with (p/k).open("xb") as f:f.write(b)
        file_set(p)
    except BaseException:
        shutil.rmtree(p)
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    cmds=p.add_subparsers(dest="action",required=True)
    cmds.add_parser("manifest")
    for cmd in ("check-files","verify","build","install"):
        s=cmds.add_parser(cmd);s.add_argument("input")
        if cmd in ("build","install"):s.add_argument("output")
    a=p.parse_args()
    try:
        if a.action=="check-files":file_set(a.input)
        elif a.action=="verify":archive(a.input)
        elif a.action=="build":build(a.input,a.output)
        elif a.action=="install":install(a.input,a.output)
    except (OSError,ValueError,BadZipFile,RuntimeError) as e:
        p.exit(2,"checkpoint-crate: "+str(e)+"\n")
    print(doc().decode(),end="")


if __name__=="__main__":
    main()
