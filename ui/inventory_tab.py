from tkinter import ttk

from database import db
from inventory import ledger


class InventoryTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_product_id = None
        self.build_ui()
        self.refresh()

    def build_ui(self):
        stock_frame = ttk.LabelFrame(self, text="Current Stock")
        stock_frame.pack(fill="both", expand=True, padx=10, pady=10)

        stock_columns = ("ProductID", "ProductName", "Vendor", "Stock", "Active")
        self.stock_tree = ttk.Treeview(stock_frame, columns=stock_columns, show="headings", height=8)
        for column in stock_columns:
            self.stock_tree.heading(column, text=column, anchor="w")
            self.stock_tree.column(column, width=160, anchor="w")
        self.stock_tree.pack(fill="both", expand=True)
        self.stock_tree.bind("<<TreeviewSelect>>", self.on_product_select)

        ledger_frame = ttk.LabelFrame(self, text="Product Ledger")
        ledger_frame.pack(fill="both", expand=True, padx=10, pady=10)

        ledger_columns = (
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
        )
        self.ledger_tree = ttk.Treeview(ledger_frame, columns=ledger_columns, show="headings")
        for column in ledger_columns:
            self.ledger_tree.heading(column, text=column, anchor="w")
            self.ledger_tree.column(column, width=120, anchor="w")
        self.ledger_tree.pack(fill="both", expand=True)

    def refresh(self):
        for item in self.stock_tree.get_children():
            self.stock_tree.delete(item)
        for row in ledger.get_stock_rows():
            self.stock_tree.insert(
                "",
                "end",
                values=(row["ProductID"], row["ProductName"], row["VendorName"], row["Stock"], row["Active"]),
            )
        self.load_ledger()

    def on_product_select(self, _event=None):
        selected = self.stock_tree.selection()
        if not selected:
            return
        self.selected_product_id = self.stock_tree.item(selected[0])["values"][0]
        self.load_ledger()

    def load_ledger(self):
        for item in self.ledger_tree.get_children():
            self.ledger_tree.delete(item)

        rows = ledger.get_ledger(self.selected_product_id)
        rows.sort(key=lambda row: int(row.get("LedgerID") or 0), reverse=True)
        for row in rows:
            product = db.find_by_id("Products", "ProductID", row["ProductID"]) or {}
            self.ledger_tree.insert(
                "",
                "end",
                values=(
                    row["LedgerID"],
                    row["Date"],
                    row["SourceType"],
                    row["SourceID"],
                    product.get("ProductName", row["ProductID"]),
                    row["QuantityIn"],
                    row["QuantityOut"],
                    row["CostPrice"],
                    row["SalePrice"],
                    row["Remarks"],
                ),
            )
