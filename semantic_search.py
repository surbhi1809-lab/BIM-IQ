"""BIM IQ Phase II semantic retrieval."""

from functools import lru_cache
from sentence_transformers import SentenceTransformer
from search import load, search

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer(MODEL_NAME, device="cpu")

@lru_cache(maxsize=2)
def get_embeddings(texts):
    return get_model().encode(
        list(texts),
        normalize_embeddings=True,
        show_progress_bar=False
    )

def semantic_search(question, clauses, top_k=3):
    if not question.strip() or not clauses:
        return []

    texts = tuple(
        c["clause"] + " " + c["excerpt"]
        for c in clauses
    )

    embeddings = get_embeddings(texts)
    query = get_model().encode(
        [question],
        normalize_embeddings=True
    )[0]

    scores = embeddings @ query
    indices = scores.argsort()[::-1][:top_k]

    return [
        (float(scores[i]), clauses[i])
        for i in indices
    ]

if __name__ == "__main__":
    _, clauses, warnings, pages = load()

    print("BIM IQ PHASE II")
    print("Indexed pages:", len(pages))
    print("Indexed clauses:", len(clauses))

    questions = [
        "What is our standard for tagging doors?",
        "How should door identifiers correspond with the schedule?",
        "How should retained existing doors be tagged during renovation?"
    ]

    for question in questions:
        print("\nQUESTION:", question)

        status, hits, near = search(question, clauses)
        print("KEYWORD STATUS:", status)

        print("SEMANTIC RESULTS:")
        for score, clause in semantic_search(question, clauses):
            print(
                round(score, 3),
                clause["document_id"],
                clause["revision"],
                "Page", clause["page"],
                clause["clause"]
            )

    print("\nSEMANTIC RETRIEVAL TEST COMPLETE")
