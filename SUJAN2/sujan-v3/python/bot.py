"""
Sujan Dry Fruits - WhatsApp Bot (Python)
Receives messages from Node.js bridge, processes, returns replies.
"""

from flask import Flask, request, jsonify
from product_loader import load_products
from order_manager import save_order
from pdf_generator import generate_pdf
from log_exporter import export_logs_to_excel
from logger import get_logger
from datetime import datetime
import uuid, os, re

app = Flask(__name__)
log = get_logger()

PRODUCTS = load_products()
log.info(f"Loaded {len(PRODUCTS)} products: {[p['name'] for p in PRODUCTS]}")

sessions = {}

UPI_ID   = "debankamvlsi-1@okhdfcbank"
MERCHANT = "Sujan Dry Foods"
SUPPORT  = "+916289983761"

# Admin numbers allowed to use EXPORTLOGS (add your number here)
ADMIN_NUMBERS = ["916289983761"]


def product_menu():
    msg = "🌟 *Welcome to Sujan Dry Fruits!* 🌟\nWe are Happy To Serve You 😊\n\n"
    msg += "🛒 *What do you want to buy?*\n\n"
    for i, p in enumerate(PRODUCTS, 1):
        msg += f"{i}. {p['name']}\n"
    msg += "\nReply with the number of your choice."
    return msg


def weight_menu(product):
    msg = f"📦 *{product['name']} - Select Weight:*\n\n"
    options = []
    idx = 1
    for weight, price in product["prices"].items():
        if price:
            msg += f"{idx}. {weight} - Rs.{price}/-\n"
            options.append({"index": idx, "weight": weight, "price": price})
            idx += 1
    msg += "\nReply with the number of your choice."
    return msg, options


def payment_msg(state):
    return (
        f"💳 *Payment Details*\n\n"
        f"Amount: Rs.{state['price']}/-\n"
        f"UPI ID: `{UPI_ID}`\n\n"
        f"👉 Pay via:\n"
        f"• Google Pay / PhonePe / Paytm\n"
        f"• Search UPI ID: *{UPI_ID}*\n\n"
        f"After payment, reply:\n"
        f"*PAID <Transaction ID>*\n\n"
        f"Example: PAID TXN123456789\n\n"
        f"Order ID: `{state['order_id']}`"
    )


def gen_order_id():
    return str(uuid.uuid4())[:8].upper()


