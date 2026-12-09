from fastembed import TextEmbedding
import db
MODEL_NAME = "BAAI/bge-small-en-v1.5"
DIM = 384


model = TextEmbedding(MODEL_NAME)



def embed_passages(texts:list[str])->list:
    return list(model.embed(texts))


def embed_query(text:str):
    return list(model.query_embed(text))[0]



def main():
    with db.connect_to_db() as conn, conn.cursor() as cur: 
        rows = db.fetch_paragraph_bodies(cur) 
        vectors = embed_passages([body for _, body in rows])

        updates = [
            {
            "id": paragraph_id, 
            "embedding": vector
            } for (paragraph_id, _), vector in zip(rows, vectors)
        ] 

        db.update_embeddings(cur, updates)

        print(len(updates))

if __name__=="__main__":
    main()
    