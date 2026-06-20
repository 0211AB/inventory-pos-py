import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from database import db


class VendorTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.search_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.build_ui()
        self.refresh()

    def build_ui(self):
        form = ttk.LabelFrame(self, text="Vendor")
        form.pack(fill="x", padx=10, pady=10)

        ttk.Label(form, text="Name").grid(row=0, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.name_var, width=45).grid(row=0, column=1, padx=6, pady=4, sticky="w")
        ttk.Label(form, text="Phone").grid(row=1, column=0, padx=6, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.phone_var, width=45).grid(row=1, column=1, padx=6, pady=4, sticky="w")

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=2, pady=8, sticky="w")
        self.add_button = ttk.Button(buttons, text="Add", command=self.add_vendor)
        self.add_button.pack(side="left", padx=4)
        self.edit_button = ttk.Button(buttons, text="Edit", command=self.edit_vendor)
        self.edit_button.pack(side="left", padx=4)
        self.deactivate_button = ttk.Button(buttons, text="Activate/Deactivate", command=self.deactivate_vendor)
        self.deactivate_button.pack(side="left", padx=4)
        self.clear_button = ttk.Button(buttons, text="Clear", command=self.clear_form)
        self.clear_button.pack(side="left", padx=4)
        self.update_button_states()

        columns = ("VendorID", "VendorName", "Phone", "Active")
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
            self.tree.column(column, width=170, anchor="w")

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def add_vendor(self):
        if not self.valid_values():
            return
        db.insert(
            "Vendors",
            {
                "VendorID": db.next_id("Vendors", "VendorID", "V"),
                "VendorName": self.name_var.get().strip(),
                "Phone": self.phone_var.get().strip(),
                "Active": "Y",
                "CreatedDate": datetime.now().isoformat(timespec="seconds"),
            },
        )
        messagebox.showinfo("Success", "Vendor added successfully")
        self.clear_form()
        self.refresh()

    def edit_vendor(self):
        if not self.selected_id:
            messagebox.showwarning("Select Vendor", "Select a vendor to edit")
            return
        if not self.valid_values():
            return
        db.update(
            "Vendors",
            "VendorID",
            self.selected_id,
            {
                "VendorName": self.name_var.get().strip(),
                "Phone": self.phone_var.get().strip(),
            },
        )
        messagebox.showinfo("Success", "Vendor updated successfully")
        self.refresh()

    def valid_values(self):
        if not self.name_var.get().strip():
            messagebox.showerror("Validation", "Vendor name is required")
            return False
        if self.phone_var.get().strip() and not self.phone_var.get().strip().isdigit():
            messagebox.showerror("Validation", "Vendor phone must contain only digits")
            return False
        if self.phone_var.get().strip() and not len(self.phone_var.get().strip()) == 10:
            messagebox.showerror("Validation", "Vendor phone must be 10 digits")
            return False
        return True

    def deactivate_vendor(self):
        if not self.selected_id:
            messagebox.showwarning("Select Vendor", "Select a vendor to Activate/Deactivate")
            return
        db.deactivate("Vendors", "VendorID", self.selected_id)
        messagebox.showinfo("Success", "Vendor status updated successfully")
        self.clear_form()
        self.refresh()

    def refresh(self):
        query = self.search_var.get().strip().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in db.get_all("Vendors"):
            values = (row["VendorID"], row["VendorName"], row["Phone"], row["Active"])
            if query and not any(query in str(value).lower() for value in values):
                continue
            self.tree.insert("", "end", values=values)

    def on_select(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        vendor_id = self.tree.item(selected[0])["values"][0]
        vendor = db.find_by_id("Vendors", "VendorID", vendor_id)
        if not vendor:
            return
        self.selected_id = vendor_id
        self.name_var.set(vendor["VendorName"])
        self.phone_var.set(vendor["Phone"])
        self.update_button_states()

    def clear_form(self):
        self.selected_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.update_button_states()

    def update_button_states(self):
        has_selection = self.selected_id is not None
        self.add_button.config(state="disabled" if has_selection else "normal")
        self.edit_button.config(state="normal" if has_selection else "disabled")
        self.deactivate_button.config(state="normal" if has_selection else "disabled")
