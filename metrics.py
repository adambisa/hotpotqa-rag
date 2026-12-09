import string
from collections import Counter

def any_at_k(retrieved, gold, k):
    top_k= set(retrieved[:k])
    return bool(top_k & gold)
    
def both_at_k(retrieved, gold, k):
    top_k = set(retrieved[:k])
    return gold <= top_k

def normalize(s: str) -> str:
    s = s.lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(w for w in s.split() if w not in {"a", "an", "the"})

def exact_match(prediction:str, gold: str) -> bool:
    return normalize(prediction) == normalize(gold)

def f1(prediction: str, gold: str) -> float:
    p = normalize(prediction).split()
    g = normalize(gold).split()

    common = sum((Counter(p) & Counter(g)).values())

    if common == 0:
        return 0.0

    precision = common / len(p)
    recall = common / len(g) 

    return 2 * precision * recall / (precision + recall) 


if __name__=="__main__":
    print(f1("BFH paper", "BFH"))