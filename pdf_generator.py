from __future__ import annotations

import os
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from database import db
from invoice import invoice_service


if getattr(sys, "frozen", False):
    APP_ROOT = Path(sys.executable).resolve().parent
    BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", APP_ROOT))
else:
    APP_ROOT = Path(__file__).resolve().parent
    BUNDLE_ROOT = APP_ROOT

PDF_DIR = Path(os.getenv("INVOICE_PDF_DIR", APP_ROOT / "pdfs" / "invoices"))
PDF_DIR.mkdir(parents=True, exist_ok=True)

COMPANY_NAME = "Jai Shree Shyam Creations"
COMPANY_PHONE = ""
DEFAULT_LOGO_PATH = BUNDLE_ROOT / "assets" / "logo.jpeg"
if not DEFAULT_LOGO_PATH.exists():
    DEFAULT_LOGO_PATH = APP_ROOT / "assets" / "logo.jpeg"
COMPANY_LOGO_PATH = Path(
    os.getenv("INVOICE_LOGO_PATH", str(DEFAULT_LOGO_PATH))
)


class PDFGenerator:
    def generate_invoice_pdf(self, invoice_id: int) -> str:
        invoice = invoice_service.get_invoice(invoice_id)
        header = invoice["header"]
        items = invoice["items"]
        customer = db.find_by_id("Customers", "CustomerID", header["CustomerID"]) or {}
        products = {row["ProductID"]: row for row in db.get_all("Products")}

        pdf_path = PDF_DIR / f"{header['InvoiceNumber']}.pdf"
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=A4,
            rightMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            topMargin=0.7 * inch,
            bottomMargin=0.7 * inch,
        )

        title_style = ParagraphStyle(
            "InvoiceTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=14,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=4,
        )
        small_style = ParagraphStyle(
            "SmallText",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#475569"),
        )
        footer_style = ParagraphStyle(
            "FooterText",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=11,
            textColor=colors.HexColor("#475569"),
        )
        label_style = ParagraphStyle(
            "LabelText",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#0f172a"),
        )
        body_style = ParagraphStyle(
            "BodyText",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#0f172a"),
        )

        company_name = COMPANY_NAME
        company_phone = COMPANY_PHONE.strip() if COMPANY_PHONE else ""
        company_logo = self._resolve_logo_path()

        invoice_number = str(header.get("InvoiceNumber", ""))
        invoice_date = str(header.get("InvoiceDate", ""))
        customer_name = customer.get("CustomerName", "")
        customer_phone = customer.get("Phone", "")
        customer_address = customer.get("Address", "")

        billing_yes = str(header.get("BillToCustomer", "N")).upper() == "Y"
        shipping_cost = float(header.get("ShippingCost") or 0)
        shipping_tracking = header.get("ShippingTrackingNumber", "")
        shipping_details = header.get("ShippingDetails", "")

        header_table = Table(
            [
                [
                    self._build_company_block(
                        company_name,
                        company_phone,
                        company_logo,
                    ),
                    [
                        Paragraph("INVOICE", title_style),
                        Paragraph(f"Invoice #: {invoice_number}", body_style),
                        Paragraph(f"Date: {invoice_date}", body_style),
                    ],
                ]
            ],
            colWidths=[4.8 * inch, 2.4 * inch],
            repeatRows=1,
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )

        info_table = Table(
            [
                [
                    self._build_section(
                        "Bill To",
                        [
                            Paragraph(customer_name or "", body_style),
                            Paragraph(customer_address or "", small_style),
                            Paragraph(customer_phone or "", small_style),
                        ],
                    ),
                    self._build_section(
                        "Invoice Details",
                        [
                            Paragraph(f"Invoice #: {invoice_number}", body_style),
                            Paragraph(f"Date: {invoice_date}", body_style),
                        ],
                    ),
                ]
            ],
            colWidths=[3.7 * inch, 3.5 * inch],
        )
        info_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )

        table_data = [["#", "Item", "Qty", "Unit Price", "Line Total"]]
        for index, item in enumerate(items, start=1):
            product = products.get(item["ProductID"], {})
            table_data.append(
                [
                    str(index),
                    product.get("ProductName", ""),
                    f"{float(item['Quantity'] or 0):.2f}",
                    f"{float(item['SalePrice'] or 0):.2f}",
                    f"{float(item['LineTotal'] or 0):.2f}",
                ]
            )

        item_table = Table(
            table_data,
            colWidths=[0.6 * inch, 3.3 * inch, 0.7 * inch, 1.0 * inch, 1.1 * inch],
            repeatRows=1,
        )
        item_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )

        subtotal = sum(float(item["LineTotal"] or 0) for item in items)
        invoice_discount = float(invoice["header"].get("Discount") or 0)
        discount_display = max(0.0, invoice_discount)
        shipping_display = shipping_cost if billing_yes else 0.0
        grand_total = subtotal - discount_display + shipping_display

        totals_table = Table(
            [
                [Paragraph("Subtotal", label_style), Paragraph(f"{subtotal:.2f}", body_style)],
                [Paragraph("Discount", label_style), Paragraph(f"-{discount_display:.2f}", body_style)],
                [Paragraph("Shipping", label_style), Paragraph(f"{shipping_display:.2f}", body_style)],
                [Paragraph("Total", label_style), Paragraph(f"{grand_total:.2f}", label_style)],
            ],
            colWidths=[1.8 * inch, 1.4 * inch],
        )
        totals_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
                    ("FONTNAME", (0, 2), (1, 2), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("BACKGROUND", (0, 2), (1, 2), colors.HexColor("#eef2ff")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )

        notes_left = []
        if shipping_tracking or shipping_details:
            notes_left.append(Paragraph(f"Tracking #: {shipping_tracking}", body_style))
            notes_left.append(Paragraph(f"Shipping Details: {shipping_details}", body_style))

        right_column = Table(
            [[totals_table]],
            colWidths=[3.2 * inch],
        )
        right_column.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )

        bottom_table = Table(
            [
                [
                    Table(
                        [[Paragraph("", body_style)]],
                        colWidths=[3.0 * inch],
                    ),
                    right_column,
                ]
            ],
            colWidths=[4.1 * inch, 3.2 * inch],
        )
        bottom_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )

        story = [
            header_table,
            Spacer(1, 0.2 * inch),
            info_table,
            Spacer(1, 0.18 * inch),
            item_table,
            Spacer(1, 0.18 * inch),
            bottom_table,
            Spacer(1, 0.18 * inch),
        ]
        story.extend(notes_left)
        story.append(Spacer(1, 0.1 * inch))
        story.append(
            Paragraph(
                "Thank you for your business.",
                ParagraphStyle(
                    "ThankYou",
                    parent=footer_style,
                    alignment=TA_CENTER,
                ),
            )
        )

        doc.build(story)
        return str(pdf_path)

    def _resolve_logo_path(self) -> Path | None:
        candidates = [
            COMPANY_LOGO_PATH,
            DEFAULT_LOGO_PATH,
            APP_ROOT / "assets" / "logo.jpeg",
            APP_ROOT / "assets" / "logo.jpg",
            APP_ROOT / "assets" / "logo.png",
            BUNDLE_ROOT / "assets" / "logo.jpeg",
            BUNDLE_ROOT / "assets" / "logo.jpg",
            BUNDLE_ROOT / "assets" / "logo.png",
            Path("logo.png"),
            Path("logo.jpg"),
            Path("logo.jpeg"),
            Path("assets/logo.png"),
            Path("assets/logo.jpg"),
            Path("assets/logo.jpeg"),
            Path("images/logo.png"),
            Path("images/logo.jpg"),
            Path("images/logo.jpeg"),
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return None

    def _build_company_block(self, name, phone, logo_path):
        detail_styles = ParagraphStyle(
            "CompanyDetails",
            parent=getSampleStyleSheet()["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#475569"),
        )
        detail_block = [
            Paragraph(
                name,
                ParagraphStyle(
                    "CompanyName",
                    parent=getSampleStyleSheet()["Heading2"],
                    fontName="Helvetica-Bold",
                    fontSize=18,
                    leading=13,
                    textColor=colors.HexColor("#0f172a"),
                ),
            )
        ]
        if phone:
            detail_block.append(Paragraph(phone, detail_styles))

        if logo_path is not None:
            try:
                logo = Image(str(logo_path), width=1.0 * inch, height=0.5 * inch, hAlign="LEFT")
                detail_block.append(Spacer(1, 0.06 * inch))
                detail_block.append(logo)
                return Table(
                    [[detail_block]],
                    colWidths=[4.8 * inch],
                    style=[
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ],
                )
            except Exception:
                pass

        return Table(
            [[detail_block]],
            colWidths=[4.8 * inch],
        )

    def _build_section(self, title, content):
        table = Table(
            [[Paragraph(title, ParagraphStyle(
                "SectionTitle",
                parent=getSampleStyleSheet()["Heading3"],
                fontName="Helvetica-Bold",
                fontSize=10,
                leading=12,
                textColor=colors.HexColor("#0f172a"),
            )), ""],
             *[[item] for item in content]],
            colWidths=[3.2 * inch, 0.3 * inch],
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#f8fafc")),
                    ("GRID", (0, 0), (1, -1), 0.5, colors.HexColor("#e2e8f0")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return table


pdf_generator = PDFGenerator()
