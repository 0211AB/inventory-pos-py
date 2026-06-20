import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from database import db
from inventory import ledger


class ProductTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.vendor_map = {}
        self.search_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.description_var = tk.StringVar()
        self.vendor_var = tk.StringVar()
        self.quantity_var = tk.StringVar()
        self.cost_var = tk.StringVar()
        self.purchase_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.purchase_mode_var = tk.StringVar(value="")
        self.build_ui()
        self.refresh()

    def build_ui(self):
        form = ttk.LabelFrame(self, text="Product")
        form.pack(fill="x", padx=10, pady=10)

        ttk.Label(form, text="Name").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.name_var, width=45).grid(row=0, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(form, text="Description").grid(row=1, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.description_var, width=45).grid(row=1, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(form, text="Vendor").grid(row=2, column=0, padx=6, pady=4, sticky="w")
        self.vendor_combo = ttk.Combobox(form, textvariable=self.vendor_var, width=42, state="readonly")
        self.vendor_combo.grid(row=2, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(form, text="Purchase Date").grid(row=3, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.purchase_date_var, width=45).grid(row=3, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(form, text="Purchase Mode").grid(row=4, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.purchase_mode_var, width=45).grid(row=4, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(form, text="Quantity").grid(row=5, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.quantity_var, width=45).grid(row=5, column=1, padx=6, pady=4, sticky="w")

        ttk.Label(form, text="Cost Price").grid(row=6, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.cost_var, width=45).grid(row=6, column=1, padx=6, pady=4, sticky="w")

        buttons = ttk.Frame(form)
        buttons.grid(row=7, column=0, columnspan=2, pady=8, sticky="w")
        self.add_button = ttk.Button(buttons, text="Add", command=self.add_product)
        self.add_button.pack(side="left", padx=4)
        self.edit_button = ttk.Button(buttons, text="Edit", command=self.edit_product)
        self.edit_button.pack(side="left", padx=4)
        self.clear_button = ttk.Button(buttons, text="Clear", command=self.clear_form)
        self.clear_button.pack(side="left", padx=4)
        self.update_button_states()

        columns = (
            "ProductName",
            "Description",
            "Vendor",
            "PurchaseDate",
            "PurchaseMode",
            "Quantity",
            "CostPrice"
        )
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

    def add_product(self):
        values = self.valid_values()
        if not values:
            return
        product_id = db.next_id("Products", "ProductID", "P")
        db.insert(
            "Products",
            {
                "ProductID": product_id,
                "ProductName": self.name_var.get().strip(),
                "Description": self.description_var.get().strip(),
                "VendorID": values["vendor_id"],
                "PurchaseDate": values["purchase_date"],
                "PurchaseMode": values["purchase_mode"],
                "Quantity": values["quantity"],
                "CostPrice": values["cost_price"],
                "Active": "Y",
                "CreatedDate": datetime.now().isoformat(timespec="seconds"),
            },
        )
        ledger.upsert_product_entry(product_id, values["quantity"], values["cost_price"])
        messagebox.showinfo("Success", "Product added successfully")
        self.clear_form()
        self.refresh()

    def edit_product(self):
        if not self.selected_id:
            messagebox.showwarning("Select Product", "Select a product to edit")
            return
        values = self.valid_values()
        if not values:
            return
        db.update(
            "Products",
            "ProductID",
            self.selected_id,
            {
                "ProductName": self.name_var.get().strip(),
                "Description": self.description_var.get().strip(),
                "VendorID": values["vendor_id"],
                "PurchaseDate": values["purchase_date"],
                "PurchaseMode": values["purchase_mode"],
                "Quantity": values["quantity"],
                "CostPrice": values["cost_price"],
            },
        )
        ledger.upsert_product_entry(self.selected_id, values["quantity"], values["cost_price"])
        messagebox.showinfo("Success", "Product updated successfully")
        self.clear_form()
        self.refresh()

    def valid_values(self):
        if not self.name_var.get().strip():
            messagebox.showerror("Validation", "Product name is required")
            return None
        if not self.vendor_var.get():
            messagebox.showerror("Validation", "Vendor is required")
            return None
        try:
            quantity = float(self.quantity_var.get())
            cost_price = float(self.cost_var.get())
        except ValueError:
            messagebox.showerror("Validation", "Quantity and cost price must be numbers")
            return None
        if quantity < 0:
            messagebox.showerror("Validation", "Quantity cannot be negative")
            return None
        if cost_price < 0:
            messagebox.showerror("Validation", "Cost price cannot be negative")
            return None
        return {
            "vendor_id": self.vendor_map[self.vendor_var.get()],
            "purchase_date": self.purchase_date_var.get().strip() or datetime.now().strftime("%Y-%m-%d"),
            "purchase_mode": self.purchase_mode_var.get().strip() or "Cash",
            "quantity": quantity,
            "cost_price": cost_price,
        }

    def refresh(self):
        vendors = [row for row in db.get_all("Vendors") if row.get("Active", "Y") == "Y"]
        self.vendor_map = {
            f"{row['VendorName']} ({row['VendorID']})": row["VendorID"]
            for row in vendors
        }
        self.vendor_combo["values"] = sorted(self.vendor_map.keys())
        vendor_names = {row["VendorID"]: row["VendorName"] for row in db.get_all("Vendors")}
        query = self.search_var.get().strip().lower()

        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in db.get_all("Products"):
            values = (
                row["ProductName"],
                row.get("Description", ""),
                vendor_names.get(row["VendorID"], ""),
                row.get("PurchaseDate", ""),
                row.get("PurchaseMode", ""),
                row["Quantity"],
                row["CostPrice"],
                row["ProductID"],
            )
            if query and not any(query in str(value).lower() for value in values):
                continue
            self.tree.insert("", "end", values=values)

    def on_select(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        product_id = self.tree.item(selected[0])["values"][7]
        product = db.find_by_id("Products", "ProductID", product_id)
        if not product:
            return
        vendor_names = {row["VendorID"]: row["VendorName"] for row in db.get_all("Vendors")}
        self.selected_id = product_id
        self.name_var.set(product["ProductName"])
        self.description_var.set(product.get("Description", ""))
        self.vendor_var.set(f"{vendor_names.get(product['VendorID'], '')} ({product['VendorID']})")
        self.purchase_date_var.set(product.get("PurchaseDate", datetime.now().strftime("%Y-%m-%d")))
        self.purchase_mode_var.set(product.get("PurchaseMode", "Cash"))
        self.quantity_var.set(product["Quantity"])
        self.cost_var.set(product["CostPrice"])
        self.update_button_states()

    def clear_form(self):
        self.selected_id = None
        self.name_var.set("")
        self.description_var.set("")
        self.vendor_var.set("")
        self.purchase_date_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.purchase_mode_var.set("Cash")
        self.quantity_var.set("")
        self.cost_var.set("")
        self.update_button_states()

    def update_button_states(self):
        has_selection = self.selected_id is not None
        self.add_button.config(state="disabled" if has_selection else "normal")
        self.edit_button.config(state="normal" if has_selection else "disabled")
