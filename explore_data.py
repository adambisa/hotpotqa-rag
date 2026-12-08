import json

with open("data/raw/hotpot_dev_distractor.jsonl") as f:
    data = [json.loads(line) for line in f]

print(len(data))        # 7405

for i in range(10):
    print(data[i]['question'])



print(data[0].keys())