"""
query.py — Boolean (AND, OR, NOT) and positional phrase queries.

Pair 3 (Query Operations):
    Yufonyuy Serge Nyuytifo (UBa23E0312)
    Achucho Noel Mokum (UBa23E0203)

Builds on the index from index.py (Pair 1):

    index[term][doc_id] = [positions]

Implements Lecture 2 (pp. 28-29):
    - INTERSECT / UNION / AND NOT as two-pointer merges on sorted
      postings lists, each O(len(p1) + len(p2))
    - query optimisation: ANDed terms processed in increasing document
      frequency (shortest postings list first)

Implements Lecture 3 (pp. 41-44):
    - phrase queries answered from the positional index: intersect the
      documents of all phrase terms, then keep a document only if the
      terms occur at consecutive positions (p, p+1, p+2, ...)

Boolean queries use the usual precedence NOT > AND > OR, support
parentheses and quoted phrases ("..."), and raise QuerySyntaxError on
malformed input. Query words go through the same textproc.process()
pipeline with the same (stop, stem) switches the index was built with.
"""

import re

from textproc import process, tokenize


class QuerySyntaxError(ValueError):
    """Raised when a Boolean or phrase query has invalid syntax."""


_QUERY_TOKEN_RE = re.compile(r'"[^"]*"|\(|\)|\bAND\b|\bOR\b|\bNOT\b|[^\s()"]+')
_OPERATORS = {"AND", "OR", "NOT"}
_PRECEDENCE = {"OR": 1, "AND": 2, "NOT": 3}


def is_structured_query(query_str):
    """True if the query uses Boolean operators, quotes or parentheses."""
    for token in _QUERY_TOKEN_RE.findall(query_str):
        if token in _OPERATORS or token in {"(", ")"}:
            return True
        if token.startswith('"') and token.endswith('"'):
            return True
    return False


# ---- postings lookup -------------------------------------------------

def postings(index, term):
    """Sorted docIDs containing term; [] if the term is not in the index.

    The merges below only work on sorted lists (Lecture 2, p. 26:
    postings are sorted by docID), so we sort defensively.
    """
    if term not in index:
        return []
    return sorted(index[term])


# ---- Lecture 2: two-pointer merges on sorted postings lists ----------

def intersect(p1, p2):
    """INTERSECT(p1, p2) from Lecture 2 (p. 28): documents in both lists.

    Two pointers walk the sorted lists simultaneously, like the merge
    step of merge sort. O(len(p1) + len(p2)).
    """
    answer = []
    i = j = 0
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            answer.append(p1[i])
            i += 1
            j += 1
        elif p1[i] < p2[j]:
            i += 1
        else:
            j += 1
    return answer


def union(p1, p2):
    """UNION(p1, p2): documents in either list (each counted once). O(x + y)."""
    answer = []
    i = j = 0
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            answer.append(p1[i])
            i += 1
            j += 1
        elif p1[i] < p2[j]:
            answer.append(p1[i])
            i += 1
        else:
            answer.append(p2[j])
            j += 1
    # one list is exhausted; append the remainder of the other
    return answer + p1[i:] + p2[j:]


def and_not(p1, p2):
    """AND_NOT(p1, p2): documents in p1 that are not in p2. O(x + y)."""
    answer = []
    i = j = 0
    while i < len(p1):
        if j < len(p2) and p2[j] < p1[i]:
            j += 1
        elif j < len(p2) and p2[j] == p1[i]:
            i += 1
            j += 1
        else:
            answer.append(p1[i])
            i += 1
    return answer


def and_terms(index, terms):
    """AND of several terms, processing the SHORTEST postings list first.

    Query optimisation from Lecture 2 (p. 29): order the intersections
    by increasing document frequency so every intermediate result stays
    no longer than the shortest list.
    """
    if not terms:
        return []
    lists = [postings(index, term) for term in terms]
    lists.sort(key=len)
    result = lists[0]
    for plist in lists[1:]:
        if not result:
            break
        result = intersect(result, plist)
    return result


# ---- Lecture 3: phrase queries from the positional index -------------

def phrase_search(phrase, index, stop=False, stem=False, stopwords=None):
    """Documents where the words of `phrase` occur at consecutive positions.

    Steps (Lecture 3, p. 41 and the practical, p. 44):
      1. process the phrase with the SAME switches the index was built
         with (otherwise query words never meet indexed terms)
      2. intersect the documents of all phrase terms
      3. inside each common document, keep it only if some position p
         of the first term has term k at position p + k
    """
    terms = process(phrase, stop=stop, stem=stem, stopwords=stopwords)
    if not terms:
        return []

    for term in terms:
        if term not in index:
            return []

    if len(terms) == 1:
        return postings(index, terms[0])

    common_docs = and_terms(index, terms)

    matches = []
    for doc_id in common_docs:
        later = [set(index[term][doc_id]) for term in terms[1:]]
        for start in index[terms[0]][doc_id]:
            if all(start + offset in later[offset - 1]
                   for offset in range(1, len(terms))):
                matches.append(doc_id)
                break
    return matches


# ---- Boolean query evaluation ----------------------------------------

