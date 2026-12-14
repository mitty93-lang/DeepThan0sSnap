"""Create an inert HTML reading copy from a saved plain-text EML body."""
from argparse import ArgumentParser
from email import policy
from email.parser import BytesParser
from html import escape
from pathlib import Path
import sys


def convert(raw):
    msg=BytesParser(policy=policy.default).parsebytes(raw)
    if len(msg.get_all("subject",[]))!=1:
        raise ValueError("exactly one Subject is required")
    subject=str(msg["subject"])
    if not subject.strip() or len(subject)>500 or any(not c.isprintable() for c in subject):
        raise ValueError("invalid Subject")
    attachment_count=0
    candidates=[]
    nodes=0
    def visit(part,depth):
        nonlocal attachment_count,nodes
        nodes+=1
        if nodes>250 or depth>12 or part.defects:
            raise ValueError("malformed or excessively nested MIME")
        if part.get_content_disposition()=="attachment" or part.get_filename() is not None or part.get_content_maintype()=="message":
            attachment_count+=1
            return
        if part.is_multipart():
            for child in part.iter_parts(): visit(child,depth+1)
            return
        if part.get_content_type()!="text/plain":
            return
        body=part.get_content(errors="strict")
        if part.defects or not isinstance(body,str) or len(body)>250000 or any(ord(c)<32 and c not in "\r\n\t" for c in body):
            raise ValueError("invalid text body")
        if body.strip(): candidates.append(body)
    visit(msg,0)
    if len(candidates)!=1:
        raise ValueError("exactly one eligible nonempty text/plain body is required")
    body=candidates[0].replace("\r\n","\n").replace("\r","\n")
    title=escape(subject)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            f'<title>{title}</title><style>body{{margin:2rem auto;max-width:70ch;padding:1rem;font-family:system-ui}}'
            'pre{white-space:pre-wrap;overflow-wrap:anywhere}</style></head>\n'
            f'<body><main><h1>{title}</h1><p>Attachment parts omitted: {attachment_count}</p>'
            f'<pre>{escape(body)}</pre></main></body></html>\n')


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("message",type=Path)
    a=p.parse_args()
    try:
        with a.message.open("rb") as f: raw=f.read(3_000_001)
        if len(raw)>3_000_000: raise ValueError("EML exceeds 3 MB")
        result=convert(raw)
    except (OSError,ValueError,TypeError,LookupError,RecursionError):
        print("Input error: unsupported or invalid EML; require one eligible plain-text body.",file=sys.stderr)
        return 2
    print(result,end="")
    return 0


if __name__=="__main__":
    sys.exit(main())
