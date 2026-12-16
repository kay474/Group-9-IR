# Pair 2 Review Report — Data Reading & Preprocessing (Mbuh & Nuru)

## Scope
This report covers the Pair 2 responsibility from the Group 8 coordination plan:
- Review and test the existing data-reading and preprocessing components.
- Verify document/query IDs, missing fields, tokenisation, stop-word removal and stemming.
- Report any errors or improvements needed.

Components reviewed:
- `cranfield.py` (Cranfield parsing/loading, qrels parsing)
- `textproc.py` (tokenisation, stop-word removal, Porter stemming)
- `index.py` (index build/save/load sanity check, because it depends on Pair 2 components)

## Data / Reference Sources Used
- `usefull informations/01_Project_Brief.pdf` (project requirements, milestones, deliverables)
- `usefull informations/02_Step_by_Step_Guide.pdf` (expected counts/checks)
- `usefull informations/UBaSearch_Group8_Proposed_Team_Coordination_Message.docx` (Pair 2 assignment)
- `usefull informations/UbaSearch.rar` / Cranfield pack files (`cran.all.1400`, `cran.qry`, `cranqrel`, `cranqrel.readme`, `README.md`, `verify_data.py`, `starter.py`)
- `usefull informations/00_READ_ME_FIRST.txt`

## Verification Performed
Automated checks were added in `tests/test_pair2_data_preprocessing.py` and executed with:

```bash
python tests/test_pair2_data_preprocessing.py
python verify_data.py
```

### 1) Cranfield Data Reading (`cranfield.py`)
| Check | Expected | Result |
|---|---:|---|
| Documents loaded | 1400 | PASS (1400) |
| Queries loaded | 225 | PASS (225) |
| Judged queries | 225 | PASS (225) |
| Total relevance judgments | 1837 | PASS (1837) |
| Document IDs | 1..1400, unique, in order | PASS |
| Empty records preserved | 471, 995 | PASS |
| Query qid mapping | file-order 1..225 (cranqrel numbering) | PASS |
| Raw query `.I` numbers | skip (001,002,004,008,009,...,365) | PASS |
| qrels code distribution | -1:225, 1:128, 2:387, 3:734, 4:363 | PASS |
| Known trap (empty but judged) | query 125 judges doc 995 as code 3 | PASS |
| All qrels doc IDs exist | no unknown IDs | PASS |

### 2) Preprocessing (`textproc.py`)
| Check | Expected | Result |
|---|---:|---|
| Stopword list size | 198 | PASS |
| Tokenisation rule | lowercase `[a-z0-9]+` tokens | PASS |
| Stop-word removal switch | removes stopwords when enabled | PASS |
| Stemming switch | Porter stemming when enabled | PASS |
| Combined pipeline | stop-word removal + stemming | PASS |
| Tokens before stop-word removal (docs, T+W) | 242776 | PASS |
| Tokens after stop-word removal/stemming (docs, T+W) | 143833 | PASS |
| First processed query | `similar law must obey construct aeroelast model heat high speed aircraft` | PASS |
| First processed document prefix (12 tokens) | `experiment investig aerodynam wing slipstream experiment investig aerodynam wing slipstream experiment studi` | PASS |
| Same pipeline for query/doc text | identical processed output for same input/settings | PASS |

### 3) Integration Sanity (Pair 1 dependency)
- `index.py` builds the positional inverted index using `cranfield.load_documents()` and `textproc.load_stopwords()/tokenize()/process()`.
- The implementation stores positions from original tokenization and skips stopwords (position gaps), which is an acceptable, documented choice.
- Saved index includes `index`, `doc_len`, `N`, and `avg_doc_len` for downstream ranking (Pair 4).

## Issues / Risks Found
1. **Path fragility in `textproc.load_stopwords()` (minor):** default path was relative (`english_stopwords.txt`), which fails when running from another working directory. `cranfield.py` already uses `Path(__file__).resolve().parent` for robust defaults.
2. **No automated Pair 2 test script existed:** verification was previously manual/README-based.
3. **Data trap awareness (not a code bug):** query `.I` numbers are not qrel query IDs; empty docs 471/995 must be preserved; relevance code `-1` must be handled consistently by evaluation code.

## Improvements Applied (Pair 2)
- Added `tests/test_pair2_data_preprocessing.py` to make Pair 2 verification repeatable.
- Made `textproc.load_stopwords()` default path robust (same-directory default via `Path(__file__)`) while keeping backward-compatible behavior.
- Added this review report for handoff/integration.

## Recommendations for Other Pairs
- **Pair 1:** keep public interfaces stable (`load_documents`, `load_queries`, `parse_qrels`, `process/tokenize/load_stopwords`, index save format).
- **Pair 3:** use the same `process(..., stop=True, stem=True, stopwords=...)` pipeline for queries and indexed terms; preserve qid handling.
- **Pair 4:** use `doc_len`, `N`, and `avg_doc_len` from the saved index; do not recompute inconsistently. Decide and document BM25 negative-weight handling and relevance-code rule (`-1`, and whether codes 1-4 or 1-3 are counted for binary metrics).
- **All:** run `python verify_data.py` before experiments and keep one command for reproducible runs.

## Conclusion
The existing Pair 1 data-reading and preprocessing components are functionally correct for the Cranfield collection and match the project guide's expected checks. Pair 2 verification is now reproducible via an automated test script, and a minor path-robustness issue in stopword loading was fixed.