def _tokenize_query(query_str):
    """Split a query into tokens; validate quotes; insert implicit ANDs.

    "heat transfer" (no operator) becomes heat AND transfer, which is
    how Lecture 2 processes multi-word conjunctive queries.
    """
    if query_str.count('"') % 2 != 0:
        raise QuerySyntaxError("Unclosed quotation mark in query.")

    raw_tokens = _QUERY_TOKEN_RE.findall(query_str)
    if not raw_tokens:
        return []

    def is_operand(token):
        return token not in _OPERATORS and token not in {"(", ")"}

    tokens = []
    for token in raw_tokens:
        if token == '""':
            raise QuerySyntaxError("Empty quoted phrase.")
        if tokens:
            previous = tokens[-1]
            if (is_operand(previous) or previous == ")") and (
                is_operand(token) or token in {"(", "NOT"}
            ):
                tokens.append("AND")
        tokens.append(token)
    return tokens


def _to_postfix(tokens):
    """Shunting-yard: infix -> postfix, keeping NOT > AND > OR precedence."""
    output = []
    stack = []

    for token in tokens:
        if token == "(":
            stack.append(token)
        elif token == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            if not stack:
                raise QuerySyntaxError("Unmatched closing parenthesis ')'.")
            stack.pop()
        elif token in _OPERATORS:
            while (
                stack
                and stack[-1] in _OPERATORS
                and (
                    _PRECEDENCE[stack[-1]] > _PRECEDENCE[token]
                    or (_PRECEDENCE[stack[-1]] == _PRECEDENCE[token] and token != "NOT")
                )
            ):
                output.append(stack.pop())
            stack.append(token)
        else:
            output.append(token)

    while stack:
        top = stack.pop()
        if top == "(":
            raise QuerySyntaxError("Unclosed opening parenthesis '('.")
        output.append(top)
    return output


def evaluate_boolean_query(query_str, index, all_docs,
                           stop=False, stem=False, stopwords=None):
    """Evaluate a Boolean / phrase query against the index.

    all_docs: sorted list of every docID in the collection (needed to
              answer NOT as the complement, Lecture 2 p. 24). Use the
              keys of doc_len from index.py so empty documents such as
              471 and 995 are included.

    Returns (matched_doc_ids, positive_terms):
      matched_doc_ids  sorted list of docIDs satisfying the query
      positive_terms   processed non-negated terms, for ranking the
                       Boolean matches in M4
    """
    tokens = _tokenize_query(query_str)
    if not tokens:
        return [], []

    # Collect non-negated terms while the grouping is still visible
    positive_terms = []
    negated = False
    for token in tokens:
        if token == "NOT":
            negated = True
            continue
        if token in {"AND", "OR", "(", ")"}:
            continue
        if not negated:
            text = token[1:-1] if token.startswith('"') else token
            positive_terms.extend(
                process(text, stop=stop, stem=stem, stopwords=stopwords)
            )
        negated = False

    postfix = _to_postfix(tokens)
    stack = []

    for token in postfix:
        if token == "NOT":
            if not stack:
                raise QuerySyntaxError("NOT operator is missing an operand.")
            stack.append(and_not(all_docs, stack.pop()))
        elif token == "AND":
            if len(stack) < 2:
                raise QuerySyntaxError("AND operator requires two operands.")
            right = stack.pop()
            left = stack.pop()
            # intersect is cheaper when the first list is the shorter one
            if len(left) <= len(right):
                stack.append(intersect(left, right))
            else:
                stack.append(intersect(right, left))
        elif token == "OR":
            if len(stack) < 2:
                raise QuerySyntaxError("OR operator requires two operands.")
            right = stack.pop()
            left = stack.pop()
            stack.append(union(left, right))
        elif token.startswith('"') and token.endswith('"'):
            stack.append(phrase_search(token[1:-1], index, stop, stem, stopwords))
        else:
            terms = process(token, stop=stop, stem=stem, stopwords=stopwords)
            if not terms:
                stack.append([])
            elif len(terms) == 1:
                stack.append(postings(index, terms[0]))
            else:
                stack.append(and_terms(index, terms))

    if len(stack) != 1:
        raise QuerySyntaxError("Malformed Boolean expression.")
    return stack[0], positive_terms


# ---- verification ----------------------------------------------------

def _fixture_index():
    """4-document example from the Lecture 2 practical (class exercise)."""
    docs = {
        1: "Bamenda city council approves new market",
        2: "New road links Bamenda and Bambili",
        3: "Bambili students visit city market",
        4: "Council budget for new road approved",
    }
    index = {}
    for doc_id, text in docs.items():
        for position, word in enumerate(tokenize(text)):
            index.setdefault(word, {}).setdefault(doc_id, []).append(position)
    return index


