"""
PDF Generator for Sujan Dry Fruits order receipts.
Uses reportlab to create professional order PDFs.
"""

import os
import logging
from datetime import datetime

logger = logging.getLogger("sujan_bot")

PDFS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../pdfs")
MERCHANT_NAME = "Sujan Dry Foods"
MERCHANT_ADDRESS = "Your Shop Address Here, City - 700001\nPhone: +916289983761"
UPI_ID = "debankamvlsi-1@okhdfcbank"


def generate_order_pdf(state: dict, phone: str) -> str | None:
    """Generate a PDF order receipt and return its filepath."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    except ImportError:
        logger.warning("reportlab not installed. Skipping PDF generation.")
        return None

    os.makedirs(PDFS_DIR, exist_ok=True)
    order_id = state.get("order_id", "UNKNOWN")
    filename = f"order_{order_id}_{phone[-4:]}.pdf"
    filepath = os.path.join(PDFS_DIR, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ──────────────────────────────────────────────────────────────
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=22, textColor=colors.HexColor("#8B4513"),
        spaceAfter=4, alignment=TA_CENTER
    )
    sub_style = ParagraphStyle(
        "Sub", parent=styles["Normal"],
        fontSize=10, textColor=colors.grey,
        alignment=TA_CENTER, spaceAfter=2
    )
    story.append(Paragraph(f"🌰 {MERCHANT_NAME}", title_style))
    for line in MERCHANT_ADDRESS.split("\n"):
        story.append(Paragraph(line, sub_style))

    story.append(Spacer(1, 0.3*cm))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#8B4513")))
    story.append(Spacer(1, 0.3*cm))

    # ── Order Receipt label ──────────────────────────────────────────────────
    receipt_style = ParagraphStyle(
        "Receipt", parent=styles["Heading2"],
        fontSize=14, textColor=colors.HexColor("#5C3317"),
        alignment=TA_CENTER, spaceAfter=8
    )
    story.append(Paragraph("ORDER RECEIPT", receipt_style))

    # ── Order Info Table ─────────────────────────────────────────────────────
    date_str = datetime.now().strftime("%d-%m-%Y  %H:%M")
    info_data = [
        ["Order ID",    order_id],
        ["Date",        date_str],
        ["Customer Ph", phone],
    ]
    info_table = Table(info_data, colWidths=[4*cm, 12*cm])
    info_table.setStyle(TableStyle([
        ("FONTNAME",    (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE",    (0,0), (-1,-1), 10),
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("TEXTCOLOR",   (0,0), (0,-1), colors.HexColor("#8B4513")),
        ("BOTTOMPADDING",(0,0),(-1,-1), 4),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.4*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
    story.append(Spacer(1, 0.4*cm))

    # ── Order For ────────────────────────────────────────────────────────────
    section_style = ParagraphStyle(
        "Section", parent=styles["Heading3"],
        fontSize=12, textColor=colors.HexColor("#5C3317"),
        spaceBefore=6, spaceAfter=4
    )
    story.append(Paragraph("Order For:", section_style))

    order_data = [
        ["Product", "Weight", "Amount"],
        [state.get("product",""), state.get("weight",""), f"₹{state.get('price','')}/-"],
    ]
    order_table = Table(order_data, colWidths=[6*cm, 5*cm, 5*cm])
    order_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0), colors.HexColor("#8B4513")),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,-1), 11),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#FDF5E6"), colors.white]),
        ("GRID",         (0,0), (-1,-1), 0.5, colors.lightgrey),
        ("BOTTOMPADDING",(0,0),(-1,-1), 8),
        ("TOPPADDING",   (0,0),(-1,-1), 8),
    ]))
    story.append(order_table)
    story.append(Spacer(1, 0.4*cm))

    # ── Delivery Address ─────────────────────────────────────────────────────
    story.append(Paragraph("Delivery Address:", section_style))
    addr_style = ParagraphStyle(
        "Addr", parent=styles["Normal"],
        fontSize=10, leftIndent=10, spaceAfter=8
    )
    story.append(Paragraph(state.get("address", ""), addr_style))
    story.append(Spacer(1, 0.3*cm))

    # ── Payment Info ─────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Payment Details:", section_style))

    pay_data = [
        ["Payment Via",     "UPI"],
        ["UPI ID",          UPI_ID],
        ["Transaction No.", state.get("txn_id", "")],
        ["Amount Paid",     f"₹{state.get('price','')}/-"],
        ["Date",            date_str],
    ]
    pay_table = Table(pay_data, colWidths=[5*cm, 11*cm])
    pay_table.setStyle(TableStyle([
        ("FONTNAME",    (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE",    (0,0), (-1,-1), 10),
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("TEXTCOLOR",   (0,0), (0,-1), colors.HexColor("#8B4513")),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[colors.HexColor("#FDF5E6"), colors.white]),
    ]))
    story.append(pay_table)

    # ── Footer ───────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.8*cm))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#8B4513")))
    story.append(Spacer(1, 0.3*cm))
    footer_style = ParagraphStyle(
        "Footer", parent=styles["Normal"],
        fontSize=9, textColor=colors.grey, alignment=TA_CENTER
    )
    story.append(Paragraph("Thank you for shopping with Sujan Dry Foods! 🙏", footer_style))
    story.append(Paragraph("For queries: +916289983761", footer_style))

    doc.build(story)
    logger.info(f"PDF generated: {filepath}")
    return filepath
