import os
import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
EXCEL = os.path.join(BASE, "../data/products.xlsx")

WEIGHTS = ["100 Grms", "250 Grms", "500 Grms", "750 Grms", "1Kg"]

def load_products():
    try:
        wb   = openpyxl.load_workbook(EXCEL, data_only=True)
        ws   = wb.active
        rows = list(ws.iter_rows(values_only=True))
        header = [str(c).strip() if c else "" for c in rows[0]]
        col    = {h: i for i, h in enumerate(header)}

        products = []
        for row in rows[1:]:
            if not row or not row[col.get("Product", 1)]:
                continue
            name = str(row[col["Product"]]).strip()
            prices = {}
            for w in WEIGHTS:
                i = col.get(w)
                val = row[i] if i is not None and i < len(row) else None
                prices[w] = int(val) if val and str(val).strip() not in ("", "None") else None
            products.append({"name": name, "prices": prices})
        return products
    except Exception as e:
        print(f"Excel load failed: {e}. Using defaults.")
        return [
            {"name": "Khajoor", "prices": {"100 Grms":50,  "250 Grms":200, "500 Grms":250, "750 Grms":None, "1Kg":400}},
            {"name": "Badam",   "prices": {"100 Grms":60,  "250 Grms":250, "500 Grms":None,"750 Grms":300,  "1Kg":500}},
            {"name": "Akhrot",  "prices": {"100 Grms":100, "250 Grms":190, "500 Grms":300, "750 Grms":None, "1Kg":600}},
        ]
