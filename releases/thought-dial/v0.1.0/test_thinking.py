import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from thought_dial import tuning, compose, text_prompt
ROOT=Path(__file__).resolve().parent
BIN=os.environ.get("THOUGHTDIAL_LLAMA")
MODEL=os.environ.get("THOUGHTDIAL_MODEL")


class ReasoningControl(unittest.TestCase):
    def test_presets_and_custom_budget(self):
        self.assertEqual(tuning("off",None,256),("off",0))
        self.assertEqual(tuning("brief",None,256),("on",32))
        self.assertEqual(tuning("extended",None,256),("on",128))
        self.assertEqual(tuning("brief",55,256),("on",55))
        for parameters in (("off",15,256),("brief",0,256),("extended",None,130),("brief",513,768)):
            with self.assertRaises(ValueError):
                tuning(*parameters)

    def test_prevents_serialization_of_reasoning_payload(self):
        data={"choices":[{"message":{"content":"Visible answer.","reasoning_content":"not for the report."},"finish_reason":"stop"}],
              "usage":{"prompt_tokens":20,"completion_tokens":60}}
        out=compose(data,"brief",32,0.100,"digest",20)
        self.assertEqual(out["answer"],"Visible answer.")
        self.assertNotIn("not for the report",json.dumps(out))
        with self.assertRaises(ValueError):
            compose(data,"off",0,0.1,"digest",20)
        data["choices"][0]["message"]["content"]="<think>unseparated"
        with self.assertRaises(ValueError):
            compose(data,"brief",32,0.1,"digest",20)

    def test_prompt_limit_and_digest(self):
        with tempfile.TemporaryDirectory() as wd:
            p=Path(wd)/"prompt.txt";p.write_text("A short prompt.")
            self.assertEqual(text_prompt(p)[1],hashlib.sha256(p.read_bytes()).hexdigest())
            p.write_bytes(b" " * 12001)
            with self.assertRaises(ValueError):
                text_prompt(p)


@unittest.skipUnless(BIN and MODEL,"Pinned Qwen3 and llama.cpp artifacts are required")
class RealModes(unittest.TestCase):
    def test_real_pinned_modes(self):
        cmd=[sys.executable,str(ROOT/"thought_dial.py"),str(ROOT/"example-prompt.txt"),
             "--llama-server",BIN,"--model",MODEL,"--mode","compare"]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=135)
        self.assertEqual(r.returncode,0,r.stderr)
        a=json.loads(r.stdout)["observations"]
        self.assertEqual([z["profile"] for z in a],["off","brief","extended"])
        n=[x["observed_reasoning_tokens_retokenized"] for x in a]
        self.assertEqual(n[0],0);self.assertGreater(n[1],0);self.assertGreater(n[2],n[1])
        for profile in a:
            self.assertEqual(profile["finish_reason"],"stop")
            self.assertIn("larger",profile["answer"].lower())
            self.assertEqual(profile["prompt_sha256"],a[0]["prompt_sha256"])
        self.assertNotIn("reasoning_content",r.stdout)

if __name__=="__main__":
    unittest.main()