def handle(phone, text):
    raw   = text.strip()
    lower = raw.lower()
    state = sessions.get(phone, {"step": "IDLE"})
    step  = state.get("step", "IDLE")

    log.info(f"[{phone}] step={step} | msg='{raw}'")

    # ── ADMIN: EXPORTLOGS command ─────────────────────────────────────────
    # Any admin can send: EXPORTLOGS 2026-06-27
    if lower.startswith("exportlogs"):
        if phone not in ADMIN_NUMBERS:
            return "❌ You are not authorized to use this command.", None, None

        parts = raw.split()
        if len(parts) < 2:
            date_str = datetime.now().strftime("%Y-%m-%d")
        else:
            date_str = parts[1].strip()

        # Validate date format
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return "❗ Invalid date format. Use: EXPORTLOGS YYYY-MM-DD\nExample: EXPORTLOGS 2026-06-27", None, None

        log.info(f"[ADMIN] {phone} requested log export for {date_str}")
        excel_path = export_logs_to_excel(date_str)

        if excel_path:
            return f"📊 Logs exported for *{date_str}*\nSending Excel file...", None, excel_path
        else:
            return f"❌ No orders found for *{date_str}*", None, None

    # ── IDLE: only respond to Hi ──────────────────────────────────────────
    if step == "IDLE":
        if lower in ("hi", "hello", "hey", "start"):
            sessions[phone] = {"step": "PRODUCT_SELECT"}
            return product_menu(), None, None
        else:
            return None, None, None

    # ── PRODUCT SELECT ────────────────────────────────────────────────────
    if step == "PRODUCT_SELECT":
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(PRODUCTS):
                product = PRODUCTS[idx]
                msg, options = weight_menu(product)
                sessions[phone] = {
                    "step": "WEIGHT_SELECT",
                    "product": product["name"],
                    "weight_options": options,
                }
                return msg, None, None
        return "❗ Please reply with a valid number.\n\n" + product_menu(), None, None

    # ── WEIGHT SELECT ─────────────────────────────────────────────────────
    if step == "WEIGHT_SELECT":
        opts = state.get("weight_options", [])
        if raw.isdigit():
            matches = [o for o in opts if o["index"] == int(raw)]
            if matches:
                chosen   = matches[0]
                order_id = gen_order_id()
                sessions[phone] = {
                    **state,
                    "step":     "ADDRESS",
                    "weight":   chosen["weight"],
                    "price":    chosen["price"],
                    "order_id": order_id,
                }
                return (
                    f"✅ Selected: *{state['product']}* - "
                    f"{chosen['weight']} @ Rs.{chosen['price']}/-\n\n"
                    f"📍 *Please enter your delivery address:*"
                ), None, None
        return "❗ Please reply with a valid number.", None, None

    # ── ADDRESS ───────────────────────────────────────────────────────────
    if step == "ADDRESS":
        if len(raw) < 10:
            return "❗ Address too short. Please enter your full delivery address.", None, None
        sessions[phone] = {**state, "step": "PAYMENT", "address": raw}
        return payment_msg({**state, "address": raw}), None, None

    # ── PAYMENT ───────────────────────────────────────────────────────────
    if step == "PAYMENT":
        if lower in ("cancel", "quit", "exit"):
            sessions.pop(phone, None)
            return "❌ Order cancelled. Type *Hi* to start again.", None, None

        if lower.startswith("paid"):
            parts      = raw.split()
            txn_id     = parts[1] if len(parts) > 1 else "UNKNOWN"
            final_state = {
                **state,
                "step":   "DONE",
                "txn_id": txn_id,
                "date":   datetime.now().strftime("%d-%m-%Y %H:%M"),
            }
            sessions.pop(phone, None)
            save_order(phone, final_state)
            log.info(
                f"ORDER CONFIRMED | phone={phone} | order={state['order_id']} | "
                f"product={state['product']} | weight={state['weight']} | "
                f"price=Rs.{state['price']} | txn={txn_id}"
            )
            pdf_path = generate_pdf(final_state, phone)
            confirm  = (
                f"✅ *Payment Done! Order Confirmed!* 🎉\n\n"
                f"📋 *Order Summary:*\n"
                f"• Product: {state['product']}\n"
                f"• Weight: {state['weight']}\n"
                f"• Amount: Rs.{state['price']}/-\n"
                f"• Transaction ID: {txn_id}\n"
                f"• Order ID: {state['order_id']}\n\n"
                f"🚚 We will deliver to your address soon!\n"
                f"Thank you for shopping with *Sujan Dry Fruits* 🙏\n\n"
                f"📄 Your order receipt is attached below."
            )
            return confirm, pdf_path, None

        return (
            "⏳ Waiting for your payment confirmation.\n\n"
            "After paying, reply: *PAID <Transaction ID>*\n"
            "Example: `PAID TXN123456789`\n\n"
            "To cancel: type *cancel*"
        ), None, None

    sessions[phone] = {"step": "IDLE"}
    return None, None, None


@app.route("/message", methods=["POST"])
def message():
    data  = request.json
    phone = data.get("phone", "")
    text  = data.get("text", "")
    reply, pdf_path, excel_path = handle(phone, text)
    return jsonify({
        "reply":      reply,
        "pdf_path":   pdf_path,
        "excel_path": excel_path,
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok", "products": len(PRODUCTS)})


if __name__ == "__main__":
    log.info("🚀 Sujan Dry Fruits Python Bot starting on port 5000...")
    app.run(host="127.0.0.1", port=5000, debug=False)
