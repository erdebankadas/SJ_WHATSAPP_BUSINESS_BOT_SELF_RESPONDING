"""
OrderManager — saves confirmed orders to daily JSON files.
Location: orders/orders_YYYY-MM-DD.json
"""

import os
import json
from datetime import datetime

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")


def save_order(phone: str, state: dict) -> dict:
    os.makedirs(ORDERS_DIR, exist_ok=True)

    today    = datetime.now().strftime("%Y-%m-%d")
    filepath = os.path.join(ORDERS_DIR, f"orders_{today}.json")

    order = {
        "order_id":    state.get("order_id", ""),
        "phone":       phone,
        "cust_name":   state.get("cust_name", ""),
        "cust_mobile": state.get("cust_mobile", ""),
        "product":     state.get("product", ""),
        "weight":      state.get("weight", ""),
        "price":       state.get("price", 0),
        "address":     state.get("address", ""),
        "txn_id":      state.get("txn_id", ""),
        "date":        state.get("date", ""),
        "timestamp":   datetime.now().isoformat(),
    }

    orders = []
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                orders = json.load(f)
        except Exception:
            orders = []

    orders.append(order)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(orders, f, indent=2, ensure_ascii=False)

    return order


def get_orders_by_date(date_str: str) -> list:
    filepath = os.path.join(ORDERS_DIR, f"orders_{date_str}.json")
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []
