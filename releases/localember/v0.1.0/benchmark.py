"""Measure cold CLI and warmed sequential batch latency with the pinned model."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

from localember import Runtime, read_json, validate

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model_dir",type=Path)
    a=p.parse_args()
    root=Path(__file__).resolve().parent
    obj=read_json((root/"example.json").read_bytes())
    report={"platform":platform.platform(),"threads":2,"cold_cli":[],"warmed":[]}
    for _ in range(3):
        result=json.loads(subprocess.check_output([sys.executable,str(root/"localember.py"),
            "--model-dir",str(a.model_dir),"generate",str(root/"example.json")],timeout=35))
        report["runtime"]=result["runtime"]
        report["cold_cli"].append(result["startup_ms"])
    runtime=Runtime(a.model_dir,2)
    baseline=[runtime.generate(validate(dict(obj,prompts=[text])))["results"][0] for text in obj["prompts"]]
    for _ in range(3):
        out=runtime.generate(validate(obj))
        if out["results"]!=baseline: raise ValueError("batch results differ from separate prompts")
        report["warmed"].append(out["generation_ms"])
    report.update(cold_start_median_ms=median(report["cold_cli"]),warm_two_prompt_median_ms=median(report["warmed"]),
                  outputs=baseline,total_generated_tokens=sum(i["generated_tokens"] for i in baseline),
                  separate_results_agree=True)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
