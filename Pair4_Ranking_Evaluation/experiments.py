
"""Evaluation experiments on the Cranfield collection for UBaSearch."""

import argparse
import csv
import sys
from pathlib import Path

from improvement import PRFBM25
from metrics import (
    average_precision,
    evaluate_rankings,
    relevant_set,
)
from ranking import BM25, DEFAULT_SETTINGS
from tfidf import TFIDF

HERE = Path(__file__).resolve().parent


def _resolve_data_dir(explicit_dir=None):
    """Locate the Cranfield collection."""
    candidates = []

    if explicit_dir:
        candidates.append(Path(explicit_dir))

    candidates.extend([
        HERE,
        HERE.parent / "IR_Mini_Search_Engine_Project" / "Cranfield_Collection",
        HERE.parent / "Group-9-IR" / "IR_Mini_Search_Engine_Project" / "Cranfield_Collection",
    ])

    for path in candidates:
        if (path / "cranfield.py").exists() and (path / "cran.all.1400").exists():
            return path

    raise FileNotFoundError(
        "Could not find Cranfield data. Pass --data-dir PATH."
    )


def prepare_corpus(documents, queries, stopwords, process_fn,
                   stop=True, stem=True):
    """Preprocess documents and queries consistently."""
    doc_tokens = {}

    for doc in documents:
        content = f"{doc.get('T', '')} {doc.get('W', '')}"
        doc_tokens[doc["id"]] = process_fn(
            content, stop=stop, stem=stem, stopwords=stopwords
        )

    query_tokens = {}

    for query in queries:
        query_tokens[query["qid"]] = process_fn(
            query.get("W", ""),
            stop=stop,
            stem=stem,
            stopwords=stopwords,
        )

    return doc_tokens, query_tokens


def run_ranker(ranker, query_tokens, top_k):
    """Retrieve documents for every query."""
    return {
        qid: ranker.search(tokens, top_k=top_k)
        for qid, tokens in query_tokens.items()
    }


def format_row(label, metrics):
    return (
        f"{label:<42} | "
        f"{metrics['P@10']:>6.4f} | "
        f"{metrics['MAP']:>6.4f} | "
        f"{metrics['nDCG@10']:>7.4f}"
    )


def save_per_query_ap(rankings, qrels, filename):
    """Save individual query Average Precision values to CSV."""
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Query ID", "Average Precision"])

        for qid in sorted(qrels):
            relevant = relevant_set(qrels[qid])
            ap = average_precision(rankings.get(qid, []), relevant)
            writer.writerow([qid, f"{ap:.6f}"])


def compare_query_ap(baseline, improved, qrels):
    """Count queries whose AP improved, worsened or stayed unchanged."""
    better = 0
    worse = 0
    unchanged = 0

    for qid, judgments in qrels.items():
        relevant = relevant_set(judgments)

        baseline_ap = average_precision(
            baseline.get(qid, []), relevant
        )
        improved_ap = average_precision(
            improved.get(qid, []), relevant
        )

        if improved_ap > baseline_ap:
            better += 1
        elif improved_ap < baseline_ap:
            worse += 1
        else:
            unchanged += 1

    return better, worse, unchanged


