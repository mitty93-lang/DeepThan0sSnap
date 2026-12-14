"""Turn VoiceBridge timestamped words into plain-text WebVTT subtitles."""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
from unicodedata import category

MAX_SECONDS=Decimal(100*3600)


def milliseconds(v):
    if type(v) not in (int,Decimal):
        raise ValueError("time must be a JSON number")
    d=Decimal(v)
    if not d.is_finite() or not 0<=d<MAX_SECONDS:
        raise ValueError("time must be in [0,100 hours)")
    return int((d*1000).to_integral_value(rounding=ROUND_HALF_UP))


def words(report):
    if type(report) is not dict or not isinstance(report.get("words"),list) or len(report["words"])>10000:
        raise ValueError("expected up to 10,000 timestamped words")
    rows=[]
    prior=0
    for i,row in enumerate(report["words"],1):
        if type(row) is not dict:
            raise ValueError(f"word {i}: expected object")
        w=row.get("word")
        if not isinstance(w,str) or not w or len(w)>256 or any(c.isspace() or category(c) in {"Cc","Cs","Cf"} for c in w):
            raise ValueError(f"word {i}: expected one printable, whitespace-free token")
        try:
            a,b=map(milliseconds,(row.get("start_seconds"),row.get("end_seconds")))
        except ValueError as e:
            raise ValueError(f"word {i}: {e}") from e
        if a<prior or b<=a:
            raise ValueError(f"word {i}: timestamps overlap, reverse, or have zero millisecond duration")
        rows.append((w,a,b))
        prior=b
    return rows


def lines(tokens,width):
    text=" ".join(tokens)
    if len(text)<=width:
        return [text]
    options=[]
    j=0
    for i,w in enumerate(tokens[:-1],1):
        j+=len(w)+(i>1)
        other=len(text)-j-1
        if j<=width and other<=width:
            options.append((abs(j-other),i))
    if not options:
        return None
    _,p=min(options)
    return [" ".join(tokens[:p])," ".join(tokens[p:])]


def layout(rows,width,duration,gap):
    # Dynamic program: fewest cues, then fewest and mildest awkward short breaks.
    n=len(rows)
    scores=[None]*(n+1)
    picks=[None]*n
    scores[n]=(0,0)
    for i in range(n-1,-1,-1):
        tokens=[]
        length=0
        for j in range(i,n):
            w,a,b=rows[j]
            if j>i and (a-rows[j-1][2]>=gap or b-rows[i][1]>duration):
                break
            length+=len(w)+(j>i)
            if j>i and length>2*width+1:
                break
            tokens.append(w)
            formatted=lines(tokens,width)
            if formatted is None and j==i:
                formatted=[w]
            if formatted is None:
                continue
            natural=j==n-1 or rows[j+1][1]-b>=gap or w.endswith((".","!","?"))
            c,s=scores[j+1]
            score=(c+1,s+(0 if natural else 10)+max(0,1000-(b-rows[i][1]))//100)
            if scores[i] is None or score<scores[i] or (score==scores[i] and j>picks[i][0]):
                scores[i]=score
                picks[i]=(j,formatted)
    i=0
    while i<n:
        j,formatted=picks[i]
        yield rows[i][1],rows[j][2],formatted
        i=j+1


def timestamp(ms):
    h,ms=divmod(ms,3600000)
    m,ms=divmod(ms,60000)
    s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def escape(t):
    return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")


def render(report,width=42,duration=5500,gap=750):
    out=["WEBVTT",""]
    warnings=[]
    for i,(a,b,split) in enumerate(layout(words(report),width,duration,gap),1):
        out+=[str(i),f"{timestamp(a)} --> {timestamp(b)}",*map(escape,split),""]
        if max(map(len,split))>width or b-a>duration:
            warnings.append(i)
    return "\n".join(out)+"\n",warnings


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("transcript",type=Path)
    p.add_argument("--width",type=int,default=42,choices=range(8,101),metavar="8..100")
    p.add_argument("--duration-ms",type=int,default=5500)
    p.add_argument("--gap-ms",type=int,default=750)
    a=p.parse_args()
    if not 500<=a.duration_ms<=30000 or not 1<=a.gap_ms<=30000:
        p.error("duration 500–30000 ms, gap 1–30000 ms")
    try:
        with a.transcript.open("rb") as stream:
            raw=stream.read(2097153)
        if len(raw)>2097152:
            raise ValueError("transcript exceeds 2 MiB")
        out,warnings=render(json.loads(raw.decode("utf-8"),parse_float=Decimal),a.width,a.duration_ms,a.gap_ms)
    except (ValueError,OSError,RecursionError,InvalidOperation) as e:
        p.exit(2,f"caption error: {e}\n")
    import sys
    sys.stdout.buffer.write(out.encode("utf-8"))
    for i in warnings:
        print(f"cue {i}: one intact word exceeds the selected width or duration",file=sys.stderr)


if __name__=="__main__":
    main()
