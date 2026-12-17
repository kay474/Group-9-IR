# UBaSearch – Pair 4: Ranking, Evaluation & Improvement

**Members:**
- **Shumanjah Marvellous (`UBa23E0293`)** — Built the **BM25** document ranker from scratch (`ranking.py`, `test_bm25.py`).
- **Fopah Princely (`UBa23E0240`)** — Built the **evaluation metrics** (`metrics.py`), **TF-IDF baseline** (`tfidf.py`), **pseudo-relevance feedback improvement** (`improvement.py`), and **Cranfield benchmark experiments** (`experiments.py`, `test_evaluation.py`).

---

## 1. What This Folder Does

When a user enters a search query into UBaSearch, the search engine must determine which of the 1,400 Cranfield aerospace documents are most relevant.

Pair 4 implements three main components:

- **Ranking (`ranking.py`, `tfidf.py`):** Calculates document relevance scores using BM25 and TF-IDF and orders documents from highest to lowest score.
- **Search improvement (`improvement.py`):** Implements Pseudo-Relevance Feedback (`PRFBM25`). It runs an initial BM25 search, examines the top 10 non-zero-scoring documents, and uses a TF-IDF centroid to identify 10 useful expansion terms. Original query terms have a weight of 1.0, while expansion terms have a weight of 0.5. It then performs a second BM25 search using the expanded query.
- **Evaluation (`metrics.py`, `experiments.py`):** Measures retrieval performance using Precision at 10 (P@10), Mean Average Precision (MAP), and Normalized Discounted Cumulative Gain at 10 (nDCG@10).

## 2. Requirements

1. Python 3.8 or later.
2. NLTK is required to run the full Cranfield benchmark because Pair 1's `textproc.py` uses the NLTK Porter Stemmer.
3. The Cranfield collection must be available. The benchmark requires:
   - `cran.all.1400`
   - `cran.qry`
   - `cranqrel`
   - `cranfield.py`
   - `textproc.py`
   - `english_stopwords.txt`

Install NLTK:

```bash
python -m pip install nltk
```

The individual ranking, evaluation, improvement modules and their unit tests use Python's standard library and do not independently require NLTK.

## 3. How to Run the Code

Open a terminal inside the `Pair4_Ranking_Evaluation` directory.

### Step 1: Run the unit tests

```bash
python3 -m unittest discover -p "test_*.py" -v
```

The verified test suite contains 18 tests:

- 6 tests for BM25.
- 12 tests covering evaluation metrics, TF-IDF and PRF.

Expected final output:

```text
Ran 18 tests

OK
```

### Step 2: Run the Cranfield benchmark

Provide the path to the directory containing the Cranfield collection:

```bash
python3 experiments.py --data-dir path/to/Cranfield_Collection
```

The script can also automatically locate the collection when it is in the expected project directory structure.

The benchmark loads 1,400 documents, 225 queries and their relevance judgments.

In our tested environment (Python 3.12.3), the benchmark completed in approximately 18.27 seconds. Actual runtime may vary depending on the computer.

### Step 3: Understand the experimental procedure

The benchmark has three stages.

**Stage A – Baseline comparison**

TF-IDF and BM25 are evaluated using:
- Stopword removal without stemming.
- Stopword removal with Porter stemming.

All 225 judged queries are used for these baseline comparisons.

**Stage B – BM25 parameter tuning**

Nine combinations of BM25 parameters are tested:

| k1 | b |
|---:|---:|
| 0.5 | 0.25 |
| 0.5 | 0.75 |
| 1.0 | 0.25 |
| 1.0 | 0.75 |
| 1.2 | 0.75 |
| 1.5 | 0.50 |
| 1.5 | 0.75 |
| 2.0 | 0.75 |
| 2.0 | 1.00 |

Odd-numbered queries are used to select the best parameter combination based on MAP.

The selected configuration is:

- k1 = 2.0
- b = 0.75

**Stage C – Final BM25 and PRF evaluation**

The selected BM25 configuration is evaluated on even-numbered queries, which were not used for parameter selection.

PRF-BM25 is evaluated on the same even-numbered queries using:
- Feedback documents (k) = 10.
- Expansion terms (m) = 10.
- Expansion weight (alpha) = 0.5.

This separation helps reduce evaluation bias from selecting parameters and testing them on the same queries.

### Step 4: Understand the evaluation metrics

- **P@10 (Precision at 10):** The proportion of relevant documents among the top 10 retrieved results. Higher is better.
- **MAP (Mean Average Precision):** Measures how effectively relevant documents are retrieved and ranked across queries. Higher is better.
- **nDCG@10:** Measures ranking quality using graded relevance, giving greater importance to highly relevant documents appearing near the top. Higher is better.

### Relevance judgment rules

The Cranfield collection uses the following relevance grades:

| Code | Meaning | nDCG gain |
|---:|---|---:|
| 1 | Complete answer | 4 |
| 2 | Highly relevant | 3 |
| 3 | Useful | 2 |
| 4 | Minimum interest | 1 |
| -1 | Excluded from relevance | 0 |

