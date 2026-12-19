from datetime import date
from decimal import Decimal

import pytest

from docuflow.domain.anomalies import check_invoice
from docuflow.domain.invoice import InvoiceData, LineItem, Party


def valid_invoice(**overrides) -> InvoiceData:
    data = InvoiceData(
        invoice_number="FV/1/2026",
        issue_date=date(2026, 12, 1),
        due_date=date(2026, 12, 15),
        seller=Party(name="Seller Sp. z o.o.", tax_id="5250000000", address=None),
        buyer=Party(name="Buyer S.A.", tax_id="1130000000", address=None),
        currency="PLN",
        net_amount=Decimal("100.00"),
        vat_amount=Decimal("23.00"),
        gross_amount=Decimal("123.00"),
        line_items=[
            LineItem(
                description="Consulting",
                quantity=Decimal("1"),
                unit_price=Decimal("100.00"),
                net_amount=Decimal("100.00"),
                vat_rate=Decimal("23"),
            )
        ],
    )
    return data.model_copy(update=overrides)


def codes(invoice: InvoiceData) -> list[str]:
    return [a.code for a in check_invoice(invoice)]


def test_valid_invoice_has_no_anomalies():
    assert codes(valid_invoice()) == []


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"gross_amount": Decimal("150.00")}, "totals_mismatch"),
        ({"gross_amount": None}, "missing_total"),
        ({"due_date": date(2026, 11, 1)}, "due_before_issue"),
        ({"net_amount": Decimal("90.00"), "gross_amount": Decimal("113.00")}, "line_items_mismatch"),
        ({"seller": Party(name="X", tax_id=None, address=None)}, "missing_seller_tax_id"),
        (
            {"net_amount": Decimal("-100.00"), "vat_amount": Decimal("-23.00"),
             "gross_amount": Decimal("-123.00"), "line_items": []},
            "negative_amount",
        ),
    ],
)
def test_detects_anomaly(overrides, expected):
    assert expected in codes(valid_invoice(**overrides))


def test_rounding_within_tolerance_is_ok():
    assert codes(valid_invoice(gross_amount=Decimal("123.01"))) == []


def test_unusual_vat_rate():
    item = valid_invoice().line_items[0].model_copy(update={"vat_rate": Decimal("19")})
    assert "unusual_vat_rate" in codes(valid_invoice(line_items=[item]))