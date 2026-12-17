# UBaSearch — Group 9 IR Project

Mini search engine project for Information Retrieval (NAHPI, University of Bamenda, 2026/2027), based on the Cranfield collection.

## Current Branch Scope (Pair 2: Mbuh & Nuru)
This branch contains the Pair 2 data-processing/preprocessing review deliverables:
- Verified Cranfield data-loading and preprocessing baseline (`cranfield.py`, `textproc.py`)
- Positional index baseline from Pair 1 (`index.py`) used for integration sanity checks
- Reproducible Pair 2 verification tests (`tests/test_pair2_data_preprocessing.py`)
- Pair 2 review report (`reports/Pair2_Data_Preprocessing_Review.md`)

## Quick Checks
```bash
python verify_data.py
python tests/test_pair2_data_preprocessing.py
```

## Notes
- Query IDs for evaluation use file order (`qid` 1..225), not raw `cran.qry` `.I` numbers.
- Empty Cranfield records 471 and 995 are preserved for ID alignment.
- Documents and queries must use the same preprocessing pipeline settings.
