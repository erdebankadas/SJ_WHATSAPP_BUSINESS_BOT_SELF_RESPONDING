import os
from datetime import datetime

BASE     = os.path.dirname(os.path.abspath(__file__))
PDFS_DIR = os.path.join(BASE, "../pdfs")
UPI_ID   = "debankamvlsi-1@okhdfcbank"
MERCHANT = "Sujan Dry Foods"
SHOP_ADDR= "Your Shop Address, City - 700001"
PHONE    = "+916289983761"          # Support phone shown in PDF
SUPPORT  = "+916289983761"          # Same or different support number

def generate_pdf(state, phone):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer,
            Table, TableStyle, HRFlowable, KeepTogether
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
    except ImportError:
        print("reportlab not installed. Run: pip install reportlab")
        return None

    os.makedirs(PDFS_DIR, exist_ok=True)
    order_id = state.get("order_id", "UNKNOWN")
    filepath = os.path.join(PDFS_DIR, f"order_{order_id}.pdf")

    doc = SimpleDocTemplate(
        filepath, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    BROWN  = colors.HexColor("#8B4513")
    LIGHT  = colors.HexColor("#FDF5E6")
    story  = []

    # ── Helper styles ────────────────────────────────────────────────────────
    def para(txt, fs=10, bold=False, color=colors.black, align=TA_LEFT, space=4):
        return Paragraph(txt, ParagraphStyle(
            "p", parent=styles["Normal"],
            fontSize=fs,
            fontName="Helvetica-Bold" if bold else "Helvetica",
            textColor=color, alignment=align, spaceAfter=space,
            leading=fs + 4,          # line height = font + 4 → prevents overlap
            wordWrap="CJK",
        ))

    def center(txt, fs=10, bold=False, color=colors.black):
        return para(txt, fs, bold, color, TA_CENTER)

    # ── Header ───────────────────────────────────────────────────────────────
    story += [
        center(MERCHANT,  20, True,  BROWN),
        center(SHOP_ADDR, 9,  False, colors.grey),
        center(f"Support: {SUPPORT}", 9, False, colors.grey),
        Spacer(1, 0.3*cm),
        HRFlowable(width="100%", thickness=2, color=BROWN),
        Spacer(1, 0.2*cm),
        center("ORDER RECEIPT", 14, True, BROWN),
        Spacer(1, 0.2*cm),
    ]

    # ── Order Info ───────────────────────────────────────────────────────────
    now = datetime.now().strftime("%d-%m-%Y  %H:%M")
    info_data = [
        ["Order ID",    state.get("order_id", "")],
        ["Date",        state.get("date", now)],
        ["Name",        state.get("cust_name", "")],
        ["Mobile",      state.get("cust_mobile", "")],
        ["OTP",         state.get("otp", "")],
        ["Support Ph.", SUPPORT],
    ]
    info = Table(info_data, colWidths=[4.5*cm, 12*cm])
    info.setStyle(TableStyle([
        ("FONTNAME",     (0,0), (0,-1), "Helvetica-Bold"),
        ("TEXTCOLOR",    (0,0), (0,-1), BROWN),
        ("FONTSIZE",     (0,0), (-1,-1), 10),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
        ("TOPPADDING",   (0,0), (-1,-1), 3),
        ("VALIGN",       (0,0), (-1,-1), "TOP"),
    ]))
    story += [info, Spacer(1, 0.3*cm)]
    story += [HRFlowable(width="100%", thickness=1, color=colors.lightgrey), Spacer(1, 0.3*cm)]

    # ── Order Details ─────────────────────────────────────────────────────────
    story.append(para("Order Details", 11, True, BROWN))
    story.append(Spacer(1, 0.15*cm))

    order_tbl = Table(
        [
            ["Product", "Weight", "Amount"],
            [
                state.get("product", ""),
                state.get("weight", ""),
                f"Rs.{state.get('price', '')}/-"
            ]
        ],
        colWidths=[6.5*cm, 5.5*cm, 4.5*cm]
    )
    order_tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0),  BROWN),
        ("TEXTCOLOR",    (0,0), (-1,0),  colors.white),
        ("FONTNAME",     (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTNAME",     (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",     (0,0), (-1,-1), 10),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [LIGHT, colors.white]),
        ("GRID",         (0,0), (-1,-1), 0.5, colors.lightgrey),
        ("TOPPADDING",   (0,0), (-1,-1), 8),
        ("BOTTOMPADDING",(0,0), (-1,-1), 8),
    ]))
    story += [order_tbl, Spacer(1, 0.4*cm)]

    # ── Delivery Address (FIXED — uses Paragraph with proper wrapping) ────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
    story.append(Spacer(1, 0.2*cm))
    story.append(para("Delivery Address", 11, True, BROWN))

    addr_text = state.get("address", "").replace("\n", "<br/>")
    addr_style = ParagraphStyle(
        "addr",
        parent=styles["Normal"],
        fontSize=10,
        fontName="Helvetica",
        leftIndent=10,
        rightIndent=10,
        spaceAfter=8,
        leading=16,          # generous line height to prevent overlap
        wordWrap="CJK",
        textColor=colors.HexColor("#333333"),
    )
    # Wrap address in a fixed-width table so long text never overflows
    addr_tbl = Table(
        [[Paragraph(addr_text, addr_style)]],
        colWidths=[16.5*cm]
    )
    addr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), LIGHT),
        ("BOX",        (0,0), (-1,-1), 0.5, colors.lightgrey),
        ("TOPPADDING", (0,0), (-1,-1), 8),
        ("BOTTOMPADDING",(0,0),(-1,-1),8),
        ("LEFTPADDING",(0,0),(-1,-1), 10),
        ("RIGHTPADDING",(0,0),(-1,-1),10),
    ]))
    story += [addr_tbl, Spacer(1, 0.4*cm)]

    # ── Payment Details ───────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
    story.append(Spacer(1, 0.2*cm))
    story.append(para("Payment Details", 11, True, BROWN))
    story.append(Spacer(1, 0.15*cm))

    pay_data = [
        ["Payment Via",     "UPI"],
        ["UPI ID",          UPI_ID],
        ["Transaction No.", state.get("txn_id", "")],
        ["Amount Paid",     f"Rs.{state.get('price', '')}/-"],
        ["Date",            state.get("date", now)],
    ]
    pay = Table(pay_data, colWidths=[5*cm, 11.5*cm])
    pay.setStyle(TableStyle([
        ("FONTNAME",     (0,0), (0,-1),  "Helvetica-Bold"),
        ("FONTNAME",     (1,0), (1,-1),  "Helvetica"),
        ("TEXTCOLOR",    (0,0), (0,-1),  BROWN),
        ("FONTSIZE",     (0,0), (-1,-1), 10),
        ("ROWBACKGROUNDS",(0,0),(-1,-1), [LIGHT, colors.white]),
        ("BOTTOMPADDING",(0,0), (-1,-1), 6),
        ("TOPPADDING",   (0,0), (-1,-1), 6),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("GRID",         (0,0), (-1,-1), 0.3, colors.lightgrey),
    ]))
    story += [pay, Spacer(1, 0.8*cm)]

    # ── Footer ────────────────────────────────────────────────────────────────
    story += [
        HRFlowable(width="100%", thickness=2, color=BROWN),
        Spacer(1, 0.3*cm),
        center("Thank you for shopping with Sujan Dry Foods! 🙏", 9, False, colors.grey),
        center(f"For support: {SUPPORT}", 9, False, colors.grey),
    ]

    doc.build(story)
    return filepath
