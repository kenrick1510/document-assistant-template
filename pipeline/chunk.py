"""Milestone 1: Documents. Pipeline step 2: chunk.

This file cuts the pages of your documents into chunks: pieces small
enough to search and to give to the model.

`python build_index.py` calls chunk_pages once, with all the pages, after
they have been cleaned in pipeline/parse.py.

chunk_pages starts as a simple placeholder. Replace its body and keep its
name, what it takes in and what it returns, so the rest of the project
keeps working. After each change, run `python build_index.py` and then
`python run_eval.py --label "what you changed"`.
"""
import re
from pathlib import Path
from helpers import config
from helpers.shapes import Chunk, Page


def chunk_pages(pages: list[Page]) -> list[Chunk]:
    """Cut the pages into chunks.

    Each chunk records the file and the pages it came from, so an answer can
    say where it was found. A chunk that begins on one page and ends on the
    next has a first_page and a last_page that differ.

    Every chunk needs an id of its own.

    What to build:

    - Cut at the end of a paragraph or a sentence, never in the middle of
      one. A blank line marks the end of a paragraph.
    - chunk_size in settings.toml is the number of characters to aim for,
      not a hard limit. A chunk can be a little longer so that a paragraph
      stays whole.
    - Keep a table in one chunk, even when it continues on the next page.
      That chunk's last_page is then the later page. A table here means
      lines that start with |, which is how a table is written in Markdown.
      Pages read with read_page_with_model in pipeline/parse.py have them.
      Plain text extraction does not mark where a table is.

    Starter version: cuts each page every chunk_size characters, at that
    exact character, even in the middle of a word. It cuts through the
    middle of sentences and tables.
    """
    size = config.settings.chunk_size
    chunks = []
    current_parts = []
    current_source = None
    first_page = None
    last_page = None
    in_table = False
    def flush_chunk():
        nonlocal current_parts, first_page, last_page
        if current_parts:
            name = Path(current_source).stem
            chunks.append(Chunk(
                id=f"{name}-p{first_page}-c{len(chunks)}",
                source=current_source,
                first_page=first_page,
                last_page=last_page,
                text="\n\n".join(current_parts)
            ))
        current_parts = []
        first_page = None
        last_page = None
    def add_part(text, page_number):
        nonlocal first_page, last_page
        if first_page is None:
            first_page = page_number
        last_page = page_number
        current_parts.append(text)
    for page in pages:
        # Never combine different documents
        if page.source != current_source:
            flush_chunk()
            current_source = page.source
            in_table = False
        elif last_page is not None and page.page > last_page + 1:
            flush_chunk()
            in_table = False
        # Identify paragraphs and Markdown tables
        blocks = []
        lines = []
        block_is_table = None
        for line in page.text.splitlines():
            line = line.strip()
            if not line:
                if lines:
                    blocks.append((
                        "\n".join(lines), block_is_table
                    ))
                    lines = []
                block_is_table = None
                continue
            is_table = line.startswith("|")
            if lines and is_table != block_is_table:
                blocks.append((
                    "\n".join(lines), block_is_table
                ))
                lines = []
            block_is_table = is_table
            lines.append(line)
        if lines:
            blocks.append((
                "\n".join(lines), block_is_table
            ))
        for block, is_table in blocks:
            # Preserve tables across pages
            if is_table:
                if not in_table:
                    flush_chunk()
                add_part(block, page.page)
                in_table = True
                continue
            # Finish the table before normal text
            if in_table:
                flush_chunk()
                in_table = False
            # Split long paragraphs into sentences
            if len(block) > size:
                parts = re.split(
                    r"(?<=[.!?])\s+", block
                )
            else:
                parts = [block]
            for part in parts:
                part = part.strip()
                if not part:
                    continue
                combined = "\n\n".join(
                    current_parts + [part]
                )
                # Split at natural boundaries
                if current_parts and len(combined) > size:
                    flush_chunk()
                add_part(part, page.page)
    # Save the final chunk
    flush_chunk()
    return chunks
