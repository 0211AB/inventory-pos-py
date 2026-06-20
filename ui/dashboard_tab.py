import tkinter as tk
from tkinter import ttk

from database import db
from inventory import ledger


class DashboardTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.inventory_cost_var = tk.StringVar(value="0.00")
        self.sales_var = tk.StringVar(value="0.00")
        self.profit_var = tk.StringVar(value="0.00")
        self.invoice_count_var = tk.StringVar(value="0")
        self.product_count_var = tk.StringVar(value="0")
        self.customer_count_var = tk.StringVar(value="0")
        self.vendor_count_var = tk.StringVar(value="0")
        self.units_on_hand_var = tk.StringVar(value="0")
        self.build_ui()
        self.refresh()

    def build_ui(self):
        header = ttk.Frame(self)
        header.pack(fill="x", padx=10, pady=10)

        ttk.Label(header, text="Dashboard", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Button(header, text="Refresh", command=self.refresh).pack(side="right")

        cards = ttk.Frame(self)
        cards.pack(fill="x", padx=10, pady=10)

        self.create_card(cards, "Total Current Inventory Cost", self.inventory_cost_var, 0, 0)
        self.create_card(cards, "Total Sales Made", self.sales_var, 0, 1)
        self.create_card(cards, "Total Profit Made", self.profit_var, 0, 2)
        self.create_card(cards, "Invoices", self.invoice_count_var, 0, 3)
        self.create_card(cards, "Active Products", self.product_count_var, 1, 0)
        self.create_card(cards, "Active Customers", self.customer_count_var, 1, 1)
        self.create_card(cards, "Active Vendors", self.vendor_count_var, 1, 2)
        self.create_card(cards, "Units On Hand", self.units_on_hand_var, 1, 3)

        table_frame = ttk.LabelFrame(self, text="Monthly Sales & Profit")
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("Month", "Revenue", "Profit")
        self.search_var = tk.StringVar()
        search_frame = ttk.Frame(table_frame)
        search_frame.pack(fill="x", padx=6, pady=(6, 0))
        ttk.Label(search_frame, text="Search:").pack(side="left", padx=(0, 6))
        ttk.Entry(search_frame, textvariable=self.search_var).pack(side="left", fill="x", expand=True)
        self.search_var.trace_add("write", lambda *_: self.refresh())

        self.monthly_tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        for column in columns:
            self.monthly_tree.heading(column, text=column, anchor="w")
            self.monthly_tree.column(column, width=180, anchor="w")

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.monthly_tree.yview)
        self.monthly_tree.configure(yscrollcommand=y_scroll.set)

        self.monthly_tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        y_scroll.pack(side="right", fill="y", pady=6)

        for column in range(4):
            cards.columnconfigure(column, weight=1)
        for row in range(2):
            cards.rowconfigure(row, weight=1)

    def create_card(self, parent, title, variable, row, column):
        frame = ttk.LabelFrame(parent, text=title)
        frame.grid(row=row, column=column, padx=5, pady=5, sticky="nsew")
        ttk.Label(frame, textvariable=variable, font=("Segoe UI", 16, "bold"), anchor="w").pack(
            fill="x",
            padx=12,
            pady=14,
        )

    def refresh(self):
        summary = self.build_summary()
        self.inventory_cost_var.set(self.money(summary["inventory_cost"]))
        self.sales_var.set(self.money(summary["sales"]))
        self.profit_var.set(self.money(summary["profit"]))
        self.invoice_count_var.set(str(summary["invoice_count"]))
        self.product_count_var.set(str(summary["active_products"]))
        self.customer_count_var.set(str(summary["active_customers"]))
        self.vendor_count_var.set(str(summary["active_vendors"]))
        self.units_on_hand_var.set(self.number(summary["units_on_hand"]))

        query = self.search_var.get().strip().lower()
        for item in self.monthly_tree.get_children():
            self.monthly_tree.delete(item)
        for month, sales, profit in summary["monthly_summary"]:
            values = (month, self.money(sales), self.money(profit))
            if query and not any(query in str(value).lower() for value in values):
                continue
            self.monthly_tree.insert("", "end", values=values)

    def build_summary(self):
        customers = db.get_all("Customers")
        vendors = db.get_all("Vendors")
        products = db.get_all("Products")
        invoices = db.get_all("Invoices")
        invoice_items = db.get_all("InvoiceItems")

        product_map = {row["ProductID"]: row for row in products}
        customer_map = {row["CustomerID"]: row for row in customers}

        inventory_rows = []
        inventory_cost = 0.0
        units_on_hand = 0.0
        for product in products:
            stock = ledger.get_stock(product["ProductID"])
            cost_price = self.to_float(product.get("CostPrice"))
            value = stock * cost_price
            inventory_cost += value
            units_on_hand += stock
            inventory_rows.append(
                {
                    "product_id": product["ProductID"],
                    "product_name": product["ProductName"],
                    "stock": stock,
                    "cost_price": cost_price,
                    "value": value,
                }
            )

        product_sales = {}
        sales = 0.0
        profit = 0.0
        monthly_summary = {}
        invoice_date_map = {row["InvoiceID"]: row.get("InvoiceDate", "") for row in invoices}
        invoice_discount_map = {row["InvoiceID"]: self.to_float(row.get("Discount")) for row in invoices}

        for invoice_id, invoice_items_for_invoice in self.group_invoice_items(invoice_items):
            invoice_discount = invoice_discount_map.get(invoice_id, 0.0)
            subtotal = 0.0
            per_item_sales = {}

            for item in invoice_items_for_invoice:
                product = product_map.get(item["ProductID"], {})
                quantity = self.to_float(item.get("Quantity"))
                sale_price = self.to_float(item.get("SalePrice"))
                line_sales = quantity * sale_price
                subtotal += line_sales
                per_item_sales[item["ItemID"]] = {
                    "product": product,
                    "quantity": quantity,
                    "sale_price": sale_price,
                    "line_sales": line_sales,
                }

            for item in invoice_items_for_invoice:
                item_id = item["ItemID"]
                item_data = per_item_sales.get(item_id, {})
                if not item_data:
                    continue
                product = item_data["product"]
                quantity = item_data["quantity"]
                sale_price = item_data["sale_price"]
                line_sales = item_data["line_sales"]
                cost_price = self.to_float(product.get("CostPrice"))

                discount_share = 0.0
                if subtotal > 0 and invoice_discount > 0:
                    discount_share = invoice_discount * (line_sales / subtotal)

                adjusted_sales = max(0.0, line_sales - discount_share)
                adjusted_profit = adjusted_sales - (quantity * cost_price)

                sales += adjusted_sales
                profit += adjusted_profit

                row = product_sales.setdefault(
                    item["ProductID"],
                    {
                        "product_id": item["ProductID"],
                        "product_name": product.get("ProductName", ""),
                        "quantity": 0.0,
                        "sales": 0.0,
                        "profit": 0.0,
                    },
                )
                row["quantity"] += quantity
                row["sales"] += adjusted_sales
                row["profit"] += adjusted_profit

                invoice_date = str(invoice_date_map.get(invoice_id, ""))
                if "T" in invoice_date:
                    invoice_date = invoice_date.split("T", 1)[0]
                if " " in invoice_date:
                    invoice_date = invoice_date.split(" ", 1)[0]
                month = invoice_date[:7] if len(invoice_date) >= 7 else invoice_date
                month_data = monthly_summary.setdefault(
                    month,
                    {"sales": 0.0, "profit": 0.0},
                )
                month_data["sales"] += adjusted_sales
                month_data["profit"] += adjusted_profit

        monthly_rows = []
        for month in sorted(monthly_summary):
            monthly_rows.append(
                (
                    month,
                    monthly_summary[month]["sales"],
                    monthly_summary[month]["profit"],
                )
            )

        return {
            "customers": customers,
            "vendors": vendors,
            "products": products,
            "invoices": invoices,
            "invoice_items": invoice_items,
            "product_map": product_map,
            "customer_map": customer_map,
            "inventory_rows": inventory_rows,
            "product_sales": list(product_sales.values()),
            "inventory_cost": inventory_cost,
            "sales": sales,
            "profit": profit,
            "invoice_count": len(invoices),
            "active_products": len([row for row in products if row.get("Active", "Y") == "Y"]),
            "active_customers": len([row for row in customers if row.get("Active", "Y") == "Y"]),
            "active_vendors": len([row for row in vendors if row.get("Active", "Y") == "Y"]),
            "units_on_hand": units_on_hand,
            "monthly_summary": monthly_rows,
        }

    def group_invoice_items(self, invoice_items):
        grouped = {}
        for item in invoice_items:
            invoice_id = item.get("InvoiceID")
            grouped.setdefault(invoice_id, []).append(item)
        return grouped.items()

    def to_float(self, value):
        try:
            return float(value or 0)
        except ValueError:
            return 0.0

    def money(self, value):
        return f"{self.to_float(value):,.2f}"

    def number(self, value):
        return f"{self.to_float(value):,.2f}"
