
from collections import defaultdict

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def parse_cranfield(text):
    """Split a Cranfield file into individual records."""

    records = []

    
    blocks = re.split(r"^\.I ", text, flags=re.M)[1:]

    for block in blocks:
        lines = block.split("\n")

        
        record = {"id": int(lines[0])}
        field = None

        for line in lines[1:]:

            
            if re.match(r"^\.[TABW]$", line.strip()):
                field = line.strip()[1]
                record[field] = ""

            
            elif field:
                record[field] += line.strip() + " "

        
        for f in "TABW":
            if f in record:
                record[f] = record[f].strip()

        records.append(record)

    return records


def load_documents(path=HERE / "cran.all.1400"):
    """Load all Cranfield documents."""
    text = path.read_text(
        encoding="utf-8",
        errors="replace"
    )
    return parse_cranfield(text)


def load_queries(path=HERE / "cran.qry"):
    """Load queries and assign their judgment IDs."""

    text = path.read_text(
        encoding="utf-8",
        errors="replace"
    )

    queries = parse_cranfield(text)

    
    for qid, query in enumerate(queries, start=1):
        query["qid"] = qid

    return queries



def parse_qrels(path=HERE / "cranqrel"):
    """Read relevance judgments and preserve their relevance grades."""
    qrels = defaultdict(dict)

    for line in path.read_text(encoding="utf-8").strip().split("\n"):
        parts = line.split()

        if len(parts) != 3:
            continue

        qid, doc_id, code = map(int, parts)
        qrels[qid][doc_id] = code

    return qrels





if __name__ == "__main__":
    documents = load_documents()
    queries = load_queries()
    qrels = parse_qrels()

    print("DOCUMENTS:", len(documents))
    print("QUERIES:", len(queries))
    print("JUDGED QUERIES:", len(qrels))
    print("TOTAL JUDGMENTS:", sum(len(v) for v in qrels.values()))

    print("\nFirst judgment group:", list(qrels.items())[0])
