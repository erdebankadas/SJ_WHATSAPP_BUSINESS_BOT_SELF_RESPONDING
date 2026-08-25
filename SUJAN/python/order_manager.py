"""
OrderManager - persists confirmed orders to a JSON file.
Each order is appended to orders/orders_YYYY-MM-DD.json
"""

import os
import json
import logging
from datetime import datetime

logger = logging.getLogger("sujan_bot")

ORDERS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../orders")


class OrderManager:
    def __init__(self):
        os.makedirs(ORDERS_DIR, exist_ok=True)

    def save_order(self, phone: str, state: dict):
        today = datetime.now().strftime("%Y-%m-%d")
        filepath = os.path.join(ORDERS_DIR, f"orders_{today}.json")

        order = {
            "order_id":   state.get("order_id"),
            "phone":      phone,
            "product":    state.get("product"),
            "weight":     state.get("weight"),
            "price":      state.get("price"),
            "address":    state.get("address"),
            "txn_id":     state.get("txn_id"),
            "timestamp":  datetime.now().isoformat(),
        }

        orders = []
        if os.path.exists(filepath):
            try:
                with open(filepath, "r") as f:
                    orders = json.load(f)
            except Exception:
                orders = []

        orders.append(order)

        with open(filepath, "w") as f:
            json.dump(orders, f, indent=2, ensure_ascii=False)

        logger.info(f"Order saved: {order['order_id']} → {filepath}")
        return order

    def get_orders_by_date(self, date_str: str) -> list:
        filepath = os.path.join(ORDERS_DIR, f"orders_{date_str}.json")
        if not os.path.exists(filepath):
            return []
        with open(filepath, "r") as f:
            return json.load(f)