def _run_fixture_tests():
    """Small tests with known answers (guide step 3: turn tables into tests)."""
    index = _fixture_index()
    all_docs = [1, 2, 3, 4]

    # INTERSECT trace from the notes (Brutus/Calpurnia, Lecture 2 p. 28)
    brutus = [1, 2, 4, 11, 31, 45, 173, 174]
    calpurnia = [2, 31, 54, 101]
    assert intersect(brutus, calpurnia) == [2, 31], "intersect trace failed"

    # Worked example from the Lecture 2 practical
    assert postings(index, "new") == [1, 2, 4]
    assert postings(index, "road") == [2, 4]
    assert intersect(postings(index, "new"), postings(index, "road")) == [2, 4]
    assert union(postings(index, "city"), postings(index, "road")) == [1, 2, 3, 4]
    assert and_not(
        intersect(postings(index, "new"), postings(index, "road")),
        postings(index, "bamenda"),
    ) == [4]

    # Same query through the evaluator: new AND road AND NOT bamenda -> [4]
    matched, terms = evaluate_boolean_query(
        "new AND road AND NOT bamenda", index, all_docs
    )
    assert matched == [4], f"Boolean evaluation failed: {matched}"
    assert terms == ["new", "road"], f"positive terms wrong: {terms}"

    # Phrase trace from Lecture 3 (p. 41): only document 4 matches "to be"
    to_be_index = {
        "to": {1: [7, 18, 33, 72, 86, 231], 4: [17, 191, 291, 430, 434], 5: [363, 367]},
        "be": {1: [17, 25], 4: [18, 192, 435], 5: [14, 19, 101]},
    }
    assert phrase_search("to be", to_be_index) == [4], "to-be phrase failed"

    # Precedence and parentheses
    matched, _ = evaluate_boolean_query("bamenda OR city AND market", index, all_docs)
    assert matched == [1, 2, 3], f"precedence failed: {matched}"
    matched, _ = evaluate_boolean_query("(bamenda OR city) AND market", index, all_docs)
    assert matched == [1, 3], f"parentheses failed: {matched}"

    # Implicit AND between adjacent words
    matched, _ = evaluate_boolean_query("bamenda bambili", index, all_docs)
    assert matched == [2], f"implicit AND failed: {matched}"

    # No-match query
    matched, _ = evaluate_boolean_query("quantum AND entanglement", index, all_docs)
    assert matched == [], "no-match query failed"

    # Syntax errors
    for bad in ['"unclosed phrase', "bamenda AND", "NOT", "(bamenda", "bamenda)"]:
        try:
            evaluate_boolean_query(bad, index, all_docs)
        except QuerySyntaxError:
            pass
        else:
            raise AssertionError(f"expected QuerySyntaxError for: {bad}")

    print("Fixture tests passed (merges, phrase, precedence, syntax errors).")


def _run_table_g3(index, all_docs, stopwords):
    """Table G.3 of the step-by-step guide: exact counts, plain pipeline."""
    expected_counts = {
        "boundary": 458,
        "layer": 397,
        "boundary AND layer": 358,
        "boundary OR layer": 497,
        "boundary AND NOT layer": 100,
        '"heat transfer"': 180,
        "heat AND transfer": 183,
        "supersonic OR hypersonic": 408,
        "NOT flow": 698,
        '"boundary layer"': 352,
        '"mach number"': 300,
        '"boundary layer" AND NOT laminar': 173,
    }

    print("\nTABLE G.3 CHECK (plain pipeline: no stop-words, no stemming)")
    print(f"{'query':<36}{'expected':>9}{'got':>8}  status")
    print("-" * 66)

    all_passed = True
    for query, expected in expected_counts.items():
        matched, _ = evaluate_boolean_query(query, index, all_docs)
        status = "OK" if len(matched) == expected else "FAIL"
        if status == "FAIL":
            all_passed = False
        print(f"{query:<36}{expected:>9}{len(matched):>8}  {status}")

    # The guide's checkpoint: first five documents of the phrase query
    matched, _ = evaluate_boolean_query('"heat transfer"', index, all_docs)
    first_five_ok = matched[:5] == [12, 21, 22, 23, 24]
    print(f"\n'heat transfer' first five docs: {matched[:5]} "
          f"(expected [12, 21, 22, 23, 24]) -> "
          f"{'OK' if first_five_ok else 'FAIL'}")
    all_passed = all_passed and first_five_ok

    print("-" * 66)
    print("TABLE G.3:", "ALL CHECKS PASSED" if all_passed else "SOME CHECKS FAILED")
    return all_passed


if __name__ == "__main__":
    from cranfield import load_documents
    from index import build_index
    from textproc import load_stopwords

    _run_fixture_tests()

    documents = load_documents()
    stopwords = load_stopwords()

    # Table G.3 counts are defined on the PLAIN pipeline
    index, doc_len = build_index(documents, stopwords, stop=False, stem=False)
    all_docs = sorted(doc_len)

    vocabulary = len(index)
    total_postings = sum(len(docs) for docs in index.values())
    total_tokens = sum(doc_len.values())
    print("\nIndex statistics (plain pipeline, cross-check with Table G.2):")
    print("  Vocabulary:", vocabulary, "(guide: 7,467)")
    print("  Postings:", total_postings, "(guide: 122,680)")
    print("  Tokens:", total_tokens, "(guide: 242,776)")
    print("  Documents:", len(all_docs), "(guide: 1,400)")

    _run_table_g3(index, all_docs, stopwords)
