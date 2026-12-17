"""Evaluation metrics for UBaSearch: P@k, MAP, and nDCG@k."""

import math

# Cleverdon's relevance scale in cranqrel:
# 1 = complete answer, 2 = highly relevant, 3 = useful, 4 = minimum interest.
# -1 is excluded per project specification.
RELEVANT_CODES = (1, 2, 3, 4)
GAIN = {1: 4, 2: 3, 3: 2, 4: 1}


def relevant_set(judgments, relevant_codes=RELEVANT_CODES):
    """Return the set of relevant document IDs from {doc_id: code}."""
    return {doc_id for doc_id, code in judgments.items() if code in relevant_codes}


def _extract_doc_ids(ranking):
    """Normalize a ranking list of doc_ids or (doc_id, score) pairs to doc_ids."""
    if not ranking:
        return []
    first = ranking[0]
    if isinstance(first, tuple):
        return [doc_id for doc_id, _ in ranking]
    return list(ranking)


def precision_at_k(ranking, relevant, k=10):
    """Compute Precision@k for a single query ranking."""
    if k <= 0:
        return 0.0
    doc_ids = _extract_doc_ids(ranking)
    hits = sum(1 for doc_id in doc_ids[:k] if doc_id in relevant)
    return hits / k


def average_precision(ranking, relevant):
    """Compute Average Precision (AP) for a single query ranking."""
    if not relevant:
        return 0.0
    doc_ids = _extract_doc_ids(ranking)
    hits = 0
    total = 0.0
    for rank, doc_id in enumerate(doc_ids, start=1):
        if doc_id in relevant:
            hits += 1
            total += hits / rank
    return total / len(relevant)


def dcg(gains):
    """Compute Discounted Cumulative Gain for a sequence of relevance gains."""
    return sum(g / math.log2(rank + 1) for rank, g in enumerate(gains, start=1))


def ndcg_at_k(ranking, judgments, k=10, gain_map=GAIN):
    """Compute graded nDCG@k for a single query using {doc_id: code} judgments."""
    if k <= 0:
        return 0.0
    doc_ids = _extract_doc_ids(ranking)
    gains = [gain_map.get(judgments.get(doc_id, 0), 0) for doc_id in doc_ids[:k]]
    ideal = sorted((gain_map.get(code, 0) for code in judgments.values()), reverse=True)[:k]
    best = dcg(ideal)
    return dcg(gains) / best if best > 0 else 0.0


def evaluate_rankings(rankings, qrels, k=10, relevant_codes=RELEVANT_CODES, gain_map=GAIN):
    """Evaluate rankings across all queries present in qrels (or rankings).

    Args:
        rankings: dict mapping qid -> list of doc_ids or (doc_id, score) tuples.
        qrels: dict mapping qid -> {doc_id: relevance_code}.
        k: cutoff rank for P@k and nDCG@k (default 10).

    Returns:
        dict with mean P@k, MAP, nDCG@k, and num_queries.
    """
    qids = sorted(qrels.keys())
    if not qids:
        return {f"P@{k}": 0.0, "MAP": 0.0, f"nDCG@{k}": 0.0, "num_queries": 0}

    p_scores = []
    ap_scores = []
    ndcg_scores = []

    for qid in qids:
        judgments = qrels[qid]
        rel = relevant_set(judgments, relevant_codes=relevant_codes)
        ranking = rankings.get(qid, [])
        p_scores.append(precision_at_k(ranking, rel, k=k))
        ap_scores.append(average_precision(ranking, rel))
        ndcg_scores.append(ndcg_at_k(ranking, judgments, k=k, gain_map=gain_map))

    n = len(qids)
    return {
        f"P@{k}": sum(p_scores) / n,
        "MAP": sum(ap_scores) / n,
        f"nDCG@{k}": sum(ndcg_scores) / n,
        "num_queries": n,
    }
