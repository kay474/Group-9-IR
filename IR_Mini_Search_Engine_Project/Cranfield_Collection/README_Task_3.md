# UBaSearch – Milestone 3: Boolean and Phrase Query Operations

**Course:** Information Retrieval  
**Project:** Mini Search Engine Project  
**Institution:** University of Bamenda  
**Academic Year:** 2026/2027

## 1. Overview

Milestone 3 implements Boolean and phrase-based query operations for the UBaSearch mini search engine using the Cranfield Collection.

The implementation builds on the document-processing and inverted-index components developed in Milestones 1 and 2.

It supports:
- Boolean AND queries.
- Boolean OR queries.
- Boolean NOT queries.
- Combined Boolean expressions.
- Parentheses for grouping expressions.
- Quoted phrase queries.
- Query validation and error handling.

## 2. Pair Members

- **Yufonyuy Serge Nyuytifo (UBa23E0312):** Boolean query operations, merging of document postings, and query evaluation.
- **Achucho Noel Mokum (UBa23E0203):** Phrase searching, test cases, and verification against the reference results.

## 3. Project Files

The main implementation files are:

| File | Purpose |
|---|---|
| `boolean.py` | Parses and evaluates Boolean and phrase queries. |
| `app.py` | Provides the command-line search interface. |
| `inverted_index.pkl` | Saved inverted index from the earlier milestone. |
| `cranfield.py` | Reads and loads Cranfield documents. |
| `textproc.py` | Tokenization, stopword processing, and stemming. |
| `english_stopwords.txt` | English stopword list. |

The Pair 3 automated tests are located in the repository's top-level `tests/` directory:
- `tests/test_boolean.py`
- `tests/test_app_integration.py`

## 4. Supported Query Operations

The search engine supports the following query operators:

| Operator | Meaning | Example |
|---|---|---|
| AND | Returns documents containing both terms. | `boundary AND layer` |
| OR | Returns documents containing either term. | `boundary OR layer` |
| NOT | Excludes documents containing a term. | `NOT flow` |
| AND NOT | Combines AND with exclusion. | `boundary AND NOT layer` |
| Parentheses | Groups query expressions. | `boundary OR (layer AND laminar)` |
| Quoted phrase | Searches for terms occurring next to each other in the specified order. | `"boundary layer"` |

Operator precedence is:

1. NOT
2. AND
3. OR

The implementation requires explicit Boolean operators between terms. For example, use `boundary AND layer`, not `boundary layer`.

## 5. Phrase Searching

Phrase searching checks whether query terms occur consecutively and in the correct order.

For example:
- `"boundary layer"` searches for the phrase in that order.
- `"layer boundary"` searches for the reverse order.

These are different queries and may return different results.

A separate phrase-search index is constructed with stopword retention so that phrases containing stopwords can be searched without losing their original positional relationships.

## 6. Running the Search Application

Run the following commands from the repository root.

### Install project dependencies

```bash
pip install -r IR_Mini_Search_Engine_Project/Cranfield_Collection/requirements.txt
```

### Start the application

```bash
python3 IR_Mini_Search_Engine_Project/Cranfield_Collection/app.py
```

Enter a query when prompted.

Example queries:

```text
boundary AND layer
boundary OR layer
boundary AND NOT layer
"boundary layer"
boundary OR (layer AND laminar)
NOT flow
```

The application displays matching document IDs, titles, and text snippets. Enter `exit` or `quit` to close the application.

## 7. Running the Automated Tests

From the repository root, run:

```bash
PYTHONPATH=IR_Mini_Search_Engine_Project/Cranfield_Collection python3 -m unittest discover -s tests -v
```

The tests cover:
- AND, OR, and NOT operations.
- Combined expressions and operator precedence.
- Parentheses and double negation.
- Phrase matching and phrase order.
- Empty, unknown, and malformed queries.
- Integration with the Cranfield document collection.
- Loading and querying the saved inverted index.

The current test suite contains 18 tests.

## 8. Reference Verification: Table G.3

The Boolean and phrase-search implementation is checked against the reference document counts in Table G.3 of the project guide.

The expected counts are:

| Query | Expected documents |
|---|---:|
| `boundary` | 458 |
| `layer` | 397 |
| `boundary AND layer` | 358 |
| `boundary OR layer` | 497 |
| `boundary AND NOT layer` | 100 |
| `heat AND transfer` | 183 |
| `supersonic OR hypersonic` | 408 |
| `NOT flow` | 698 |
| `"boundary layer"` | 352 |
| `"heat transfer"` | 180 |
| `"mach number"` | 300 |
| `"boundary layer" AND NOT laminar` | 173 |

The phrase-search checkpoint for `"heat transfer"` expects the first five document IDs:

```text
[12, 21, 22, 23, 24]
```

These reference checks use the plain, unstemmed test index specified for Table G.3. The application itself uses the project's processed index, so its live query counts are not necessarily identical to the reference counts.

## 9. Implementation Notes and Scope

The implementation uses the existing Cranfield document-processing and indexing components.

Boolean expressions are parsed and evaluated with operator precedence and parentheses support. Phrase queries use positional information to verify consecutive terms in the correct order.

This milestone implements Boolean and phrase retrieval. It does not yet implement the TF-IDF or BM25 ranking required in the later ranking milestone.

## 10. Conclusion

Milestone 3 provides Boolean query processing, phrase searching, and a command-line interface for retrieving documents from the Cranfield Collection.

The implementation is supported by automated unit and integration tests and reference-count verification against Table G.3 of the project guide.
