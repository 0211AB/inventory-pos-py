import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

from database import db
from inventory import ledger
from invoice import invoice_service
from pdf_generator import pdf_generator


class InvoiceTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.current_items = []
        self.customer_map = {}
        self.product_map = {}
        self.search_var = tk.StringVar()
        self.item_search_var = tk.StringVar()
        self.customer_var = tk.StringVar()
        self.invoice_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.invoice_mode_var = tk.StringVar(value="")
        self.product_var = tk.StringVar()
        self.quantity_var = tk.StringVar()
        self.sale_price_var = tk.StringVar()
        self.discount_var = tk.StringVar(value="0.00")
        self.tracking_var = tk.StringVar()
        self.shipping_details_var = tk.StringVar()
        self.shipping_cost_var = tk.StringVar(value="0.00")
        self.bill_to_customer_var = tk.StringVar(value="Yes")
        self.total_var = tk.StringVar(value="0.00")
        self.build_ui()
        self.refresh()

    def build_ui(self):
        form = ttk.LabelFrame(self, text="Invoice")
        form.pack(fill="x", padx=10, pady=10)

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        left = ttk.Frame(form)
        left.grid(row=0, column=0, padx=8, pady=6, sticky="nsew")

        ttk.Label(left, text="Customer").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        self.customer_combo = ttk.Combobox(left, textvariable=self.customer_var, width=58, state="normal")
        self.customer_combo.grid(row=0, column=1, padx=6, pady=4, sticky="w")
        self.customer_combo.bind("<KeyRelease>", self._schedule_customer_filter)

        ttk.Label(left, text="Product").grid(row=1, column=0, padx=6, pady=4, sticky="w")
        self.product_combo = ttk.Combobox(left, textvariable=self.product_var, width=58, state="normal")
        self.product_combo.grid(row=1, column=1, padx=6, pady=4, sticky="w")
        self.product_combo.bind("<KeyRelease>", self._schedule_product_filter)

        ttk.Label(left, text="Quantity").grid(row=2, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(left, textvariable=self.quantity_var, width=20).grid(row=2, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(left, text="Sale Price").grid(row=3, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(left, textvariable=self.sale_price_var, width=20).grid(row=3, column=1, padx=6, pady=4, sticky="w")

        item_buttons = ttk.Frame(left)
        item_buttons.grid(row=4, column=0, columnspan=2, pady=8, sticky="w")
        ttk.Button(item_buttons, text="Add Item", command=self.add_item).pack(side="left", padx=4)
        ttk.Button(item_buttons, text="Remove Selected Item", command=self.remove_item).pack(side="left", padx=4)

        item_columns = ("ProductID", "Product", "Quantity", "SalePrice", "LineTotal")
        item_search_frame = ttk.Frame(left)
        item_search_frame.grid(row=5, column=0, columnspan=2, sticky="ew", padx=6, pady=(6, 0))
        ttk.Label(item_search_frame, text="Search:").pack(side="left", padx=(0, 6))
        ttk.Entry(item_search_frame, textvariable=self.item_search_var).pack(side="left", fill="x", expand=True)
        self.item_search_var.trace_add("write", lambda *_: self.refresh_item_tree())

        self.item_tree = ttk.Treeview(left, columns=item_columns, show="headings", height=5)
        for column in item_columns:
            self.item_tree.heading(column, text=column, anchor="w")
            self.item_tree.column(column, width=130, anchor="w")

        item_y_scroll = ttk.Scrollbar(left, orient="vertical", command=self.item_tree.yview)
        self.item_tree.configure(yscrollcommand=item_y_scroll.set)

        self.item_tree.grid(row=6, column=0, columnspan=2, sticky="nsew", padx=6, pady=6)
        item_y_scroll.grid(row=6, column=2, sticky="ns", pady=6)
        left.grid_rowconfigure(6, weight=1)

        total_frame = ttk.Frame(left)
        total_frame.grid(row=8, column=0, columnspan=2, pady=4, sticky="w")
        ttk.Label(total_frame, text="Total").pack(side="left", padx=4)
        ttk.Label(total_frame, textvariable=self.total_var).pack(side="left", padx=4)

        right = ttk.Frame(form)
        right.grid(row=0, column=1, padx=8, pady=6, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)

        invoice_info = ttk.LabelFrame(right, text="Invoice Details")
        invoice_info.grid(row=0, column=0, padx=0, pady=(0, 8), sticky="ew")
        invoice_info.grid_columnconfigure(1, weight=1)

        ttk.Label(invoice_info, text="Invoice Date").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(invoice_info, textvariable=self.invoice_date_var, width=24).grid(row=0, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(invoice_info, text="Mode").grid(row=1, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(invoice_info, textvariable=self.invoice_mode_var, width=24).grid(row=1, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(invoice_info, text="Discount").grid(row=2, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(invoice_info, textvariable=self.discount_var, width=18).grid(row=2, column=1, padx=6, pady=4, sticky="w")

        shipping = ttk.LabelFrame(right, text="Shipping")
        shipping.grid(row=1, column=0, padx=0, pady=0, sticky="ew")
        shipping.grid_columnconfigure(1, weight=1)

        ttk.Label(shipping, text="Tracking Number").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(shipping, textvariable=self.tracking_var, width=58).grid(row=0, column=1, padx=6, pady=4, sticky="ew")

        ttk.Label(shipping, text="Shipping Details").grid(row=1, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(shipping, textvariable=self.shipping_details_var, width=58).grid(row=1, column=1, padx=6, pady=4, sticky="ew")

        ttk.Label(shipping, text="Shipping Cost").grid(row=2, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(shipping, textvariable=self.shipping_cost_var, width=20).grid(row=2, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(shipping, text="Bill to Customer").grid(row=3, column=0, padx=6, pady=4, sticky="w")
        self.bill_to_customer_combo = ttk.Combobox(
            shipping,
            textvariable=self.bill_to_customer_var,
            values=("Yes", "No"),
            state="readonly",
            width=18,
        )
        self.bill_to_customer_combo.grid(row=3, column=1, padx=6, pady=4, sticky="w")

        invoice_buttons = ttk.Frame(form)
        invoice_buttons.grid(row=1, column=0, columnspan=2, pady=8, sticky="w")
        self.add_invoice_button = ttk.Button(invoice_buttons, text="Add Invoice", command=self.add_invoice)
        self.add_invoice_button.pack(side="left", padx=4)
        self.edit_invoice_button = ttk.Button(invoice_buttons, text="Edit Invoice", command=self.edit_invoice)
        self.edit_invoice_button.pack(side="left", padx=4)
        self.download_button = ttk.Button(invoice_buttons, text="Download PDF", command=self.download_pdf)
        self.download_button.pack(side="left", padx=4)
        self.clear_button = ttk.Button(invoice_buttons, text="Clear", command=self.clear_form)
        self.clear_button.pack(side="left", padx=4)
        self.update_button_states()

        columns = ("InvoiceID", "InvoiceNumber", "Date", "Mode", "Customer", "Items", "Total")
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        search_frame = ttk.Frame(table_frame)
        search_frame.pack(fill="x", pady=(0, 6))
        ttk.Label(search_frame, text="Search:").pack(side="left", padx=(0, 6))
        ttk.Entry(search_frame, textvariable=self.search_var).pack(side="left", fill="x", expand=True)
        self.search_var.trace_add("write", lambda *_: self.refresh())

        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        for column in columns:
            self.tree.heading(column, text=column, anchor="w")
            self.tree.column(column, width=150, anchor="w")

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def _schedule_customer_filter(self, _event=None):
        if hasattr(self, "_customer_filter_job"):
            self.after_cancel(self._customer_filter_job)
        self._customer_filter_job = self.after(300, self._apply_customer_filter)

    def _schedule_product_filter(self, _event=None):
        if hasattr(self, "_product_filter_job"):
            self.after_cancel(self._product_filter_job)
        self._product_filter_job = self.after(300, self._apply_product_filter)

    def _apply_customer_filter(self):
        query = self.customer_var.get().strip().lower()
        if not query:
            values = sorted(self.customer_map.keys())
        else:
            values = sorted(
                [value for value in self.customer_map if query in value.lower()]
            )
        self.customer_combo["values"] = values
        if values:
            self.customer_combo.configure(state="normal")

    def _apply_product_filter(self):
        query = self.product_var.get().strip().lower()
        if not query:
            values = sorted(self.product_map.keys())
        else:
            values = sorted(
                [value for value in self.product_map if query in value.lower()]
            )
        self.product_combo["values"] = values
        if values:
            self.product_combo.configure(state="normal")

    def add_item(self):
        values = self.valid_item_values()
        if not values:
            return
        product = db.find_by_id("Products", "ProductID", values["product_id"]) or {}
        item = {
            "product_id": values["product_id"],
            "product_name": product.get("ProductName", ""),
            "quantity": values["quantity"],
            "sale_price": values["sale_price"],
        }
        self.current_items.append(item)
        self.refresh_item_tree()
        self.product_var.set("")
        self.quantity_var.set("")
        self.sale_price_var.set("")

    def remove_item(self):
        selected = self.item_tree.selection()
        if not selected:
            messagebox.showwarning("Select Item", "Select an item to remove")
            return
        index = self.item_tree.index(selected[0])
        del self.current_items[index]
        self.refresh_item_tree()

    def add_invoice(self):
        values = self.valid_invoice_values()
        if not values:
            return
        try:
            invoice = invoice_service.create_invoice(
                values["customer_id"],
                self.current_items,
                shipping=values["shipping"],
                invoice_date=values["invoice_date"],
                mode=values["mode"],
                invoice_discount=values["invoice_discount"],
            )
        except ValueError as exc:
            messagebox.showerror("Inventory Error", str(exc))
            return

        self._download_invoice_pdf(invoice["header"]["InvoiceID"])
        messagebox.showinfo("Success", "Invoice added successfully")
        self.clear_form()
        self.refresh()

    def edit_invoice(self):
        if not self.selected_id:
            messagebox.showwarning("Select Invoice", "Select an invoice to edit")
            return
        values = self.valid_invoice_values()
        if not values:
            return
        try:
            invoice_service.update_invoice(
                self.selected_id,
                values["customer_id"],
                self.current_items,
                shipping=values["shipping"],
                invoice_date=values["invoice_date"],
                mode=values["mode"],
                invoice_discount=values["invoice_discount"],
            )
        except ValueError as exc:
            messagebox.showerror("Inventory Error", str(exc))
            return

        self._download_invoice_pdf(self.selected_id)
        messagebox.showinfo("Success", "Invoice updated successfully")
        self.refresh()

    def download_pdf(self):
        if not self.selected_id:
            messagebox.showwarning("Select Invoice", "Select an invoice first")
            return
        self._download_invoice_pdf(self.selected_id)

    def _download_invoice_pdf(self, invoice_id):
        invoice = invoice_service.get_invoice(invoice_id)
        invoice_number = invoice["header"].get("InvoiceNumber", "")
        pdf_path = Path("pdfs") / "invoices" / f"{invoice_number}.pdf"
        if pdf_path.exists():
            pdf_path.unlink()
        generated_path = pdf_generator.generate_invoice_pdf(invoice_id)
        messagebox.showinfo("PDF Downloaded", generated_path)

    def valid_item_values(self):
        if not self.product_var.get():
            messagebox.showerror("Validation", "Product is required")
            return None
        if self.product_var.get() not in self.product_map:
            messagebox.showerror("Validation", "Select a valid product")
            return None
        try:
            quantity = float(self.quantity_var.get())
            sale_price = float(self.sale_price_var.get())
        except ValueError:
            messagebox.showerror("Validation", "Quantity and sale price must be numbers")
            return None
        if quantity <= 0:
            messagebox.showerror("Validation", "Quantity must be greater than zero")
            return None
        if sale_price < 0:
            messagebox.showerror("Validation", "Sale price cannot be negative")
            return None

        product_id = self.product_map[self.product_var.get()]
        current_qty = sum(
            float(item["quantity"]) for item in self.current_items if item["product_id"] == product_id
        )
        available = ledger.get_stock(product_id)
        if quantity + current_qty > available:
            messagebox.showerror(
                "Validation",
                f"Only {available - current_qty} units available for this product",
            )
            return None

        return {
            "product_id": product_id,
            "quantity": quantity,
            "sale_price": sale_price,
        }

    def valid_invoice_values(self):
        if not self.customer_var.get():
            messagebox.showerror("Validation", "Customer is required")
            return None
        if self.customer_var.get() not in self.customer_map:
            messagebox.showerror("Validation", "Select a valid customer")
            return None
        if not self.current_items:
            messagebox.showerror("Validation", "Add at least one invoice item")
            return None

        try:
            shipping_cost = float(self.shipping_cost_var.get() or 0)
            invoice_discount = float(self.discount_var.get() or 0)
        except ValueError:
            messagebox.showerror("Validation", "Shipping cost and invoice discount must be numbers")
            return None
        if shipping_cost < 0:
            messagebox.showerror("Validation", "Shipping cost cannot be negative")
            return None
        if invoice_discount < 0:
            messagebox.showerror("Validation", "Invoice discount cannot be negative")
            return None

        return {
            "customer_id": self.customer_map[self.customer_var.get()],
            "invoice_date": self.invoice_date_var.get().strip() or datetime.now().strftime("%Y-%m-%d"),
            "mode": self.invoice_mode_var.get().strip() or "Sale",
            "invoice_discount": invoice_discount,
            "shipping": {
                "tracking_number": self.tracking_var.get().strip(),
                "shipping_details": self.shipping_details_var.get().strip(),
                "shipping_cost": shipping_cost,
                "bill_to_customer": "Y" if self.bill_to_customer_var.get().strip().lower() == "yes" else "N",
            },
        }

    def refresh(self):
        customers = [row for row in db.get_all("Customers") if row.get("Active", "Y") == "Y"]
        products = [row for row in db.get_all("Products") if row.get("Active", "Y") == "Y"]
        vendor_names = {row["VendorID"]: row["VendorName"] for row in db.get_all("Vendors")}
        self.customer_map = {}
        for row in customers:
            phone = row.get("Phone", "") or ""
            display = f"{row['CustomerName']}"
            if phone:
                display = f"{display} | {phone}"
            self.customer_map[display] = row["CustomerID"]
        self.product_map = {}
        for row in products:
            product_id = row["ProductID"]
            stock = ledger.get_stock(product_id)
            if stock <= 0:
                continue
            display = self.product_display(row, vendor_names, stock)
            self.product_map[display] = product_id
        self.customer_combo["values"] = sorted(self.customer_map.keys())
        self.product_combo["values"] = sorted(self.product_map.keys())
        self.refresh_invoice_tree()

    def refresh_invoice_tree(self):
        customer_names = {row["CustomerID"]: row["CustomerName"] for row in db.get_all("Customers")}
        query = self.search_var.get().strip().lower()

        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in invoice_service.list_invoices():
            invoice = invoice_service.get_invoice(row["InvoiceID"])
            values = (
                row["InvoiceID"],
                row["InvoiceNumber"],
                row["InvoiceDate"],
                row.get("Mode", ""),
                customer_names.get(row["CustomerID"], ""),
                len(invoice["items"]),
                row["Total"],
            )
            if query and not any(query in str(value).lower() for value in values):
                continue
            self.tree.insert("", "end", values=values)

    def refresh_item_tree(self):
        query = self.item_search_var.get().strip().lower()
        for item in self.item_tree.get_children():
            self.item_tree.delete(item)
        total = 0.0
        for item in self.current_items:
            line_total = round(
                float(item["quantity"]) * float(item["sale_price"]),
                2,
            )
            values = (
                item["product_id"],
                item.get("product_name", ""),
                item["quantity"],
                item["sale_price"],
                line_total,
            )
            if query and not any(query in str(value).lower() for value in values):
                continue
            self.item_tree.insert("", "end", values=values)
            total += line_total
        self.total_var.set(f"{total:.2f}")

    def on_select(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        invoice_id = self.tree.item(selected[0])["values"][0]
        invoice = invoice_service.get_invoice(invoice_id)
        customer_names = {row["CustomerID"]: row["CustomerName"] for row in db.get_all("Customers")}
        product_names = {row["ProductID"]: row["ProductName"] for row in db.get_all("Products")}

        header = invoice["header"]
        self.selected_id = invoice_id
        customer_name = customer_names.get(header.get("CustomerID", ""), "")
        customer_row = db.find_by_id("Customers", "CustomerID", header.get("CustomerID", "")) or {}
        self.customer_var.set(self.customer_display(customer_row, customer_name))
        self.invoice_date_var.set(
            header.get("InvoiceDate", datetime.now().strftime("%Y-%m-%d"))
        )
        self.invoice_mode_var.set(header.get("Mode", "Sale"))
        self.discount_var.set(f"{float(header.get('Discount') or 0):.2f}")
        self.tracking_var.set(header.get("ShippingTrackingNumber", ""))
        self.shipping_details_var.set(header.get("ShippingDetails", ""))
        self.shipping_cost_var.set(f"{float(header.get('ShippingCost') or 0):.2f}")
        self.bill_to_customer_var.set(
            "Yes" if str(header.get("BillToCustomer", "N")).upper() == "Y" else "No"
        )
        self.current_items = []
        for item in invoice["items"]:
            self.current_items.append(
                {
                    "product_id": item["ProductID"],
                    "product_name": product_names.get(item["ProductID"], ""),
                    "quantity": float(item["Quantity"] or 0),
                    "sale_price": float(item["SalePrice"] or 0),
                }
            )
        self.refresh_item_tree()
        self.update_button_states()

    def customer_display(self, customer, fallback_name=None):
        if not customer:
            return fallback_name or ""
        phone = customer.get("Phone", "") or ""
        display = customer.get("CustomerName", fallback_name or "")
        if phone:
            display = f"{display} | {phone}"
        return display

    def product_display(self, product, vendor_names=None, stock=None):
        vendor_name = ""
        if vendor_names is None:
            vendor_names = {row["VendorID"]: row["VendorName"] for row in db.get_all("Vendors")}
        vendor_name = vendor_names.get(product.get("VendorID", ""), "")
        description = product.get("Description", "") or ""
        if stock is None:
            stock = ledger.get_stock(product["ProductID"])
        return f"{product['ProductName']} | {description} | {vendor_name} | {stock}"

    def clear_form(self):
        self.selected_id = None
        self.current_items = []
        self.customer_var.set("")
        self.invoice_date_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.invoice_mode_var.set("Sale")
        self.product_var.set("")
        self.quantity_var.set("")
        self.sale_price_var.set("")
        self.discount_var.set("0.00")
        self.tracking_var.set("")
        self.shipping_details_var.set("")
        self.shipping_cost_var.set("0.00")
        self.bill_to_customer_var.set("Yes")
        self.refresh_item_tree()
        self.update_button_states()

    def update_button_states(self):
        has_selection = self.selected_id is not None
        self.add_invoice_button.config(state="disabled" if has_selection else "normal")
        self.edit_invoice_button.config(state="normal" if has_selection else "disabled")
        self.customer_combo.config(state="disabled" if has_selection else "normal")
