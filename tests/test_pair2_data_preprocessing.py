"""Pair 2 (Mbuh & Nuru) verification tests for data reading and preprocessing.

Run from repository root:
    python tests/test_pair2_data_preprocessing.py
"""

from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "IR_Mini_Search_Engine_Project" / "Cranfield_Collection"

if str(DATA_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_DIR))


from cranfield import load_documents, load_queries, parse_qrels
from textproc import load_stopwords, process, tokenize



def assert_equal(actual, expected, label):
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def test_cranfield_loading():
    docs = load_documents(DATA_DIR / "cran.all.1400")
    queries = load_queries(DATA_DIR / "cran.qry")
    qrels = parse_qrels(DATA_DIR / "cranqrel")

    assert_equal(len(docs), 1400, "document count")
    assert_equal(len(queries), 225, "query count")
    assert_equal(len(qrels), 225, "judged query count")
    assert_equal(sum(len(v) for v in qrels.values()), 1837, "total judgments")

    ids = [d["id"] for d in docs]
    assert_equal(ids, list(range(1, 1401)), "document IDs must be 1..1400 in order")
    assert_equal(len(set(ids)), 1400, "document IDs unique")

    empty = [d["id"] for d in docs if not d.get("T") and not d.get("W")]
    assert_equal(empty, [471, 995], "empty document records preserved")

    # Trap 1: cran.qry .I numbers skip; qid must be file-order 1..225.
    qids = [q["qid"] for q in queries]
    raw_ids = [q["id"] for q in queries]
    assert_equal(qids, list(range(1, 226)), "query qids must be 1..225")
    assert_equal(raw_ids[:5], [1, 2, 4, 8, 9], "first raw query .I numbers")
    assert_equal(raw_ids[-1], 365, "last raw query .I number")
    assert_equal(len(set(raw_ids)), 225, "raw query IDs unique")

    # Every query should have text after parsing.
    missing_text = [q["qid"] for q in queries if not q.get("W")]
    assert_equal(missing_text, [], "queries missing W text")

    # Relevance code distribution (includes explained -1 lines).
    codes = Counter(code for judgments in qrels.values() for code in judgments.values())
    assert_equal(dict(sorted(codes.items())), {-1: 225, 1: 128, 2: 387, 3: 734, 4: 363}, "qrels code distribution")

    # Known trap: doc 995 is empty but judged relevant for query 125.
    assert_equal(qrels[125].get(995), 3, "known empty-doc relevance judgment")

    # All judged document IDs exist in the collection.
    doc_id_set = set(ids)
    bad = [(qid, doc_id) for qid, docs_map in qrels.items() for doc_id in docs_map if doc_id not in doc_id_set]
    assert_equal(bad, [], "qrels references unknown document IDs")

    print("PASS cranfield loading/parsing checks")


def test_text_processing():
    docs = load_documents(DATA_DIR / "cran.all.1400")
    queries = load_queries(DATA_DIR / "cran.qry")
    stopwords = load_stopwords(DATA_DIR / "english_stopwords.txt")

    assert_equal(len(stopwords), 198, "stopword count")

    # Tokenization rule from guide: lowercase alphanumeric tokens.
    sample = "Aero-Elasticity:  HIGH-speed aircraft (1958)."
    assert_equal(tokenize(sample), ["aero", "elasticity", "high", "speed", "aircraft", "1958"], "tokenize() rule")

    # Stop-word removal and stemming switches.
    tokens = ["the", "aerodynamics", "of", "wings"]
    assert_equal(process("the aerodynamics of wings", stop=True, stem=False, stopwords=stopwords),
                 ["aerodynamics", "wings"], "stop-word removal only")
    assert_equal(process("the aerodynamics of wings", stop=False, stem=True, stopwords=stopwords),
                 ["the", "aerodynam", "of", "wing"], "stemming only")
    assert_equal(process("the aerodynamics of wings", stop=True, stem=True, stopwords=stopwords),
                 ["aerodynam", "wing"], "stop-word removal + stemming")

    # Guide verification values.
    total_before = 0
    total_after = 0
    for doc in docs:
        text = doc.get("T", "") + " " + doc.get("W", "")
        total_before += len(tokenize(text))
        total_after += len(process(text, stop=True, stem=True, stopwords=stopwords))
    assert_equal(total_before, 242776, "tokens before stop-word removal")
    assert_equal(total_after, 143833, "tokens after stop-word removal/stemming")

    first_query = process(queries[0].get("W", ""), stop=True, stem=True, stopwords=stopwords)
    assert_equal(" ".join(first_query),
                 "similar law must obey construct aeroelast model heat high speed aircraft",
                 "first processed query")

    first_doc = process((docs[0].get("T", "") + " " + docs[0].get("W", "")),
                        stop=True, stem=True, stopwords=stopwords)
    assert_equal(" ".join(first_doc[:12]),
                 "experiment investig aerodynam wing slipstream experiment investig aerodynam wing slipstream experiment studi",
                 "first processed document prefix")

    # Same-pipeline rule: query and document use same process() behaviour.
    q_text = "Boundary-Layer FLOW"
    d_text = "boundary layer flow"
    assert_equal(process(q_text, stop=True, stem=True, stopwords=stopwords),
                 process(d_text, stop=True, stem=True, stopwords=stopwords),
                 "same pipeline for query/document text")

    print("PASS text preprocessing checks")


def main():
    test_cranfield_loading()
    test_text_processing()
    print("All Pair 2 data/preprocessing checks passed.")


if __name__ == "__main__":
    main()
