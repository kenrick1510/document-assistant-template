"""Milestone 2: Search. Scoring the search.

This file scores one search: did it find the places where your questions
file says the answer is?

`python run_eval.py` calls retrieval_scores for every question that has
sources, and averages the results into the recall and precision columns
of results.csv.
"""

from helpers.shapes import Chunk, Source


def retrieval_scores(found: list[Chunk], expected: list[Source]) -> tuple[float | None, float | None]:
    """Score one search: return (recall, precision), each between 0 and 1.

    `found` is what search returned. `expected` is where your questions file
    says the answer is. A chunk counts as relevant when it comes from an
    expected file and the expected page is inside the chunk's pages
    (from chunk.first_page to chunk.last_page).

    Recall: of the expected places, what share did the search find?
    Precision: of the chunks the search returned, what share were relevant?

    If the search returned nothing, precision is 0.

    Starter version: returns (None, None), which leaves both columns of the
    results table blank.
    """
    if not expected:
        return None, None
    def matches(chunk: Chunk, source: Source) -> bool:
        last_page = source.last_page or source.first_page
        return (
            chunk.source == source.source
            and chunk.first_page <= last_page
            and source.first_page <= chunk.last_page)
    places_found = sum(
        any(matches(chunk, source) for chunk in found)
        for source in expected
    )
    relevant_chunks = sum(
        any(matches(chunk, source) for source in expected)
        for chunk in found
    )

    recall = places_found / len(expected)
    precision = relevant_chunks / len(found) if found else 0.0
    return recall, precision
