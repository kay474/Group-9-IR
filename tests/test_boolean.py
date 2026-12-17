
import sys
import unittest
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from boolean import BooleanSearcher, and_not, intersect, union
from cranfield import load_documents
from textproc import tokenize


EXPECTED_COUNTS = {
    "boundary": 458,
    "layer": 397,
    "boundary AND layer": 358,
    "boundary OR layer": 497,
    "boundary AND NOT layer": 100,
    "heat AND transfer": 183,
    "supersonic OR hypersonic": 408,
    "NOT flow": 698,
    '"boundary layer"': 352,
    '"heat transfer"': 180,
    '"mach number"': 300,
    '"boundary layer" AND NOT laminar': 173,
}


def build_plain_index(documents):
    """Build the no-stopword/no-stemming index required by Table G.3."""
    index = defaultdict(lambda: defaultdict(list))
    for document in documents:
        text = document.get("T", "") + " " + document.get("W", "")
        for position, term in enumerate(tokenize(text)):
            index[term][document["id"]].append(position)
    return {term: dict(postings) for term, postings in index.items()}


class PostingMergeTests(unittest.TestCase):
    def test_intersection(self):
        self.assertEqual(intersect([1, 2, 4, 7], [2, 3, 4, 8]), [2, 4])

    def test_union(self):
        self.assertEqual(union([1, 2, 4], [2, 3, 5]), [1, 2, 3, 4, 5])

    def test_and_not(self):
        self.assertEqual(and_not([1, 2, 3, 4], [2, 4]), [1, 3])


class OfficialCranfieldTableG3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        documents = load_documents()
        index = build_plain_index(documents)
        cls.searcher = BooleanSearcher(index, [doc["id"] for doc in documents])

    def test_all_twelve_official_counts(self):
        for query, expected_count in EXPECTED_COUNTS.items():
            with self.subTest(query=query):
                self.assertEqual(len(self.searcher.search(query)), expected_count)

    def test_first_five_heat_transfer_phrase_results(self):
        self.assertEqual(
            self.searcher.search('"heat transfer"')[:5],
            [12, 21, 22, 23, 24],
        )

    def test_phrase_is_subset_of_and(self):
        phrase = set(self.searcher.search('"boundary layer"'))
        both_terms = set(self.searcher.search("boundary AND layer"))
        self.assertLessEqual(phrase, both_terms)

    def test_phrase_order_matters(self):
        self.assertEqual(self.searcher.search('"layer boundary"'), [])


class QuerySyntaxTests(unittest.TestCase):
    def setUp(self):
        index = {
            "alpha": {1: [0], 2: [0], 3: [0]},
            "beta": {1: [1], 4: [0]},
            "gamma": {2: [1], 3: [2]},
        }
        self.searcher = BooleanSearcher(index, [1, 2, 3, 4, 5])

    def test_not(self):
        self.assertEqual(self.searcher.search("NOT beta"), [2, 3, 5])

    def test_precedence_not_and_or(self):
        self.assertEqual(self.searcher.search("alpha OR beta AND NOT gamma"), [1, 2, 3, 4])

    def test_parentheses(self):
        self.assertEqual(self.searcher.search("(alpha OR beta) AND NOT gamma"), [1, 4])

    def test_double_not(self):
        self.assertEqual(self.searcher.search("NOT NOT alpha"), [1, 2, 3])

    def test_unknown_term(self):
        self.assertEqual(self.searcher.search("unknown"), [])

    def test_empty_query(self):
        with self.assertRaises(ValueError):
            self.searcher.search("")

    def test_malformed_queries(self):
        for query in ("AND alpha", "alpha OR", "alpha beta", "(alpha", "alpha)"):
            with self.subTest(query=query), self.assertRaises(ValueError):
                self.searcher.search(query)


if __name__ == "__main__":
    unittest.main()
