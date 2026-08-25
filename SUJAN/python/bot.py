"""
Sujan Dry Fruits - WhatsApp Bot (Python)
Uses Twilio WhatsApp Sandbox OR whatsapp-web.js bridge
Library: Flask + Twilio (for quick start)
"""

import os
import json
import logging
import uuid
from datetime import datetime
from flask import Flask, request, jsonify
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
import threading

from database import db
from product_loader import ProductLoader
from order_manager import OrderManager
from pdf_generator import generate_order_pdf
from logger import setup_logger

# ─── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
logger = setup_logger()

# ─── Load Products from Excel on startup ──────────────────────────────────────
product_loader = ProductLoader(excel_path="../data/products.xlsx")
products = product_loader.load()
logger.info(f"Loaded {len(products)} products from Excel: {[p['name'] for p in products]}")

order_manager = OrderManager()

# ─── Twilio Config (set in .env) ───────────────────────────────────────────────
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WA_NUMBER   = os.getenv("TWILIO_WA_NUMBER", "whatsapp:+14155238886")  # Twilio sandbox
UPI_ID             = os.getenv("UPI_ID", "debankamvlsi-1@okhdfcbank")
MERCHANT_NAME      = "Sujan Dry Fruits"
SHOP_ADDRESS       = "Your Shop Address Here, City - 700001"

twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) if TWILIO_ACCOUNT_SID else None


# ─── Conversation State Machine ───────────────────────────────────────────────
# States:
#  IDLE → GREETING → PRODUCT_SELECT → WEIGHT_SELECT → ADDRESS → PAYMENT → DONE

def get_state(phone):
    return db.get(f"state:{phone}", {})

def set_state(phone, data):
    db[f"state:{phone}"] = data

def clear_state(phone):
    db.pop(f"state:{phone}", None)


def build_product_menu():
    lines = ["🛒 *What do you want to buy?*\n"]
    for i, p in enumerate(products, 1):
        lines.append(f"{i}. {p['name']}")
    lines.append("\nReply with the number of your choice.")
    return "\n".join(lines)


def build_weight_menu(product):
    lines = [f"📦 *{product['name']} - Select Weight:*\n"]
    idx = 1
    options = []
    for weight, price in product["prices"].items():
        if price:
            lines.append(f"{idx}. {weight} - ₹{price}/-")
            options.append({"index": idx, "weight": weight, "price": price})
            idx += 1
    lines.append("\nReply with the number of your choice.")
    return "\n".join(lines), options


def build_payment_message(order):
    upi_link = (
        f"upi://pay?pa={UPI_ID}"
        f"&pn={MERCHANT_NAME.replace(' ', '%20')}"
        f"&am={order['price']}"
        f"&cu=INR"
        f"&tn=Order-{order['order_id']}"
    )
    msg = (
        f"💳 *Payment Details*\n\n"
        f"Amount: ₹{order['price']}/-\n"
        f"UPI ID: `{UPI_ID}`\n\n"
        f"👉 Pay via:\n"
        f"• Google Pay / PhonePe / Paytm\n"
        f"• Search UPI ID: *{UPI_ID}*\n\n"
        f"After payment, reply:\n"
        f"*PAID <Transaction ID>*\n\n"
        f"Example: PAID TXN123456789\n\n"
        f"Order ID: `{order['order_id']}`"
    )
    return msg


def send_message(to_number, body, media_url=None):
    """Send WhatsApp message via Twilio."""
    if not twilio_client:
        logger.warning(f"[DRY RUN] To: {to_number} | Msg: {body[:60]}...")
        return
    try:
        kwargs = {
            "from_": TWILIO_WA_NUMBER,
            "to": f"whatsapp:{to_number}",
            "body": body
        }
        if media_url:
            kwargs["media_url"] = [media_url]
        twilio_client.messages.create(**kwargs)
    except Exception as e:
        logger.error(f"Twilio send error to {to_number}: {e}")


