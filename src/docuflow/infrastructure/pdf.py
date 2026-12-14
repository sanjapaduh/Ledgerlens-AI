import pymupdf

from docuflow.domain.exceptions import InvalidPdf, NoTextInDocument


def extract_pages(data: bytes) -> list[str]:
    """ Returns text of each page in the PDF file as a list of strings. Raises InvalidPdf if the PDF is invalid or corrupted. """
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except pymupdf.DocumentError:
        raise InvalidPdf("Invalid or corrupted PDF file")

    with doc:
        pages = [
            page.get_text("text").replace("\n", " ").strip() for page in doc
            ]
        if not any(pages):
            raise NoTextInDocument("PDF file has no text content")
        return pages


def format_pages(pages: list[str]) -> str:
    """ Returns a single string with all pages concatenated, separated by page breaks. """
    return "\n\n".join(f"[page {n}]\n{text}" for n, text in enumerate(pages, start=1))