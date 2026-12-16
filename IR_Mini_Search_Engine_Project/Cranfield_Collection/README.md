# The Cranfield collection: the data for the mini search engine project

Information Retrieval, final year Computer Engineering, NAHPI, 2026/2027.
Tangu Achilis Shey Dor.

This folder is the data the project brief sends you to look for. Unzip it,
keep the files together, and read this page before you write any code. It
takes ten minutes and saves you a week of chasing a bug that is not in your
code.

## What is in the folder

| File | What it is |
|---|---|
| `cran.all.1400` | The documents: 1,400 records of aerodynamics abstracts |
| `cran.qry` | The queries: 225 natural-language questions |
| `cranqrel` | The relevance judgments: 1,837 lines of (query, document, code) |
| `cranqrel.readme` | The note that came with the judgments, from Glasgow |
| `english_stopwords.txt` | NLTK's English stop-word list, 198 words, saved so you need no internet |
| `starter.py` | The brief's walkthrough, wired to these files, with P@10, MAP and nDCG@10 |
| `verify_data.py` | Checks your copy and prints the numbers your own reader must match |
| `get_cranfield.py` | Downloads the collection again if you lose it |
| `CHECKSUMS.sha256` | SHA-256 of the data files |
| `requirements.txt` | The Python packages |

## Where it comes from

The Cranfield collection is the first test collection in information
retrieval, built at the College of Aeronautics, Cranfield, by Cyril Cleverdon
and his colleagues in the 1960s (Lecture 1 and Lecture 8). It is small, it is
fully judged, and it is free, which is why the whole field used it for thirty
years and why your project uses it.

These files come from the test collections page of the University of Glasgow:
<https://ir.dcs.gla.ac.uk/resources/test_collections/cran/cran.tar.gz>.
`get_cranfield.py` fetches that archive and checks it. The collection is
distributed for research and teaching; cite it in your report as the Cranfield
1400 collection and say where you got it.

## First thing to do

Open a terminal in this folder and run:

```
python verify_data.py
```

You should see exactly this:

```
files              all present, checksums match
documents          1400
queries            225
judged queries     225
judgments          1837
relevance codes    -1: 225, 1: 128, 2: 387, 3: 734, 4: 363
judgments/query    min 2, max 40, mean 8.2
docs without .W    2 -> [471, 995]
docs without .T    2 -> [471, 995]
query .I numbers   001, 002, 004, ... , 365   (NOT the judgment numbers: those run 1 to 225)
```

Then run the baseline:

```
pip install -r requirements.txt
python starter.py
```

It prints P@10 = 0.2200, MAP = 0.2689 and nDCG@10 = 0.3373 for the `rank_bm25`
library on title plus abstract, with no stop-word removal and no stemming.
Those are your yardstick for milestone M4: your own BM25 on the same fields
should land near them. Use the library to check your code, never to replace
it. Your report states your own numbers.

## The file format

Documents, in `cran.all.1400`:

```
.I 1
.T
experimental investigation of the aerodynamics of a wing in a slipstream
.A
brenckman,m.
.B
j. ae. scs. 25, 1958, 324.
.W
an experimental study of a wing in a propeller slipstream was made in order to
determine the spanwise distribution of the lift increase due to slipstream.
```

`.I` is the document number, `.T` the title, `.A` the authors, `.B` the
bibliographic source and `.W` the abstract. A field runs until the next line
that begins with a dot. Queries, in `cran.qry`, use `.I` and `.W` only.

Judgments, in `cranqrel`, are one per line: query number, document number,
relevance code.

```
1 184 2
1 29 2
2 12 1
```

## Five traps, and what to do about them

**1. The query numbers in `cran.qry` are not the query numbers in `cranqrel`.**
This is the one that wastes a week. In `cran.qry` the `.I` numbers skip:
001, 002, 004, 008, and so on up to 365, for 225 queries. `cranqrel` numbers
the same 225 queries 1 to 225, in file order. Join on the `.I` number and
almost nothing matches: your MAP comes out near zero and your retrieval code
looks broken when only the numbering is wrong. Number the queries yourself as
you read the file, 1 to 225, and use that number against `cranqrel`.
`load_queries()` in `starter.py` shows it.

