from __future__ import annotations

import os
from datetime import datetime, timedelta

from database import ExcelDB
from inventory import ledger
from invoice import invoice_service


DATA_FILE = "data.xlsx"

CUSTOMERS = [
    ("C0001", "Aarav Sharma", "9876543210", "12, Green Park, Delhi"),
    ("C0002", "Diya Patel", "9123456780", "45, Lotus Colony, Ahmedabad"),
    ("C0003", "Rohan Mehta", "9012345678", "88, Gulmohar Road, Mumbai"),
    ("C0004", "Neha Kapoor", "9988776655", "7, Raj Nagar, Jaipur"),
    ("C0005", "Kabir Singh", "9765432109", "21, Rose Street, Bengaluru"),
    ("C0006", "Ananya Iyer", "9654321098", "55, Lake View, Chennai"),
    ("C0007", "Arjun Verma", "9543210987", "34, Park Avenue, Pune"),
    ("C0008", "Meera Reddy", "9432109876", "62, Market Lane, Hyderabad"),
    ("C0009", "Ishaan Khan", "9321098765", "9, Hill Top, Kolkata"),
    ("C0010", "Saanvi Desai", "9210987654", "18, Sukhdev Vihar, Delhi"),
    ("C0011", "Vihaan Rao", "9109876543", "74, Shalimar, Lucknow"),
    ("C0012", "Kavya Nair", "9098765432", "28, Main Road, Kochi"),
    ("C0013", "Aditya Joshi", "8987654321", "13, Silver Oak, Nagpur"),
    ("C0014", "Mira Malhotra", "8876543210", "41, Central Avenue, Chandigarh"),
    ("C0015", "Ritvik Bhatia", "8765432109", "67, Gulshan, Noida"),
    ("C0016", "Tanisha Agarwal", "8654321098", "14, New Colony, Indore"),
    ("C0017", "Yash Thakur", "8543210987", "50, Peace Road, Bhopal"),
    ("C0018", "Pooja Sen", "8432109876", "29, Hill Side, Dehradun"),
    ("C0019", "Nikhil Dutta", "8321098765", "3, Ashok Vihar, Surat"),
    ("C0020", "Aditi Choudhary", "8210987654", "16, Garden Street, Vadodara"),
]

VENDORS = [
    ("V0001", "Metro Supplies", "9900112233"),
    ("V0002", "Prime Trade Co.", "9800112234"),
    ("V0003", "BlueStar Wholesale", "9700112235"),
    ("V0004", "Global Goods Ltd.", "9600112236"),
    ("V0005", "Urban Market Hub", "9500112237"),
    ("V0006", "Evergreen Distributors", "9400112238"),
    ("V0007", "Northway Traders", "9300112239"),
    ("V0008", "SilverLine Imports", "9200112240"),
    ("V0009", "TopChoice Vendors", "9100112241"),
    ("V0010", "Royal Stock House", "9000112242"),
]

