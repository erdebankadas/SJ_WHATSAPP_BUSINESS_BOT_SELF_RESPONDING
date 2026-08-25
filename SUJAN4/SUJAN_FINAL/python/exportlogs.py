"""
Sujan Dry Fruits - Export Logs to Excel
Usage:
  python exportlogs.py 2026-07-09
  python exportlogs.py 2026-07-01 2026-07-09
"""

import os, sys, json, re
from datetime import datetime, timedelta

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")
EXPORT_DIR = os.path.join(BASE, "../exports")
MERCHANT   = "Sujan Dry Foods"
UPI_ID     = "debankamvlsi-1@okhdfcbank"


def clean_phone(phone):
    return re.sub(r'@.*', '', str(phone or ''))


def get_dates(start_str, end_str=None):
    fmt   = "%Y-%m-%d"
    start = datetime.strptime(start_str, fmt)
    end   = datetime.strptime(end_str, fmt) if end_str else start
    dates, cur = [], start
    while cur <= end:
        dates.append(cur.strftime(fmt))
        cur += timedelta(days=1)
    return dates


def load_orders(dates):
    all_orders = []
    for d in dates:
        fp = os.path.join(ORDERS_DIR, f"orders_{d}.json")
        if os.path.exists(fp):
            try:
                with open(fp, encoding="utf-8") as f:
                    all_orders.extend(json.load(f))
            except Exception as e:
                print(f"  Warning: Could not read {fp}: {e}")
    return all_orders