def main():
    parser = argparse.ArgumentParser(
        description="Run Pair 4 Cranfield evaluation experiments."
    )
    parser.add_argument(
        "--data-dir",
        help="Path to Cranfield_Collection directory."
    )
    args = parser.parse_args()

    data_dir = _resolve_data_dir(args.data_dir)

    if str(data_dir) not in sys.path:
        sys.path.insert(0, str(data_dir))

    from cranfield import load_documents, load_queries, parse_qrels
    from textproc import load_stopwords, process

    documents = load_documents(data_dir / "cran.all.1400")
    queries = load_queries(data_dir / "cran.qry")
    qrels = parse_qrels(data_dir / "cranqrel")
    stopwords = load_stopwords(data_dir / "english_stopwords.txt")

    full_k = len(documents)

    print(
        f"Loaded {len(documents)} documents, "
        f"{len(queries)} queries, "
        f"{len(qrels)} judged queries.\n"
    )

    # Separate odd and even query IDs for fair parameter selection.
    odd_qrels = {
        qid: judgments
        for qid, judgments in qrels.items()
        if int(qid) % 2 == 1
    }

    even_qrels = {
        qid: judgments
        for qid, judgments in qrels.items()
        if int(qid) % 2 == 0
    }

    even_queries = {
        qid: tokens
        for qid, tokens in {}
    }

    header = (
        f"{'Experiment':<42} | "
        f"{'P@10':>6} | {'MAP':>6} | {'nDCG@10':>7}"
    )
    separator = "-" * len(header)

    print(header)
    print(separator)

    # Baseline experiments: TF-IDF and BM25.
    for stem in (False, True):
        tag = "with stemming" if stem else "no stemming"

        doc_tokens, query_tokens = prepare_corpus(
            documents,
            queries,
            stopwords,
            process,
            stop=True,
            stem=stem,
        )

        tfidf = TFIDF(doc_tokens)
        tfidf_rankings = run_ranker(
            tfidf, query_tokens, top_k=full_k
        )

        tfidf_metrics = evaluate_rankings(tfidf_rankings, qrels)
        print(format_row(f"TF-IDF ({tag})", tfidf_metrics))

        bm25 = BM25(doc_tokens, k1=1.2, b=0.75)
        bm25_rankings = run_ranker(
            bm25, query_tokens, top_k=full_k
        )

        bm25_metrics = evaluate_rankings(bm25_rankings, qrels)
        print(format_row(
            f"BM25 k1=1.2, b=0.75 ({tag})",
            bm25_metrics,
        ))

    print(separator)

    # Use the stemming configuration for parameter selection.
    doc_tokens, query_tokens = prepare_corpus(
        documents,
        queries,
        stopwords,
        process,
        stop=True,
        stem=True,
    )

    odd_queries = {
        qid: tokens
        for qid, tokens in query_tokens.items()
        if int(qid) % 2 == 1 and qid in odd_qrels
    }

    even_queries = {
        qid: tokens
        for qid, tokens in query_tokens.items()
        if int(qid) % 2 == 0 and qid in even_qrels
    }

    # Tune BM25 parameters using odd-numbered queries only.
    best_setting = None
    best_map = -1.0

    print("\nBM25 parameter selection (odd-numbered queries):")

    for k1, b in DEFAULT_SETTINGS:
        ranker = BM25(doc_tokens, k1=k1, b=b)

        rankings = run_ranker(
            ranker, odd_queries, top_k=full_k
        )

        metrics = evaluate_rankings(rankings, odd_qrels)

        print(
            f"k1={k1}, b={b} | "
            f"MAP={metrics['MAP']:.4f}"
        )

        if metrics["MAP"] > best_map:
            best_map = metrics["MAP"]
            best_setting = (k1, b)

    # Evaluate the selected model on even-numbered queries.
    best_ranker = BM25(
        doc_tokens,
        k1=best_setting[0],
        b=best_setting[1],
    )

    test_rankings = run_ranker(
        best_ranker, even_queries, top_k=full_k
    )

    test_metrics = evaluate_rankings(
        test_rankings, even_qrels
    )

    print(separator)
    print("\nFinal BM25 evaluation (even-numbered queries):")
    print(format_row(
        f"BM25 k1={best_setting[0]}, b={best_setting[1]}",
        test_metrics,
    ))

    # PRF evaluation using lecturer's recommended settings.
    baseline = BM25(
    doc_tokens,
    k1=best_setting[0],
    b=best_setting[1],
)

    baseline_rankings = run_ranker(
        baseline, even_queries, top_k=full_k
    )

    prf = PRFBM25(
        baseline,
        num_feedback_docs=10,
        num_expansion_terms=10,
        alpha=0.5,
    )

    prf_rankings = run_ranker(
        prf, even_queries, top_k=full_k
    )

    prf_metrics = evaluate_rankings(
        prf_rankings, even_qrels
    )

    print("\nPRF evaluation (even-numbered queries):")
    print(format_row(
        f"Baseline BM25 k1={best_setting[0]}, b={best_setting[1]}",
        evaluate_rankings(baseline_rankings, even_qrels),
    ))
    print(format_row("PRF-BM25 (k=10, m=10, w=0.5)", prf_metrics))

    better, worse, unchanged = compare_query_ap(
        baseline_rankings, prf_rankings, even_qrels
    )

    print("\nPRF query-level comparison:")
    print(f"Queries improved:  {better}")
    print(f"Queries worsened:  {worse}")
    print(f"Queries unchanged: {unchanged}")

    save_per_query_ap(
        baseline_rankings,
        even_qrels,
        HERE / "baseline_per_query_ap.csv",
    )

    save_per_query_ap(
        prf_rankings,
        even_qrels,
        HERE / "prf_per_query_ap.csv",
    )

    print("\nPer-query AP files saved:")
    print("  baseline_per_query_ap.csv")
    print("  prf_per_query_ap.csv")


if __name__ == "__main__":
    main()