PRODUCTS = [
    ("P0001", "Wireless Mouse", "Ergonomic wireless mouse", "V0001", 45, 350.0),
    ("P0002", "USB-C Cable", "Fast charging USB-C cable", "V0001", 60, 180.0),
    ("P0003", "Laptop Stand", "Aluminum laptop stand", "V0002", 35, 950.0),
    ("P0004", "Notebook Set", "A5 ruled notebook pack", "V0002", 80, 220.0),
    ("P0005", "Desk Lamp", "LED desk lamp", "V0003", 30, 650.0),
    ("P0006", "Office Chair", "Mesh office chair", "V0003", 18, 4200.0),
    ("P0007", "Webcam", "1080p webcam", "V0004", 22, 1400.0),
    ("P0008", "Keyboard", "Mechanical keyboard", "V0004", 28, 1100.0),
    ("P0009", "Monitor Arm", "Dual monitor arm", "V0005", 15, 1800.0),
    ("P0010", "Printer Paper", "A4 copier paper", "V0005", 120, 450.0),
    ("P0011", "Pens Pack", "Pack of 10 pens", "V0006", 100, 90.0),
    ("P0012", "Markers", "Assorted marker set", "V0006", 55, 170.0),
    ("P0013", "File Folder", "Expandable file folder", "V0007", 90, 70.0),
    ("P0014", "Sticky Notes", "Color sticky notes", "V0007", 70, 55.0),
    ("P0015", "Coffee Mug", "Ceramic office mug", "V0008", 40, 160.0),
    ("P0016", "Travel Bottle", "Insulated water bottle", "V0008", 25, 260.0),
    ("P0017", "Power Bank", "10000mAh power bank", "V0009", 20, 1200.0),
    ("P0018", "Headphones", "Bluetooth over-ear headphones", "V0009", 12, 2300.0),
    ("P0019", "Projector", "Portable projector", "V0010", 8, 7800.0),
    ("P0020", "Tablet Stand", "Foldable tablet stand", "V0010", 18, 420.0),
    ("P0021", "Wireless Earbuds", "Noise-canceling earbuds", "V0001", 16, 1500.0),
    ("P0022", "HDMI Cable", "4K HDMI cable", "V0001", 50, 240.0),
    ("P0023", "External SSD", "1TB external SSD", "V0002", 10, 5200.0),
    ("P0024", "USB Hub", "7-port USB hub", "V0002", 24, 980.0),
    ("P0025", "Desk Organizer", "Wooden desk organizer", "V0003", 26, 520.0),
    ("P0026", "Whiteboard", "Magnetic whiteboard", "V0003", 12, 1800.0),
    ("P0027", "Document Scanner", "Portable scanner", "V0004", 9, 6500.0),
    ("P0028", "Phone Holder", "Adjustable phone holder", "V0004", 34, 310.0),
    ("P0029", "Label Printer", "Compact label printer", "V0005", 7, 4200.0),
    ("P0030", "Photo Frame", "Glass photo frame", "V0005", 28, 300.0),
    ("P0031", "Backpack", "Laptop backpack", "V0006", 30, 950.0),
    ("P0032", "Umbrella", "Compact umbrella", "V0006", 48, 180.0),
    ("P0033", "Bottle Set", "Set of 2 bottles", "V0007", 22, 260.0),
    ("P0034", "Sunglasses", "UV protection sunglasses", "V0007", 18, 420.0),
    ("P0035", "Smart Speaker", "Voice assistant speaker", "V0008", 11, 2100.0),
    ("P0036", "Fitness Band", "Heart rate tracker", "V0008", 16, 1700.0),
    ("P0037", "Portable Fan", "USB portable fan", "V0009", 21, 640.0),
    ("P0038", "Mini Lamp", "Battery lamp", "V0009", 27, 200.0),
    ("P0039", "Desk Clock", "Digital desk clock", "V0010", 19, 350.0),
    ("P0040", "Wall Calendar", "2026 wall calendar", "V0010", 36, 150.0),
    ("P0041", "Laptop Sleeve", "Neoprene sleeve", "V0001", 29, 470.0),
    ("P0042", "Flash Drive", "64GB flash drive", "V0001", 44, 420.0),
    ("P0043", "Bluetooth Mouse", "Compact Bluetooth mouse", "V0002", 23, 560.0),
    ("P0044", "Tablet Cover", "Leather tablet cover", "V0002", 35, 380.0),
    ("P0045", "Air Purifier", "Small air purifier", "V0003", 10, 3200.0),
    ("P0046", "Cable Organizer", "Cable management box", "V0003", 42, 220.0),
    ("P0047", "Laser Pointer", "Presentation laser pointer", "V0004", 18, 250.0),
    ("P0048", "Conference Kit", "Meeting kit bundle", "V0004", 14, 980.0),
    ("P0049", "Safety Lock", "Steel locker lock", "V0005", 31, 300.0),
    ("P0050", "Doormat", "Non-slip doormat", "V0005", 27, 260.0),
]

