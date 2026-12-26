"""Search the heart MRI guides, kept in their own database next to the HotpotQA one.

uv run python guides.py --load              fill the database
uv run python guides.py --check             12 questions with known right answers
uv run python guides.py "your question"     try a search
"""

import json
import os
import sys
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

import db
from embeddings import embed_passages, embed_query
from rerank import rerank

# Take the best few from every document before reranking. Otherwise 526 passages
# from long papers drown out the 30 short hospital and app pages.
PER_DOCUMENT = 5
CANDIDATES = r"""
SELECT id, title, body FROM (
    SELECT id, title, body, row_number() OVER (
        PARTITION BY substring(title FROM '\[(.+)-[0-9]+\]$')  -- the id without its number
        ORDER BY embedding <=> %(vector)s
    ) AS place
    FROM paragraphs
) ranked
WHERE place <= %(per_document)s
"""

# Question, and the passages that answer it.
CHECKS = [
    ("How do I measure the left ventricular volume?", ["PMC7066763-008", "PMC7066763-010", "PMC7066763-011"]),
    ("Should papillary muscles be included in the mass?", ["PMC7066763-010", "PMC7066763-012"]),
    ("Which slice thickness should short-axis cine images have?", ["PMC7038611-022", "PMC7038611-042"]),
    ("What should a report say about the left ventricle?", ["PMC9052489-012", "PMC9052489-017", "PMC9052489-018"]),
    ("I saw something in the lung, what now?", ["mock-hospital-005", "PMC4860770-032", "PMC4860770-033"]),
    ("The images are too blurred to measure, what do I do?", ["mock-hospital-008"]),
    ("Where does the signed report go?", ["mock-hospital-002"]),
    ("How do I change a report I already signed?", ["mock-hospital-010"]),
    ("Where do I download the PDF?", ["mock-app-013"]),
    ("Do you support CT scans?", ["mock-app-002"]),
    ("Does the app measure scar?", ["mock-app-018"]),
    ("How do I undo a change to an outline?", ["mock-app-008"]),
]


def read_pages() -> dict[str, dict]:
    """All pages by title. The id is part of the title because titles must be unique."""
    pages = {}
    for path in sorted(Path("data/pages").glob("*.jsonl")):
        for line in path.read_text().splitlines():
            page = json.loads(line)
            pages[f"{page['title']} [{page['id']}]"] = page
    return pages


PAGES = read_pages()


def connect() -> psycopg.Connection:
    conn = psycopg.connect(os.environ["DATABASE_URL"], dbname="guides")
    register_vector(conn)
    return conn


def text_of(page: dict) -> str:
    return f"{page['title']}\n{page['body']}"


def load() -> None:
    with connect() as conn, conn.cursor() as cur:
        db.truncate_all(cur)
        db.insert_paragraphs(cur, [{"title": t, "sentences": [p["body"]]} for t, p in PAGES.items()])
        ids = db.fetch_title_ids(cur)
        vectors = embed_passages([text_of(p) for p in PAGES.values()])
        db.update_embeddings(
            cur, [{"id": ids[t], "embedding": v} for t, v in zip(PAGES, vectors, strict=True)]
        )
    print(f"loaded {len(PAGES)} pages")


def search(question: str, k: int = 5) -> list[dict]:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(CANDIDATES, {"vector": embed_query(question), "per_document": PER_DOCUMENT})
        found = {i: PAGES[title] for i, title, _ in cur.fetchall()}
    best = rerank(question, list(found), {i: text_of(p) for i, p in found.items()})[:k]
    return [{key: found[i][key] for key in ("id", "title", "body", "source", "url")} for i in best]


def check() -> None:
    first = top5 = 0
    for question, right in CHECKS:
        got = [page["id"] for page in search(question)]
        first += got[0] in right
        hit = any(i in right for i in got)
        top5 += hit
        print("ok  " if hit else "MISS", question, "" if hit else f"\n       got {got}")
    print(f"right page first: {first}/{len(CHECKS)}, in the top 5: {top5}/{len(CHECKS)}")


if __name__ == "__main__":
    if sys.argv[1] == "--load":
        load()
    elif sys.argv[1] == "--check":
        check()
    else:
        for page in search(sys.argv[1]):
            print(f"{page['id']}  {page['title']}\n    {page['source']}\n    {page['body'][:150]}\n")
