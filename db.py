import psycopg
from dotenv import load_dotenv
import os
from pgvector.psycopg import register_vector

load_dotenv()


SPLIT = "dev"

SPLIT_FILTER = """
WHERE id IN (SELECT qp.paragraph_id FROM question_paragraphs qp
             JOIN questions q ON q.id = qp.question_id
             WHERE q.split = %(split)s)
"""

def connect_to_db():
    conn = psycopg.connect(os.getenv("DATABASE_URL"))
    register_vector(conn)
    return conn

def close_db_connection(conn):
    conn.close()

def insert_paragraphs(cur, rows):
    cur.executemany(
        "INSERT INTO paragraphs (title, sentences) VALUES (%(title)s, %(sentences)s) "
        "ON CONFLICT (title) DO NOTHING",
        rows
    )
def update_embeddings(cur, rows:list[dict]):
    cur.executemany("UPDATE paragraphs SET embedding = %(embedding)s WHERE id = %(id)s", rows)

def insert_questions(cur, rows, split="dev"):
    cur.executemany(
        "INSERT INTO questions (id, question, answer, type, level, split) "
        "VALUES (%(id)s, %(question)s, %(answer)s, %(type)s, %(level)s, %(split)s)",
        [{**r, "split": split} for r in rows],
    )

def insert_question_paragraphs(cur, rows):
    cur.executemany(
        "INSERT INTO question_paragraphs (question_id, paragraph_id, is_gold, gold_sentences) "
        "VALUES (%(question_id)s, %(paragraph_id)s, %(is_gold)s, %(gold_sentences)s)",
        rows,
    )
def truncate_all(cur):
    cur.execute("TRUNCATE question_paragraphs, questions, paragraphs RESTART IDENTITY CASCADE")

def fetch_title_ids(cur):
    cur.execute("SELECT title, id FROM paragraphs")
    return dict(cur.fetchall())

def fetch_gold_ids(cur, question_id):
    cur.execute("SELECT paragraph_id FROM question_paragraphs WHERE question_id = %s AND is_gold", (question_id,))
    return {row[0] for row in cur.fetchall()}

def fetch_pool_ids(cur, question_id):
    cur.execute("SELECT paragraph_id FROM question_paragraphs WHERE question_id = %s ORDER BY paragraph_id", (question_id,))
    return [row[0] for row in cur.fetchall()]

def fetch_global_ids(cur):
    cur.execute("SELECT id FROM paragraphs ORDER BY id")
    return [row[0] for row in cur.fetchall()]

def fetch_questions(cur, split="dev"):
    cur.execute("SELECT id, type FROM questions WHERE split = %s ORDER BY id", (split,))
    return cur.fetchall()

def fetch_question_text(cur, question_id) -> str:
    cur.execute("SELECT question FROM questions WHERE id = %s", (question_id,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"unknown question: {question_id!r}")
    return row[0]

def search_fts_global(cur, text: str, k: int) -> list[int]:
    cur.execute(
        "SELECT id FROM paragraphs " + SPLIT_FILTER + """
        ORDER BY ts_rank('{0.1, 0.2, 0.4, 0.3}', tsv, replace(plainto_tsquery('english', %(text)s)::text, '&', '|')::tsquery) DESC
        LIMIT %(k)s
        """,
        {"text": text, "k": k, "split": SPLIT},
    )
    return [row[0] for row in cur.fetchall()]

def search_fts_pool(cur, question_id: str, text: str, k: int) -> list[int]:
    cur.execute(
        """
        SELECT id FROM paragraphs
        WHERE id IN (
            SELECT paragraph_id FROM question_paragraphs
            WHERE question_id = %(question_id)s
        )
        ORDER BY ts_rank('{0.1, 0.2, 0.4, 0.3}', tsv, replace(plainto_tsquery('english', %(text)s)::text, '&', '|')::tsquery) DESC
        LIMIT %(k)s
        """,
        {"question_id": question_id, "text": text, "k": k},
    )
    return [row[0] for row in cur.fetchall()]

def fetch_paragraph_bodies(cur) -> list[tuple[int, str]]:
    cur.execute("SELECT id, body FROM paragraphs ORDER BY id")
    return cur.fetchall()

def search_vector_global(cur, query_vector, k):
    cur.execute(
        f"SELECT id FROM paragraphs {SPLIT_FILTER} ORDER BY embedding <=> %(query_vector)s LIMIT %(k)s",
        {"query_vector": query_vector, "k": k, "split": SPLIT},
    )
    return [row[0] for row in cur.fetchall()]

def search_vector_pool(cur, question_id: str, query_vec, k: int) -> list[int]:
    cur.execute(
        """
        SELECT id FROM paragraphs
        WHERE id IN (
            SELECT paragraph_id FROM question_paragraphs
            WHERE question_id = %(question_id)s
        )
        ORDER BY embedding <=> %(query_vec)s
        LIMIT %(k)s
        """,
        {"question_id": question_id, "query_vec": query_vec, "k": k},
    )
    return [row[0] for row in cur.fetchall()]

def fetch_bodies_by_ids(cur, ids) -> dict[int,str]:
    cur.execute("SELECT id, body FROM paragraphs WHERE id = ANY(%(ids)s)", {"ids": ids})
    return dict(cur.fetchall())

def fetch_cached_response(cur, model: str, prompt_hash: str) -> str | None:
    cur.execute(
        """
        SELECT response FROM llm_cache
        WHERE model = %(model)s AND prompt_hash = %(prompt_hash)s
        """,
        {"model": model, "prompt_hash": prompt_hash},
    )
    row = cur.fetchone()
    return row[0] if row else None


def insert_cached_response(cur, model: str, prompt_hash: str, response: str) -> None:
    cur.execute(
        """
        INSERT INTO llm_cache (model, prompt_hash, response)
        VALUES (%(model)s, %(prompt_hash)s, %(response)s)
        ON CONFLICT (model, prompt_hash) DO NOTHING
        """,
        {"model": model, "prompt_hash": prompt_hash, "response": response},
    )
    cur.connection.commit()
def fetch_gold_answer(cur, question_id):
    cur.execute("SELECT answer FROM questions WHERE id = %s", (question_id,))
    return cur.fetchone()[0]

def fetch_pages(cur, ids):
    cur.execute("SELECT id, title, body FROM paragraphs WHERE id = ANY(%s)", (list(ids),))
    return {pid: (title, body) for pid, title, body in cur.fetchall()}
    
def main():
    with connect_to_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT version();")
            print(cursor.fetchone())

        
if __name__ == "__main__":
    main()