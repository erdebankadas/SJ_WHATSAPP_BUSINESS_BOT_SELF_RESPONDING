"""
ProductLoader - reads products.xlsx on startup and caches in memory.
On restart, re-reads the Excel file (picks up any price changes).
"""

import os
import logging
import openpyxl

logger = logging.getLogger("sujan_bot")

WEIGHT_COLUMNS = ["100 Grms", "250 Grms", "500 Grms", "750 Grms", "1Kg"]


class ProductLoader:
    def __init__(self, excel_path: str):
        # Resolve path relative to this file's location
        base = os.path.dirname(os.path.abspath(__file__))
        self.excel_path = os.path.join(base, excel_path)
        self._cache = None

    def load(self) -> list:
        """Load products from Excel. Returns cached list if already loaded."""
        if self._cache is not None:
            return self._cache

        if not os.path.exists(self.excel_path):
            logger.warning(f"Excel not found at {self.excel_path}. Using defaults.")
            return self._defaults()

        try:
            wb = openpyxl.load_workbook(self.excel_path, data_only=True)
            ws = wb.active

            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                return self._defaults()

            # Detect header row
            header = [str(c).strip() if c else "" for c in rows[0]]
            col_map = {name: i for i, name in enumerate(header)}

            products = []
            for row in rows[1:]:
                if not row or not row[1]:
                    continue
                name = str(row[col_map.get("Product", 1)]).strip()
                prices = {}
                for w in WEIGHT_COLUMNS:
                    col_idx = col_map.get(w)
                    if col_idx is not None and col_idx < len(row):
                        val = row[col_idx]
                        prices[w] = int(val) if val and str(val).strip() not in ("", "None") else None
                    else:
                        prices[w] = None

                products.append({"name": name, "prices": prices})

            self._cache = products
            logger.info(f"Loaded products from Excel: {[p['name'] for p in products]}")
            return products

        except Exception as e:
            logger.error(f"Error loading Excel: {e}")
            return self._defaults()

    def _defaults(self):
        """Hardcoded fallback if Excel is missing."""
        self._cache = [
            {"name": "Khajoor", "prices": {"100 Grms": 50, "250 Grms": 200, "500 Grms": 250, "750 Grms": None, "1Kg": 400}},
            {"name": "Badam",   "prices": {"100 Grms": 60, "250 Grms": 250, "500 Grms": None, "750 Grms": 300, "1Kg": 500}},
            {"name": "Akhrot",  "prices": {"100 Grms": 100,"250 Grms": 190, "500 Grms": 300, "750 Grms": None, "1Kg": 600}},
        ]
        return self._cache
