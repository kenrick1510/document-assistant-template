"""Milestone 2: Search. Pipeline step 5: retrieve.

This file finds the chunks most likely to hold the answer to a question.

`search` is called for every question, by the app and by the tests. Which
kind of search it runs is set by search_mode in settings.toml, so you can
switch between them and compare.

The starter can only search by shared words. In this milestone you build
search by meaning, measure it, then add one improvement and measure again.
"""

from helpers import config
from helpers.shapes import Chunk
from pipeline import store
from pipeline.embed import embed


def search(question: str, k: int, source: str | None = None) -> list[Chunk]:
    """Return the k chunks most likely to answer the question, best first."""
    mode = config.settings.search_mode
    match mode:
        case "shared_words":
            return search_by_shared_words(question, k, source)
        case "meaning":
            return search_by_meaning(question, k, source)
        case "improved":
            return search_improved(question, k, source)
        case _:
            raise ValueError(f"Unknown search_mode in settings.toml: {mode!r}")


def search_by_shared_words(question: str, k: int, source: str | None = None) -> list[Chunk]:
    """The starter search: rank chunks by how many of the question's words they contain.

    It reads every chunk and counts. A chunk that says the same thing in
    different words scores zero.
    """
    question_words = set(question.lower().split())
    scored = []

    for chunk in store.all_chunks():
        if source is not None and chunk.source != source:
            continue

        chunk_words = set(chunk.text.lower().split())
        chunk.score = len(question_words & chunk_words)
        scored.append(chunk)

    scored.sort(key=lambda chunk: chunk.score, reverse=True)
    return scored[:k]



def search_by_meaning(question: str, k: int, source: str | None = None) -> list[Chunk]:
    """Search with embeddings: find the chunks whose meaning is closest to the question's.

    Two steps: turn the question into a vector, then ask the store for the
    nearest chunks. Look in pipeline/embed.py and pipeline/store.py for the
    two functions you need.

    Starter version: not built yet.
    """
    vector = embed([question])[0]
    return store.search_by_meaning(vector, k,source)

def search_improved(question: str, k: int, source: str | None = None) -> list[Chunk]:
    """Your one improvement on search by meaning: hybrid search or a reranker.

    Hybrid search runs a search by meaning and a search by keyword, and
    merges the two lists. A reranker scores the chunks a first search found
    and keeps the best. pipeline/store.py and helpers/models.py have the
    calls for both.

    Whichever you build, return exactly k chunks, best first, each chunk
    only once. Set chunk.score on each one so that a higher score means a
    better match.

    For hybrid search, merge by each chunk's position in the two lists, not
    by its scores. The two searches score on different scales, so their
    scores can't be added or compared.

    For a reranker, first add a line to .env that names the model, like
    RERANK_MODEL=qwen/qwen3-reranker-8b. Not every provider has a reranker.

    Starter version: not built yet.
    """
    candidate_count = 2 * k
    meaning_hits = search_by_meaning(question, candidate_count, source)
    keyword_hits = store.search_by_keyword(question, candidate_count, source)

    chunks_by_id = {}
    scores = {}

    for hits in (meaning_hits, keyword_hits):
        for rank, chunk in enumerate(hits, start=1):
            chunks_by_id[chunk.id] = chunk
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1 / (60 + rank)

    ranked_ids = sorted(scores, key=scores.get, reverse=True)
    results = []
    for chunk_id in ranked_ids[:k]:
        chunk = chunks_by_id[chunk_id]
        chunk.score = scores[chunk_id]
        results.append(chunk)

    return results
