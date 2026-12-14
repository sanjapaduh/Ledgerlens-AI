from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class Party(BaseModel):
    name: str | None
    tax_id: str | None = Field(description="VAT number, e.g. Polish NIP")
    address: str | None


class LineItem(BaseModel):
    description: str
    quantity: Decimal | None
    unit_price: Decimal | None
    net_amount: Decimal | None
    vat_rate: Decimal | None = Field(description="Percent, e.g. 23 for 23%")


class InvoiceData(BaseModel):
    invoice_number: str | None
    issue_date: date | None
    due_date: date | None
    seller: Party
    buyer: Party
    currency: str | None = Field(description="ISO 4217 code, e.g. PLN, EUR")
    net_amount: Decimal | None
    vat_amount: Decimal | None
    gross_amount: Decimal | None
    line_items: list[LineItem]


class Anomaly(BaseModel):
    code: str
    message: str