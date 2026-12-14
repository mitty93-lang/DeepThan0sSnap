"""Stage verified, data-only ModelScope checkpoint files without loading weights."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = "https://www.modelscope.cn/api/v1/models/"
IDENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}")
SAFE = re.compile(r"(?:[A-Za-z0-9_-]+[.])*[A-Za-z0-9_-]+")
DIGEST = re.compile(r"[0-9a-f]{64}")
REV = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
ANCILLARY = {"LICENSE", "NOTICE", "README.md", "chat_template.jinja"}
BLOCK = 1 << 20

def endpoint(repo, route, **query):
    parts = repo.split("/")
    if len(parts) != 2 or not all(IDENT.fullmatch(s) for s in parts):
        raise ValueError("repository must be owner/model")
    return BASE + repo + route + "?" + urlencode(query)

def read_manifest(repo, revision):
    url = endpoint(repo, "/repo/files", Revision=revision, Recursive="false")
    with urlopen(url, timeout=30) as stream:
        raw = stream.read(16 * BLOCK + 1)
    if len(raw) > 16 * BLOCK:
        raise ValueError("manifest too large")
    result = json.loads(raw)
    if result.get("Code") != 200:
        raise ValueError("ModelScope did not return a public file manifest")
    return result["Data"]["Files"]

def choose(files, metadata_only):
    chosen = {}
    for item in files:
        name = item["Path"]
        if item["Type"] != "blob" or not SAFE.fullmatch(name):
            continue
        if not (name in ANCILLARY or name.endswith((".json", ".txt", ".model"))
                or (not metadata_only and name.endswith(".safetensors"))):
            continue
        size, digest = item["Size"], item["Sha256"]
        if (type(size) is not int or size < 0 or not DIGEST.fullmatch(digest)
                or name.casefold() in {p.casefold() for p in chosen}):
            raise ValueError("invalid or ambiguous manifest entry: " + name)
        if name.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10))}:
            raise ValueError("unsupported reserved filename: " + name)
        chosen[name] = {"size": size, "sha256": digest}
    if "config.json" not in chosen or "LICENSE" not in chosen:
        raise ValueError("checkpoint needs config.json and LICENSE")
    if not metadata_only and not any(n.endswith(".safetensors") for n in chosen):
        raise ValueError("no SafeTensors weights in listing")
    return dict(sorted(chosen.items()))

def copy_verified(stream, output, entry):
    h, remaining = hashlib.sha256(), entry["size"]
    while remaining:
        data = stream.read(min(BLOCK, remaining))
        if not data:
            raise ValueError("download truncated")
        output.write(data)
        h.update(data)
        remaining -= len(data)
    if stream.read(1) or h.hexdigest() != entry["sha256"]:
        raise ValueError("download fails size or SHA-256 verification")

def check_index(folder, files, metadata_only):
    index = folder / "model.safetensors.index.json"
    if metadata_only or not index.exists():
        return
    shards = set(json.loads(index.read_text(encoding="utf-8"))["weight_map"].values())
    if not shards or any(s not in files or not s.endswith(".safetensors") for s in shards):
        raise ValueError("SafeTensors index references missing shards")

def run(repo, revision, output, limit, metadata_only=False, plan=False):
    if not REV.fullmatch(revision) or limit < 1:
        raise ValueError("invalid revision or byte limit")
    files = choose(read_manifest(repo, revision), metadata_only)
    total = sum(x["size"] for x in files.values())
    receipt = {"repository": repo, "revision": revision, "bytes": total, "files": files,
               "mode": "metadata" if metadata_only else "checkpoint"}
    if plan:
        return receipt
    if total > limit:
        raise ValueError(f"checkpoint needs {total} bytes; limit is {limit}")
    if output.exists() or output.is_symlink():
        raise ValueError("destination already exists")
    parent = output.parent.resolve(strict=True)
    if total > shutil.disk_usage(parent).free:
        raise ValueError("insufficient destination disk space")
    with tempfile.TemporaryDirectory(prefix=".shardloom-", dir=parent) as work:
        folder = Path(work) / "snapshot"
        folder.mkdir()
        for name, record in files.items():
            url = endpoint(repo, "/repo", Revision=revision, FilePath=name)
            with urlopen(url, timeout=60) as stream, (folder / name).open("xb") as out:
                copy_verified(stream, out, record)
        check_index(folder, files, metadata_only)
        receipt["verified"] = True
        (folder / ".shardloom-receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2)+"\n",encoding="utf-8")
        if output.exists() or output.is_symlink():
            raise ValueError("destination appeared during download")
        folder.rename(output)
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("repository")
    p.add_argument("--revision",required=True)
    p.add_argument("--output",type=Path,default=Path("snapshot"))
    p.add_argument("--max-bytes",type=int,default=64*BLOCK)
    p.add_argument("--metadata-only",action="store_true")
    p.add_argument("--plan",action="store_true")
    a=p.parse_args()
    try:
        print(json.dumps(run(a.repository,a.revision,a.output,a.max_bytes,a.metadata_only,a.plan),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(f"shardloom: {e}",file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
