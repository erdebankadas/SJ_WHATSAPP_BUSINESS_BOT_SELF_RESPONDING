"""
Sujan Dry Fruits - Log Exporter CLI
=====================================
Usage:
  Single day:    python exportlogs.py 2026-06-27
  Date range:    python exportlogs.py 2026-06-25 2026-06-27
"""

import os, sys, json, re
from datetime import datetime, timedelta

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")
EXPORT_DIR = os.path.join(BASE, "../exports")

UPI_ID   = "debankamvlsi-1@okhdfcbank"
MERCHANT = "Sujan Dry Foods"


def get_dates(start_str, end_str=None):
    """Return list of date strings between start and end (inclusive)."""
    fmt   = "%Y-%m-%d"
    start = datetime.strptime(start_str, fmt)
    end   = datetime.strptime(end_str, fmt) if end_str else start
    dates = []
    cur   = start
    while cur <= end:
        dates.append(cur.strftime(fmt))
        cur += timedelta(days=1)
    return dates


def load_orders(dates):
    """Load all orders for given date list."""
    all_orders = []
    for d in dates:
        path = os.path.join(ORDERS_DIR, f"orders_{d}.json")
        if os.path.exists(path):
            try:
                with open(path) as f:
                    orders = json.load(f)
                    all_orders.extend(orders)
            except Exception as e:
                print(f"  ⚠️  Could not read {path}: {e}")
    return all_orders


