
"""BM25 ranking using an inverted index and document postings."""

from collections import Counter, defaultdict
from math import log


DEFAULT_SETTINGS = [
    (0.5, 0.25),
    (0.5, 0.75),
    (1.0, 0.25),
    (1.0, 0.75),
    (1.2, 0.75),
    (1.5, 0.50),
    (1.5, 0.75),
    (2.0, 0.75),
    (2.0, 1.0),
]


class BM25:
    """BM25 search engine with an inverted index."""

    def __init__(self, documents, k1=1.2, b=0.75):
        if k1 <= 0:
            raise ValueError("k1 must be greater than 0.")

        if not 0 <= b <= 1:
            raise ValueError("b must be between 0 and 1.")

        self.k1 = float(k1)
        self.b = float(b)

        self.documents = {}
        self.doc_lengths = {}
        self.term_frequencies = {}
        self.document_frequency = Counter()
        self.postings = defaultdict(list)

        # Build document statistics and the inverted index.
        for doc_id, tokens in documents.items():
            tokens = list(tokens)

            self.documents[doc_id] = tokens
            self.doc_lengths[doc_id] = len(tokens)

            frequencies = Counter(tokens)
            self.term_frequencies[doc_id] = frequencies

            for term in frequencies:
                self.document_frequency[term] += 1
                self.postings[term].append(doc_id)

        self.N = len(self.documents)

        self.avgdl = (
            sum(self.doc_lengths.values()) / self.N
            if self.N > 0 else 0.0
        )

    def calculate_idf(self, term):
        """Calculate Lucene-style positive inverse document frequency."""
        if self.N == 0:
            return 0.0

        df = self.document_frequency.get(term, 0)

        return log(
            1 + (self.N - df + 0.5) / (df + 0.5)
        )

    def _term_score(self, term, doc_id):
        """Calculate the contribution of one term to one document."""
        tf = self.term_frequencies[doc_id].get(term, 0)

        if tf == 0 or self.avgdl == 0:
            return 0.0

        doc_length = self.doc_lengths[doc_id]

        normalization = self.k1 * (
            1 - self.b + self.b * doc_length / self.avgdl
        )

        return self.calculate_idf(term) * (
            tf * (self.k1 + 1) / (tf + normalization)
        )

    def score(self, query, doc_id):
        """Calculate the BM25 score for a single document."""
        if doc_id not in self.documents:
            raise KeyError(f"Unknown document ID: {doc_id}")

        return sum(
            self._term_score(term, doc_id)
            for term in set(query)
        )

    @staticmethod
    def _document_sort_key(doc_id):
        """Sort numeric IDs numerically and other IDs alphabetically."""
        value = str(doc_id)

        if value.isdigit():
            return (0, int(value))

        return (1, value)

    def search(self, query, top_k=10):
        """Return the highest-ranked documents using postings."""
        if top_k < 0:
            raise ValueError("top_k cannot be negative.")

        if top_k == 0 or self.N == 0:
            return []

        scores = Counter()

        # Accumulate scores using only documents in matching postings.
        for term in set(query):
            for doc_id in self.postings.get(term, []):
                scores[doc_id] += self._term_score(term, doc_id)

        # Include every document, even when its score is zero.
        results = [
            (doc_id, scores.get(doc_id, 0.0))
            for doc_id in self.documents
        ]

        results.sort(
            key=lambda item: (
                -item[1],
                self._document_sort_key(item[0])
            )
        )

        return results[:top_k]


def run_parameter_experiment(
    documents, queries, relevance, parameter_settings=None
):
    """Evaluate BM25 using different k1 and b parameter combinations."""
    if parameter_settings is None:
        parameter_settings = DEFAULT_SETTINGS

    experiments = {}

    for k1, b in parameter_settings:
        ranker = BM25(documents, k1=k1, b=b)

        rankings = {
            query_id: ranker.search(tokens, top_k=10)
            for query_id, tokens in queries.items()
        }

        experiments[(k1, b)] = {
            "rankings": rankings,
            "relevance": relevance,
        }

    return experiments

