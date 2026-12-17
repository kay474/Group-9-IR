
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from app import load_searcher
from boolean import BooleanSearcher


class Pair1IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.searcher, cls.documents = load_searcher()

    def test_loads_complete_corpus(self):
        self.assertEqual(len(self.documents), 1400)

    def test_saved_index_boolean_query(self):
        results = self.searcher.search("boundary AND layer")
        self.assertTrue(results)
        self.assertTrue(all(isinstance(doc_id, int) for doc_id in results))

    def test_saved_index_phrase_query(self):
        results = self.searcher.search('"heat transfer"')
        self.assertEqual(results[:5], [12, 21, 22, 23, 24])

    def test_phrase_index_can_retain_stopwords(self):
        main_index = {
            "state": {1: [0]},
            "art": {1: [2]},
        }
        phrase_index = {
            "state": {1: [0]},
            "of": {1: [1]},
            "art": {1: [2]},
        }
        searcher = BooleanSearcher(
            main_index,
            all_doc_ids=[1, 2],
            preprocess=lambda text: [word for word in text.lower().split() if word != "of"],
            phrase_index=phrase_index,
            phrase_preprocess=lambda text: text.lower().split(),
        )
        self.assertEqual(searcher.search('"state of art"'), [1])


if __name__ == "__main__":
    unittest.main()
