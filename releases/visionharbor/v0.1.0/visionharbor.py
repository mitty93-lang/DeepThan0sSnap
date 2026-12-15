"""Pinned offline vision question/answer workflow through CLI or loopback UI."""
import argparse,base64,hashlib,io,json,signal,sys,time,urllib.error
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from PIL import Image,ImageOps
import chromalens as backend
from chat_state import Sessions,ChatError
BASE=Path(__file__).resolve().parent
def sha(s):return hashlib.sha256(s).hexdigest()
def read(path,n):
    with path.open('rb') as f:b=f.read(n+1)
    if len(b)>n:raise ValueError('bounded input exceeded')
    return b
def ask(port,key,raw,pin,prompt,history=()):
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>2000 or sha(raw)!=pin:
        raise ValueError('bad prompt or image digest')
    if len(raw)>4<<20:raise ValueError('image exceeds size bound')
    from PIL import UnidentifiedImageError
    try:
        with Image.open(io.BytesIO(raw),formats=['PNG','JPEG']) as im:
            if im.width>2048 or im.height>2048 or getattr(im,'n_frames',1)!=1:raise ValueError('unsupported image dimensions')
            im=ImageOps.exif_transpose(im).convert('RGB')
            fresh=Image.frombytes('RGB',im.size,im.tobytes())
            capture=io.BytesIO();fresh.save(capture,format='PNG')
    except (OSError,Image.DecompressionBombError) as e:raise ValueError('corrupt or unsupported image') from e
    normalized=capture.getvalue()
    messages=[]
    turns=[*history, (prompt,None)]
    for i,(question,answer) in enumerate(turns):
        content=question
        if i==0:
            content=[{'type':'text','text':question},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(normalized).decode()}}]
        messages.append({'role':'user','content':content})
        if answer is not None:messages.append({'role':'assistant','content':answer})
    payload={'model':'chromalens','messages':messages,
        'temperature':0,'seed':1,'max_tokens':20,'cache_prompt':False}
    start=time.monotonic();r=backend.request(port,key,'/v1/chat/completions',payload,60);elapsed=time.monotonic()-start
    x=r['choices'][0]
    reply=x['message']['content']
    if not isinstance(reply,str) or not reply.strip() or x.get('finish_reason') not in ('stop','length'):raise RuntimeError('invalid inference answer')
    return dict(answer=reply.strip(),finish=x['finish_reason'],image_sha256=pin,upright_sha256=sha(normalized),
      request_sha256=sha(prompt.encode()),upright_dimensions=list(im.size),pins=backend.PIN,elapsed_seconds=round(elapsed,6))
