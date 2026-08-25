"""
OrderManager - saves orders, retrieves by mobile, updates delivery status
"""

import os, json, re
from datetime import datetime

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")


def _all_order_files():
    if not os.path.exists(ORDERS_DIR):
        return []
    return sorted([f for f in os.listdir(ORDERS_DIR) if f.startswith("orders_") and f.endswith(".json")])


def save_order(phone: str, state: dict) -> dict:
    os.makedirs(ORDERS_DIR, exist_ok=True)
    today    = datetime.now().strftime("%Y-%m-%d")
    filepath = os.path.join(ORDERS_DIR, f"orders_{today}.json")

    order = {
        "order_id":        state.get("order_id", ""),
        "phone":           re.sub(r'@.*', '', str(phone)),
        "cust_name":       state.get("cust_name", ""),
        "cust_mobile":     state.get("cust_mobile", ""),
        "product":         state.get("product", ""),
        "weight":          state.get("weight", ""),
        "price":           state.get("price", 0),
        "address":         state.get("address", ""),
        "txn_id":          state.get("txn_id", ""),
        "otp":             state.get("otp", ""),
        "date":            state.get("date", ""),
        "delivery_status": state.get("delivery_status", "Pending"),
        "timestamp":       datetime.now().isoformat(),
    }

    orders = []
    if os.path.exists(filepath):
        try:
            with open(filepath, encoding="utf-8") as f:
                orders = json.load(f)
        except:
            orders = []

    orders.append(order)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(orders, f, indent=2, ensure_ascii=False)
    return order


def get_orders_by_mobile(mobile: str) -> list:
    """Search all order files for orders matching this mobile number."""
    results = []
    for fname in _all_order_files():
        fp = os.path.join(ORDERS_DIR, fname)
        try:
            with open(fp, encoding="utf-8") as f:
                orders = json.load(f)
            for o in orders:
                if str(o.get("cust_mobile","")).strip() == mobile.strip():
                    results.append(o)
        except:
            pass
    # Sort by timestamp newest first
    results.sort(key=lambda x: x.get("timestamp",""), reverse=True)
    return results


def update_delivery_status(order_id: str, status: str):
    """Find order by order_id across all files and update its delivery_status."""
    for fname in _all_order_files():
        fp = os.path.join(ORDERS_DIR, fname)
        try:
            with open(fp, encoding="utf-8") as f:
                orders = json.load(f)
            changed = False
            for o in orders:
                if o.get("order_id","") == order_id:
                    o["delivery_status"] = status
                    changed = True
            if changed:
                with open(fp, "w", encoding="utf-8") as f:
                    json.dump(orders, f, indent=2, ensure_ascii=False)
                return True
        except:
            pass
    return False


def get_orders_by_date(date_str: str) -> list:
    fp = os.path.join(ORDERS_DIR, f"orders_{date_str}.json")
    if not os.path.exists(fp):
        return []
    try:
        with open(fp, encoding="utf-8") as f:
            return json.load(f)
    except:
        return []
