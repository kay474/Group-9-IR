# Information Retrieval Project — M3

## 1. Project Overview

This project implements the third milestone (M3) of the UBaSearch
Information Retrieval system: **Boolean and phrase query processing** on
top of the positional inverted index built by Pair 1.

-   **M3:** Support Boolean (`AND`, `OR`, `AND NOT`) and quoted phrase
    (`"..."`) queries, answered directly from the inverted index using
    the postings-merge algorithms of Lecture 2 and the positional-index
    phrase matching of Lecture 3.

The implementation is written in Python and reuses the data-reading,
text-preprocessing, and index modules produced by Pair 1 (M1 and M2).

## 2. Project Files

The main file produced for this milestone is:

| File          | Purpose                                                                            |
| ------------- | ---------------------------------------------------------------------------------- |
| `query.py`    | Boolean merges, query optimisation, positional phrase search, and query evaluation. |

It builds on the modules from Pair 1, which are imported by `query.py`:

| File           | Purpose (provided by Pair 1)                                        |
| -------------- | ------------------------------------------------------------------- |
| `cranfield.py` | Reads the Cranfield documents, queries, and relevance judgments.    |
| `textproc.py`  | Tokenizes text, removes stop words, and applies Porter stemming.    |
| `index.py`     | Builds the positional inverted index (`index[term][doc_id] = positions`). |

All files are kept in the same project folder
(`IR_Mini_Search_Engine_Project/Cranfield_Collection/`).

## 3. M3 — Boolean and Phrase Queries

### 3.1 Postings merges (Lecture 2, p. 28)

Because the postings lists are sorted by document ID, the Boolean
operations are implemented as two-pointer merges that walk two sorted
lists simultaneously, like the merge step of merge sort. Each runs in
linear time, `O(len(p1) + len(p2))`.

-   **`intersect(p1, p2)`** — documents present in both lists (`AND`).
-   **`union(p1, p2)`** — documents present in either list (`OR`).
-   **`and_not(p1, p2)`** — documents in `p1` that are not in `p2`
    (`AND NOT`). A `NOT` on its own is answered as the complement of a
    postings list against the full set of document IDs.

### 3.2 Query optimisation (Lecture 2, p. 29)

For a conjunctive query with several `AND`ed terms, the intersections are
performed **in order of increasing document frequency** (shortest postings
list first). Every intermediate result is then no longer than the shortest
list, so all later merges stay cheap. This is implemented in
`and_terms()`.

### 3.3 Positional phrase search (Lecture 3, p. 41)

A quoted phrase such as `"heat transfer"` is answered from the positional
index in two steps:

1.  Intersect the documents that contain **all** the phrase terms.
2.  Inside each common document, keep it only if some position `p` of the
    first term has every later term at position `p + 1, p + 2, ...`
    (consecutive positions).

The phrase words are passed through the same `textproc.process()`
pipeline, with the same `(stop, stem)` switches the index was built with,
so query words always meet indexed terms.

### 3.4 Boolean query evaluation

`evaluate_boolean_query()` parses a full query string and evaluates it:

-   **Tokenising** the query into terms, operators (`AND`, `OR`, `NOT`),
    parentheses, and quoted phrases.
-   **Implicit `AND`** between adjacent words, so `heat transfer` is
    treated as `heat AND transfer`.
-   **Precedence** `NOT > AND > OR`, with support for parentheses, using
    the shunting-yard algorithm to convert the query to postfix form.
-   **Syntax checking** — unclosed quotes, empty phrases, unmatched
    parentheses, and missing operands raise `QuerySyntaxError`.

The function returns both the matching document IDs and the positive
(negation-free) query terms, so the matches can be ranked in M4.

### 3.5 M3 verification

The implementation was checked against the small worked examples in the
lecture notes and against the exact counts in **Table G.3** of the project
step-by-step guide (plain pipeline: no stop-word removal, no stemming).