# ─── Main Message Handler ──────────────────────────────────────────────────────
def handle_message(phone, text):
    text = text.strip()
    text_lower = text.lower()
    state = get_state(phone)
    step = state.get("step", "IDLE")

    logger.info(f"[{phone}] Step={step} | Msg='{text}'")

    # ── GREETING ──
    if text_lower in ("hi", "hello", "hey", "start") or step == "IDLE":
        reply = (
            "🌟 *Welcome to Sujan Dry Fruits!* 🌟\n"
            "We are Happy To Serve You 😊\n\n"
        )
        reply += build_product_menu()
        set_state(phone, {"step": "PRODUCT_SELECT"})
        return reply

    # ── PRODUCT SELECTION ──
    if step == "PRODUCT_SELECT":
        if text.isdigit():
            idx = int(text) - 1
            if 0 <= idx < len(products):
                product = products[idx]
                weight_msg, options = build_weight_menu(product)
                set_state(phone, {
                    "step": "WEIGHT_SELECT",
                    "product": product["name"],
                    "weight_options": options
                })
                return weight_msg
        return "❗ Please reply with a valid number from the menu.\n\n" + build_product_menu()

    # ── WEIGHT SELECTION ──
    if step == "WEIGHT_SELECT":
        options = state.get("weight_options", [])
        if text.isdigit():
            idx = int(text) - 1
            if 0 <= idx < len(options):
                chosen = options[idx]
                order_id = str(uuid.uuid4())[:8].upper()
                set_state(phone, {
                    "step": "ADDRESS",
                    "product": state["product"],
                    "weight": chosen["weight"],
                    "price": chosen["price"],
                    "order_id": order_id
                })
                return (
                    f"✅ Selected: *{state['product']}* - {chosen['weight']} @ ₹{chosen['price']}/-\n\n"
                    f"📍 *Please enter your delivery address:*"
                )
        _, options_rebuilt = build_weight_menu(
            next(p for p in products if p["name"] == state["product"])
        )
        return "❗ Please reply with a valid number.\n\n" + build_weight_menu(
            next(p for p in products if p["name"] == state["product"])
        )[0]

    # ── ADDRESS ──
    if step == "ADDRESS":
        if len(text) < 10:
            return "❗ Address seems too short. Please enter your full delivery address."
        state["address"] = text
        state["step"] = "PAYMENT"
        set_state(phone, state)
        return build_payment_message(state)

    # ── PAYMENT CONFIRMATION ──
    if step == "PAYMENT":
        if text_lower.startswith("paid"):
            parts = text.split()
            txn_id = parts[1] if len(parts) > 1 else "UNKNOWN"
            state["txn_id"] = txn_id
            state["step"] = "DONE"
            state["date"] = datetime.now().strftime("%d-%m-%Y %H:%M")
            set_state(phone, state)

            # Save order
            order_manager.save_order(phone, state)

            # Generate PDF
            pdf_path = generate_order_pdf(state, phone)

            logger.info(
                f"ORDER CONFIRMED | Phone={phone} | "
                f"Order={state['order_id']} | Product={state['product']} | "
                f"Weight={state['weight']} | Price=₹{state['price']} | "
                f"TXN={txn_id}"
            )

            # Send confirmation text
            confirm_msg = (
                f"✅ *Payment Done! Order Confirmed!* 🎉\n\n"
                f"📋 Order Summary:\n"
                f"• Product: {state['product']}\n"
                f"• Weight: {state['weight']}\n"
                f"• Amount: ₹{state['price']}/-\n"
                f"• Transaction ID: {txn_id}\n"
                f"• Order ID: {state['order_id']}\n\n"
                f"🚚 We will deliver to your address soon!\n"
                f"Thank you for shopping with *Sujan Dry Fruits* 🙏\n\n"
                f"📄 Your order receipt PDF is being sent..."
            )

            # Clear state
            clear_state(phone)

            # Schedule PDF send (async)
            if pdf_path and twilio_client:
                threading.Timer(2, lambda: send_pdf_to_user(phone, pdf_path)).start()

            return confirm_msg

        elif text_lower in ("cancel", "quit", "exit"):
            clear_state(phone)
            return "❌ Order cancelled. Type *Hi* to start again."
        else:
            return (
                "⏳ Waiting for your payment confirmation.\n\n"
                "After paying, reply: *PAID <Transaction ID>*\n"
                "Example: `PAID TXN123456789`\n\n"
                "To cancel, type: *cancel*"
            )

    # ── DONE / RESTART ──
    if step == "DONE" or text_lower in ("hi", "hello", "start"):
        clear_state(phone)
        reply = (
            "🌟 *Welcome back to Sujan Dry Fruits!* 🌟\n"
            "We are Happy To Serve You 😊\n\n"
        )
        reply += build_product_menu()
        set_state(phone, {"step": "PRODUCT_SELECT"})
        return reply

    return "Type *Hi* to start shopping! 🛒"


def send_pdf_to_user(phone, pdf_path):
    """Upload PDF and send via Twilio (requires publicly accessible URL)."""
    # In production: upload pdf_path to S3/Cloudinary and pass URL
    # For now, log that PDF is ready
    logger.info(f"PDF ready for {phone}: {pdf_path}")


# ─── Flask Webhook ─────────────────────────────────────────────────────────────
@app.route("/webhook", methods=["POST"])
def webhook():
    incoming_msg = request.values.get("Body", "").strip()
    from_number  = request.values.get("From", "").replace("whatsapp:", "")

    logger.info(f"INCOMING | From={from_number} | Msg='{incoming_msg}'")

    reply_text = handle_message(from_number, incoming_msg)

    resp = MessagingResponse()
    resp.message(reply_text)
    return str(resp)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "products_loaded": len(products),
        "timestamp": datetime.now().isoformat()
    })


if __name__ == "__main__":
    logger.info("🚀 Sujan Dry Fruits WhatsApp Bot starting...")
    app.run(host="0.0.0.0", port=5000, debug=False)
