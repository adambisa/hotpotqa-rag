import argparse
import random

import db
import metrics
import retrievers
from functools import partial

KS = (2, 5, 10)
SCOPES = ("pool", "global")
RETRIEVERS = {
    "random": retrievers.random_retriever,
    "fts": retrievers.fts_retriever,
    "vector": retrievers.vector_retriever,
    
    "hybrid_1.0": partial(retrievers.hybrid_retriever, weights=(1.0, 1.0)),
    "hybrid_0.5": partial(retrievers.hybrid_retriever, weights=(0.5, 1.0)),
    "hybrid_0.25": partial(retrievers.hybrid_retriever, weights=(0.25, 1.0)),
    "rerank": retrievers.rerank_retriever,
    "multihop": retrievers.multihop_retriever
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score retrievers on the sample.")
    parser.add_argument("--retriever", choices=list(RETRIEVERS))
    parser.add_argument("--scope", choices=SCOPES)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--split", choices=["dev", "heldout"], default="dev")
    return parser.parse_args()


def run_eval(cur, questions, gold_by_question, retriever, scope, seed) -> dict:
    rng = random.Random(seed)
    hits = {f"{m}@{k}": 0 for k in KS for m in ("any", "both")}
    for question_id, _ in questions:
        retrieved = retriever(cur, question_id, scope, max(KS), rng)
        gold = gold_by_question[question_id]
        for k in KS:
            hits[f"any@{k}"] += metrics.any_at_k(retrieved, gold, k)
            hits[f"both@{k}"] += metrics.both_at_k(retrieved, gold, k)
    return {key: count / len(questions) for key, count in hits.items()}


def main():
    args = parse_args()
    db.SPLIT = args.split
    names = [args.retriever] if args.retriever else list(RETRIEVERS)
    scopes = [args.scope] if args.scope else list(SCOPES)

    with db.connect_to_db() as conn, conn.cursor() as cur:
        questions = db.fetch_questions(cur, args.split)                      # [(qid, type), ...]
        gold_by_question = {qid: db.fetch_gold_ids(cur, qid) for qid, _ in questions}

        groups = {
            "bridge": [q for q in questions if q[1] == "bridge"],
            "comparison": [q for q in questions if q[1] == "comparison"],
        }

        header = f"{'retriever':<12}{'scope':<8}{'type':<12}"
        header += "".join(f"{f'{m}@{k}':>9}" for k in KS for m in ("any", "both"))
        print(header)

        for name in names:
            for scope in scopes:
                for group, qs in groups.items():
                    rates = run_eval(cur, qs, gold_by_question, RETRIEVERS[name], scope, args.seed)
                    row = f"{name:<12}{scope:<8}{group:<12}"
                    row += "".join(f"{v:>9.1%}" for v in rates.values())
                    print(row)


if __name__ == "__main__":
    main()