from collections import Counter

def rrf(rankings: list[list[int]], c: int = 60, weights: tuple[float, ...] = (1.0, 1.0)) -> list[int]:
    scores = Counter()
    for ranking, weight in zip(rankings, weights):
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] += weight / (c + rank)
    return [doc_id for doc_id, _ in scores.most_common()]
    
def main():
    fts_ids    = [412, 87, 903, 15, 220]
    vector_ids = [87, 640, 412, 731, 15]

    print(rrf([fts_ids, vector_ids]))
    # expected: [87, 412, 15, 640, 903, 731, 220]
if __name__=="__main__":
    main()