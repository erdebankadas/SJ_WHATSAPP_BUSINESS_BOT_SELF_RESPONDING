"""
ProductLoader — reads products.xlsx on startup and caches in memory.
Edit products.xlsx → restart bot → prices update automatically.
"""

import os
import openpyxl

BASE        = os.path.dirname(os.path.abspath(__file__))
EXCEL_PATH  = os.path.join(BASE, "../data/products.xlsx")
WEIGHT_COLS = ["100 Grms", "250 Grms", "500 Grms", "750 Grms", "1Kg"]

_cache = None   # loaded once per run


def load_products() -> list:
    global _cache
    if _cache is not None:
        return _cache

    if not os.path.exists(EXCEL_PATH):
        print(f"⚠️  products.xlsx not found at {EXCEL_PATH}. Using defaults.")
        _cache = _defaults()
        return _cache

    try:
        wb   = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
        ws   = wb.active
        rows = list(ws.iter_rows(values_only=True))

        if not rows:
            _cache = _defaults()
            return _cache

        # Build column index from header row
        header  = [str(c).strip() if c else "" for c in rows[0]]
        col_map = {name: i for i, name in enumerate(header)}

        products = []
        for row in rows[1:]:
            if not row:
                continue
            prod_col = col_map.get("Product", 1)
            if prod_col >= len(row) or not row[prod_col]:
                continue

            name   = str(row[prod_col]).strip()
            prices = {}
            for w in WEIGHT_COLS:
                col_idx = col_map.get(w)
                val     = None
                if col_idx is not None and col_idx < len(row):
                    raw = row[col_idx]
                    try:
                        val = int(raw) if raw and str(raw).strip() not in ("", "None") else None
                    except (ValueError, TypeError):
                        val = None
                prices[w] = val

            products.append({"name": name, "prices": prices})

        _cache = products
        return _cache

    except Exception as e:
        print(f"⚠️  Excel load error: {e}. Using defaults.")
        _cache = _defaults()
        return _cache


def _defaults() -> list:
    """Hardcoded fallback if Excel is missing or unreadable."""
    return [
        {
            "name": "Khajoor",
            "prices": {
                "100 Grms": 50,
                "250 Grms": 200,
                "500 Grms": 250,
                "750 Grms": None,
                "1Kg":      400,
            },
        },
        {
            "name": "Badam",
            "prices": {
                "100 Grms": 60,
                "250 Grms": 250,
                "500 Grms": None,
                "750 Grms": 300,
                "1Kg":      500,
            },
        },
        {
            "name": "Akhrot",
            "prices": {
                "100 Grms": 100,
                "250 Grms": 190,
                "500 Grms": 300,
                "750 Grms": None,
                "1Kg":      600,
            },
        },
    ]
