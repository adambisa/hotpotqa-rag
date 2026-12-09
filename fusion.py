from collections import Counter

from collections import Counter

def rrf(rankings: list[list[int]], c: int = 60) -> list[int]:
    scores = Counter()
    for ranking in rankings:                        # each list: FTS, then vector
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] += 1 / (c + rank)                   # the points for this position
    return [doc_id for doc_id, _ in scores.most_common()]    # keep only the ids

def main():
    fts_ids    = [412, 87, 903, 15, 220]
    vector_ids = [87, 640, 412, 731, 15]

    print(rrf([fts_ids, vector_ids]))
    # expected: [87, 412, 15, 640, 903, 731, 220]
if __name__=="__main__":
    main()