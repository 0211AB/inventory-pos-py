from __future__ import annotations

from datetime import datetime
from typing import Any

from database import db


class LedgerService:
    def upsert_product_entry(
        self,
        product_id: str,
        quantity: float,
        cost_price: float,
    ) -> None:
        self._upsert_entry(
            source_type="PRODUCT",
            source_id=product_id,
            product_id=product_id,
            quantity_in=quantity,
            quantity_out=0,
            cost_price=cost_price,
            sale_price=0,
            remarks="Product quantity and cost price",
        )

    def replace_invoice_entries(
        self,
        invoice_id: int,
        items: list[dict[str, Any]],
    ) -> None:
        current_source_ids = []
        for item in items:
            source_id = self.invoice_source_id(invoice_id, item["line_number"])
            current_source_ids.append(source_id)
            self._upsert_entry(
                source_type="INVOICE",
                source_id=source_id,
                product_id=item["product_id"],
                quantity_in=0,
                quantity_out=item["quantity"],
                cost_price=0,
                sale_price=item["sale_price"],
                remarks=f"Invoice {invoice_id} line {item['line_number']}",
            )

        for row in db.get_all("ProductLedger"):
            if str(row.get("SourceType")) != "INVOICE":
                continue
            source_id = str(row.get("SourceID"))
            if source_id.startswith(f"{invoice_id}-") and source_id not in current_source_ids:
                db.delete_where("ProductLedger", LedgerID=row["LedgerID"])

    def invoice_source_id(self, invoice_id: int, line_number: int) -> str:
        return f"{invoice_id}-{line_number}"

    def get_ledger(self, product_id: str | None = None) -> list[dict[str, Any]]:
        rows = db.get_all("ProductLedger")
        if product_id:
            rows = [row for row in rows if str(row["ProductID"]) == str(product_id)]
        return rows

    def get_stock(self, product_id: str) -> float:
        total_in = 0.0
        total_out = 0.0
        for row in self.get_ledger(product_id):
            total_in += self._float(row.get("QuantityIn"))
            total_out += self._float(row.get("QuantityOut"))
        return total_in - total_out

    def get_stock_rows(self) -> list[dict[str, Any]]:
        vendors = {row["VendorID"]: row["VendorName"] for row in db.get_all("Vendors")}
        rows = []
        for product in db.get_all("Products"):
            rows.append(
                {
                    "ProductID": product["ProductID"],
                    "ProductName": product["ProductName"],
                    "VendorName": vendors.get(product["VendorID"], ""),
                    "Stock": self.get_stock(product["ProductID"]),
                    "Active": product.get("Active", "Y"),
                }
            )
        return rows

    def _upsert_entry(
        self,
        source_type: str,
        source_id: Any,
        product_id: str,
        quantity_in: float,
        quantity_out: float,
        cost_price: float,
        sale_price: float,
        remarks: str,
    ) -> None:
        existing = None
        for row in db.get_all("ProductLedger"):
            if (
                str(row.get("SourceType")) == str(source_type)
                and str(row.get("SourceID")) == str(source_id)
            ):
                existing = row
                break

        data = {
            "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "SourceType": source_type,
            "SourceID": source_id,
            "ProductID": product_id,
            "QuantityIn": float(quantity_in),
            "QuantityOut": float(quantity_out),
            "CostPrice": float(cost_price),
            "SalePrice": float(sale_price),
            "Remarks": remarks,
        }

        if existing:
            db.update("ProductLedger", "LedgerID", existing["LedgerID"], data)
            return

        data["LedgerID"] = db.next_int_id("ProductLedger", "LedgerID")
        db.insert("ProductLedger", data)

    def _float(self, value: Any) -> float:
        try:
            return float(value or 0)
        except ValueError:
            return 0.0


ledger = LedgerService()
