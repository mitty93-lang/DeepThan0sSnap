"""Verify indexed release ZIPs as inert bytes; never extract or execute members."""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import re
import sys
import zipfile

OWNER="mitty93-lang/DeepThan0sSnap"
HASH=re.compile(r"[0-9a-f]{64}")
NAME=re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")


def path_ok(name):
    return NAME.fullmatch(name) and all(part not in (".","..") for part in name.split("/"))


def regular(root, rel):
    p=root.joinpath(*PurePosixPath(rel).parts)
    if not p.is_file() or any(q.is_symlink() for q in (p,*p.parents) if q!=root and root in q.parents):
        raise ValueError(f"missing or linked local file: {rel}")
    return p


def check_archive(p):
    if p.stat().st_size>64*1024*1024:
        raise ValueError("ZIP larger than qualification limit")
    with zipfile.ZipFile(p) as z:
        entries=z.infolist()
        if not 2<=len(entries)<=2000 or sum(x.file_size for x in entries)>128*1024*1024:
            raise ValueError("ZIP member limits exceeded")
        names={}
        for item in entries:
            name=item.filename.rstrip("/") if item.is_dir() else item.filename
            mode=(item.external_attr>>16)&0o170000
            if not path_ok(name) or name in names or mode not in (0,0o100000,0o040000):
                raise ValueError("unsafe or duplicate ZIP path")
            names[name]=item
        files={k for k,v in names.items() if not v.is_dir()}
        sums=[n for n in files if PurePosixPath(n).name=="SHA256SUMS"]
        if "SHA256SUMS" in files: sums=["SHA256SUMS"]
        if len(sums)!=1: raise ValueError("expected exactly one embedded manifest")
        manifest=sums[0]
        prefix=manifest[:-len("SHA256SUMS")]
        if names[manifest].file_size>500_000: raise ValueError("oversized checksum manifest")
        checked={manifest}
        for line in z.read(manifest).decode("ascii").splitlines():
            digest,member=line.split("  ",1)
            full=prefix+member
            if not HASH.fullmatch(digest) or not path_ok(member) or full not in files or full in checked:
                raise ValueError("invalid checksum manifest entry")
            with z.open(full) as f:
                actual=sha256()
                for chunk in iter(lambda:f.read(65536),b""): actual.update(chunk)
            if actual.hexdigest()!=digest:
                raise ValueError(f"embedded digest differs: {full}")
            checked.add(full)
        if checked!=files:
            raise ValueError("ZIP contains unmanifested data")


def verify(root):
    idx=json.loads(regular(root,"publication/index.json").read_text(encoding="utf-8"))
    config=json.loads(regular(root,"project/config.json").read_text(encoding="utf-8"))
    if idx["schema"]!="deepthan0ssnap.publication.v1":
        raise ValueError("unknown index format")
    name=config["capability_coverage"]
    if not re.fullmatch(r"publication/coverage-v[0-9]+\.[0-9]+\.[0-9]+\.json",name):
        raise ValueError("bad coverage location")
    coverage=json.loads(regular(root,name).read_text(encoding="utf-8"))
    if name!=f"publication/coverage-v{coverage['version']}.json":
        raise ValueError("coverage filename/version mismatch")
    entries={}
    for row in idx["releases"]:
        i,v,commit=row["id"],row["version"],row["artifact_commit"]
        if (i,v) in entries or not re.fullmatch(r"[A-Za-z0-9_-]+",i) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v) or not re.fullmatch("[0-9a-f]{40}",commit):
            raise ValueError("duplicate or malformed release identity")
        prefixes=(f"https://raw.githubusercontent.com/{OWNER}/{commit}/",f"https://github.com/{OWNER}/blob/{commit}/")
        link=row["zip"]
        prefix=next((p for p in prefixes if link.startswith(p)),None)
        if not prefix: raise ValueError("ZIP URL is not an immutable canonical GitHub path")
        rel=link[len(prefix):]
        if not path_ok(rel) or not rel.startswith(f"releases/{i}/") or not rel.endswith(".zip"):
            raise ValueError("invalid indexed ZIP path")
        path=regular(root,rel)
        if not HASH.fullmatch(row["sha256"]):
            raise ValueError("bad outer ZIP digest")
        with path.open("rb") as f:
            digest=sha256()
            for chunk in iter(lambda:f.read(65536),b""): digest.update(chunk)
        if digest.hexdigest()!=row["sha256"]:
            raise ValueError(f"outer ZIP digest differs: {rel}")
        try: check_archive(path)
        except ValueError as e: raise ValueError(f"{rel}: {e}") from None
        entries[i,v]=row
    covered=set()
    for row in coverage["records"]:
        k=(row["id"],row["version"])
        if k in covered or k not in entries or any(row[x]!=entries[k][x] for x in ("zip","sha256","catalogue_id")):
            raise ValueError(f"coverage/index mismatch: {k}")
        covered.add(k)
    if not covered or not entries: raise ValueError("missing indexed releases or coverage")
    print(f"Validated {len(entries)} indexed ZIPs and {len(covered)} coverage records without executing or extracting any package.")
    return len(entries)


if __name__=="__main__":
    try:
        verify(Path(sys.argv[1]).resolve() if len(sys.argv)==2 else Path(__file__).resolve().parents[1])
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,RuntimeError) as e:
        print(f"Publication validation failed: {e}",file=sys.stderr)
        sys.exit(1)
