"""Command-line interface for UBaSearch Boolean and phrase retrieval."""
from __future__ import annotations

import pickle
from collections import defaultdict
from pathlib import Path

from cranfield import load_documents
from textproc import load_stopwords, process, tokenize
from boolean import BooleanSearcher

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE


INDEX_FILE = DATA_DIR / "inverted_index.pkl"
STOPWORDS_FILE = DATA_DIR / "english_stopwords.txt"


def build_phrase_index(documents, stem=True):
    """Build a positional phrase index that retains stop words.

    the staters saved main index removes stop words. A separate phrase index is
    needed so quoted exact phrases containing words such as 'of', 'in' or 'the'
    can still be matched at their original token positions.
    """
    phrase_index = defaultdict(lambda: defaultdict(list))

    for document in documents:
        document_id = document["id"]
        text = document.get("T", "") + " " + document.get("W", "")
        processed_tokens = process(text, stop=False, stem=stem)

        # With stop-word removal disabled, token positions stay aligned with
        # Pair 1's original token positions; stemming changes terms, not count.
        for position, term in enumerate(processed_tokens):
            phrase_index[term][document_id].append(position)

    return {
        term: dict(postings)
        for term, postings in phrase_index.items()
    }


def load_searcher():
    """Load given files saved index and construct the phrase index."""
    if not INDEX_FILE.exists():
        raise FileNotFoundError(
            f"{INDEX_FILE.name} was not found. Run index.py first to build it."
        )

    with INDEX_FILE.open("rb") as file:
        saved = pickle.load(file)

    documents = load_documents()
    stopwords = load_stopwords(str(STOPWORDS_FILE))

    # This exactly matches the given files saved index: stop=True, stem=True.
    term_preprocess = lambda text: process(
        text, stop=True, stem=True, stopwords=stopwords
    )

    # Phrase processing retains stop words so original phrase positions remain
    # meaningful; stemming remains consistent with Pair 1's indexed vocabulary.
    phrase_preprocess = lambda text: process(text, stop=False, stem=True)
    phrase_index = build_phrase_index(documents, stem=True)

    searcher = BooleanSearcher(
        index=saved["index"],
        all_doc_ids=saved["doc_len"].keys(),
        preprocess=term_preprocess,
        phrase_index=phrase_index,
        phrase_preprocess=phrase_preprocess,
    )
    return searcher, documents


def make_snippet(document, query, width=240):
    """Create a short excerpt from the document abstract or title."""
    text = document.get("W", "") or document.get("T", "")
    if not text:
        return "[No text available for this document.]"

    query_words = [word.lower() for word in tokenize(query.replace('"', ""))]
    lowered = text.lower()
    positions = [lowered.find(word) for word in query_words]
    positions = [position for position in positions if position >= 0]
    start = max(0, min(positions, default=0) - 65)
    excerpt = text[start:start + width].strip()

    prefix = "..." if start else ""
    suffix = "..." if start + width < len(text) else ""
    return prefix + excerpt + suffix


def run_cli():
    print("=" * 66)
    print("                 UBaSearch — Boolean Search")
    print("       AND | OR | NOT | quoted exact-phrase search")
    print("=" * 66)

    try:
        searcher, documents = load_searcher()
    except (FileNotFoundError, KeyError, pickle.UnpicklingError) as error:
        print(f"Unable to load the search system: {error}")
        return

    documents_by_id = {document["id"]: document for document in documents}
    print(f"Loaded {len(documents_by_id)} documents and the saved positional index.")
    print("Examples:")
    print("  boundary AND layer")
    print("  boundary OR layer")
    print("  boundary AND NOT layer")
    print('  "boundary layer"')
    print("  (boundary OR layer) AND NOT laminar")
    print("Type exit to close the application.\n")

    while True:
        try:
            query = input("UBaSearch> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSearch session closed.")
            break

        if query.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break
        if not query:
            print("Please enter a query.\n")
            continue

        try:
            results = searcher.search(query)
        except ValueError as error:
            print(f"Query error: {error}\n")
            continue

        print(f"\n{len(results)} matching document(s).")
        if not results:
            print("No matching documents found.\n")
            continue

        for rank, document_id in enumerate(results[:10], start=1):
            document = documents_by_id.get(document_id, {})
            title = document.get("T", "") or "[Untitled document]"
            print(f"\n{rank}. Document {document_id}")
            print(f"   Title: {title}")
            print(f"   {make_snippet(document, query)}")

        if len(results) > 10:
            print(f"\nShowing the first 10 of {len(results)} matching documents.")
        print()


def main():
    run_cli()


if __name__ == "__main__":
    main()
