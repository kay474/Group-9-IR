"""Unit tests for metrics.py, tfidf.py, and improvement.py."""

import unittest

from improvement import PRFBM25
from metrics import (
    average_precision,
    evaluate_rankings,
    ndcg_at_k,
    precision_at_k,
    relevant_set,
)
from ranking import BM25
from tfidf import TFIDF


class TestMetrics(unittest.TestCase):
    def test_relevant_set_excludes_minus_one(self):
        judgments = {1: 1, 2: 3, 3: 4, 4: -1}
        self.assertEqual(relevant_set(judgments), {1, 2, 3})
    def test_precision_at_k(self):
        ranking = [10, 20, 30, 40, 50]
        relevant = {10, 30, 60}
        self.assertAlmostEqual(precision_at_k(ranking, relevant, k=5), 2 / 5)
        self.assertAlmostEqual(precision_at_k(ranking, relevant, k=2), 1 / 2)
        self.assertEqual(precision_at_k(ranking, relevant, k=0), 0.0)

    def test_precision_at_k_accepts_score_tuples(self):
        ranking = [(10, 0.9), (20, 0.5), (30, 0.2)]
        self.assertAlmostEqual(precision_at_k(ranking, {10, 30}, k=3), 2 / 3)

    def test_average_precision(self):
        ranking = [1, 2, 3, 4]
        relevant = {1, 3}
        # rank 1 -> 1/1, rank 3 -> 2/3; mean = (1 + 2/3) / 2 = 5/6
        self.assertAlmostEqual(average_precision(ranking, relevant), 5 / 6)
        self.assertEqual(average_precision(ranking, set()), 0.0)

    def test_ndcg_at_k_perfect_order(self):
        judgments = {1: 1, 2: 3, 3: -1}  # gains: doc 1 -> 4, doc 2 -> 2
        self.assertAlmostEqual(ndcg_at_k([1, 2], judgments, k=10), 1.0)
        self.assertLess(ndcg_at_k([2, 1], judgments, k=10), 1.0)
        self.assertEqual(ndcg_at_k([1, 2], {}, k=10), 0.0)

    def test_evaluate_rankings(self):
        qrels = {
            1: {101: 1, 102: 4, 103: -1},
            2: {201: 2},
        }
        rankings = {
            1: [(101, 2.0), (999, 1.0), (102, 0.5)],
            2: [(201, 1.5)],
        }
        summary = evaluate_rankings(rankings, qrels, k=10)
        self.assertEqual(summary["num_queries"], 2)
        self.assertGreater(summary["P@10"], 0.0)
        self.assertGreater(summary["MAP"], 0.0)
        self.assertGreater(summary["nDCG@10"], 0.0)


class TestTFIDF(unittest.TestCase):
    def setUp(self):
        self.documents = {
            "D1": ["aircraft", "design", "aircraft", "wing"],
            "D2": ["aircraft", "engine", "performance"],
            "D3": ["bridge", "construction", "steel"],
        }
        self.ranker = TFIDF(self.documents)

    def test_relevant_document_ranks_first(self):
        results = self.ranker.search(["aircraft", "design"], top_k=3)
        self.assertEqual([doc_id for doc_id, _ in results], ["D1", "D2", "D3"])
        self.assertGreater(results[0][1], results[1][1])
        self.assertEqual(results[2][1], 0.0)

    def test_unmatched_document_has_zero_score(self):
        self.assertEqual(self.ranker.score(["aircraft"], "D3"), 0.0)

    def test_unknown_document_raises_key_error(self):
        with self.assertRaises(KeyError):
            self.ranker.score(["aircraft"], "MISSING")

    def test_empty_and_zero_top_k(self):
        self.assertEqual(TFIDF({}).search(["aircraft"]), [])
        self.assertEqual(self.ranker.search(["aircraft"], top_k=0), [])



class TestPRFBM25(unittest.TestCase):

    def setUp(self):
        self.documents = {
            "D1": ["wing", "aerodynamics", "lift", "airfoil"],
            "D2": ["lift", "airfoil", "drag"],
            "D3": ["bridge", "concrete", "steel"],
        }

        self.bm25 = BM25(self.documents, k1=1.5, b=0.75)

        self.prf = PRFBM25(
            self.bm25,
            num_feedback_docs=1,
            num_expansion_terms=2,
            alpha=0.5
        )

    def test_expansion_retrieves_related_document(self):
        expanded = self.prf.expand_query(["wing"])

        self.assertTrue(len(expanded) > 0)

        results = self.prf.search(["wing"], top_k=3)
        doc_ids = [doc_id for doc_id, _ in results]

        self.assertEqual(doc_ids, ["D1", "D2", "D3"])
        self.assertGreater(results[0][1], results[1][1])
        self.assertEqual(results[2][1], 0.0)

    def test_invalid_parameters_rejected(self):
        with self.assertRaises(ValueError):
            PRFBM25(self.bm25, num_feedback_docs=-1)

        with self.assertRaises(ValueError):
            PRFBM25(self.bm25, alpha=-0.1)




    
def test_expansion_retrieves_related_document(self):
    # D1 contains "wing" and shares related terms with D2.
    expanded = self.prf.expand_query(["wing"])

    self.assertTrue(len(expanded) > 0)

    results = self.prf.search(["wing"], top_k=3)
    doc_ids = [doc_id for doc_id, _ in results]

    self.assertEqual(doc_ids, ["D1", "D2", "D3"])
    self.assertGreater(results[0][1], results[1][1])
    self.assertEqual(results[2][1], 0.0)


    def test_invalid_parameters_rejected(self):
        with self.assertRaises(ValueError):
            PRFBM25(self.bm25, num_feedback_docs=-1)
        with self.assertRaises(ValueError):
            PRFBM25(self.bm25, alpha=-0.1)


if __name__ == "__main__":
    unittest.main()
