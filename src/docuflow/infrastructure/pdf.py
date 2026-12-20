import pymupdf

from docuflow.domain.exceptions import InvalidPdf, NoTextInDocument


def extract_pages(data: bytes) -> list[str]:
    """Return the text of each page of the PDF.

    Raises InvalidPdf if the PDF is invalid or corrupted.
    """
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except pymupdf.FileDataError as exc:
        raise InvalidPdf("Invalid or corrupted PDF file") from exc

    with doc:
        pages = [
            doc[i].get_text("text").replace("\n", " ").strip() for i in range(doc.page_count)
        ]
        if not any(pages):
            raise NoTextInDocument("PDF file has no text content")
        return pages


def format_pages(pages: list[str]) -> str:
    """ Returns a single string with all pages concatenated, separated by page breaks. """
    return "\n\n".join(f"[page {n}]\n{text}" for n, text in enumerate(pages, start=1))