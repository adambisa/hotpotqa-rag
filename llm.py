import hashlib
import json

import ollama

import db

MODEL = "qwen2.5:7b"


def call_llm(prompt: str, schema: dict | None = None, cur=None) -> str:
    prompt_hash = hashlib.sha256((prompt + json.dumps(schema, sort_keys=True)).encode()).hexdigest()

    if cur is not None:
        cached = db.fetch_cached_response(cur, MODEL, prompt_hash)
        if cached is not None:
            return cached

    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        format=schema,
        options={"temperature": 0},
    )
    text = response["message"]["content"]

    if cur is not None:
        db.insert_cached_response(cur, MODEL, prompt_hash, text)
    return text