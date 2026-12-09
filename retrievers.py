import random
from typing import Literal
import psycopg
import db

from embeddings import embed_query


from fusion import rrf

from rerank import rerank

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



def vector_retriever(cur:psycopg.Cursor, question_id:str, scope:Literal["pool", "global"], k:int, rng: random.Random)->list[int]:
    if k < 1:
        raise ValueError("k has to be 1 or greater")
    text = db.fetch_question_text(cur, question_id)
    query_vector = embed_query(text)
    if scope =="pool":
        ids = db.search_vector_pool(cur, question_id, query_vector, k)
    elif scope == "global":
        ids = db.search_vector_global(cur, query_vector, k)
    else:
        raise ValueError(f"unknown scope: {scope!r}")
    return ids

HYBRID_DEPTH = 50  # candidates fetched from each retriever before fusion
HYBRID_WEIGHTS = (1.0, 1.0)  # fts, vector

def hybrid_retriever(cur: psycopg.Cursor, question_id: str, scope: Literal["pool", "global"], k: int, rng: random.Random, weights=HYBRID_WEIGHTS) -> list[int]:
    if k < 1:
        raise ValueError("k has to be 1 or greater")

    fts_ids = fts_retriever(cur, question_id, scope, HYBRID_DEPTH, rng)
    vct_ids = vector_retriever(cur, question_id, scope, HYBRID_DEPTH, rng)

    if scope == "pool":
        ids = rrf([fts_ids, vct_ids], weights=weights)
    elif scope == "global":
        ids = rrf([fts_ids, vct_ids], weights=weights)
    else:
        raise ValueError(f"unknown scope: {scope!r}")
    return ids[:k]

RERANK_DEPTH = 20


def rerank_retriever(cur:psycopg.Cursor, question_id:str, scope:Literal["pool", "global"], k:int, rng: random.Random)->list[int]:
    candidates = hybrid_retriever(cur, question_id, scope, k, rng)
    question = db.fetch_question_text(cur, question_id)
    bodies = db.fetch_bodies_by_ids(cur, candidates)

    return rerank(question, candidates, bodies)[:k]