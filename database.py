from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook


if getattr(sys, "frozen", False):
    APP_ROOT = Path(sys.executable).resolve().parent
else:
    APP_ROOT = Path(__file__).resolve().parent

DATA_FILE = Path(os.getenv("INVOICE_DATA_FILE", APP_ROOT / "data.xlsx"))
SQLITE_FILE = DATA_FILE.with_suffix(".sqlite3")


SCHEMA = {
    "Customers": [
        "CustomerID",
        "CustomerName",
        "Phone",
        "Address",
        "Active",
        "CreatedDate",
    ],
    "Vendors": [
        "VendorID",
        "VendorName",
        "Phone",
        "Active",
        "CreatedDate",
    ],
    "Products": [
        "ProductID",
        "ProductName",
        "Description",
        "VendorID",
        "PurchaseDate",
        "PurchaseMode",
        "Quantity",
        "CostPrice",
        "Active",
        "CreatedDate",
    ],
    "Invoices": [
        "InvoiceID",
        "InvoiceNumber",
        "InvoiceDate",
        "Mode",
        "CustomerID",
        "Discount",
        "Total",
        "ShippingTrackingNumber",
        "ShippingDetails",
        "ShippingCost",
        "BillToCustomer",
        "CreatedDate",
    ],
    "InvoiceItems": [
        "ItemID",
        "InvoiceID",
        "LineNumber",
        "ProductID",
        "Quantity",
        "SalePrice",
        "Discount",
        "LineTotal",
    ],
    "ProductLedger": [
        "LedgerID",
        "Date",
        "SourceType",
        "SourceID",
        "ProductID",
        "QuantityIn",
        "QuantityOut",
        "CostPrice",
        "SalePrice",
        "Remarks",
    ],
    "Settings": [
        "Setting",
        "Value",
    ],
}


