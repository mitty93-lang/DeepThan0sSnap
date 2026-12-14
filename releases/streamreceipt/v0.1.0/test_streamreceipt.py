import json, subprocess, sys, unittest
from streamreceipt import audit, frames

def cap(items):
    return b"".join(b"data: "+(x.encode() if isinstance(x,str) else json.dumps(x,ensure_ascii=False).encode())+b"\n\n" for x in items)
def c(i,text,end=None,ident="sample"):
    return dict(object="chat.completion.chunk",id=ident,choices=[dict(index=i,delta={"content":text},finish_reason=end)])
def r(i,t,**kw):
    return dict(type=t,sequence_number=i,**kw)
def responses(done="Sun 🌞"):
    k=dict(item_id="item-demo",output_index=0,content_index=0)
    return [r(0,"response.created"),r(1,"response.output_text.delta",delta="Sun ",**k),r(2,"response.output_text.delta",delta="🌞",**k),r(3,"response.output_text.done",text=done,**k),r(4,"response.completed")]

class Tests(unittest.TestCase):
    def test_chat_choices(self):
        out=audit(cap([c(1,"B","stop"),c(0,"A"),c(0,"1","length"),"[DONE]"]),"chat")
        self.assertEqual(out["status"],"completed")
        self.assertEqual([(x["text"],x["finish_reason"]) for x in out["output"]],[("A1","length"),("B","stop")])
    def test_incomplete(self):
        self.assertEqual(audit(cap([c(0,"A"),"[DONE]"]),"chat")["status"],"incomplete")
        self.assertEqual(audit(cap(responses()[:-2]),"responses")["status"],"incomplete")
    def test_responses_exact(self):
        obj=audit(cap(responses()),"responses")
        self.assertEqual((obj["status"],obj["frames"],obj["output"][0]["text"]),("completed",5,"Sun 🌞"))
    def test_corruption(self):
        for data,mode in [(cap(responses("wrong")),"responses"),(cap(responses()[:1]+responses()[2:]),"responses"),(cap([c(0,"A"),c(0,"B",ident="bad")]),"chat"),(cap([c(0,"A","stop"),"[DONE]",c(1,"B")]),"chat")]:
            with self.subTest(mode=mode), self.assertRaises(ValueError):audit(data,mode)
    def test_sse(self):
        self.assertEqual(list(frames(b": keepalive\r\nevent: x\r\ndata: first\r\ndata:second\r\n\r\n")),[("x","first\nsecond")])
        with self.assertRaises(ValueError):list(frames(b"data: { }\n"))
    def test_cli(self):
        p=subprocess.run([sys.executable,"streamreceipt.py","responses","example.sse"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0)
        o=json.loads(p.stdout)
        self.assertEqual(o["output"][0]["characters"],5)
        self.assertNotIn("text",o["output"][0])
if __name__=="__main__":unittest.main()
