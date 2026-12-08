from random import sample
import json
from pathlib import Path


with open("data/raw/hotpot_dev_distractor.jsonl") as f:
    data = [json.loads(line) for line in f]



golden_data = sample(data, 100)

out = Path("data/sample/golden100.json")
out.parent.mkdir(parents=True, exist_ok=True)

with open(out, "w") as f:
    json.dump(golden_data, f, indent=2)