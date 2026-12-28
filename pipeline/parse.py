"""Milestone 1: Documents. Pipeline step 1: parse.

Parsing means getting usable text out of a file. helpers/reading.py pulls
the plain text out of each page. The two functions here make that text
better.

`python build_index.py` calls them in this order:

    read_page_with_model   only for the pages you list in settings.toml
    clean_pages            once, with all the pages

Each one starts as a simple placeholder. Replace the body of each function
and keep its name, what it takes in and what it returns, so the rest of the
project keeps working. After each change, run `python build_index.py` and
then `python run_eval.py --label "what you changed"`.
"""
import re
import base64
from io import BytesIO

import pypdfium2 as pdfium

from helpers import models
from collections import Counter, defaultdict
from pathlib import Path
from helpers.shapes import Page


def read_page_with_model(pdf_path: Path, page_number: int) -> str:
    """Read one PDF page by showing it to an AI model, and return the text.

    Plain text extraction scrambles tables and forms. A model that can look
    at the page as a picture can write the table out properly.

    This is only called for the pages listed under pages_to_read_with_model
    in settings.toml. That list starts empty.

    What to build:

    - Draw the page as a picture. pypdfium2 and pillow do this; they are in
      requirements.txt and are already installed. page_number is 1 for the
      first page, and pypdfium2 counts from 0.
    - Send the picture to the chat model with models.chat, in the same
      message as your instructions. Ask for all the text on the page as
      Markdown, with every table as a Markdown table: one row per line,
      with | between the cells.
    - A full page is longer than a chat answer. models.chat cuts a reply
      off at max_reply_tokens in settings.toml unless you pass a larger
      limit, like this: models.chat(messages, max_tokens=3000)
    - Return the text of the reply.

    The chat model has to accept pictures; not every model does. If yours
    doesn't, choose one that does: python setup_check.py --switch

    Starter version: not built yet.
    """
    # Open the PDF document
    pdf = pdfium.PdfDocument(str(pdf_path))

    try:
        # Convert from 1-based to 0-based page numbering
        page = pdf[page_number - 1]

        # Render the PDF page as an image
        bitmap = page.render(scale=3)
        image = bitmap.to_pil()

        # Convert the image into Base64
        buffer = BytesIO()
        image.save(buffer, format="PNG")

        encoded_image = base64.b64encode(
            buffer.getvalue()
        ).decode("utf-8")

    finally:
        pdf.close()

    # Prepare the instructions and image
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "Transcribe all text on this PDF page into Markdown. "
                        "Preserve headings, paragraphs, numbers and document order. "
                        "Convert every table into a Markdown table with one row per line "
                        "and vertical bars between cells. "
                        "Double-check every numerical value against the original image. "
                        "For tables containing totals, verify row and column consistency "
                        "and re-examine the image if inconsistencies are found. "
                        "Do not calculate replacement values or invent information. "
                        "Preserve the original values exactly as shown. "
                        "Do not summarize or omit content. "
                        "Ensure every table row has the same number of columns as its header. "
                        "Flatten merged cells and multi-level headers into a single header row. "
                        "Do not create unnecessary columns or external image URLs. "
                        "Return only the extracted Markdown."
                    )
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": (
                            "data:image/png;base64,"
                            + encoded_image
                        )
                    }
                }
            ]
        }
    ]

    # Allow enough tokens to transcribe a full page
    return models.chat(messages, max_tokens=3000)



def clean_pages(pages: list[Page]) -> list[Page]:
    """Tidy up the text of every page before it is cut into chunks.

    Real documents repeat things on every page that are not part of the
    content: a title at the top, a page number at the bottom. Left in,
    they end up in the middle of your chunks. This function gets all the
    pages at once, so it can see what repeats from page to page.

    Return the same pages, in the same order, with their text cleaned.

    What to remove:

    - Lines that repeat at the top or bottom of the pages of one document,
      such as a title or a footer.
    - Page numbers. "Page 2 of 6" and "Page 3 of 6" are the same line with
      a different number.
    - Runs of one-letter lines. Text printed in a circle, such as a seal or
      a logo, comes out one letter per line.

    Keep everything else. A line that appears on only a few pages, in the
    middle of the page, is content.

    Starter version: returns the pages unchanged.
    """
    # Group pages by document
    documents = defaultdict(list)

    for page in pages:
        documents[page.source].append(page)

    repeated_lines = {}

    # Identify repeated headers and footers
    for source, document_pages in documents.items():
        counts = Counter()

        for page in document_pages:
            lines = [line.strip()
                for line in page.text.splitlines()
                if line.strip()
            ]

            # Examine the first and last two lines
            boundary_lines = set(lines[:2] + lines[-2:])
            counts.update(
                line for line in boundary_lines
                if not line.startswith("|")
            )

        repeated_lines[source] = {
            line for line, count in counts.items()
            if len(document_pages) > 1
            and count == len(document_pages)
        }

    cleaned_pages = []

    for page in pages:
        lines = page.text.splitlines()
        cleaned_lines = []

        nonempty = [
            i for i, line in enumerate(lines)
            if line.strip()
        ]

        boundary_indices = set(
            nonempty[:2] + nonempty[-2:]
        )

        i = 0

        while i < len(lines):
            line = lines[i].strip()
            # Remove repeated headers and footers
            if (
                i in boundary_indices
                and line in repeated_lines[page.source]
            ):
                i += 1
                continue

            # Remove page numbers
            if re.fullmatch(
                r"Page\s+\d+(?:\s+of\s+\d+)?",
                line,
                flags=re.IGNORECASE
            ):
                i += 1
                continue

            # Detect consecutive one-letter lines
            if re.fullmatch(r"[A-Za-z]", line):
                j = i

                while (
                    j < len(lines)
                    and re.fullmatch(
                        r"[A-Za-z]", lines[j].strip()
                    )
                ):
                    j += 1

                # Remove runs of five or more letters
                if j - i >= 5:
                    i = j
                    continue

            # Preserve actual document content
            cleaned_lines.append(lines[i])
            i += 1

        cleaned_pages.append(
            Page(
                source=page.source,
                page=page.page,
                text="\n".join(cleaned_lines).strip()
            )
        )

    return cleaned_pages
