from decimal import Decimal

from docuflow.domain.invoice import Anomaly, InvoiceData

TOLERANCE = Decimal("0.02")  # rounding differences of a few grosze are normal
POLISH_VAT_RATES = {Decimal("23"), Decimal("8"), Decimal("5"), Decimal("0")}


def check_invoice(invoice: InvoiceData) -> list[Anomaly]:
    anomalies: list[Anomaly] = []

    def add(code: str, message: str) -> None:
        anomalies.append(Anomaly(code=code, message=message))

    net, vat, gross = invoice.net_amount, invoice.vat_amount, invoice.gross_amount

    if gross is None:
        add("missing_total", "Gross amount not found")
    if invoice.seller.tax_id is None:
        add("missing_seller_tax_id", "Seller tax ID (NIP) not found")

    if net is not None and vat is not None and gross is not None:
        if abs(net + vat - gross) > TOLERANCE:
            add("totals_mismatch", f"net {net} + VAT {vat} != gross {gross}")

    for field, value in (("net", net), ("VAT", vat), ("gross", gross)):
        if value is not None and value < 0:
            add("negative_amount", f"Negative {field} amount: {value} (credit note?)")

    if invoice.issue_date and invoice.due_date and invoice.due_date < invoice.issue_date:
        add("due_before_issue", f"Due date {invoice.due_date} is before issue date {invoice.issue_date}")

    item_nets = [i.net_amount for i in invoice.line_items if i.net_amount is not None]
    if net is not None and item_nets and len(item_nets) == len(invoice.line_items):
        items_total = sum(item_nets, Decimal("0"))
        if abs(items_total - net) > TOLERANCE:
            add("line_items_mismatch", f"Line items sum {items_total} != net {net}")

    for item in invoice.line_items:
        if item.vat_rate is not None and item.vat_rate not in POLISH_VAT_RATES:
            add("unusual_vat_rate", f"Unusual VAT rate {item.vat_rate}% in '{item.description}'")

    return anomalies