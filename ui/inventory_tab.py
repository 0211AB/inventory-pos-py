import tkinter as tk
from tkinter import ttk

from database import db
from inventory import ledger
from invoice import invoice_service


class InventoryTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.mode_var = tk.StringVar(value="Customers")
        self.selected_customer_id = None
        self.selected_vendor_id = None
        self.selected_invoice_id = None
        self.selected_product_id = None
        self.build_ui()
        self.refresh()

    def build_ui(self):
        top_frame = ttk.Frame(self)
        top_frame.pack(fill="x", padx=10, pady=(10, 6))

        ttk.Label(top_frame, text="View:").pack(side="left")
        ttk.Combobox(
            top_frame,
            textvariable=self.mode_var,
            values=("Customers", "Vendors"),
            state="readonly",
            width=14,
        ).pack(side="left", padx=6)
        self.mode_var.trace_add("write", lambda *_: self.refresh())

        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=2)
        main.columnconfigure(2, weight=2)
        main.rowconfigure(0, weight=1)

        self.left_frame = ttk.LabelFrame(main, text="Customers / Vendors")
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        self.entity_tree = ttk.Treeview(self.left_frame, columns=("ID", "Name", "Phone"), show="headings")
        self.entity_tree.heading("ID", text="ID")
        self.entity_tree.heading("Name", text="Name")
        self.entity_tree.heading("Phone", text="Phone")
        self.entity_tree.column("ID", width=90, anchor="w")
        self.entity_tree.column("Name", width=180, anchor="w")
        self.entity_tree.column("Phone", width=140, anchor="w")
        self.entity_tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.entity_tree.bind("<<TreeviewSelect>>", self.on_entity_select)

        entity_y = ttk.Scrollbar(self.left_frame, orient="vertical", command=self.entity_tree.yview)
        self.entity_tree.configure(yscrollcommand=entity_y.set)
        entity_y.pack(side="right", fill="y")

        self.middle_frame = ttk.LabelFrame(main, text="Transactions / Stock Items")
        self.middle_frame.grid(row=0, column=1, sticky="nsew", padx=4)
        self.middle_tree = ttk.Treeview(self.middle_frame, columns=(), show="headings")
        self.middle_tree.pack(fill="both", expand=True, padx=6, pady=6)
        self.middle_tree.bind("<<TreeviewSelect>>", self.on_middle_select)

        middle_y = ttk.Scrollbar(self.middle_frame, orient="vertical", command=self.middle_tree.yview)
        self.middle_tree.configure(yscrollcommand=middle_y.set)
        middle_y.pack(side="right", fill="y")

        self.right_frame = ttk.LabelFrame(main, text="Details")
        self.right_frame.grid(row=0, column=2, sticky="nsew", padx=(4, 0))
        self.detail_tree = ttk.Treeview(self.right_frame, columns=(), show="headings")
        self.detail_tree.pack(fill="both", expand=True, padx=6, pady=6)

        detail_y = ttk.Scrollbar(self.right_frame, orient="vertical", command=self.detail_tree.yview)
        self.detail_tree.configure(yscrollcommand=detail_y.set)
        detail_y.pack(side="right", fill="y")

    def refresh(self):
        self._refresh_entities()
        self._refresh_middle()
        self._refresh_detail()

    def _refresh_entities(self):
        for item in self.entity_tree.get_children():
            self.entity_tree.delete(item)

        if self.mode_var.get() == "Customers":
            self.left_frame.configure(text="Customers")
            self.entity_tree.configure(columns=("ID", "Name", "Phone"))
            self.entity_tree.heading("ID", text="CustomerID")
            self.entity_tree.heading("Name", text="CustomerName")
            self.entity_tree.heading("Phone", text="Phone")
            self.entity_tree.column("ID", width=90, anchor="w")
            self.entity_tree.column("Name", width=180, anchor="w")
            self.entity_tree.column("Phone", width=140, anchor="w")
            for row in db.get_all("Customers"):
                self.entity_tree.insert(
                    "",
                    "end",
                    values=(row.get("CustomerID", ""), row.get("CustomerName", ""), row.get("Phone", "")),
                )
        else:
            self.left_frame.configure(text="Vendors")
            self.entity_tree.configure(columns=("ID", "Name", "Phone"))
            self.entity_tree.heading("ID", text="VendorID")
            self.entity_tree.heading("Name", text="VendorName")
            self.entity_tree.heading("Phone", text="Phone")
            self.entity_tree.column("ID", width=90, anchor="w")
            self.entity_tree.column("Name", width=180, anchor="w")
            self.entity_tree.column("Phone", width=140, anchor="w")
            for row in db.get_all("Vendors"):
                self.entity_tree.insert(
                    "",
                    "end",
                    values=(row.get("VendorID", ""), row.get("VendorName", ""), row.get("Phone", "")),
                )

        if self.entity_tree.get_children():
            first = self.entity_tree.get_children()[0]
            self.entity_tree.selection_set(first)
            self.on_entity_select()

    def _refresh_middle(self):
        for item in self.middle_tree.get_children():
            self.middle_tree.delete(item)

        if self.mode_var.get() == "Customers":
            self.middle_tree.configure(columns=("InvoiceID", "InvoiceNumber", "Date", "Items", "Total"))
            self.middle_tree.heading("InvoiceID", text="InvoiceID")
            self.middle_tree.heading("InvoiceNumber", text="InvoiceNumber")
            self.middle_tree.heading("Date", text="Date")
            self.middle_tree.heading("Items", text="Items")
            self.middle_tree.heading("Total", text="Total")
            self.middle_tree.column("InvoiceID", width=90, anchor="w")
            self.middle_tree.column("InvoiceNumber", width=140, anchor="w")
            self.middle_tree.column("Date", width=110, anchor="w")
            self.middle_tree.column("Items", width=80, anchor="w")
            self.middle_tree.column("Total", width=100, anchor="w")
            self.middle_frame.configure(text="Customer Transactions")

            if self.selected_customer_id is None:
                return
            for row in invoice_service.list_invoices():
                if str(row.get("CustomerID")) != str(self.selected_customer_id):
                    continue
                invoice = invoice_service.get_invoice(row["InvoiceID"])
                self.middle_tree.insert(
                    "",
                    "end",
                    values=(
                        row.get("InvoiceID", ""),
                        row.get("InvoiceNumber", ""),
                        row.get("InvoiceDate", ""),
                        len(invoice.get("items", [])),
                        row.get("Total", ""),
                    ),
                )
            if self.middle_tree.get_children():
                first = self.middle_tree.get_children()[0]
                self.middle_tree.selection_set(first)
                self.on_middle_select()
        else:
            self.middle_tree.configure(columns=("ProductID", "ProductName", "Stock", "CostPrice", "Active"))
            self.middle_tree.heading("ProductID", text="ProductID")
            self.middle_tree.heading("ProductName", text="ProductName")
            self.middle_tree.heading("Stock", text="Current Stock")
            self.middle_tree.heading("CostPrice", text="CostPrice")
            self.middle_tree.heading("Active", text="Active")
            self.middle_tree.column("ProductID", width=90, anchor="w")
            self.middle_tree.column("ProductName", width=210, anchor="w")
            self.middle_tree.column("Stock", width=110, anchor="w")
            self.middle_tree.column("CostPrice", width=110, anchor="w")
            self.middle_tree.column("Active", width=80, anchor="w")
            self.middle_frame.configure(text="Vendor Stock Items")

            if self.selected_vendor_id is None:
                return
            for row in db.get_all("Products"):
                if str(row.get("VendorID")) != str(self.selected_vendor_id):
                    continue
                self.middle_tree.insert(
                    "",
                    "end",
                    values=(
                        row.get("ProductID", ""),
                        row.get("ProductName", ""),
                        ledger.get_stock(row.get("ProductID", "")),
                        row.get("CostPrice", ""),
                        row.get("Active", ""),
                    ),
                )
            if self.middle_tree.get_children():
                first = self.middle_tree.get_children()[0]
                self.middle_tree.selection_set(first)
                self.on_middle_select()

    def _refresh_detail(self):
        for item in self.detail_tree.get_children():
            self.detail_tree.delete(item)

        if self.mode_var.get() == "Customers":
            self.detail_tree.configure(columns=("ProductID", "ProductName", "Quantity", "SalePrice", "LineTotal"))
            self.detail_tree.heading("ProductID", text="ProductID")
            self.detail_tree.heading("ProductName", text="ProductName")
            self.detail_tree.heading("Quantity", text="Quantity")
            self.detail_tree.heading("SalePrice", text="SalePrice")
            self.detail_tree.heading("LineTotal", text="LineTotal")
            self.detail_tree.column("ProductID", width=90, anchor="w")
            self.detail_tree.column("ProductName", width=210, anchor="w")
            self.detail_tree.column("Quantity", width=90, anchor="w")
            self.detail_tree.column("SalePrice", width=100, anchor="w")
            self.detail_tree.column("LineTotal", width=110, anchor="w")
            self.right_frame.configure(text="Invoice Items")
            if self.selected_invoice_id is None:
                return
            invoice = invoice_service.get_invoice(self.selected_invoice_id)
            for item in invoice.get("items", []):
                product = db.find_by_id("Products", "ProductID", item.get("ProductID")) or {}
                self.detail_tree.insert(
                    "",
                    "end",
                    values=(
                        item.get("ProductID", ""),
                        product.get("ProductName", item.get("ProductID", "")),
                        item.get("Quantity", ""),
                        item.get("SalePrice", ""),
                        item.get("LineTotal", ""),
                    ),
                )
        else:
            self.detail_tree.configure(columns=("LedgerID", "Date", "SourceType", "SourceID", "QuantityIn", "QuantityOut", "Remarks"))
            self.detail_tree.heading("LedgerID", text="LedgerID")
            self.detail_tree.heading("Date", text="Date")
            self.detail_tree.heading("SourceType", text="SourceType")
            self.detail_tree.heading("SourceID", text="SourceID")
            self.detail_tree.heading("QuantityIn", text="QuantityIn")
            self.detail_tree.heading("QuantityOut", text="QuantityOut")
            self.detail_tree.heading("Remarks", text="Remarks")
            self.detail_tree.column("LedgerID", width=80, anchor="w")
            self.detail_tree.column("Date", width=140, anchor="w")
            self.detail_tree.column("SourceType", width=100, anchor="w")
            self.detail_tree.column("SourceID", width=90, anchor="w")
            self.detail_tree.column("QuantityIn", width=90, anchor="w")
            self.detail_tree.column("QuantityOut", width=100, anchor="w")
            self.detail_tree.column("Remarks", width=220, anchor="w")
            self.right_frame.configure(text="Stock History")
            if self.selected_product_id is None:
                return
            rows = ledger.get_ledger(self.selected_product_id)
            rows.sort(key=lambda row: int(row.get("LedgerID") or 0), reverse=True)
            for row in rows:
                self.detail_tree.insert(
                    "",
                    "end",
                    values=(
                        row.get("LedgerID", ""),
                        row.get("Date", ""),
                        row.get("SourceType", ""),
                        row.get("SourceID", ""),
                        row.get("QuantityIn", ""),
                        row.get("QuantityOut", ""),
                        row.get("Remarks", ""),
                    ),
                )

    def on_entity_select(self, _event=None):
        selected = self.entity_tree.selection()
        if not selected:
            return
        values = self.entity_tree.item(selected[0])["values"]
        if self.mode_var.get() == "Customers":
            self.selected_customer_id = values[0]
            self.selected_vendor_id = None
        else:
            self.selected_vendor_id = values[0]
            self.selected_customer_id = None
        self.selected_invoice_id = None
        self.selected_product_id = None
        self._refresh_middle()
        self._refresh_detail()

    def on_middle_select(self, _event=None):
        selected = self.middle_tree.selection()
        if not selected:
            return
        values = self.middle_tree.item(selected[0])["values"]
        if self.mode_var.get() == "Customers":
            self.selected_invoice_id = values[0]
        else:
            self.selected_product_id = values[0]
        self._refresh_detail()
