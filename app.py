import tkinter as tk
from tkinter import ttk

from ui.customer_tab import CustomerTab
from ui.dashboard_tab import DashboardTab
from ui.inventory_tab import InventoryTab
from ui.invoice_tab import InvoiceTab
from ui.product_tab import ProductTab
from ui.vendor_tab import VendorTab


class InvoiceApplication(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Invoice App")
        self.geometry("1200x750")

        style = ttk.Style()
        style.configure("Treeview", rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.dashboard_tab = DashboardTab(self.notebook)
        self.customer_tab = CustomerTab(self.notebook)
        self.vendor_tab = VendorTab(self.notebook)
        self.product_tab = ProductTab(self.notebook)
        self.invoice_tab = InvoiceTab(self.notebook)
        self.inventory_tab = InventoryTab(self.notebook)

        self.notebook.add(self.dashboard_tab, text="Dashboard")
        self.notebook.add(self.customer_tab, text="Customers")
        self.notebook.add(self.vendor_tab, text="Vendors")
        self.notebook.add(self.product_tab, text="Products")
        self.notebook.add(self.invoice_tab, text="Invoices")
        self.notebook.add(self.inventory_tab, text="Ledger")

        self.notebook.bind("<<NotebookTabChanged>>", self.refresh_current_tab)

    def refresh_current_tab(self, _event=None):
        tab = self.notebook.nametowidget(self.notebook.select())
        if hasattr(tab, "refresh"):
            tab.refresh()


if __name__ == "__main__":
    app = InvoiceApplication()
    app.mainloop()