def export(start_str, end_str=None):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        print("ERROR: openpyxl not installed. Run: pip install openpyxl")
        sys.exit(1)

    dates  = get_dates(start_str, end_str)
    label  = start_str if not end_str else f"{start_str} to {end_str}"
    orders = load_orders(dates)

    if not orders:
        print(f"No orders found for {label}")
        sys.exit(0)

    os.makedirs(EXPORT_DIR, exist_ok=True)

    filename = f"logs_{start_str}.xlsx" if not end_str else f"logs_{start_str}_to_{end_str}.xlsx"
    out_path = os.path.join(EXPORT_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Order Logs"

    # Colors
    BROWN = "8B4513"
    LIGHT = "FDF5E6"
    WHITE = "FFFFFF"
    GREEN = "E8F5E9"
    DARK  = "333333"

    def B(): 
        s = Side(style="thin", color="CCCCCC")
        return Border(left=s, right=s, top=s, bottom=s)

    def F(c): return PatternFill("solid", fgColor=c)
    def HF(): return Font(bold=True, color=WHITE, size=11, name="Calibri")
    def RF(bold=False, color=DARK): return Font(bold=bold, color=color, size=10, name="Calibri")
    def AL(h="left"): return Alignment(horizontal=h, vertical="center", wrap_text=True)

    BD = B()

    # Title row
    ws.merge_cells("A1:L1")
    c = ws["A1"]
    c.value = f"{MERCHANT}  —  Order Logs  ({label})"
    c.font  = Font(bold=True, size=15, color=BROWN, name="Calibri")
    c.fill  = F(LIGHT)
    c.alignment = AL("center")
    ws.row_dimensions[1].height = 34

    # Subtitle
    ws.merge_cells("A2:L2")
    c2 = ws["A2"]
    c2.value = f"Generated: {datetime.now().strftime('%d-%m-%Y  %H:%M:%S')}   |   UPI: {UPI_ID}"
    c2.font  = Font(size=9, color="888888", italic=True, name="Calibri")
    c2.fill  = F(LIGHT)
    c2.alignment = AL("center")
    ws.row_dimensions[2].height = 18

    # Headers — 12 columns
    headers    = ["Sl No.", "Date", "Time", "Name", "Mobile No.",
                  "WA Number", "Product", "Weight", "Price (Rs.)",
                  "Transaction ID", "Order ID", "Delivery Address"]
    col_widths = [7, 13, 10, 18, 14, 18, 13, 13, 12, 24, 12, 45]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        c = ws.cell(row=3, column=col, value=h)
        c.font      = HF()
        c.fill      = F(BROWN)
        c.alignment = AL("center")
        c.border    = BD
        ws.column_dimensions[c.column_letter].width = w

    ws.row_dimensions[3].height = 26
    ws.freeze_panes = "A4"

    # Data
    total_revenue = 0
    for i, order in enumerate(orders, 1):
        row_num = i + 3

        ts = order.get("timestamp", "")
        try:
            dt = datetime.fromisoformat(ts)
            date = dt.strftime("%d-%m-%Y")
            time = dt.strftime("%H:%M:%S")
        except:
            date = order.get("date", "")[:10]
            time = ""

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
            order.get("cust_name",   "") or "",
            order.get("cust_mobile", "") or "",
            f"+{clean_phone(order.get('phone', ''))}",
            order.get("product",  "") or "",
            order.get("weight",   "") or "",
            price,
            order.get("txn_id",   "") or "",
            order.get("order_id", "") or "",
            order.get("address",  "") or "",
        ]

        rf = F(LIGHT) if i % 2 == 1 else F(WHITE)

        for col, val in enumerate(row_data, 1):
            c = ws.cell(row=row_num, column=col, value=val)
            c.font   = RF()
            c.fill   = rf
            c.border = BD
            c.alignment = AL("center") if col in (1,2,3,8,9,11) else AL("left")

        ws.row_dimensions[row_num].height = 22

    # Summary — each item on its own row
    gap = len(orders) + 3 + 2
    ws.row_dimensions[gap].height = 10

    t_row = gap + 1
    ws.merge_cells(f"A{t_row}:L{t_row}")
    sc = ws.cell(row=t_row, column=1, value="SUMMARY")
    sc.font      = Font(bold=True, size=13, color=WHITE, name="Calibri")
    sc.fill      = F(BROWN)
    sc.alignment = AL("center")
    sc.border    = BD
    ws.row_dimensions[t_row].height = 28

    summary = [
        ("Total Orders",   str(len(orders))),
        ("Total Revenue",  f"Rs. {total_revenue}/-"),
        ("Date Range",     label),
        ("Export Time",    datetime.now().strftime("%d-%m-%Y  %H:%M:%S")),
    ]

    for idx, (lbl, val) in enumerate(summary):
        r = t_row + 1 + idx

        ws.merge_cells(f"A{r}:C{r}")
        lc = ws.cell(row=r, column=1, value=lbl)
        lc.font      = RF(bold=True, color=BROWN)
        lc.fill      = F(LIGHT) if idx % 2 == 0 else F(WHITE)
        lc.alignment = AL("right")
        lc.border    = BD

        ws.merge_cells(f"D{r}:L{r}")
        vc = ws.cell(row=r, column=4, value=val)
        vc.font      = Font(bold=True, size=11, color=DARK, name="Calibri")
        vc.fill      = F(GREEN)
        vc.alignment = AL("left")
        vc.border    = BD

        ws.row_dimensions[r].height = 24

    wb.save(out_path)
    return os.path.abspath(out_path)


def main():
    args = sys.argv[1:]
    print()

    if len(args) == 0:
        start = datetime.now().strftime("%Y-%m-%d")
        end   = None
        print(f"No date given — exporting today ({start})")
    elif len(args) == 1:
        start, end = args[0], None
    elif len(args) == 2:
        start, end = args[0], args[1]
    else:
        print("Usage: python exportlogs.py 2026-07-09")
        print("       python exportlogs.py 2026-07-01 2026-07-09")
        sys.exit(1)

    label = start if not end else f"{start} to {end}"
    print(f"Exporting logs for: {label}")

    path = export(start, end)

    print(f"\nExcel exported successfully!")
    print(f"File: {path}\n")

    try:
        os.startfile(path)
        print("Opening in Excel...")
    except:
        print("Open the file manually from the path above.")


if __name__ == "__main__":
    main()