For P@10 and MAP, relevance codes 1, 2, 3 and 4 count as relevant. Code -1 is excluded.

Queries with no relevant documents receive zero scores. All judged queries are included when calculating the average metrics.

## 4. BM25 Implementation and IDF Handling

The BM25 ranker uses an inverted index and document postings to retrieve matching documents efficiently.

The default parameters are:

- k1 = 1.2
- b = 0.75

The implementation uses the Lucene-style positive inverse document frequency formula:

IDF(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))

Where:
- N is the total number of documents.
- df(t) is the number of documents containing term t.

This formula avoids negative IDF values for common terms. Therefore, no additional negative-IDF correction is required.

Document lengths and term frequencies are calculated when the index is built. Search scores are accumulated using postings rather than scanning every document for every query term. Documents without matching query terms are retained with zero scores.

The ranker returns results ordered by descending score, using numeric document IDs to break ties.

## 5. Verified Cranfield Results

The following results were obtained from the benchmark.

### Baseline comparison – all 225 queries

| Experiment | P@10 | MAP | nDCG@10 |
|---|---:|---:|---:|
| TF-IDF (no stemming) | 0.2044 | 0.2541 | 0.3096 |
| BM25 (no stemming) | 0.2333 | 0.2934 | 0.3600 |
| TF-IDF (with stemming) | 0.2209 | 0.2764 | 0.3369 |
| BM25 (with stemming) | 0.2400 | 0.3174 | 0.3743 |

### Parameter tuning – odd-numbered queries

The best configuration was:

| k1 | b | MAP |
|---:|---:|---:|
| 2.0 | 0.75 | 0.3338 |

### Final comparison – 112 even-numbered queries

| Experiment | P@10 | MAP | nDCG@10 |
|---|---:|---:|---:|
| Tuned BM25 | 0.2393 | 0.3119 | 0.3812 |
| PRF-BM25 | 0.2589 | 0.3228 | 0.3763 |

### PRF query-level comparison

Out of the 112 even-numbered queries:

- 60 queries improved in Average Precision.
- 48 queries worsened.
- 4 queries remained unchanged.

PRF-BM25 improved P@10 from 0.2393 to 0.2589 and MAP from 0.3119 to 0.3228. However, nDCG@10 decreased slightly from 0.3812 to 0.3763.

This shows that query expansion improved some aspects of retrieval performance, but did not improve every evaluation metric.

### Per-query evaluation files

The experiment generates two CSV files:

- `baseline_per_query_ap.csv`
- `prf_per_query_ap.csv`

Each file contains 112 query records and an Average Precision value for each query, plus one header row.

These files allow individual query performance to be examined rather than relying only on average results.

## 6. How Other Pairs Can Integrate Our Code

Pair 1 (Core Development) can pass already-preprocessed document and query token lists into the rankers.

Example:

```python
from ranking import BM25
from tfidf import TFIDF
from improvement import PRFBM25

# Dictionary of document IDs and processed tokens.
doc_tokens = {
    1: ["aircraft", "design", "wing"],
    2: ["engine", "performance", "aircraft"],
}

# Processed query tokens.
query_tokens = ["aircraft", "design"]

# Option 1: TF-IDF
tfidf_ranker = TFIDF(doc_tokens)
tfidf_results = tfidf_ranker.search(query_tokens, top_k=10)

# Option 2: Tuned BM25
bm25_ranker = BM25(doc_tokens, k1=2.0, b=0.75)
bm25_results = bm25_ranker.search(query_tokens, top_k=10)

# Option 3: BM25 with pseudo-relevance feedback
prf_ranker = PRFBM25(
    bm25_ranker,
    num_feedback_docs=10,
    num_expansion_terms=10,
    alpha=0.5,
)
prf_results = prf_ranker.search(query_tokens, top_k=10)
```

Each search method returns a list of `(document_id, score)` pairs ordered from highest score to lowest.

**Important:** Documents and queries must use the same preprocessing configuration, including stopword removal and stemming. Otherwise, their terms may not match correctly.

## 7. Project File Structure

| File | Description |
|---|---|
| `README.md` | Setup, usage and integration instructions |
| `ranking.py` | BM25 implementation, default parameter settings and parameter experiment helper |
| `tfidf.py` | TF-IDF cosine-similarity ranker |
| `metrics.py` | P@10, MAP, nDCG@10 and relevance evaluation functions |
| `improvement.py` | PRF-BM25 query expansion implementation |
| `experiments.py` | Cranfield benchmark, parameter tuning and PRF evaluation |
| `test_bm25.py` | Unit tests for BM25 |
| `test_evaluation.py` | Unit tests for metrics, TF-IDF and PRF |
| `baseline_per_query_ap.csv` | Per-query baseline Average Precision results |
| `prf_per_query_ap.csv` | Per-query PRF Average Precision results |
| `Pair4_UBaSearch_Explanation.docx` | Detailed explanation of Pair 4's implementation and results |

---

**Pair 4 contribution:** Ranking, retrieval evaluation and search improvement for the UBaSearch Information Retrieval project.
