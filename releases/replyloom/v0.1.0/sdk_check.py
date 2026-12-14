"""Optional end-to-end check using the open Anthropic client on loopback only."""
import argparse
import anthropic
import httpx
from pathlib import Path

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8088)
    a=p.parse_args()
    if not 1<=a.port<=65535:
        p.error("Invalid local port")
    with httpx.Client(trust_env=False) as transport:
        with anthropic.Anthropic(api_key="local-only",base_url=f"http://127.0.0.1:{a.port}",
                                 max_retries=0,http_client=transport) as cli:
            arg=dict(model="replyloom",messages=[{"role":"user","content":[{"type":"text","text":"What is the capital of France?"}]}])
            count=cli.messages.count_tokens(**arg)
            answer=cli.messages.create(max_tokens=64,**arg)
            limited=cli.messages.create(max_tokens=1,**arg)
            assert count.input_tokens==answer.usage.input_tokens>0
            assert "paris" in answer.content[0].text.lower() and answer.stop_reason=="end_turn"
            assert limited.stop_reason=="max_tokens" and limited.usage.output_tokens==1
            print(f"Anthropic SDK {anthropic.__version__}: {count.input_tokens} input tokens; {answer.stop_reason}; {limited.stop_reason}")
