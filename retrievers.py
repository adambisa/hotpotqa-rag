import random
from typing import Literal
import psycopg
import db

def random_retriever(cur:psycopg.Cursor, question_id:str, scope:Literal["pool", "global"], k:int, rng:random.Random)->list[int]:
    if k < 1: 
        raise ValueError("k has to be 1 or greater")
    if scope == "pool":
        ids = db.fetch_pool_ids(cur, question_id)
    elif scope == "global":
        ids = db.fetch_global_ids(cur)
    
    else:
        raise ValueError(f"unknown scope: {scope!r}")
    rng.shuffle(ids)
    return ids[:k]
    


def fts_retriever(cur:psycopg.Cursor, question_id:str, scope:Literal["pool", "global"], k:int, rng: random.Random)->list[int]:
    if k < 1: 
        raise ValueError("k has to be 1 or greater")
    text = db.fetch_question_text(cur, question_id)
    if scope =="pool":
        ids = db.search_fts_pool(cur, question_id, text, k)
    elif scope == "global":
        ids = db.search_fts_global(cur, text, k)
    else:
        raise ValueError(f"unknown scope: {scope!r}")
    return ids