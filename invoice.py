from __future__ import annotations

from datetime import datetime
from typing import Any

from database import db
from inventory import ledger


class InvoiceService:
    def create_invoice(
        self,
        customer_id: str,
        items: list[dict[str, Any]],
        shipping: dict[str, Any] | None = None,
        invoice_date: str | None = None,
        mode: str | None = None,
        invoice_discount: float | str | None = None,
    ) -> dict[str, Any]:
        self._validate_inventory(items)
        invoice_id = db.next_int_id("Invoices", "InvoiceID")
        invoice_number = db.next_invoice_number()
        shipping_data = self._shipping_data(shipping)
        invoice_discount = self._to_float(invoice_discount)
        total = self._total(items, shipping_data, invoice_discount)
        invoice_date = invoice_date or datetime.now().strftime("%Y-%m-%d")
        mode = mode or "Sale"

        db.insert(
            "Invoices",
            {
                "InvoiceID": invoice_id,
                "InvoiceNumber": invoice_number,
                "InvoiceDate": invoice_date,
                "Mode": mode,
                "CustomerID": customer_id,
                "Discount": invoice_discount,
                "Total": total,
                "ShippingTrackingNumber": shipping_data["tracking_number"],
                "ShippingDetails": shipping_data["shipping_details"],
                "ShippingCost": shipping_data["shipping_cost"],
                "BillToCustomer": shipping_data["bill_to_customer"],
                "CreatedDate": datetime.now().isoformat(timespec="seconds"),
            },
        )
        self._replace_items(invoice_id, items)
        return self.get_invoice(invoice_id)

    def update_invoice(
        self,
        invoice_id: int,
        customer_id: str,
        items: list[dict[str, Any]],
        shipping: dict[str, Any] | None = None,
        invoice_date: str | None = None,
        mode: str | None = None,
        invoice_discount: float | str | None = None,
    ) -> dict[str, Any]:
        self._validate_inventory(items, invoice_id=invoice_id)
        shipping_data = self._shipping_data(shipping)
        invoice_discount = self._to_float(invoice_discount)
        db.update(
            "Invoices",
            "InvoiceID",
            invoice_id,
            {
                "InvoiceDate": invoice_date or datetime.now().strftime("%Y-%m-%d"),
                "Mode": mode or "Sale",
                "CustomerID": customer_id,
                "Discount": invoice_discount,
                "Total": self._total(items, shipping_data, invoice_discount),
                "ShippingTrackingNumber": shipping_data["tracking_number"],
                "ShippingDetails": shipping_data["shipping_details"],
                "ShippingCost": shipping_data["shipping_cost"],
                "BillToCustomer": shipping_data["bill_to_customer"],
            },
        )
        self._replace_items(invoice_id, items)
        return self.get_invoice(invoice_id)

    def get_invoice(self, invoice_id: int) -> dict[str, Any]:
        invoice = db.find_by_id("Invoices", "InvoiceID", invoice_id)
        if not invoice:
            raise ValueError("Invoice not found")
        items = db.filter_rows("InvoiceItems", InvoiceID=invoice_id)
        items.sort(key=lambda row: int(row.get("LineNumber") or 0))
        return {
            "header": invoice,
            "items": items,
        }

    def list_invoices(self) -> list[dict[str, Any]]:
        rows = db.get_all("Invoices")
        rows.sort(key=lambda row: int(row.get("InvoiceID") or 0), reverse=True)
        return rows

    def _replace_items(self, invoice_id: int, items: list[dict[str, Any]]) -> None:
        db.delete_where("InvoiceItems", InvoiceID=invoice_id)
        ledger_items = []

        for index, item in enumerate(items, start=1):
            quantity = float(item["quantity"])
            sale_price = float(item["sale_price"])
            line_total = round(quantity * sale_price, 2)
            db.insert(
                "InvoiceItems",
                {
                    "ItemID": db.next_int_id("InvoiceItems", "ItemID"),
                    "InvoiceID": invoice_id,
                    "LineNumber": index,
                    "ProductID": item["product_id"],
                    "Quantity": quantity,
                    "SalePrice": sale_price,
                    "Discount": 0,
                    "LineTotal": line_total,
                },
            )
            ledger_items.append(
                {
                    "line_number": index,
                    "product_id": item["product_id"],
                    "quantity": quantity,
                    "sale_price": sale_price,
                }
            )

        ledger.replace_invoice_entries(invoice_id, ledger_items)

    def _validate_inventory(self, items: list[dict[str, Any]], invoice_id: int | None = None) -> None:
        product_totals: dict[str, float] = {}
        for item in items:
            product_id = item["product_id"]
            product_totals[product_id] = product_totals.get(product_id, 0.0) + float(item["quantity"])

        for product_id, requested_total in product_totals.items():
            current_stock = ledger.get_stock(product_id)
            if invoice_id is not None:
                current_stock += self._existing_invoice_quantity(invoice_id, product_id)

            if requested_total > current_stock:
                product = db.find_by_id("Products", "ProductID", product_id) or {}
                product_name = product.get("ProductName", product_id)
                raise ValueError(
                    f"Not enough inventory for {product_name} ({product_id}). "
                    f"Available: {current_stock}, requested: {requested_total}"
                )

    def _existing_invoice_quantity(self, invoice_id: int, product_id: str) -> float:
        total = 0.0
        for row in db.filter_rows("InvoiceItems", InvoiceID=invoice_id):
            if str(row.get("ProductID")) == str(product_id):
                total += float(row.get("Quantity") or 0)
        return total

    def _shipping_data(self, shipping: dict[str, Any] | None) -> dict[str, Any]:
        if not shipping:
            shipping = {}
        tracking = str(shipping.get("tracking_number", "")).strip()
        details = str(shipping.get("shipping_details", "")).strip()
        shipping_cost = self._to_float(shipping.get("shipping_cost"))
        bill_to_customer = str(shipping.get("bill_to_customer", "N")).upper()
        if bill_to_customer not in {"Y", "N"}:
            bill_to_customer = "Y" if str(shipping.get("bill_to_customer", "")).lower() in {"yes", "true", "1"} else "N"
        return {
            "tracking_number": tracking,
            "shipping_details": details,
            "shipping_cost": shipping_cost,
            "bill_to_customer": bill_to_customer,
        }

    def _total(
        self,
        items: list[dict[str, Any]],
        shipping: dict[str, Any] | None = None,
        invoice_discount: float = 0.0,
    ) -> float:
        subtotal = sum(
            float(item["quantity"]) * float(item["sale_price"])
            for item in items
        )
        subtotal = max(0.0, round(subtotal - invoice_discount, 2))
        shipping_data = self._shipping_data(shipping)
        if shipping_data["bill_to_customer"] == "Y":
            subtotal += shipping_data["shipping_cost"]
        return round(subtotal, 2)

    def _to_float(self, value: Any) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0


invoice_service = InvoiceService()
