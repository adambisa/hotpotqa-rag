import psycopg
from dotenv import load_dotenv
import os

load_dotenv()

def connect_to_db():
    conn = psycopg.connect(os.getenv("DATABASE_URL"))
    return conn

def close_db_connection(conn):
    conn.close()

def insert_paragraphs(cur, rows):
    cur.executemany(
        "INSERT INTO paragraphs (title, sentences) VALUES (%(title)s, %(sentences)s) "
        "ON CONFLICT (title) DO NOTHING",
        rows
    )
def insert_questions(cur, rows):
    cur.executemany(
        "INSERT INTO questions (id, question, answer, type, level) "
        "VALUES (%(id)s, %(question)s, %(answer)s, %(type)s, %(level)s)",
        rows,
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

def main():
    with connect_to_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT version();")
            print(cursor.fetchone())
        
if __name__ == "__main__":
    main()