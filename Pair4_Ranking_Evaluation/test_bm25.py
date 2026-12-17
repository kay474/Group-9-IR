
import unittest
from ranking import BM25


class TestBM25(unittest.TestCase):

    def setUp(self):
        self.documents = {
            "D1": ["aircraft", "design", "aircraft", "wing"],
            "D2": ["aircraft", "engine", "performance"],
            "D3": ["bridge", "construction", "steel"],
        }

        self.ranker = BM25(self.documents, k1=1.2, b=0.75)

    def test_relevant_document_ranks_first(self):
        results = self.ranker.search(
            ["aircraft", "design"],
            top_k=3
        )

        self.assertEqual(
            [doc_id for doc_id, _ in results],
            ["D1", "D2", "D3"]
        )

        self.assertGreater(results[0][1], results[1][1])
        self.assertEqual(results[2][1], 0.0)

    def test_unmatched_document_has_zero_score(self):
        score = self.ranker.score(["aircraft"], "D3")
        self.assertEqual(score, 0.0)

    def test_unknown_document_raises_error(self):
        with self.assertRaises(KeyError):
            self.ranker.score(["aircraft"], "MISSING")

    def test_invalid_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            BM25(self.documents, k1=0, b=0.75)

        with self.assertRaises(ValueError):
            BM25(self.documents, k1=1.5, b=1.2)

    def test_empty_collection(self):
        ranker = BM25({})

        self.assertEqual(ranker.search(["anything"]), [])
        self.assertEqual(ranker.avgdl, 0.0)

    def test_top_k_zero(self):
        self.assertEqual(
            self.ranker.search(["aircraft"], top_k=0),
            []
        )


if __name__ == "__main__":
    unittest.main()

