from fastembed.rerank.cross_encoder import TextCrossEncoder

RERANK_MODEL = "BAAI/bge-reranker-base"

encoder = TextCrossEncoder(model_name= RERANK_MODEL)


def rerank(query, ids, bodies) -> list[int]:
    texts = [bodies[i] for i in ids]
    scores = list(encoder.rerank(query, texts))

    pairs = zip(scores, ids)
    ranked = sorted(pairs, reverse=True)

    return [doc_id for _, doc_id in ranked]