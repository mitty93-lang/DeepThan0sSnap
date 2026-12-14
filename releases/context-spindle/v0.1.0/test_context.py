import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from context_spindle import text,budget
from example_document import fixture

ROOT=Path(__file__).resolve().parent
BIN=os.environ.get("CONTEXTSPINDLE_LLAMA")
MODEL=os.environ.get("CONTEXTSPINDLE_MODEL")
QUESTION="What is the relay locker code in the final inventory addendum? Reply with the code only."

class Inputs(unittest.TestCase):
    def test_budget_keeps_explicit_output_reserve(self):
        self.assertEqual(budget(100,116,16),0)
        with self.assertRaises(ValueError):
            budget(100,115,16)

    def test_input_reading_and_control_tokens(self):
        self.assertEqual(text("é".encode(),2,"fixture"),"é")
        for v in (b"",b" ",b"aaa\x00",b"<|im_end|>", b"<think>",b"abcdefghi"):
            with self.assertRaises(ValueError):
                text(v,8,"fixture")

@unittest.skipUnless(BIN and MODEL,"Pinned CPU runtime and Qwen3 model are needed")
class LiveLongContext(unittest.TestCase):
    def call(self,ctx):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.txt"; data=fixture().encode()
            p.write_bytes(data)
            cmd=[sys.executable,str(ROOT/"context_spindle.py"),str(p),QUESTION,
                 "--context",str(ctx),"--llama-server",BIN,"--model",MODEL]
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=205)
            return result,hashlib.sha256(data).hexdigest()

    def test_real_full_input_and_answer(self):
        r,sha=self.call(8192)
        self.assertEqual(r.returncode,0,r.stderr)
        out=json.loads(r.stdout)
        self.assertGreater(out["input_tokens"],4096)
        self.assertEqual(out["input_tokens"],out["runtime_evaluated_tokens"])
        self.assertEqual(out["input_tokens"]+out["output_reserved"]+out["headroom_tokens"],8192)
        self.assertEqual(out["document_sha256"],sha)
        self.assertEqual(out["answer"].strip().casefold(),"amber-cove")
        print(json.dumps(out,sort_keys=True))

    def test_rejects_instead_of_shortening_document(self):
        r,_=self.call(4096)
        self.assertEqual(r.returncode,2,r.stdout)
        self.assertIn("exceeds the 4096-token context",r.stderr)
        self.assertFalse(r.stdout)

if __name__=="__main__":
    unittest.main()
