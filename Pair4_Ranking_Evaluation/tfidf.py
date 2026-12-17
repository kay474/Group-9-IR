"""TF-IDF with cosine similarity ranking for UBaSearch."""

from collections import Counter
from math import log10, sqrt


class TFIDF:
    """TF-IDF cosine similarity using the lecturer's specified formula."""

    def __init__(self, documents):
        self.documents = {}
        self.term_frequencies = {}
        self.document_frequency = Counter()

        for doc_id, tokens in documents.items():
            tokens = list(tokens)
            self.documents[doc_id] = tokens

            counts = Counter(tokens)
            self.term_frequencies[doc_id] = counts
            self.document_frequency.update(counts.keys())

        self.N = len(self.documents)

        self.idf = {
            term: log10(self.N / df)
            for term, df in self.document_frequency.items()
        } if self.N else {}

        # Calculate document vector lengths once during initialization.
        self.doc_norms = {}

        for doc_id, counts in self.term_frequencies.items():
            squared_weights = []

            for term, tf in counts.items():
                weight = (1 + log10(tf)) * self.idf[term]
                squared_weights.append(weight ** 2)

            self.doc_norms[doc_id] = sqrt(sum(squared_weights))

    def _query_weights(self, query):
        counts = Counter(query)
        weights = {}

        for term, tf in counts.items():
            if term in self.idf:
                weights[term] = (
                    (1 + log10(tf)) * self.idf[term]
                )

        norm = sqrt(sum(weight ** 2 for weight in weights.values()))
        return weights, norm

    def score(self, query, doc_id):
        if doc_id not in self.documents:
            raise KeyError(f"Unknown document ID: {doc_id}")

        query_weights, query_norm = self._query_weights(query)
        doc_norm = self.doc_norms[doc_id]

        if query_norm == 0 or doc_norm == 0:
            return 0.0

        counts = self.term_frequencies[doc_id]
        dot_product = 0.0

        for term, query_weight in query_weights.items():
            tf = counts.get(term, 0)

            if tf > 0:
                doc_weight = (
                    (1 + log10(tf)) * self.idf[term]
                )
                dot_product += query_weight * doc_weight

        return dot_product / (query_norm * doc_norm)

    def search(self, query, top_k=10):
        if top_k < 0:
            raise ValueError("top_k cannot be negative.")

        if top_k == 0 or self.N == 0:
            return []

        results = []

        # Include every document, even those with a zero score.
        for doc_id in self.documents:
            value = self.score(query, doc_id)
            results.append((doc_id, value))

        results.sort(
            key=lambda pair: (-pair[1], str(pair[0]))
        )

        return results[:top_k] 