INVOICE_ITEMS = [
    ("C0001", [("P0001", 2), ("P0003", 1), ("P0015", 3)]),
    ("C0002", [("P0007", 1), ("P0010", 5), ("P0021", 1)]),
    ("C0003", [("P0009", 1), ("P0012", 2), ("P0023", 1)]),
    ("C0004", [("P0018", 1), ("P0025", 2), ("P0031", 1)]),
    ("C0005", [("P0004", 4), ("P0011", 6), ("P0037", 2)]),
    ("C0006", [("P0027", 1), ("P0035", 1), ("P0042", 3)]),
    ("C0007", [("P0006", 1), ("P0029", 1), ("P0045", 1)]),
    ("C0008", [("P0017", 1), ("P0033", 2), ("P0048", 1)]),
]


def reset_database() -> None:
    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    global db
    db = ExcelDB()


def seed_customers() -> None:
    for customer_id, name, phone, address in CUSTOMERS:
        db.insert(
            "Customers",
            {
                "CustomerID": customer_id,
                "CustomerName": name,
                "Phone": phone,
                "Address": address,
                "Active": "Y",
                "CreatedDate": datetime.now().strftime("%Y-%m-%d"),
            },
        )


def seed_vendors() -> None:
    for vendor_id, name, phone in VENDORS:
        db.insert(
            "Vendors",
            {
                "VendorID": vendor_id,
                "VendorName": name,
                "Phone": phone,
                "Active": "Y",
                "CreatedDate": datetime.now().strftime("%Y-%m-%d"),
            },
        )


def seed_products() -> None:
    for product_id, name, description, vendor_id, quantity, cost_price in PRODUCTS:
        db.insert(
            "Products",
            {
                "ProductID": product_id,
                "ProductName": name,
                "Description": description,
                "VendorID": vendor_id,
                "Quantity": quantity,
                "CostPrice": cost_price,
                "Active": "Y",
                "CreatedDate": datetime.now().strftime("%Y-%m-%d"),
            },
        )
        ledger.upsert_product_entry(product_id, quantity, cost_price)


def seed_invoices() -> None:
    base_date = datetime(2026, 1, 1)
    for index, (customer_id, items) in enumerate(INVOICE_ITEMS, start=1):
        invoice_date = (base_date + timedelta(days=(index - 1) * 9)).strftime("%Y-%m-%d")
        line_items = []
        for product_id, quantity in items:
            product = db.find_by_id("Products", "ProductID", product_id) or {}
            sale_price = float(product.get("CostPrice", 0) or 0) * 1.5
            line_items.append(
                {
                    "product_id": product_id,
                    "quantity": quantity,
                    "sale_price": round(sale_price, 2),
                }
            )

        shipping = {
            "tracking_number": f"TRK{index:03d}",
            "shipping_details": f"Shipment for invoice {index}",
            "shipping_cost": round(50 + index * 5, 2),
            "bill_to_customer": "Y" if index % 2 == 0 else "N",
        }
        invoice = invoice_service.create_invoice(customer_id, line_items, shipping=shipping)
        invoice_id = invoice["header"]["InvoiceID"]
        db.update(
            "Invoices",
            "InvoiceID",
            invoice_id,
            {"InvoiceDate": invoice_date},
        )


def main() -> None:
    reset_database()
    seed_customers()
    seed_vendors()
    seed_products()
    seed_invoices()
    print(f"Seed data created successfully in {DATA_FILE}")
    print(f"Customers: {len(CUSTOMERS)}")
    print(f"Vendors: {len(VENDORS)}")
    print(f"Products: {len(PRODUCTS)}")
    print(f"Invoices: {len(INVOICE_ITEMS)}")


if __name__ == "__main__":
    main()
