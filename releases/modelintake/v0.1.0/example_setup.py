import json,sys
from pathlib import Path
from fixture import create
p=Path(sys.argv[1])
create(p)
(p/"config.json").write_text(json.dumps({"architectures":["Qwen2ForCausalLM"]}))
