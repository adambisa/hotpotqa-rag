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
    names = [args.retriever] if args.retriever else list(RETRIEVERS)
    scopes = [args.scope] if args.scope else list(SCOPES)
    columns = [f"{m}@{k}" for k in KS for m in ("any", "both")]

    with db.connect_to_db() as conn, conn.cursor() as cur:
        questions = db.fetch_questions(cur)
        gold_by_question = {
            question_id: db.fetch_gold_ids(cur, question_id)
            for question_id, _ in questions
        }
        print(f"{'retriever':<10}{'scope':<8}" + "".join(f"{c:>9}" for c in columns))
        for name in names:
            for scope in scopes:
                rates = run_eval(cur, questions, gold_by_question, RETRIEVERS[name], scope, args.seed)
                print(f"{name:<12}{scope:<8}" + "".join(f"{rates[c]:>9.1%}" for c in columns))


if __name__ == "__main__":
    main()