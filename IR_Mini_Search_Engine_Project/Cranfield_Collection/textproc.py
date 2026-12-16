

import re
from nltk.stem import PorterStemmer

stemmer = PorterStemmer()
stem_cache = {}


def load_stopwords(path="english_stopwords.txt"):
    with open(path, "r", encoding="utf-8") as file:
        return set(word.strip().lower() for word in file if word.strip())


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def process(text, stop=True, stem=True, stopwords=None):
    tokens = tokenize(text)

    if stop and stopwords is not None:
        tokens = [word for word in tokens if word not in stopwords]

    if stem:
        processed = []
        for word in tokens:
            if word not in stem_cache:
                stem_cache[word] = stemmer.stem(word)
            processed.append(stem_cache[word])
        tokens = processed

    return tokens



from cranfield import load_documents, load_queries

if __name__ == "__main__":
    stopwords = load_stopwords()

    documents = load_documents()
    queries = load_queries()

    total_before = 0
    total_after = 0

    # Process all documents using title + abstract
    for doc in documents:
        text = doc.get("T", "") + " " + doc.get("W", "")

        original_tokens = tokenize(text)
        processed_tokens = process(
            text, stop=True, stem=True, stopwords=stopwords
        )

        total_before += len(original_tokens)
        total_after += len(processed_tokens)

    print("DOCUMENT PROCESSING")
    print("Documents:", len(documents))
    print("Tokens before stop-word removal:", total_before)
    print("Tokens after stop-word removal:", total_after)

    # Process all queries
    print("\nQUERY PROCESSING")
    print("Queries:", len(queries))

    first_query = process(
        queries[0].get("W", ""),
        stop=True,
        stem=True,
        stopwords=stopwords
    )

    print("First query:", " ".join(first_query))

    # Show the first document's processed tokens
    first_doc_text = (
        documents[0].get("T", "") + " " +
        documents[0].get("W", "")
    )

    first_doc = process(
        first_doc_text,
        stop=True,
        stem=True,
        stopwords=stopwords
    )

    print("\nFirst document token prefix:")
    print(" ".join(first_doc[:12]))