class ExcelDB:
    def __init__(self, file_path: str = DATA_FILE):
        self.file_path = Path(file_path)
        self.sqlite_file = self.file_path.with_suffix(".sqlite3")
        self.initialize()

    def initialize(self) -> None:
        self._ensure_excel_schema()
        self._ensure_sqlite_schema()
        if self._sqlite_is_empty():
            self._sync_sqlite_from_excel()

    def _ensure_excel_schema(self) -> None:
        if not self.file_path.exists():
            wb = Workbook()
            wb.remove(wb.active)
            for sheet_name, columns in SCHEMA.items():
                ws = wb.create_sheet(sheet_name)
                ws.append(columns)
            wb["Settings"].append(["NextInvoiceNumber", 1])
            self._safe_save_workbook(wb)
            return

        wb = load_workbook(self.file_path)
        changed = False
        legacy_invoice_rows = []

        for sheet_name, columns in SCHEMA.items():
            if sheet_name not in wb.sheetnames:
                ws = wb.create_sheet(sheet_name)
                ws.append(columns)
                changed = True
                continue

            ws = wb[sheet_name]
            old_headers = [cell.value for cell in ws[1]]
            if old_headers == columns:
                continue

            existing_rows = []
            for row in ws.iter_rows(min_row=2, values_only=True):
                if any(value is not None for value in row):
                    existing_rows.append(dict(zip(old_headers, row)))

            if sheet_name == "Invoices" and "ProductID" in old_headers:
                legacy_invoice_rows = existing_rows

            ws.delete_rows(1, ws.max_row)
            ws.append(columns)
            for old_row in existing_rows:
                ws.append([old_row.get(column, "") for column in columns])
            changed = True

        if self._migrate_legacy_invoice_items(wb, legacy_invoice_rows):
            changed = True

        if self._migrate_legacy_invoice_ledger(wb):
            changed = True

        if changed:
            self._safe_save_workbook(wb)

    def _ensure_sqlite_schema(self) -> None:
        conn = self._connect_sqlite()
        try:
            for sheet_name, columns in SCHEMA.items():
                col_sql = ", ".join(f'"{column}" TEXT' for column in columns)
                conn.execute(
                    f'CREATE TABLE IF NOT EXISTS "{sheet_name}" ({col_sql})'
                )
                existing_columns = {
                    row[1] for row in conn.execute(f'PRAGMA table_info("{sheet_name}")').fetchall()
                }
                for column in columns:
                    if column not in existing_columns:
                        conn.execute(
                            f'ALTER TABLE "{sheet_name}" ADD COLUMN "{column}" TEXT'
                        )
            conn.commit()
        finally:
            conn.close()

    def _sqlite_is_empty(self) -> bool:
        conn = self._connect_sqlite()
        try:
            for sheet_name in SCHEMA:
                row = conn.execute(
                    f'SELECT COUNT(*) FROM "{sheet_name}"'
                ).fetchone()
                if row and row[0] > 0:
                    return False
            return True
        finally:
            conn.close()

    def _connect_sqlite(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sqlite_file)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _safe_save_workbook(self, wb) -> None:
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        temp_path = temp_file.name
        temp_file.close()
        wb.save(temp_path)
        shutil.move(temp_path, self.file_path)

    def _sync_sqlite_from_excel(self) -> None:
        wb = load_workbook(self.file_path, read_only=True, data_only=True)
        conn = self._connect_sqlite()
        try:
            for sheet_name, columns in SCHEMA.items():
                ws = wb[sheet_name]
                conn.execute(f'DELETE FROM "{sheet_name}"')
                headers = [cell.value for cell in ws[1]]
                rows = []
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if not any(value is not None for value in row):
                        continue
                    rows.append(
                        tuple("" if value is None else value for value in row)
                    )

                if rows:
                    placeholders = ", ".join("?" for _ in columns)
                    conn.executemany(
                        f'INSERT INTO "{sheet_name}" ({", ".join(f"\"{column}\"" for column in columns)}) VALUES ({placeholders})',
                        rows,
                    )
            conn.commit()
        finally:
            conn.close()
            wb.close()

    def _sync_excel_from_sqlite(self) -> None:
        conn = self._connect_sqlite()
        try:
            wb = load_workbook(self.file_path)
            for sheet_name, columns in SCHEMA.items():
                ws = wb[sheet_name]
                ws.delete_rows(2, ws.max_row)
                ws.append(columns)
                rows = conn.execute(
                    f'SELECT {", ".join(f"\"{column}\"" for column in columns)} FROM "{sheet_name}"'
                ).fetchall()
                for row in rows:
                    ws.append([row[column] for column in columns])
            self._safe_save_workbook(wb)
        finally:
            conn.close()

    def _migrate_legacy_invoice_items(self, wb, legacy_invoice_rows) -> bool:
        if not legacy_invoice_rows or "InvoiceItems" not in wb.sheetnames:
            return False

        ws = wb["InvoiceItems"]
        headers = [cell.value for cell in ws[1]]
        invoice_id_col = headers.index("InvoiceID") + 1
        existing_invoice_ids = {
            str(ws.cell(row_num, invoice_id_col).value)
            for row_num in range(2, ws.max_row + 1)
        }

        changed = False
        next_item_id = max(
            [
                int(ws.cell(row_num, 1).value or 0)
                for row_num in range(2, ws.max_row + 1)
            ]
            or [0]
        ) + 1

        for invoice in legacy_invoice_rows:
            invoice_id = invoice.get("InvoiceID")
            product_id = invoice.get("ProductID")
            if not invoice_id or not product_id or str(invoice_id) in existing_invoice_ids:
                continue
            quantity = float(invoice.get("Quantity") or 0)
            sale_price = float(invoice.get("SalePrice") or 0)
            ws.append(
                [
                    next_item_id,
                    invoice_id,
                    1,
                    product_id,
                    quantity,
                    sale_price,
                    round(quantity * sale_price, 2),
                ]
            )
            next_item_id += 1
            changed = True

        return changed

    def _migrate_legacy_invoice_ledger(self, wb) -> bool:
        if "ProductLedger" not in wb.sheetnames:
            return False

        ws = wb["ProductLedger"]
        headers = [cell.value for cell in ws[1]]
        if "SourceType" not in headers or "SourceID" not in headers:
            return False

        source_type_col = headers.index("SourceType") + 1
        source_id_col = headers.index("SourceID") + 1
        changed = False

        for row_num in range(2, ws.max_row + 1):
            if str(ws.cell(row_num, source_type_col).value) != "INVOICE":
                continue
            source_id = str(ws.cell(row_num, source_id_col).value or "")
            if source_id and "-" not in source_id:
                ws.cell(row_num, source_id_col).value = f"{source_id}-1"
                changed = True

        return changed

    def get_all(self, sheet: str) -> list[dict[str, Any]]:
        conn = self._connect_sqlite()
        try:
            rows = conn.execute(f'SELECT * FROM "{sheet}"').fetchall()
            return [
                {
                    key: "" if value is None else value
                    for key, value in dict(row).items()
                }
                for row in rows
            ]
        finally:
            conn.close()

    def find_by_id(self, sheet: str, id_column: str, value: Any) -> dict[str, Any] | None:
        conn = self._connect_sqlite()
        try:
            row = conn.execute(
                f'SELECT * FROM "{sheet}" WHERE "{id_column}" = ?',
                (str(value),),
            ).fetchone()
            if row is None:
                return None
            return {key: "" if val is None else val for key, val in dict(row).items()}
        finally:
            conn.close()

    def filter_rows(self, sheet: str, **filters: Any) -> list[dict[str, Any]]:
        if not filters:
            return self.get_all(sheet)

        conn = self._connect_sqlite()
        try:
            clauses = [f'"{key}" = ?' for key in filters]
            values = [str(value) for value in filters.values()]
            rows = conn.execute(
                f'SELECT * FROM "{sheet}" WHERE {" AND ".join(clauses)}',
                values,
            ).fetchall()
            return [
                {key: "" if value is None else value for key, value in dict(row).items()}
                for row in rows
            ]
        finally:
            conn.close()

    def insert(self, sheet: str, data: dict[str, Any]) -> None:
        conn = self._connect_sqlite()
        try:
            columns = [key for key in SCHEMA.get(sheet, []) if key in data]
            values = [data.get(column, "") for column in columns]
            placeholders = ", ".join("?" for _ in columns)
            conn.execute(
                f'INSERT INTO "{sheet}" ({", ".join(f"\"{column}\"" for column in columns)}) VALUES ({placeholders})',
                values,
            )
            conn.commit()
        finally:
            conn.close()
        self._sync_excel_from_sqlite()

    def update(self, sheet: str, id_column: str, id_value: Any, updates: dict[str, Any]) -> None:
        conn = self._connect_sqlite()
        try:
            columns = list(updates.keys())
            values = [updates[column] for column in columns]
            values.append(str(id_value))
            conn.execute(
                f'UPDATE "{sheet}" SET {", ".join(f"\"{column}\" = ?" for column in columns)} WHERE "{id_column}" = ?',
                values,
            )
            conn.commit()
        finally:
            conn.close()
        self._sync_excel_from_sqlite()

    def delete_where(self, sheet: str, **filters: Any) -> None:
        conn = self._connect_sqlite()
        try:
            clauses = [f'"{key}" = ?' for key in filters]
            values = [str(value) for value in filters.values()]
            conn.execute(
                f'DELETE FROM "{sheet}" WHERE {" AND ".join(clauses)}',
                values,
            )
            conn.commit()
        finally:
            conn.close()
        self._sync_excel_from_sqlite()

    def deactivate(self, sheet: str, id_column: str, id_value: Any) -> None:
        row = self.find_by_id(sheet, id_column, id_value)
        if row is None:
            raise ValueError(f"{id_value} not found in {sheet}")

        current_status = str(row.get("Active") or "")
        new_status = "N" if current_status == "Y" else "Y"
        self.update(sheet, id_column, id_value, {"Active": new_status})

    def next_id(self, sheet: str, id_column: str, prefix: str) -> str:
        rows = self.get_all(sheet)
        max_num = 0
        for row in rows:
            value = str(row.get(id_column, ""))
            if value.startswith(prefix):
                try:
                    max_num = max(max_num, int(value[len(prefix) :]))
                except ValueError:
                    pass
        return f"{prefix}{max_num + 1:04d}"

    def next_int_id(self, sheet: str, id_column: str) -> int:
        conn = self._connect_sqlite()
        try:
            row = conn.execute(
                f'SELECT MAX(CAST("{id_column}" AS INTEGER)) FROM "{sheet}"'
            ).fetchone()
            return (row[0] or 0) + 1
        finally:
            conn.close()

    def get_setting(self, key: str, default: Any = None) -> Any:
        rows = self.filter_rows("Settings", Setting=key)
        if not rows:
            return default
        return rows[0]["Value"]

    def set_setting(self, key: str, value: Any) -> None:
        if self.filter_rows("Settings", Setting=key):
            self.update("Settings", "Setting", key, {"Value": value})
        else:
            self.insert("Settings", {"Setting": key, "Value": value})

    def next_invoice_number(self) -> str:
        current = int(self.get_setting("NextInvoiceNumber", 1) or 1)
        for row in self.get_all("Invoices"):
            invoice_number = str(row.get("InvoiceNumber", "") or "")
            parts = invoice_number.split("-")
            if len(parts) == 3 and parts[0] == "INV" and parts[1].isdigit() and parts[2].isdigit():
                current = max(current, int(parts[2]) + 1)

        self.set_setting("NextInvoiceNumber", current + 1)
        return f"INV-{datetime.now().year}-{current:05d}"


db = ExcelDB()
