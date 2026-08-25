"""
Log Exporter — exports orders to a formatted Excel file.

CLI usage (from VS Code terminal):
  Single day:   python exportlogs.py 2026-06-27
  Date range:   python exportlogs.py 2026-06-25 2026-06-27

Also called internally by bot.py for WhatsApp admin export.
"""

import os
import json
import re
from datetime import datetime, timedelta

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")
EXPORT_DIR = os.path.join(BASE, "../exports")

MERCHANT = "Sujan Dry Foods"
UPI_ID   = "debankamvlsi-1@okhdfcbank"


def get_date_range(start_str: str, end_str: str = None) -> list:
    fmt   = "%Y-%m-%d"
    start = datetime.strptime(start_str, fmt)
    end   = datetime.strptime(end_str, fmt) if end_str else start
    dates = []
    cur   = start
    while cur <= end:
        dates.append(cur.strftime(fmt))
        cur += timedelta(days=1)
    return dates


def load_orders_for_dates(dates: list) -> list:
    all_orders = []
    for d in dates:
        filepath = os.path.join(ORDERS_DIR, f"orders_{d}.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    all_orders.extend(json.load(f))
            except Exception as e:
                print(f"  ⚠️  Could not read {filepath}: {e}")
    return all_orders


def export_logs_to_excel(start_str: str, end_str: str = None) -> str | None:
    """
    Export orders to Excel.
    Returns filepath of generated Excel, or None if no data found.
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        print("❌ openpyxl not installed. Run: pip install openpyxl")
        return None

    for d in ([start_str] + ([end_str] if end_str else [])):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            print(f"❌ Invalid date: {d} — use YYYY-MM-DD")
            return None

    dates  = get_date_range(start_str, end_str)
    label  = start_str if not end_str else f"{start_str} to {end_str}"
    orders = load_orders_for_dates(dates)

    if not orders:
        return None

    os.makedirs(EXPORT_DIR, exist_ok=True)
    filename = (
        f"logs_{start_str}.xlsx"
        if not end_str
        else f"logs_{start_str}_to_{end_str}.xlsx"
    )
    out_path = os.path.join(EXPORT_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Order Logs"

    BROWN = "8B4513"
    LIGHT = "FDF5E6"
    WHITE = "FFFFFF"
    GREEN = "E8F5E9"
    DARK  = "333333"

    def make_border():
        s = Side(style="thin", color="CCCCCC")
        return Border(left=s, right=s, top=s, bottom=s)

    def make_fill(hex_color):
        return PatternFill("solid", fgColor=hex_color)

    def hdr_font():
        return Font(bold=True, color=WHITE, size=11, name="Calibri")

    def row_font(bold=False, color=DARK):
        return Font(bold=bold, color=color, size=10, name="Calibri")

    def align(h="left", wrap=True):
        return Alignment(horizontal=h, vertical="center", wrap_text=wrap)

    BD = make_border()

    # ── Title ─────────────────────────────────────────────────────────────────
    ws.merge_cells("A1:L1")
    c        = ws["A1"]
    c.value  = f"{MERCHANT}  —  Order Logs  ({label})"
    c.font   = Font(bold=True, size=15, color=BROWN, name="Calibri")
    c.fill   = make_fill(LIGHT)
    c.alignment = align("center")
    ws.row_dimensions[1].height = 34

    # Sub-title
    ws.merge_cells("A2:L2")
    c2        = ws["A2"]
    c2.value  = (
        f"Generated: {datetime.now().strftime('%d-%m-%Y  %H:%M:%S')}   |   "
        f"UPI: {UPI_ID}"
    )
    c2.font      = Font(size=9, color="888888", italic=True, name="Calibri")
    c2.fill      = make_fill(LIGHT)
    c2.alignment = align("center")
    ws.row_dimensions[2].height = 18

    # ── Headers ───────────────────────────────────────────────────────────────
    headers    = [
        "Sl No.", "Date", "Time", "Name", "Mobile No.",
        "WA Number", "Product", "Weight", "Price (Rs.)",
        "Transaction ID", "Order ID", "Delivery Address"
    ]
    col_widths = [7, 13, 10, 18, 14, 16, 13, 13, 12, 24, 12, 45]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        c           = ws.cell(row=3, column=col, value=h)
        c.font      = hdr_font()
        c.fill      = make_fill(BROWN)
        c.alignment = align("center")
        c.border    = BD
        ws.column_dimensions[c.column_letter].width = w

    ws.row_dimensions[3].height = 26
    ws.freeze_panes = "A4"

    # ── Data rows ─────────────────────────────────────────────────────────────
    total_revenue = 0

    for i, order in enumerate(orders, 1):
        row_num = i + 3
        is_odd  = (i % 2 == 1)

        ts = order.get("timestamp", "")
        try:
            dt   = datetime.fromisoformat(ts)
            date = dt.strftime("%d-%m-%Y")
            time = dt.strftime("%H:%M:%S")
        except Exception:
            date = order.get("date", "")[:10]
            time = ""

        price = 0
        try:
            price = int(order.get("price", 0) or 0)
        except (ValueError, TypeError):
            price = 0
        total_revenue += price

        row_data = [
            i,
            date,
            time,
            order.get("cust_name",   ""),
            order.get("cust_mobile", ""),
            f"+{order.get('phone', '')}",
            order.get("product",  ""),
            order.get("weight",   ""),
            price,
            order.get("txn_id",   ""),
            order.get("order_id", ""),
            order.get("address",  ""),
        ]

        fill_color = LIGHT if is_odd else WHITE

        for col, val in enumerate(row_data, 1):
            c           = ws.cell(row=row_num, column=col, value=val)
            c.font      = row_font()
            c.fill      = make_fill(fill_color)
            c.border    = BD
            c.alignment = align("center") if col in (1, 2, 3, 8, 9, 11) else align("left")

        ws.row_dimensions[row_num].height = 22

    # ── Summary ───────────────────────────────────────────────────────────────
    # Start summary after all data rows + 2 gap rows
    gap_row = len(orders) + 3 + 2   # header=row3, data starts row4

    # Blank spacer
    ws.row_dimensions[gap_row].height = 10

    # Summary title row
    title_row = gap_row + 1
    ws.merge_cells(f"A{title_row}:L{title_row}")
    sc           = ws.cell(row=title_row, column=1, value="─── SUMMARY ───")
    sc.font      = Font(bold=True, size=12, color=WHITE, name="Calibri")
    sc.fill      = make_fill(BROWN)
    sc.alignment = align("center")
    sc.border    = BD
    ws.row_dimensions[title_row].height = 28

    # Summary data rows — one per line, clearly readable
    summary_rows = [
        ("Total Orders",    str(len(orders))),
        ("Total Revenue",   f"Rs. {total_revenue}/-"),
        ("Date Range",      label),
        ("Export Time",     datetime.now().strftime("%d-%m-%Y  %H:%M:%S")),
    ]

    for idx, (lbl, val) in enumerate(summary_rows):
        r        = title_row + 1 + idx
        row_fill = make_fill(LIGHT) if idx % 2 == 0 else make_fill(WHITE)

        # Merge label cols A-C
        ws.merge_cells(f"A{r}:C{r}")
        lc           = ws.cell(row=r, column=1, value=lbl)
        lc.font      = row_font(bold=True, color=BROWN)
        lc.fill      = row_fill
        lc.alignment = align("right")
        lc.border    = BD

        # Merge value cols D-L
        ws.merge_cells(f"D{r}:L{r}")
        vc           = ws.cell(row=r, column=4, value=val)
        vc.font      = Font(bold=True, size=11, color=DARK, name="Calibri")
        vc.fill      = make_fill(GREEN)
        vc.alignment = align("left")
        vc.border    = BD

        ws.row_dimensions[r].height = 24

    wb.save(out_path)
    return out_path