def serve(port,key,user_port):
    chats=Sessions()
    class Handler(BaseHTTPRequestHandler):
        timeout=8
        def log_message(self,*_):pass
        def allowed(self):
            origin=f'http://127.0.0.1:{user_port}'
            return self.headers.get('Host')==f'127.0.0.1:{user_port}' and self.headers.get('Origin',origin)==origin
        def send(self,status,ty,body):
            self.send_response(status)
            for k,v in {'Content-Type':ty,'Content-Length':str(len(body)),'Cache-Control':'no-store',
                'Content-Security-Policy':"default-src 'self'; img-src blob:; object-src 'none'; frame-ancestors 'none'",
                'Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'}.items():self.send_header(k,v)
            self.end_headers();self.wfile.write(body)
        def do_GET(self):
            files={'/':('index.html','text/html'),'/ui.js':('ui.js','application/javascript'),'/style.css':('style.css','text/css')}
            if not self.allowed() or self.path not in files:return self.send(404,'text/plain',b'Not found')
            p,ty=files[self.path];self.send(200,ty,(BASE/p).read_bytes())
        def post_json(self,status,obj):
            self.send(status,'application/json',json.dumps(obj).encode())
        def do_POST(self):
            if not self.allowed() or self.headers.get('Content-Type')!='application/json' or self.path not in ('/ask','/chat/start','/chat/reset','/chat/turn'):
                return self.post_json(403,{'error':'not_allowed'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=6<<20:raise ValueError('invalid request size')
                p=json.loads(self.rfile.read(n))
                if not isinstance(p,dict):raise ValueError('wrong request')
                fields=set(p)
                if self.path=='/ask':
                    if fields!={'image','sha256','question'}:raise ValueError('wrong request')
                    result=ask(port,key,base64.b64decode(p['image'],validate=True),p['sha256'],p['question'])
                elif self.path=='/chat/start':
                    if fields:raise ValueError('wrong request')
                    result=chats.start()
                elif self.path=='/chat/reset':
                    if fields!={'session','revision'}:raise ValueError('wrong request')
                    result=chats.reset(p['session'],p['revision'])
                else:
                    common={'session','revision','question','mode'}
                    mode=p.get('mode')
                    if mode not in ('follow','replace') or fields!=(common if mode=='follow' else common|{'image','sha256'}):
                        raise ValueError('wrong request')
                    state=chats.get(p['session'],p['revision'])
                    if mode=='replace':
                        raw=base64.b64decode(p['image'],validate=True);pin=p['sha256'];turns=[]
                    else:
                        if state['image'] is None:raise ChatError(422,'no_active_image')
                        raw,pin,turns=state['image'],state['pin'],state['turns']
                        if len(turns)>=6:raise ChatError(429,'turn_limit')
                    question=p['question']
                    if not isinstance(question,str):raise ValueError('question must be text')
                    if len(question.encode())+sum(len(q.encode())+len(a.encode()) for q,a in turns)>2400:
                        raise ChatError(429,'context_limit')
                    result=ask(port,key,raw,pin,question,turns)
                    result['context_turns']=len(turns)
                    # Failed inference never mutates the active image or its revision.
                    result['revision']=chats.apply(state,raw,pin,[*turns,(p['question'],result['answer'])])
                self.post_json(200,result)
            except ChatError as e:self.post_json(e.status,{'error':e.code})
            except (ValueError,TypeError,KeyError,RecursionError):self.post_json(422,{'error':'invalid_image_or_request'})
            except (OSError,RuntimeError,IndexError):self.post_json(502,{'error':'local_runtime_failed'})
    with HTTPServer(('127.0.0.1',user_port),Handler) as s:s.serve_forever()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('runtime','model','projector'):p.add_argument('--'+k,type=Path,required=True)
    a=p.add_subparsers(dest='cmd',required=True)
    b=a.add_parser('ask');b.add_argument('image',type=Path);b.add_argument('pin');b.add_argument('question')
    b=a.add_parser('evaluate');b.add_argument('cases',type=Path)
    b=a.add_parser('serve');b.add_argument('--port',type=int,default=8095)
    args=p.parse_args()
    try:
        with backend.runtime(args.runtime.resolve(),args.model.resolve(),args.projector.resolve(),3) as (port,key):
            if args.cmd=='ask':
                print(json.dumps(ask(port,key,read(args.image,4<<20),args.pin,args.question)))
            elif args.cmd=='evaluate':
                cases=json.loads(read(args.cases,1<<20))
                if not isinstance(cases,list) or len(cases)!=24:raise ValueError('expected 24 frozen cases')
                for f in cases:
                    name=f['file']
                    if not isinstance(name,str) or Path(name).name!=name:raise ValueError('case image must be a basename')
                    a=ask(port,key,read(args.cases.parent/name,4<<20),f['sha256'],f['question']);a.update(id=f['id'],expected=f['expected'])
                    print(json.dumps(a),flush=True)
            else:
                if not 1024<=args.port<=65535:raise ValueError('invalid local browser port')
                serve(port,key,args.port)
        return 0
    except (OSError,ValueError,RuntimeError,KeyError,RecursionError) as e:
        print(f'VisionHarbor: {e}',file=sys.stderr);return 2
if __name__=='__main__':
    def terminate(_signum,_frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM,terminate)
    raise SystemExit(main())
