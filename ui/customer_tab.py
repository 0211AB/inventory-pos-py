import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from database import db


class CustomerTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.search_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.build_ui()
        self.refresh()

    def build_ui(self):
        form = ttk.LabelFrame(self, text="Customer")
        form.pack(fill="x", padx=10, pady=10)

        self.add_field(form, "Name", self.name_var, 0)
        self.add_field(form, "Phone", self.phone_var, 1)
        self.add_field(form, "Address", self.address_var, 2)

        buttons = ttk.Frame(form)
        buttons.grid(row=3, column=0, columnspan=2, pady=8, sticky="w")
        self.add_button = ttk.Button(buttons, text="Add", command=self.add_customer)
        self.add_button.pack(side="left", padx=4)
        self.edit_button = ttk.Button(buttons, text="Edit", command=self.edit_customer)
        self.edit_button.pack(side="left", padx=4)
        self.deactivate_button = ttk.Button(buttons, text="Activate/Deactivate", command=self.deactivate_customer)
        self.deactivate_button.pack(side="left", padx=4)
        self.clear_button = ttk.Button(buttons, text="Clear", command=self.clear_form)
        self.clear_button.pack(side="left", padx=4)
        self.update_button_states()

        columns = ("CustomerID", "CustomerName", "Phone", "Address", "Active")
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
            self.tree.column(column, width=160, anchor="w")

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def add_field(self, parent, label, variable, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(parent, textvariable=variable, width=45).grid(row=row, column=1, padx=6, pady=4, sticky="w")

    def add_customer(self):
        if not self.valid_values():
            return
        db.insert(
            "Customers",
            {
                "CustomerID": db.next_id("Customers", "CustomerID", "C"),
                "CustomerName": self.name_var.get().strip(),
                "Phone": self.phone_var.get().strip(),
                "Address": self.address_var.get().strip(),
                "Active": "Y",
                "CreatedDate": datetime.now().isoformat(timespec="seconds"),
            },
        )
        messagebox.showinfo("Success", "Customer added successfully")
        self.clear_form()
        self.refresh()

    def edit_customer(self):
        if not self.selected_id:
            messagebox.showwarning("Select Customer", "Select a customer to edit")
            return
        if not self.valid_values():
            return
        db.update(
            "Customers",
            "CustomerID",
            self.selected_id,
            {
                "CustomerName": self.name_var.get().strip(),
                "Phone": self.phone_var.get().strip(),
                "Address": self.address_var.get().strip(),
            },
        )
        messagebox.showinfo("Success", "Customer updated successfully")
        self.refresh()

    def valid_values(self):
        if not self.name_var.get().strip():
            messagebox.showerror("Validation", "Customer name is required")
            return False
        if self.phone_var.get().strip() and not self.phone_var.get().strip().isdigit():
            messagebox.showerror("Validation", "Customer phone must contain only digits")
            return False
        if self.phone_var.get().strip() and not len(self.phone_var.get().strip()) == 10:
            messagebox.showerror("Validation", "Customer phone must be 10 digits")
            return False
        return True

    def deactivate_customer(self):
        if not self.selected_id:
            messagebox.showwarning("Select Customer", "Select a customer to Activate/Deactivate")
            return
        db.deactivate("Customers", "CustomerID", self.selected_id)
        messagebox.showinfo("Success", "Customer status updated successfully")
        self.clear_form()
        self.refresh()

    def refresh(self):
        query = self.search_var.get().strip().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in db.get_all("Customers"):
            values = (row["CustomerID"], row["CustomerName"], row["Phone"], row["Address"], row["Active"])
            if query and not any(query in str(value).lower() for value in values):
                continue
            self.tree.insert("", "end", values=values)

    def on_select(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        customer_id = self.tree.item(selected[0])["values"][0]
        customer = db.find_by_id("Customers", "CustomerID", customer_id)
        if not customer:
            return
        self.selected_id = customer_id
        self.name_var.set(customer["CustomerName"])
        self.phone_var.set(customer["Phone"])
        self.address_var.set(customer["Address"])
        self.update_button_states()

    def clear_form(self):
        self.selected_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.address_var.set("")
        self.update_button_states()

    def update_button_states(self):
        has_selection = self.selected_id is not None
        self.add_button.config(state="disabled" if has_selection else "normal")
        self.edit_button.config(state="normal" if has_selection else "disabled")
        self.deactivate_button.config(state="normal" if has_selection else "disabled")