**Fixture tests (known answers):**

-   `intersect` of the Brutus/Calpurnia lists from Lecture 2 → `[2, 31]`.
-   The Lecture 2 practical query `new AND road AND NOT bamenda` → `[4]`.
-   The Lecture 3 phrase example `"to be"` → document `4` only.
-   Operator precedence, parentheses, implicit `AND`, a no-match query,
    and five malformed queries (all raising `QuerySyntaxError`).

**Table G.3 counts (plain pipeline):**

| Query                             | Expected | Got |
| --------------------------------- | -------:| --: |
| `boundary`                        |      458 |  458 |
| `layer`                           |      397 |  397 |
| `boundary AND layer`              |      358 |  358 |
| `boundary OR layer`               |      497 |  497 |
| `boundary AND NOT layer`          |      100 |  100 |
| `"heat transfer"`                 |      180 |  180 |
| `heat AND transfer`               |      183 |  183 |
| `supersonic OR hypersonic`        |      408 |  408 |
| `NOT flow`                        |      698 |  698 |
| `"boundary layer"`                |      352 |  352 |
| `"mach number"`                   |      300 |  300 |
| `"boundary layer" AND NOT laminar`|      173 |  173 |

**Phrase checkpoint:** the first five documents for `"heat transfer"` are
`[12, 21, 22, 23, 24]`, matching the guide.

The verification output was:

``` text
Fixture tests passed (merges, phrase, precedence, syntax errors).

Index statistics (plain pipeline, cross-check with Table G.2):
  Vocabulary: 7467 (guide: 7,467)
  Postings: 122680 (guide: 122,680)
  Tokens: 242776 (guide: 242,776)
  Documents: 1400 (guide: 1,400)

TABLE G.3: ALL CHECKS PASSED
'heat transfer' first five docs: [12, 21, 22, 23, 24] -> OK
```

The index statistics also match Table G.2 of the guide, confirming that
the underlying index from Pair 1 is correct and that M3 is building on a
sound foundation.

## 4. How to Run

Run the verification from the project folder
(`IR_Mini_Search_Engine_Project/Cranfield_Collection/`):

``` bash
python query.py
```

This runs the fixture tests, rebuilds the plain-pipeline index from the
Cranfield collection, and prints the Table G.3 checks. Make sure the
Cranfield data files, the stop-word file, and the Pair 1 modules
(`cranfield.py`, `textproc.py`, `index.py`) are present in the same
folder.

## 5. Current Progress

| Milestone | Work completed                                                                    |
| --------- | --------------------------------------------------------------------------------- |
| M3        | `AND`, `OR`, and `AND NOT` implemented as two-pointer postings merges.            |
| M3        | Query optimisation: `AND` terms processed shortest-list-first.                    |
| M3        | Quoted phrase search implemented from the positional index.                       |
| M3        | Boolean evaluation with precedence, parentheses, implicit `AND`, and syntax errors.|
| M3        | All Table G.3 counts and the phrase checkpoint verified on the full collection.   |

**M3 has been implemented and its verification checks have passed.** The
next step is integration with the command-line interface (`main.py`),
which will call `is_structured_query()` and `evaluate_boolean_query()` so
that Boolean and phrase queries can be issued from the terminal.

## 6. Member Contributions

| Member                          | Contribution                                                                 |
| ------------------------------- | ---------------------------------------------------------------------------- |
| Yufonyuy Serge Nyuytifo         | Implemented the Boolean postings merges (`intersect`, `union`, `and_not`), the |
| (`UBa23E0312`)                  | shortest-list-first query optimisation, and the Boolean query evaluator      |
|                                 | (tokenising, precedence, parentheses, syntax errors).                        |
| Achucho Noel Mokum (`UBa23E0203`)| Implemented positional phrase search and prepared the test cases, including  |
|                                 | the Table G.3 counts and the `"heat transfer"` checkpoint.                   |
