import argparse

import db
from answer import generate_answer
from metrics import exact_match, f1
from retrievers import rerank_retriever, multihop_retriever

K = 5

PASSAGE_SOURCES = {
    "rerank": lambda cur, qid: rerank_retriever(cur, qid, "global", K, None),
    "multihop": lambda cur, qid: multihop_retriever(cur, qid, "global", K, None),
    "gold": lambda cur, qid: list(db.fetch_gold_ids(cur, qid)),
}


def run_qa(cur, questions, get_passage_ids):
    em_total, f1_total = 0.0, 0.0
    for qid, _ in questions:
        question = db.fetch_question_text(cur, qid)
        ids = get_passage_ids(cur, qid)
        passages = list(db.fetch_bodies_by_ids(cur, ids).values())
        pred = generate_answer(question, passages, cur)
        gold = db.fetch_gold_answer(cur, qid)
        em_total += exact_match(pred, gold)
        f1_total += f1(pred, gold)
    n = len(questions)
    return em_total / n, f1_total / n


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--source", choices=PASSAGE_SOURCES)
    parser.add_argument("--split", choices=["dev", "heldout"], default="dev")
    args = parser.parse_args()
    db.SPLIT = args.split
    sources = [args.source] if args.source else list(PASSAGE_SOURCES)

    with db.connect_to_db() as conn, conn.cursor() as cur:
        questions = db.fetch_questions(cur, args.split)[: args.limit]
        print(f"{'source':<10}{'EM':>8}{'F1':>8}")
        for name in sources:
            em, f = run_qa(cur, questions, PASSAGE_SOURCES[name])
            print(f"{name:<10}{em:>8.1%}{f:>8.1%}")

if __name__ == "__main__":
    main()