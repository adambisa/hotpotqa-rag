def any_at_k(retrieved, gold, k):
    top_k= set(retrieved[:k])
    return bool(top_k & gold)
    
def both_at_k(retrieved, gold, k):
    top_k = set(retrieved[:k])
    return gold <= top_k