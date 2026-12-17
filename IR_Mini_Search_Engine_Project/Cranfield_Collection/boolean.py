"""Boolean and exact-phrase retrieval for the UBaSearch project.

The primary index follows Pair 1's format:
    index[term][document_id] = [position, ...]

Document IDs in every posting list are sorted before merge operations.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping


def _sort_key(value):
    """Sort integer-like document IDs numerically; other IDs lexically."""
    try:
        return (0, int(value))
    except (TypeError, ValueError):
        return (1, str(value))


def sorted_ids(values):
    """Return unique document IDs in a stable sorted order."""
    return sorted(set(values), key=_sort_key)


def intersect(left, right):
    """Return the intersection of two sorted posting lists (two-pointer merge)."""
    i = j = 0
    result = []
    while i < len(left) and j < len(right):
        a, b = left[i], right[j]
        if a == b:
            result.append(a)
            i += 1
            j += 1
        elif _sort_key(a) < _sort_key(b):
            i += 1
        else:
            j += 1
    return result


def union(left, right):
    """Return the union of two sorted posting lists without duplicates."""
    i = j = 0
    result = []
    while i < len(left) and j < len(right):
        a, b = left[i], right[j]
        if a == b:
            result.append(a)
            i += 1
            j += 1
        elif _sort_key(a) < _sort_key(b):
            result.append(a)
            i += 1
        else:
            result.append(b)
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def and_not(left, right):
    """Return documents in left but not in right (sorted-list difference)."""
    i = j = 0
    result = []
    while i < len(left):
        if j >= len(right):
            result.extend(left[i:])
            break
        a, b = left[i], right[j]
        if a == b:
            i += 1
            j += 1
        elif _sort_key(a) < _sort_key(b):
            result.append(a)
            i += 1
        else:
            j += 1
    return result


_QUERY_TOKEN = re.compile(r'"([^"]*)"|([A-Za-z0-9]+)|([()])')


def tokenize_query(query):
    """Tokenize words, quoted phrases, operators and parentheses."""
    tokens = []
    cursor = 0

    for match in _QUERY_TOKEN.finditer(query):
        gap = query[cursor:match.start()]
        if gap.strip():
            raise ValueError(f"Unrecognised query text: {gap!r}")

        phrase, word, parenthesis = match.groups()
        if phrase is not None:
            if not phrase.strip():
                raise ValueError("An empty quoted phrase is not allowed.")
            tokens.append(("PHRASE", phrase))
        elif parenthesis:
            tokens.append((parenthesis, parenthesis))
        else:
            operator = word.upper()
            if operator in {"AND", "OR", "NOT"}:
                tokens.append(("OP", operator))
            else:
                tokens.append(("TERM", word))
        cursor = match.end()

    if query[cursor:].strip():
        raise ValueError(f"Unrecognised query text: {query[cursor:]!r}")
    if not tokens:
        raise ValueError("Please enter a search query.")
    return tokens


class _QueryParser:
    """Recursive-descent parser with NOT > AND > OR precedence."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    def _peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def _take(self):
        token = self._peek()
        if token is not None:
            self.position += 1
        return token

    def parse(self):
        tree = self._parse_or()
        if self._peek() is not None:
            kind, value = self._peek()
            if kind == ")":
                raise ValueError("Unmatched closing parenthesis.")
            raise ValueError(f"Unexpected token: {value}")
        return tree

    def _parse_or(self):
        node = self._parse_and()
        while self._peek() == ("OP", "OR"):
            self._take()
            node = ("OR", node, self._parse_and())
        return node

    def _parse_and(self):
        node = self._parse_unary()
        while self._peek() == ("OP", "AND"):
            self._take()
            node = ("AND", node, self._parse_unary())
        return node

    def _parse_unary(self):
        if self._peek() == ("OP", "NOT"):
            self._take()
            return ("NOT", self._parse_unary())
        return self._parse_primary()

    def _parse_primary(self):
        token = self._take()
        if token is None:
            raise ValueError("The query ends before an operand was provided.")

        kind, value = token
        if kind in {"TERM", "PHRASE"}:
            return (kind, value)
        if kind == "(":
            node = self._parse_or()
            if self._take() != (")", ")"):
                raise ValueError("Unmatched opening parenthesis.")
            return node
        if kind == ")":
            raise ValueError("Unexpected closing parenthesis.")
        if kind == "OP":
            raise ValueError(f"Operator {value} is missing an operand.")
        raise ValueError(f"Unexpected query token: {value}")


