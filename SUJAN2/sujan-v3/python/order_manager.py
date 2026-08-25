import os, json
from datetime import datetime

BASE       = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(BASE, "../orders")

def save_order(phone, state):
    os.makedirs(ORDERS_DIR, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    path  = os.path.join(ORDERS_DIR, f"orders_{today}.json")

    order = {
        "order_id":  state.get("order_id"),
        "phone":     phone,
        "product":   state.get("product"),
        "weight":    state.get("weight"),
        "price":     state.get("price"),
        "address":   state.get("address"),
        "txn_id":    state.get("txn_id"),
        "timestamp": datetime.now().isoformat(),
    }

    orders = []
    if os.path.exists(path):
        try:
            with open(path) as f:
                orders = json.load(f)
        except:
            orders = []

    orders.append(order)
    with open(path, "w") as f:
        json.dump(orders, f, indent=2, ensure_ascii=False)
    return order
