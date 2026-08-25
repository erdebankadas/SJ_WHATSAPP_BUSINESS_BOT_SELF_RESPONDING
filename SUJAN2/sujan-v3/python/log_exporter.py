"""
Log Exporter - exports orders for a given date to Excel
Usage via WhatsApp: send  EXPORTLOGS 2026-06-27
Usage via cmd:      python log_exporter.py 2026-06-27
"""

import os, json
from datetime import datetime

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")
EXPORT_DIR = os.path.join(BASE, "../exports")


def export_logs_to_excel(date_str: str) -> str | None:
    """
    Export orders for date_str (YYYY-MM-DD) to Excel.
    Returns path to generated Excel file, or None if no data.
    """
    try:
        import openpyxl
        from openpyxl.styles import (
            Font, PatternFill, Alignment, Border, Side
        )
    except ImportError:
        print("openpyxl not installed. Run: pip install openpyxl")
        return None

    # ── Validate date ──────────────────────────────────────────────────────
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return None

    orders_file = os.path.join(ORDERS_DIR, f"orders_{date_str}.json")
    if not os.path.exists(orders_file):
        return None

    with open(orders_file) as f:
        orders = json.load(f)

    if not orders:
        return None

    os.makedirs(EXPORT_DIR, exist_ok=True)
    out_path = os.path.join(EXPORT_DIR, f"logs_{date_str}.xlsx")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Orders {date_str}"

    # ── Styles ─────────────────────────────────────────────────────────────
    BROWN      = "8B4513"
    LIGHT      = "FDF5E6"
    WHITE      = "FFFFFF"
    DARK_TEXT  = "333333"

    header_font    = Font(bold=True, color=WHITE, size=11)
    header_fill    = PatternFill("solid", fgColor=BROWN)
    header_align   = Alignment(horizontal="center", vertical="center", wrap_text=True)

    row_fill_odd   = PatternFill("solid", fgColor=LIGHT)
    row_fill_even  = PatternFill("solid", fgColor=WHITE)
    row_font       = Font(color=DARK_TEXT, size=10)
    row_align      = Alignment(horizontal="left", vertical="center", wrap_text=True)
    center_align   = Alignment(horizontal="center", vertical="center", wrap_text=True)

    thin = Side(style="thin", color="CCCCCC")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # ── Title row ──────────────────────────────────────────────────────────
    ws.merge_cells("A1:I1")
    title_cell = ws["A1"]
    title_cell.value = f"Sujan Dry Foods — Order Logs  ({date_str})"
    title_cell.font  = Font(bold=True, size=14, color=BROWN)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    title_cell.fill  = PatternFill("solid", fgColor="FDF5E6")
    ws.row_dimensions[1].height = 30

    # ── Header row ─────────────────────────────────────────────────────────
    headers = [
        "Sl No.", "Date", "Time", "Phone No.",
        "Product", "Weight / Qty", "Price (Rs.)",
        "Transaction ID", "Delivery Address"
    ]
    col_widths = [7, 14, 10, 16, 14, 14, 12, 22, 40]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=2, column=col, value=h)
        cell.font      = header_font
        cell.fill      = header_fill
        cell.alignment = header_align
        cell.border    = border
        ws.column_dimensions[cell.column_letter].width = w

    ws.row_dimensions[2].height = 28

    # ── Data rows ──────────────────────────────────────────────────────────
    total_revenue = 0

    for i, order in enumerate(orders, 1):
        row_num = i + 2
        fill    = row_fill_odd if i % 2 == 1 else row_fill_even

        # Parse timestamp
        ts = order.get("timestamp", "")
        try:
            dt   = datetime.fromisoformat(ts)
            date = dt.strftime("%d-%m-%Y")
            time = dt.strftime("%H:%M:%S")
        except:
            date = date_str
            time = ""

        price = order.get("price", 0) or 0
        total_revenue += int(price)

        row_data = [
            i,
            date,
            time,
            f"+{order.get('phone', '')}",
            order.get("product", ""),
            order.get("weight", ""),
            price,
            order.get("txn_id", ""),
            order.get("address", ""),
        ]

        for col, val in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=val)
            cell.font   = row_font
            cell.fill   = fill
            cell.border = border
            if col in (1, 2, 3, 6, 7):
                cell.alignment = center_align
            else:
                cell.alignment = row_align

        ws.row_dimensions[row_num].height = 22

    # ── Summary row ────────────────────────────────────────────────────────
    summary_row = len(orders) + 3
    ws.row_dimensions[summary_row].height = 26

    sum_fill = PatternFill("solid", fgColor="8B4513")

    ws.merge_cells(f"A{summary_row}:F{summary_row}")
    sum_label = ws.cell(row=summary_row, column=1, value=f"Total Orders: {len(orders)}")
    sum_label.font      = Font(bold=True, color=WHITE, size=11)
    sum_label.fill      = sum_fill
    sum_label.alignment = Alignment(horizontal="right", vertical="center")
    sum_label.border    = border

    sum_val = ws.cell(row=summary_row, column=7, value=total_revenue)
    sum_val.font      = Font(bold=True, color=WHITE, size=11)
    sum_val.fill      = sum_fill
    sum_val.alignment = Alignment(horizontal="center", vertical="center")
    sum_val.border    = border

    ws.merge_cells(f"H{summary_row}:I{summary_row}")
    sum_note = ws.cell(row=summary_row, column=8, value=f"Total Revenue: Rs.{total_revenue}/-")
    sum_note.font      = Font(bold=True, color=WHITE, size=11)
    sum_note.fill      = sum_fill
    sum_note.alignment = Alignment(horizontal="center", vertical="center")
    sum_note.border    = border

    # ── Freeze top 2 rows ──────────────────────────────────────────────────
    ws.freeze_panes = "A3"

    wb.save(out_path)
    return out_path


# ── CLI usage ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    date = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime("%Y-%m-%d")
    path = export_logs_to_excel(date)
    if path:
        print(f"✅ Exported: {path}")
    else:
        print(f"❌ No orders found for {date}")