def export(start_str, end_str=None):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        print("❌ openpyxl not installed. Run:  pip install openpyxl")
        sys.exit(1)

    # ── Validate dates ────────────────────────────────────────────────────
    for d in ([start_str] + ([end_str] if end_str else [])):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            print(f"❌ Invalid date format: '{d}'  →  Use YYYY-MM-DD")
            sys.exit(1)

    dates = get_dates(start_str, end_str)
    label = start_str if not end_str else f"{start_str} to {end_str}"
    print(f"\n📅 Exporting logs for: {label}")
    print(f"   Checking {len(dates)} day(s)...")

    orders = load_orders(dates)
    if not orders:
        print(f"\n❌ No orders found for {label}")
        sys.exit(0)

    print(f"   Found {len(orders)} order(s). Building Excel...\n")

    os.makedirs(EXPORT_DIR, exist_ok=True)
    filename = f"logs_{start_str}.xlsx" if not end_str else f"logs_{start_str}_to_{end_str}.xlsx"
    out_path = os.path.join(EXPORT_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Order Logs"

    # ── Color palette ─────────────────────────────────────────────────────
    BROWN     = "8B4513"
    LIGHT     = "FDF5E6"
    WHITE     = "FFFFFF"
    DARK      = "333333"
    GREEN     = "E8F5E9"
    GREY_FILL = "F5F5F5"

    def side():
        return Side(style="thin", color="CCCCCC")

    def border():
        s = side()
        return Border(left=s, right=s, top=s, bottom=s)

    def hfont(size=11):
        return Font(bold=True, color=WHITE, size=size, name="Calibri")

    def rfont(size=10, bold=False, color=DARK):
        return Font(bold=bold, color=color, size=size, name="Calibri")

    def fill(color):
        return PatternFill("solid", fgColor=color)

    def align(h="left", wrap=True):
        return Alignment(horizontal=h, vertical="center", wrap_text=wrap)

    # ── Title ─────────────────────────────────────────────────────────────
    ws.merge_cells("A1:J1")
    c = ws["A1"]
    c.value     = f"Sujan Dry Foods  —  Order Logs  ({label})"
    c.font      = Font(bold=True, size=15, color=BROWN, name="Calibri")
    c.fill      = fill(LIGHT)
    c.alignment = align("center")
    ws.row_dimensions[1].height = 34

    # Sub-title
    ws.merge_cells("A2:J2")
    c2 = ws["A2"]
    c2.value     = f"Generated on: {datetime.now().strftime('%d-%m-%Y  %H:%M:%S')}   |   UPI: {UPI_ID}"
    c2.font      = Font(size=9, color="888888", name="Calibri")
    c2.fill      = fill(LIGHT)
    c2.alignment = align("center")
    ws.row_dimensions[2].height = 18

    # ── Header ────────────────────────────────────────────────────────────
    headers    = ["Sl No.", "Date", "Time", "Phone No.", "Product",
                  "Weight", "Price (Rs.)", "Transaction ID", "Order ID", "Delivery Address"]
    col_widths = [7, 13, 10, 16, 13, 13, 12, 24, 12, 45]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        c = ws.cell(row=3, column=col, value=h)
        c.font      = hfont()
        c.fill      = fill(BROWN)
        c.alignment = align("center")
        c.border    = border()
        ws.column_dimensions[c.column_letter].width = w

    ws.row_dimensions[3].height = 26
    ws.freeze_panes = "A4"

    # ── Data rows ─────────────────────────────────────────────────────────
    total_revenue = 0

    for i, order in enumerate(orders, 1):
        row = i + 3
        odd = i % 2 == 1

        ts = order.get("timestamp", "")
        try:
            dt   = datetime.fromisoformat(ts)
            date = dt.strftime("%d-%m-%Y")
            time = dt.strftime("%H:%M:%S")
        except:
            date, time = "", ""

        price = 0
        try:
            price = int(order.get("price", 0) or 0)
        except:
            pass
        total_revenue += price

        row_data = [
            i,
            date,
            time,
            f"+{order.get('phone','')}",
            order.get("product", ""),
            order.get("weight", ""),
            price,
            order.get("txn_id", ""),
            order.get("order_id", ""),
            order.get("address", ""),
        ]

        row_fill = fill(LIGHT) if odd else fill(WHITE)

        for col, val in enumerate(row_data, 1):
            c = ws.cell(row=row, column=col, value=val)
            c.font   = rfont()
            c.fill   = row_fill
            c.border = border()
            c.alignment = align("center") if col in (1,2,3,6,7,9) else align("left")

        ws.row_dimensions[row].height = 20

    # ── Summary section ───────────────────────────────────────────────────
    sum_row = len(orders) + 4 + 1   # blank row gap

    # Blank spacer row
    ws.row_dimensions[sum_row - 1].height = 10

    ws.merge_cells(f"A{sum_row}:C{sum_row}")
    c = ws.cell(row=sum_row, column=1, value="SUMMARY")
    c.font = Font(bold=True, size=11, color=WHITE, name="Calibri")
    c.fill = fill(BROWN)
    c.alignment = align("center")
    c.border = border()
    ws.row_dimensions[sum_row].height = 24

    summary_items = [
        ("Total Orders",   str(len(orders)),         4),
        ("Total Revenue",  f"Rs. {total_revenue}/-", 5),
        ("Date Range",     label,                    6),
        ("Export Time",    datetime.now().strftime("%d-%m-%Y %H:%M"), 7),
    ]

    for label_text, value, col_start in summary_items:
        # Label cell
        lc = ws.cell(row=sum_row, column=col_start, value=label_text)
        lc.font = rfont(bold=True, color=BROWN)
        lc.fill = fill(LIGHT)
        lc.alignment = align("right")
        lc.border = border()

        # Value cell
        vc = ws.cell(row=sum_row, column=col_start + 1, value=value)
        vc.font = rfont(bold=True, color=DARK)
        vc.fill = fill(GREEN)
        vc.alignment = align("left")
        vc.border = border()

    wb.save(out_path)
    return out_path


# ── CLI Entry Point ───────────────────────────────────────────────────────────
def main():
    args = sys.argv[1:]

    if len(args) == 0:
        print(__doc__)
        print("Example 1:  python exportlogs.py 2026-06-27")
        print("Example 2:  python exportlogs.py 2026-06-25 2026-06-27")
        sys.exit(0)

    elif len(args) == 1:
        start = args[0]
        path  = export(start)

    elif len(args) == 2:
        start, end = args[0], args[1]
        path = export(start, end)

    else:
        print("❌ Too many arguments.")
        print("   Usage: python exportlogs.py 2026-06-27")
        print("          python exportlogs.py 2026-06-25 2026-06-27")
        sys.exit(1)

    abs_path = os.path.abspath(path)
    print(f"✅ Excel exported successfully!")
    print(f"📁 File: {abs_path}\n")

    # Auto-open in Excel
    try:
        os.startfile(abs_path)
        print("📊 Opening in Excel...")
    except:
        print("📊 Open the file manually from the path above.")


if __name__ == "__main__":
    main()
