import argparse
import db
import retrievers
import metrics
import random

K = 2

RETRIEVERS = {"random": retrievers.random_retriever, "fts": retrievers.fts_retriever}

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score a retriever on the sample.")
    parser.add_argument("--retriever", choices=RETRIEVERS, default="fts")
    parser.add_argument("--scope", choices=["pool", "global"], required=True)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main():
    args = parse_args()
    with db.connect_to_db() as conn, conn.cursor() as cur:
        questions = db.fetch_questions(cur)
        scores = []
        gold_by_question = {
            question_id: db.fetch_gold_ids(cur, question_id)
            for question_id, _ in questions
        }
        rng = random.Random(args.seed)
        retriever = RETRIEVERS[args.retriever]
        for question_id, question_type in questions:
            retrieved = retriever(cur, question_id, args.scope, K,  rng)
            gold = gold_by_question[question_id]
            scores.append({
                "question_id": question_id,
                "type": question_type,
                "any": metrics.any_at_k(retrieved, gold, K),
                "both": metrics.both_at_k(retrieved, gold, K),
            })
            #print(len(scores), scores[:2])
        any_rate = sum(s["any"] for s in scores) / len(scores)
        both_rate = sum(s["both"] for s in scores) / len(scores)
        print(f"any@{K}: {any_rate:.1%}  both@{K}: {both_rate:.1%}")
                        
    
if __name__=="__main__":
    main()