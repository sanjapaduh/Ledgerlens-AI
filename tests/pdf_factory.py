import pymupdf


def make_pdf(*pages: str) -> bytes:
    """Create a PDF with the given pages as text."""
    doc = pymupdf.open()
    for page_text in pages:
        page = doc.new_page()
        if page_text:
            page.insert_text((72, 72), page_text)
    data = doc.tobytes()
    doc.close()
    return doc.write()