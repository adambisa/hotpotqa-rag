import llm
from pydantic import BaseModel

ANSWER_PROMPT = """Answer the question using only the passages below.

Question: {question}

Passages:
{passages}

Give only the answer span, as short as possible, copied from the passages when you can. Examples:
Q: Who wrote the novel that inspired the film? -> {{"answer": "Mary Shelley"}}
Q: In what year was the company founded? -> {{"answer": "1902"}}
Q: Are both bands from Canada? -> {{"answer": "yes"}}

Reply as JSON {{"answer": ...}}"""
class Answer(BaseModel):
    answer: str


def generate_answer(question, passages, cur) -> str:
    filled = ANSWER_PROMPT.format(question= question, passages="\n\n".join(passages))
    reply = llm.call_llm(filled, schema=Answer.model_json_schema(), cur=cur)
    return Answer.model_validate_json(reply).answer

if __name__ == "__main__":
    import db
    with db.connect_to_db() as conn, conn.cursor() as cur:
        for qid, _ in db.fetch_questions(cur)[:3]:
            question = db.fetch_question_text(cur, qid)
            gold_ids = list(db.fetch_gold_ids(cur, qid))
            passages = list(db.fetch_bodies_by_ids(cur, gold_ids).values())
            print(question)
            print("  pred:", generate_answer(question, passages, cur))
            print("  gold:", db.fetch_gold_answer(cur, qid))