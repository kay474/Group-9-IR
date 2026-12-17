
"""Pseudo-Relevance Feedback query expansion using TF-IDF centroids and BM25."""

from collections import Counter, defaultdict
from math import log10, sqrt


class PRFBM25:
    """BM25 retrieval improved with Rocchio-style pseudo-relevance feedback."""

    def __init__(
        self,
        bm25,
        num_feedback_docs=10,
        num_expansion_terms=10,
        alpha=0.5
    ):
        if num_feedback_docs < 0:
            raise ValueError("num_feedback_docs cannot be negative.")
        if num_expansion_terms < 0:
            raise ValueError("num_expansion_terms cannot be negative.")
        if alpha < 0:
            raise ValueError("alpha cannot be negative.")

        self.bm25 = bm25
        self.num_feedback_docs = num_feedback_docs
        self.num_expansion_terms = num_expansion_terms
        self.alpha = float(alpha)

        self.idf = {}
        if self.bm25.N:
            for term, df in self.bm25.document_frequency.items():
                self.idf[term] = log10(self.bm25.N / df)

    def _document_vector(self, doc_id):
        """Build a document's TF-IDF vector."""
        counts = self.bm25.term_frequencies[doc_id]
        vector = {}

        for term, tf in counts.items():
            idf = self.idf.get(term, 0.0)
            weight = (1 + log10(tf)) * idf

            if weight != 0:
                vector[term] = weight

        return vector

    def expand_query(self, query):
        """Select expansion terms from the TF-IDF centroid of feedback docs."""
        query_terms = set(query)

        if self.num_feedback_docs == 0 or self.num_expansion_terms == 0:
            return []

        initial_results = self.bm25.search(
            query, top_k=self.num_feedback_docs
        )

        # Zero-score documents are not assumed relevant.
        feedback_docs = [
            doc_id for doc_id, score in initial_results if score > 0
        ]

        if not feedback_docs:
            return []

        centroid = Counter()

        for doc_id in feedback_docs:
            vector = self._document_vector(doc_id)

            for term, weight in vector.items():
                centroid[term] += weight

        # Dividing by the number of documents gives the centroid.
        for term in centroid:
            centroid[term] /= len(feedback_docs)

        candidates = [
            (term, weight)
            for term, weight in centroid.items()
            if term not in query_terms
        ]

        candidates.sort(key=lambda item: (-item[1], item[0]))

        return [
            term
            for term, _ in candidates[:self.num_expansion_terms]
        ]

    def score_weighted(self, term_weights, doc_id):
        """Calculate BM25 score using weighted query terms."""
        if doc_id not in self.bm25.documents:
            raise KeyError(f"Unknown document ID: {doc_id}")

        if self.bm25.avgdl == 0:
            return 0.0

        counts = self.bm25.term_frequencies[doc_id]
        length_ratio = (
            self.bm25.doc_lengths[doc_id] / self.bm25.avgdl
        )

        norm = self.bm25.k1 * (
            1 - self.bm25.b + self.bm25.b * length_ratio
        )

        total = 0.0

        for term, weight in term_weights.items():
            tf = counts.get(term, 0)

            if tf > 0:
                total += weight * self.bm25.calculate_idf(term) * (
                    tf * (self.bm25.k1 + 1) / (tf + norm)
                )

        return total

    def search(self, query, top_k=10):
        """Retrieve documents using expanded-query BM25 scoring."""
        if top_k < 0:
            raise ValueError("top_k cannot be negative.")

        if top_k == 0 or self.bm25.N == 0:
            return []

        query = list(query)
        expansion_terms = self.expand_query(query)

        term_weights = {term: 1.0 for term in set(query)}

        for term in expansion_terms:
            term_weights[term] = self.alpha

        scores = Counter()

        # Use BM25 postings rather than scanning every document for every term.
        for term, weight in term_weights.items():
            idf = self.bm25.calculate_idf(term)

            for doc_id in self.bm25.postings.get(term, []):
                tf = self.bm25.term_frequencies[doc_id][term]

                length_ratio = (
                    self.bm25.doc_lengths[doc_id] / self.bm25.avgdl
                )

                norm = self.bm25.k1 * (
                    1 - self.bm25.b + self.bm25.b * length_ratio
                )

                scores[doc_id] += weight * idf * (
                    tf * (self.bm25.k1 + 1) / (tf + norm)
                )

        results = [
            (doc_id, scores.get(doc_id, 0.0))
            for doc_id in self.bm25.documents
        ]

        results.sort(
            key=lambda pair: (
                -pair[1],
                self.bm25._document_sort_key(pair[0])
            )
        )

        return results[:top_k]