class BooleanSearcher:
    """Search a positional inverted index using Boolean and phrase queries.

    Args:
        index: term -> {document_id: [positions]} from Pair 1.
        all_doc_ids: IDs of every document; required to evaluate NOT correctly.
        preprocess: Pair 1-compatible function for ordinary query terms.
        phrase_index: Optional positional index that retains stop words. If
            omitted, the main index is also used for phrase queries.
        phrase_preprocess: Optional normalizer corresponding to phrase_index.
    """

    def __init__(
        self,
        index: Mapping,
        all_doc_ids: Iterable,
        preprocess: Callable[[str], Iterable[str]] | None = None,
        phrase_index: Mapping | None = None,
        phrase_preprocess: Callable[[str], Iterable[str]] | None = None,
    ):
        self.index = index
        self.all_doc_ids = sorted_ids(all_doc_ids)
        self.preprocess = preprocess or self._plain_tokens
        self.phrase_index = phrase_index if phrase_index is not None else index
        self.phrase_preprocess = phrase_preprocess or self.preprocess
        self._postings = {
            term: sorted_ids(posting_map.keys())
            for term, posting_map in self.index.items()
        }
        self._phrase_postings = {
            term: sorted_ids(posting_map.keys())
            for term, posting_map in self.phrase_index.items()
        }

    @staticmethod
    def _plain_tokens(text):
        return re.findall(r"[a-z0-9]+", text.lower())

    def _normalise(self, text, phrase=False):
        processor = self.phrase_preprocess if phrase else self.preprocess
        return [str(token).lower() for token in processor(text)]

    def _term_result(self, raw_term):
        terms = self._normalise(raw_term)
        if not terms:
            return []
        if len(terms) != 1:
            raise ValueError(
                f"The query term {raw_term!r} did not produce exactly one indexed token."
            )
        return self._postings.get(terms[0], [])

    def _phrase_result(self, phrase):
        terms = self._normalise(phrase, phrase=True)
        if not terms:
            return []

        # First intersect all term postings to obtain candidate documents.
        candidates = self._phrase_postings.get(terms[0], [])
        for term in terms[1:]:
            candidates = intersect(candidates, self._phrase_postings.get(term, []))
            if not candidates:
                return []

        # A phrase matches only when positions are consecutive and ordered.
        matches = []
        for document_id in candidates:
            first_positions = set(self.phrase_index[terms[0]][document_id])
            for offset, term in enumerate(terms[1:], start=1):
                term_positions = set(self.phrase_index[term][document_id])
                first_positions = {
                    position for position in first_positions
                    if position + offset in term_positions
                }
                if not first_positions:
                    break
            if first_positions:
                matches.append(document_id)
        return matches

    def _evaluate(self, node):
        operator = node[0]

        if operator == "TERM":
            return self._term_result(node[1])
        if operator == "PHRASE":
            return self._phrase_result(node[1])
        if operator == "NOT":
            return and_not(self.all_doc_ids, self._evaluate(node[1]))
        if operator == "OR":
            return union(self._evaluate(node[1]), self._evaluate(node[2]))
        if operator == "AND":
            # Flatten a chain of ANDs and process the rarest terms first.
            operands = []

            def collect(current):
                if current[0] == "AND":
                    collect(current[1])
                    collect(current[2])
                else:
                    operands.append(self._evaluate(current))

            collect(node)
            operands.sort(key=len)
            result = operands[0]
            for posting_list in operands[1:]:
                result = intersect(result, posting_list)
                if not result:
                    break
            return result

        raise ValueError(f"Unsupported query operation: {operator}")

    def search(self, query):
        """Return sorted document IDs that satisfy the query."""
        tree = _QueryParser(tokenize_query(query)).parse()
        return self._evaluate(tree)
