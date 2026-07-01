"""
retrieval_utils.py — lightweight retrieval using TF-IDF + cosine similarity.

Why TF-IDF instead of neural embeddings?
- Zero external downloads (no HuggingFace access needed), works fully offline.
- Fast and good enough for small/medium personal knowledge bases.
- Easy to swap later for real embeddings if you get model access.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def retrieve_top_chunks(query: str, chunk_rows: list, top_k: int = 4):
    """
    chunk_rows: list of sqlite3.Row objects (must have a 'content' field), e.g.
                from db.get_all_chunks_for_user(...)
    Returns: list of dicts: {"row": row, "score": float}, sorted by score desc.
    """
    if not chunk_rows:
        return []

    texts = [row["content"] for row in chunk_rows]

    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        tfidf_matrix = vectorizer.fit_transform(texts + [query])
    except ValueError:
        # happens if vocabulary is empty (e.g. all-stopword content)
        return []

    doc_vectors = tfidf_matrix[:-1]
    query_vector = tfidf_matrix[-1]

    scores = cosine_similarity(query_vector, doc_vectors).flatten()

    ranked_idx = scores.argsort()[::-1][:top_k]
    results = [
        {"row": chunk_rows[i], "score": float(scores[i])}
        for i in ranked_idx
        if scores[i] > 0
    ]
    return results
