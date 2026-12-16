# Information Retrieval Project --- M1 and M2

## 1. Project Overview

This project implements the first two milestones (M1 and M2) of an
Information Retrieval system using the Cranfield collection.

-   **M1:** Read the Cranfield collection and preprocess document and
    query text.
-   **M2:** Build a positional inverted index, calculate basic index
    statistics, and save and reload the index.

The implementation is written in Python.

## 2. Project Files

The main files used so far are:

  -----------------------------------------------------------------------
  File                                Purpose
  ----------------------------------- -----------------------------------
  `cranfield.py`                      Reads the Cranfield documents,
                                      queries, and relevance judgments.

  `textproc.py`                       Tokenizes text, removes stop words,
                                      and applies Porter stemming.

  `index.py`                          Builds the inverted index,
                                      calculates statistics, and
                                      saves/reloads the index.

  `cran.all.1400`                     Cranfield document collection.

  `cran.qry`                          Cranfield query collection.

  `cranqrel`                          Relevance judgments for the queries
                                      and documents.

  `english_stopwords.txt`             Stop-word list used during
                                      preprocessing.

  `inverted_index.pkl`                Saved positional inverted index
                                      produced by `index.py`.
  -----------------------------------------------------------------------

The data files are currently kept in the same project folder as the
Python files.

## 3. M1 --- Cranfield Data Reading and Text Preprocessing

### 3.1 Reading the collection

The functions in `cranfield.py` load:

-   **1,400 documents** from `cran.all.1400`
-   **225 queries** from `cran.qry`
-   Relevance judgments from `cranqrel`

Each query is assigned a sequential query ID (`qid`) so that it can be
matched with the relevance judgments.

The relevance judgments are stored as a nested dictionary in the form:

``` python
{query_id: {document_id: relevance_grade}}
```

The original document numbering is preserved, including the two empty
document records. This is important because changing or removing records
could cause document IDs to become misaligned with the relevance
judgments.

### 3.2 Text preprocessing

The functions in `textproc.py` prepare text for indexing and searching.
The preprocessing steps are:

1.  **Tokenization:** Convert text to lowercase and extract alphanumeric
    tokens using a regular expression.
2.  **Stop-word removal:** Remove common English words using
    `english_stopwords.txt`, when enabled.
3.  **Stemming:** Apply the NLTK Porter Stemmer to reduce words to their
    stems, when enabled.

The `process()` function supports switches that allow stop-word removal
and stemming to be enabled or disabled independently. The same
preprocessing function can therefore be used with different
configurations.

A cache is used to avoid repeatedly stemming the same word.

### 3.3 M1 verification

The collection was processed to check the number of tokens before and
after stop-word removal.

  Check                                Result
  --------------------------------- ---------
  Documents loaded                      1,400
  Queries loaded                          225
  Tokens before stop-word removal     242,776
  Tokens after stop-word removal      143,833

The first processed query and the beginning of the first processed
document were also checked against the expected output in the project
guide.

## 4. M2 --- Positional Inverted Index

### 4.1 Index structure

The `build_index()` function in `index.py` creates a positional inverted
index.

The index maps each term to the documents in which it occurs, together
with the positions where it appears:

``` python
index[term] = {
    document_id: [position_1, position_2, ...]
}
```

For each document, the title (`T`) and abstract (`W`) are combined
before processing.

Positions are recorded using the token positions in the original
tokenized text, before stop-word removal. Consequently, positions can
contain gaps where stop words were removed.

The implementation also stores each document's processed length in
`doc_len`.

### 4.2 Index statistics

Three configurations were built and compared:

1.  No stop-word removal and no stemming.
2.  Stop-word removal without stemming.
3.  Stop-word removal with Porter stemming.

The following statistics were obtained:

  ---------------------------------------------------------------------------
  Configuration       Vocabulary       Postings         Tokens        Average
                                                                     document
                                                                       length
  --------------- -------------- -------------- -------------- --------------
  No stop words,           7,467        122,680        242,776          173.4
  no stemming                                                  

  Stop words               7,348         92,608        143,833          102.7
  removed, no                                                  
  stemming                                                     

  Stop words               4,706         86,562        143,833          102.7
  removed, Porter                                              
  stemming                                                     
  ---------------------------------------------------------------------------

**Definitions:**

-   **Vocabulary:** Number of unique terms in the index.
-   **Postings:** Total number of term-document entries in the index.
-   **Tokens:** Total number of indexed token occurrences.
-   **Average document length:** Total indexed tokens divided by the
    number of documents.

The results match the expected statistics provided in the project guide.

### 4.3 Saving and reloading the index

The final configuration (stop-word removal and Porter stemming) is saved
to `inverted_index.pkl` using Python's `pickle` module.

The saved data contains:

-   The positional inverted index.
-   Document lengths.
-   Number of documents (`N`).
-   Average document length.

After saving, the index is loaded again from the pickle file. Equality
checks confirm that the reloaded index and document lengths match the
original data.

The verification output was:

``` text
INDEX SAVED SUCCESSFULLY
INDEX LOADED SUCCESSFULLY
Index matches: True
Document lengths match: True
Number of documents: 1400
Average document length: 102.7
```

## 5. How to Run

Run the following commands from the project folder:

``` bash
python cranfield.py
python textproc.py
python index.py
```

Make sure the required Cranfield data files, stop-word file, and Python
dependencies are available in the project folder/environment.

Running `index.py` builds all three configurations, prints their
statistics, and saves then reloads the final positional inverted index.

## 6. Current Progress

  -----------------------------------------------------------------------
  Milestone                           Work completed
  ----------------------------------- -----------------------------------
  M1                                  Cranfield documents, queries, and
                                      relevance judgments loaded and
                                      checked.

  M1                                  Tokenization, stop-word removal,
                                      and Porter stemming implemented and
                                      tested.

  M2                                  Positional inverted index
                                      implemented.

  M2                                  Document lengths and index
                                      statistics calculated.

  M2                                  Final index saved and reloaded
                                      using pickle; equality checks
                                      passed.
  -----------------------------------------------------------------------

**M1 and M2 have been implemented and their main verification checks
have passed.** Further milestones of the Information Retrieval project
have not yet been covered in this README.
