import json
import re

import db
from answer import generate_answer
from metrics import exact_match, f1
from retrievers import multihop_retriever

N = 20
OUT = "demo/traces.json"


def snippet(body, limit=200):
    s = " ".join(re.split(r"(?<=[.!?])\s+", body)[:2])
    return s[:limit]


def page_list(ids, pages, gold):
    return [
        {"id": pid, "title": pages[pid][0], "snippet": snippet(pages[pid][1]),
         "score": round(1 - r * 0.1, 2), "is_gold": pid in gold}
        for r, pid in enumerate(ids)
    ]


def main():
    with db.connect_to_db() as conn, conn.cursor() as cur:  # check
        traces = []
        for qid, qtype in db.fetch_questions(cur):  # check: need id + type
            t = {}
            final = multihop_retriever(cur, qid, "global", 5, trace=t)
            gold = set(db.fetch_gold_ids(cur, qid))
            if not gold <= set(final):
                continue
            question = db.fetch_question_text(cur, qid)
            pages = db.fetch_pages(cur, set(t["hop1"]) | set(t["hop2"]) | set(final))
            pred = generate_answer(question, [pages[i][1] for i in final], cur=cur)  # check
            gold_answer = db.fetch_gold_answer(cur, qid)
            if not exact_match(pred, gold_answer):
                continue
            traces.append({
                "id": qid, "question": question, "type": qtype,
                "gold_answer": gold_answer, "answer": pred,
                "em": 1, "f1": f1(pred, gold_answer), "bridge": t["bridge"],
                "hop1": page_list(t["hop1"], pages, gold),
                "hop2": page_list(t["hop2"], pages, gold),
                "final": page_list(final, pages, gold),
            })
            print(f"{len(traces)}/{N}  {question[:60]}")
            if len(traces) == N:
                break
    with open(OUT, "w") as f:
        json.dump(traces, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()