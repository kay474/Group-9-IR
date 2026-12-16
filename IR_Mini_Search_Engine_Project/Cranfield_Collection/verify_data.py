"""Check that your copy of the Cranfield collection is complete and intact.

Information Retrieval, Tangu Achilis Shey Dor, NAHPI 2026/2027.

Run this once, before you write any indexing code:

    python verify_data.py

Every number it prints is a number your own reader must reproduce. If one of
them differs, fix your reader before you go on: a wrong document count or a
wrong judgment count quietly ruins every evaluation figure later.
"""

import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ["cran.all.1400", "cran.qry", "cranqrel", "cranqrel.readme"]
EXPECTED = {
    "documents": 1400,
    "queries": 225,
    "judged_queries": 225,
    "judgments": 1837,
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def check_files():
    missing = [name for name in FILES if not (HERE / name).exists()]
    if missing:
        print("MISSING: " + ", ".join(missing))
        print("Download the collection again with:  python get_cranfield.py")
        return False

    sums_file = HERE / "CHECKSUMS.sha256"
    if not sums_file.exists():
        print("note: CHECKSUMS.sha256 is missing, so contents were not checked")
        return True

    expected = {}
    for line in sums_file.read_text(encoding="utf-8").strip().split("\n"):
        digest, name = line.split(maxsplit=1)
        expected[name.lstrip("*").strip()] = digest

    ok = True
    for name in FILES:
        got = sha256(HERE / name)
        want = expected.get(name)
        if want and got != want:
            print(f"CHANGED: {name} does not match the published checksum")
            print(f"         expected {want}")
            print(f"         found    {got}")
            ok = False
    if ok:
        print("files              all present, checksums match")
    return ok


def main():
    if not check_files():
        sys.exit(1)

    sys.path.insert(0, str(HERE))
    from starter import load_documents, load_queries, parse_qrels

    docs = load_documents()
    queries = load_queries()
    qrels = parse_qrels()
    judgments = sum(len(v) for v in qrels.values())

    found = {
        "documents": len(docs),
        "queries": len(queries),
        "judged_queries": len(qrels),
        "judgments": judgments,
    }
    problems = [k for k, v in EXPECTED.items() if found[k] != v]

    print(f"documents          {found['documents']}")
    print(f"queries            {found['queries']}")
    print(f"judged queries     {found['judged_queries']}")
    print(f"judgments          {found['judgments']}")

    codes = Counter(c for v in qrels.values() for c in v.values())
    print("relevance codes    " + ", ".join(
        f"{code}: {codes[code]}" for code in sorted(codes)))

    per_query = [len(v) for v in qrels.values()]
    print(f"judgments/query    min {min(per_query)}, max {max(per_query)}, "
          f"mean {sum(per_query) / len(per_query):.1f}")

    empty_abstract = [d["id"] for d in docs if not d.get("W")]
    no_title = [d["id"] for d in docs if not d.get("T")]
    print(f"docs without .W    {len(empty_abstract)}"
          + (f" -> {empty_abstract}" if empty_abstract else ""))
    print(f"docs without .T    {len(no_title)}"
          + (f" -> {no_title}" if no_title else ""))

    ids = [q["id"] for q in queries]
    print(f"query .I numbers   {ids[0]:03d}, {ids[1]:03d}, {ids[2]:03d}, ... , "
          f"{ids[-1]:03d}   (NOT the judgment numbers: those run 1 to 225)")

    print()
    if problems:
        print("MISMATCH in: " + ", ".join(problems))
        print("Your copy of the data or your reader is wrong. Fix it first.")
        sys.exit(1)
    print("All counts match the published collection. You may start indexing.")


if __name__ == "__main__":
    main()
