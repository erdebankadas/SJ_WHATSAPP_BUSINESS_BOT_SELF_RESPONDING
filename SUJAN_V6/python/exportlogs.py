"""
Sujan Dry Fruits - Export Logs CLI
Usage:
  python exportlogs.py 2026-07-09
  python exportlogs.py 2026-07-01 2026-07-09
"""

import os, sys, re
from datetime import datetime
from log_exporter import export_logs_to_excel

def validate_date(d):
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
        return False
    try:
        datetime.strptime(d, "%Y-%m-%d")
        return True
    except:
        return False

def main():
    args = sys.argv[1:]
    print("\n" + "="*55)
    print("  Sujan Dry Fruits - Log Exporter")
    print("="*55)

    if len(args) == 0:
        start, end = datetime.now().strftime("%Y-%m-%d"), None
        print(f"  No date given - exporting today ({start})\n")
    elif len(args) == 1:
        start, end = args[0], None
        if not validate_date(start):
            print(f"  Invalid date: '{start}' - use YYYY-MM-DD"); sys.exit(1)
    elif len(args) == 2:
        start, end = args[0], args[1]
        for d in [start, end]:
            if not validate_date(d):
                print(f"  Invalid date: '{d}' - use YYYY-MM-DD"); sys.exit(1)
        if start > end:
            print(f"  Start date after end date!"); sys.exit(1)
    else:
        print("  Usage: python exportlogs.py 2026-07-09")
        print("         python exportlogs.py 2026-07-01 2026-07-09")
        sys.exit(1)

    label = start if not end else f"{start} to {end}"
    print(f"  Exporting: {label}\n")

    path = export_logs_to_excel(start, end)
    if not path:
        print(f"  No orders found for {label}\n")
        sys.exit(0)

    abs_path = os.path.abspath(path)
    print(f"  Excel exported successfully!")
    print(f"  File: {abs_path}\n")
    try:
        os.startfile(abs_path)
        print("  Opening in Excel...")
    except:
        print("  Open the file manually.")

if __name__ == "__main__":
    main()
