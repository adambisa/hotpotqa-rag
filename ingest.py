import psycopg
import json
from pathlib import Path
from collections import defaultdict
from db import *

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


def main():
    with open("data/sample/golden100.json") as f:
        gold_data = json.load(f)

    with connect_to_db() as conn, conn.cursor() as cur:
        truncate_all(cur)
        insert_paragraphs(cur, parse_paragraphs(gold_data))
        tti = fetch_title_ids(cur)
        insert_questions(cur, parse_questions(gold_data, tti))
        insert_question_paragraphs(cur, parse_question_paragraphs(gold_data, tti))

if __name__ == "__main__":
    main()