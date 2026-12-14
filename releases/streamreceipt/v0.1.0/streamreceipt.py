"""Assemble saved plain-text SSE responses without an API connection."""
import argparse, hashlib, json
from pathlib import Path
import sys

LIMIT = 8 * 1024 * 1024

def frames(raw):
    data, event = [], None
    for line in raw.decode("utf-8-sig").replace("\r\n","\n").replace("\r","\n").split("\n")[:-1]:
        if not line:
            if data:
                yield event, "\n".join(data)
            data, event = [], None
            continue
        key, _, value = line.partition(":")
        if value.startswith(" "):
            value = value[1:]
        if key == "data":
            data.append(value)
        elif key == "event":
            event = value
    if data:
        raise ValueError("unterminated SSE frame")

def index(x):
    if type(x) is not int or not 0 <= x <= 10000:
        raise ValueError("invalid output index")
    return x

def object_pairs(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result

def forbidden_constant(_):
    raise ValueError("non-finite JSON")

def audit(raw, mode):
    if not raw or len(raw) > LIMIT:
        raise ValueError("empty or oversized capture")
    text, ended, finish = {}, {}, {}
    identity, terminal, seq, count = None, None, None, 0
    for event, payload in frames(raw):
        count += 1
        if terminal is not None:
            raise ValueError("frame after terminal")
        if payload == "[DONE]":
            if mode != "chat":
                raise ValueError("unexpected [DONE]")
            terminal = "completed" if finish and set(text) <= set(finish) else "incomplete"
            continue
        d = json.loads(payload, object_pairs_hook=object_pairs, parse_constant=forbidden_constant)
        if not isinstance(d, dict):
            raise ValueError("expected JSON object")
        if mode == "chat":
            if d.get("object") != "chat.completion.chunk" or not isinstance(d.get("id"), str) or not d["id"]:
                raise ValueError("not a chat chunk")
            if identity is not None and identity != d["id"]:
                raise ValueError("mixed capture identities")
            identity = d["id"]
            seen = set()
            for c in d["choices"]:
                i = index(c["index"])
                delta = c["delta"]
                if i in seen or i in finish:
                    raise ValueError("duplicate or closed choice")
                seen.add(i)
                if set(delta) - {"role","content","refusal","tool_calls","function_call"}:
                    raise ValueError("unknown chat delta field")
                if any(delta.get(k) is not None for k in ("tool_calls","function_call","refusal")):
                    raise ValueError("capture is not plain text")
                part = delta.get("content")
                text.setdefault(i, [])
                if part is not None:
                    if type(part) is not str:
                        raise ValueError("non-text content")
                    text[i].append(part)
                status = c["finish_reason"]
                if status is not None:
                    if status not in ("stop","length","content_filter"):
                        raise ValueError("unsupported finish reason")
                    finish[i] = status
        else:
            typ = d["type"]
            if event not in (None,"message",typ):
                raise ValueError("SSE label disagrees with JSON")
            n = d["sequence_number"]
            if type(n) is not int or n < 0 or (seq is not None and n != seq+1):
                raise ValueError("non-contiguous event sequence")
            seq = n
            if typ in ("response.output_text.delta","response.output_text.done"):
                key = (index(d["output_index"]), index(d["content_index"]))
                item = d["item_id"]
                if not isinstance(item,str) or not item or key in ended:
                    raise ValueError("invalid or closed content slot")
                old, fragments = text.setdefault(key,(item,[]))
                if old != item:
                    raise ValueError("slot identity changed")
                value = d["delta"] if typ.endswith(".delta") else d["text"]
                if type(value) is not str:
                    raise ValueError("non-text content")
                if typ.endswith(".delta"):
                    fragments.append(value)
                else:
                    if "".join(fragments) != value:
                        raise ValueError("done text disagrees with deltas")
                    ended[key] = item
            elif typ in ("response.completed","response.failed","response.incomplete"):
                terminal = typ.partition(".")[2]
                if terminal == "completed" and (not text or set(text) != set(ended)):
                    terminal = "incomplete"
            elif typ not in {"response.created","response.in_progress","response.output_item.added","response.output_item.done","response.content_part.added","response.content_part.done"}:
                raise ValueError("unsupported response event")
    collected = [{"index":k,"finish_reason":finish.get(k),"text":"".join(v)} for k,v in sorted(text.items())] if mode=="chat" else [{"output_index":k[0],"content_index":k[1],"item_id":v[0],"text":"".join(v[1])} for k,v in sorted(text.items())]
    return {"mode":mode,"frames":count,"status":terminal or "incomplete","input_sha256":hashlib.sha256(raw).hexdigest(),"output":collected}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("chat","responses"))
    p.add_argument("path", type=Path)
    p.add_argument("--show-text", action="store_true", help="include assembled text rather than slot lengths")
    a = p.parse_args()
    try:
        with a.path.open("rb") as f:
            report = audit(f.read(LIMIT+1),a.mode)
        if not a.show_text:
            for out in report["output"]:
                out["characters"] = len(out.pop("text"))
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return int(report["status"] != "completed")
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("invalid, damaged, or unsupported capture",file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
