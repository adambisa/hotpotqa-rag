import psycopg
import json
from pathlib import Path
from collections import defaultdict
from db import *

import argparse
import random

def parse_paragraphs(data):
    rows = []
    for record in data:
        for title, sentences in zip(record["context"]["title"], record["context"]["sentences"]):
            rows.append({"title": title, "sentences": sentences})
    return rows

def parse_questions(data, title_to_id):
    questions = []

    for record in data:
        questions.append(
            {
                "id": record["id"],
                "question": record["question"],
                "answer": record["answer"],
                "type": record["type"],
                "level": record["level"],
            }
        )
    return questions

from collections import defaultdict

def parse_question_paragraphs(data, title_to_id):
    question_paragraphs = []

    for record in data:
        gold = defaultdict(list)
        for title, sent_id in zip(record["supporting_facts"]["title"],
                                  record["supporting_facts"]["sent_id"]):
            gold[title].append(sent_id)

        for title in record["context"]["title"]:
            question_paragraphs.append(
                {
                    "question_id": record["id"],
                    "paragraph_id": title_to_id[title],
                    "is_gold": title in gold,
                    "gold_sentences": gold.get(title, []),
                }
            )

    return question_paragraphs

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load HotpotQA dev questions and paragraphs into the DB")
    parser.add_argument("--heldout", action="store_true", help="add 500 held-outq questions (seed 500, disjoint from the existing ones)")
    return parser.parse_args()

def main():
    args = parse_args()
    with connect_to_db() as conn, conn.cursor() as cur:
        if args.heldout:
            with open("data/raw/hotpot_dev_distractor.jsonl") as f:
                dev = [json.loads(line) for line in f]
            cur.execute("SELECT id FROM questions")
            existing = {r[0] for r in cur.fetchall()}
            pool = [q for q in dev if q["id"] not in existing]
            random.Random(500).shuffle(pool)
            data, split = pool[:500], "heldout"
        else:
            with open("data/sample/golden100.json") as f:
                data = json.load(f)
            truncate_all(cur)
            split = "dev"
        insert_paragraphs(cur, parse_paragraphs(data))
        tti = fetch_title_ids(cur)
        insert_questions(cur, parse_questions(data, tti), split)
        insert_question_paragraphs(cur, parse_question_paragraphs(data, tti))

if __name__ == "__main__":
    main()