"""Compile a reviewed OpenCode project command set to native Markdown files."""
import argparse
import json
from pathlib import Path
import re
import sys

NAME=re.compile(r"[a-z][a-z0-9-]{0,31}(?:/[a-z][a-z0-9-]{0,31}){0,3}")
def strict(pairs):
    o={}
    for k,v in pairs:
        if k in o:raise ValueError("duplicate JSON key")
        o[k]=v
    return o

def compile_commands(doc):
    if not isinstance(doc,dict) or set(doc)!={"commands"} or not isinstance(doc["commands"],dict) or not 1<=len(doc["commands"])<=100:
        raise ValueError("expected one to 100 named commands")
    outputs={}
    for name,s in sorted(doc["commands"].items()):
        if not NAME.fullmatch(name) or not isinstance(s,dict) or set(s)!={"description","prompt"}:
            raise ValueError("invalid command name or fields")
        description,prompt=s["description"],s["prompt"]
        if not isinstance(description,str) or not 1<=len(description.strip())<=140 or not isinstance(prompt,str) or not 1<=len(prompt.strip())<=12000:
            raise ValueError("invalid description or prompt length")
        if any(c in description for c in "\r\n\t") or any(ord(c)<32 and c not in "\r\n\t" or 0xD800<=ord(c)<=0xDFFF for c in description+prompt):
            raise ValueError("invalid characters")
        prompt=prompt.replace("\r\n","\n").replace("\r","\n").strip()
        # Deliberately accepts prompts without OpenCode runtime expansion syntax.
        if any(marker in prompt for marker in ('$','@','!')):
            raise ValueError("static profile rejects runtime markers $ @ !")
        if any(re.fullmatch(r'con|aux|nul|prn|com[1-9]|lpt[1-9]', component) for component in name.split('/')):
            raise ValueError("reserved platform name")
        outputs[Path(name+".md")]='---\ndescription: '+json.dumps(description,ensure_ascii=True)+'\n---\n\n'+prompt+'\n'
    return outputs

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec",type=Path)
    p.add_argument("staging_parent",type=Path)
    a=p.parse_args()
    try:
        with a.spec.open("rb") as f: raw=f.read((1<<20)+1)
        if len(raw)>1<<20:raise ValueError("spec exceeds 1 MiB")
        outputs=compile_commands(json.loads(raw.decode("utf-8"),object_pairs_hook=strict))
        # Build beside destination; choose an exclusive new empty package directory.
        # Never write to an existing OpenCode project or replace a command set.
        from tempfile import mkdtemp
        stage=Path(mkdtemp(prefix="commandloom-",dir=a.staging_parent))
        for path,text in outputs.items():
            target=stage/'.opencode'/'commands'/path
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("x",encoding="utf-8",newline="\n") as f:f.write(text)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Command pack rejected: {exc}",file=sys.stderr);return 2
    print(json.dumps(dict(package=str(stage),commands=[p.as_posix() for p in outputs])))
    return 0
if __name__=="__main__":
    sys.exit(main())