**2. Small code means more relevant.** Cleverdon's scale, quoted in
`cranqrel.readme`, is: 1 a complete answer to the question, 2 highly relevant,
3 useful, 4 of minimum interest, 5 of no interest (never written in the file).
So the codes run the opposite way to the TREC convention, where a bigger
number is better. For nDCG you must turn a code into a gain, and the gain must
rise as the code falls. `starter.py` uses gain = 4, 3, 2, 1 for codes 1, 2, 3,
4. Get this backwards and nothing crashes: the baseline above scores
nDCG@10 = 0.3373 with the gains the right way round and 0.3100 with
gain = code. A number that is only a little wrong is worse than one that is
obviously wrong, so check the direction on paper for one query before you
trust the column. Some libraries read these codes the other way round too, so
if you compare with one, check its scale first.

**3. The code -1.** 225 lines carry the code -1, exactly one per query. It is
not part of Cleverdon's scale and `cranqrel.readme` does not explain it.
`starter.py` leaves those lines out of the relevant set and gives them gain 0.
You may do the same or argue for something else, but decide once, write the
same rule in every measure, and state it in your report. Changing it changes
every figure in your results table.

**4. Relevance is binary for P@10 and MAP, graded for nDCG@10.** P@10 and MAP
need a set of relevant documents, so you must choose a cut-off: `starter.py`
counts codes 1, 2, 3 and 4 as relevant. nDCG needs the grades themselves. So
do not throw the codes away while reading `cranqrel`: keep
`{query: {document: code}}` and reduce it per measure. A reader that returns
only sets of document numbers cannot produce nDCG, and you will have to write
it twice.

Careful: the walkthrough in the project brief uses `parse_qrels(text,
max_code=3)`, which counts only codes 1, 2 and 3 as relevant. Both cut-offs
are defensible, but they give different numbers for the same ranking. For the
baseline above:

| Relevant codes | P@10 | MAP |
|---|---|---|
| 1, 2, 3, 4 (`starter.py`) | 0.2200 | 0.2689 |
| 1, 2, 3 (the brief's walkthrough) | 0.1840 | 0.2568 |

nDCG@10 does not change (0.3373), because it uses the grades, not the cut-off.
With codes 1 to 3, three queries have no relevant document at all and score 0
on every system. Pick one cut-off, use it everywhere, and compare your numbers
with the matching row.

**5. Documents 471 and 995 are empty.** Both records have a `.T`, `.A`, `.B`
and `.W` line with nothing after them. That is why the brief says 1,398
abstracts while the file is called `cran.all.1400`: 1,400 records, two of them
empty. Both counts are right. Keep the two records, with empty text, so your
document numbers stay aligned with the judgments, and say in your report how
you handled them. Note also that document 995 is judged relevant (code 3) for
query 125, and no system can ever retrieve it on its text: that one query can
never reach perfect average precision. That is a property of the collection,
not a bug in your code.

One more thing you will notice: in many records the abstract repeats the
title. That is how the collection was typed and it is left as it is. Decide
whether you index title and abstract together or as separate fields, and say
which.

## Stop words and stemming

Milestone M1 asks for stop-word removal and Porter stemming, and milestone M5
asks for your results with and without stemming. NLTK's stemmer needs no
download, so `nltk.stem.PorterStemmer` works offline. Its stop-word list
normally does need `nltk.download('stopwords')`, which fails on a weak
connection, so the list is saved here as `english_stopwords.txt`. Read it with:

```python
stop = set(open("english_stopwords.txt", encoding="utf-8").read().split())
```

If you use a different list, put it in your repository and say so in the
report. Two groups with different stop-word lists get different numbers, and
that is fine as long as each group can explain its own.

## What to report

Your results table has one row per configuration and three columns, P@10, MAP
and nDCG@10, averaged over all 225 queries. At the least: tf-idf and BM25,
each with and without stemming, plus your M6 improvement against the better of
the two. State your BM25 parameters (k1 and b), your relevance cut-off, your
rule for the code -1, and what you did with documents 471 and 995. Those four
sentences are what makes your numbers comparable with anyone else's, and marks
in the evaluation criterion depend on them.

## If something is wrong with your copy

Run `python verify_data.py`. If it reports a changed or missing file, run
`python get_cranfield.py` and then verify again. If the download fails, copy
the four data files from a classmate and verify: matching checksums mean the
copy is good. If `verify_data.py` passes but your own counts differ, the
problem is in your reader, not in the data.
