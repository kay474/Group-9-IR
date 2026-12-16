
import pickle
from pathlib import Path
from collections import defaultdict

from cranfield import load_documents
from textproc import load_stopwords, tokenize, process


def build_index(documents, stopwords, stop=True, stem=True):
    index = defaultdict(lambda: defaultdict(list))
    doc_len = {}

    for doc in documents:
        doc_id = doc["id"]

        
        text = doc.get("T", "") + " " + doc.get("W", "")

        
        tokens = tokenize(text)

        length = 0

        for position, word in enumerate(tokens):

            
            if stop and word in stopwords:
                continue

            
            term = process(
                word,
                stop=False,
                stem=stem
            )[0]

            
            index[term][doc_id].append(position)

            length += 1

        doc_len[doc_id] = length

    return index, doc_len


def show_statistics(name, index, doc_len):
    vocabulary = len(index)

    postings = sum(
        len(documents) for documents in index.values()
    )

    tokens = sum(doc_len.values())

    N = len(doc_len)

    average_length = tokens / N if N else 0

    print(f"\n{name}")
    print("Vocabulary:", vocabulary)
    print("Postings:", postings)
    print("Tokens:", tokens)
    print("Average document length:", round(average_length, 1))


if __name__ == "__main__":

    
    documents = load_documents()
    stopwords = load_stopwords()

    
    index1, lengths1 = build_index(
        documents, stopwords, stop=False, stem=False
    )

    
    index2, lengths2 = build_index(
        documents, stopwords, stop=True, stem=False
    )

    
    index3, lengths3 = build_index(
        documents, stopwords, stop=True, stem=True
    )

    
    show_statistics("CONFIGURATION 1", index1, lengths1)
    show_statistics("CONFIGURATION 2", index2, lengths2)
    show_statistics("CONFIGURATION 3", index3, lengths3)

    
    normal_index = {
        term: dict(postings)
        for term, postings in index3.items()
    }

    
    index_data = {
        "index": normal_index,
        "doc_len": lengths3,
        "N": len(lengths3),
        "avg_doc_len": sum(lengths3.values()) / len(lengths3)
    }

    
    save_path = Path(__file__).resolve().parent / "inverted_index.pkl"

    with open(save_path, "wb") as file:
        pickle.dump(index_data, file)

    print("\nINDEX SAVED SUCCESSFULLY")


    with open(save_path, "rb") as file:
        loaded_data = pickle.load(file)

    loaded_index = loaded_data["index"]
    loaded_doc_len = loaded_data["doc_len"]

    print("INDEX LOADED SUCCESSFULLY")

    
    print("Index matches:", loaded_index == normal_index)
    print("Document lengths match:", loaded_doc_len == lengths3)

    
    print("Number of documents:", loaded_data["N"])
    print("Average document length:", round(loaded_data["avg_doc_len"], 1))
