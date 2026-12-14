from docuflow.domain.invoice import InvoiceData, Party


def empty_invoice() -> InvoiceData:
    empty_party = Party(name=None, tax_id=None, address=None)
    return InvoiceData(
        invoice_number=None,
        issue_date=None,
        due_date=None,
        seller=empty_party,
        buyer=empty_party.model_copy(),
        currency=None,
        net_amount=None,
        vat_amount=None,
        gross_amount=None,
        line_items=[],
    )


class StubInvoiceExtractor:
    """Placeholder until the real LLM is wired in (Stage 4, part B)."""

    async def extract(self, text: str) -> InvoiceData:
        return empty_invoice()