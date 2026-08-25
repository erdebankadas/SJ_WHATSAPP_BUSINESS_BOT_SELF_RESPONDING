# """
# Sujan Dry Fruits - WhatsApp Bot (Python)
# Payment options: 1. QR Code  2. UPI ID
# Owner gets notified on every new order.
# """

# from flask import Flask, request, jsonify
# from product_loader import load_products
# from order_manager  import save_order
# from pdf_generator  import generate_pdf
# from log_exporter   import export_logs_to_excel
# from logger         import get_logger
# from datetime       import datetime
# import uuid, os, re

# app = Flask(__name__)
# log = get_logger()

# PRODUCTS = load_products()
# log.info(f"Loaded {len(PRODUCTS)} products: {[p['name'] for p in PRODUCTS]}")

# sessions = {}

# UPI_ID        = "debankamvlsi-1@okhdfcbank"
# MERCHANT      = "Sujan Dry Foods"
# SUPPORT_PHONE = "+916289983761"
# OWNER_NUMBER  = "916289983761"
# ADMIN_NUMBERS = ["916289983761"]


# def product_menu():
#     msg  = "🌟 *Welcome to Sujan Dry Fruits!* 🌟\n"
#     msg += "We are Happy To Serve You 😊\n\n"
#     msg += "🛒 *What do you want to buy?*\n\n"
#     for i, p in enumerate(PRODUCTS, 1):
#         msg += f"{i}. {p['name']}\n"
#     msg += "\nReply with the number of your choice."
#     return msg


# def weight_menu(product):
#     msg     = f"📦 *{product['name']} — Select Weight:*\n\n"
#     options = []
#     idx     = 1
#     for weight, price in product["prices"].items():
#         if price:
#             msg += f"{idx}. {weight} — Rs.{price}/-\n"
#             options.append({"index": idx, "weight": weight, "price": price})
#             idx += 1
#     msg += "\nReply with the number of your choice."
#     return msg, options


# def gen_order_id():
#     return str(uuid.uuid4())[:8].upper()


# def is_txn_id(text):
#     t = text.strip()
#     if t.lower() in ("cancel", "quit", "exit", "hi", "hello", "hey", "start"):
#         return False
#     if t.isdigit() and len(t) <= 4:
#         return False
#     return bool(re.match(r'^[A-Za-z0-9]{6,30}$', t))


# def owner_notification(phone, state, txn_id):
#     return (
#         f"🔔 *NEW ORDER RECEIVED!*\n\n"
#         f"👤 Name     : {state.get('cust_name','')}\n"
#         f"📱 Mobile   : {state.get('cust_mobile','')}\n"
#         f"📞 WA No.   : +{phone}\n"
#         f"📦 Product  : {state.get('product','')}\n"
#         f"⚖️  Weight   : {state.get('weight','')}\n"
#         f"💰 Amount   : Rs.{state.get('price','')}/-\n"
#         f"🧾 TXN ID   : {txn_id}\n"
#         f"🆔 Order ID : {state.get('order_id','')}\n\n"
#         f"📍 *Delivery Address:*\n{state.get('address','')}\n\n"
#         f"🕐 Time: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
#     )


# def handle(phone, text):
#     """Returns 8-tuple: (reply, pdf_path, excel_path, send_upi_qr, amount, order_id, owner_msg, owner_pdf)"""
#     raw   = text.strip()
#     lower = raw.lower()
#     state = sessions.get(phone, {"step": "IDLE"})
#     step  = state.get("step", "IDLE")

#     log.info(f"[{phone}] step={step} | msg='{raw}'")

#     N = (None, None)  # no owner notification shorthand

#     # ── ADMIN: EXPORTLOGS ─────────────────────────────────────────────────────
#     if lower.startswith("exportlogs"):
#         if phone not in ADMIN_NUMBERS:
#             return "❌ Not authorized.", None, None, False, None, None, *N
#         parts    = raw.split()
#         date_str = parts[1].strip() if len(parts) > 1 else datetime.now().strftime("%Y-%m-%d")
#         if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
#             return "❗ Use: EXPORTLOGS YYYY-MM-DD", None, None, False, None, None, *N
#         log.info(f"[ADMIN] Export for {date_str}")
#         excel_path = export_logs_to_excel(date_str)
#         if excel_path:
#             return f"📊 Logs for *{date_str}* — sending Excel...", None, excel_path, False, None, None, *N
#         return f"❌ No orders found for *{date_str}*", None, None, False, None, None, *N

#     # ── IDLE ──────────────────────────────────────────────────────────────────
#     if step == "IDLE":
#         if lower in ("hi", "hello", "hey", "start"):
#             sessions[phone] = {"step": "PRODUCT_SELECT"}
#             return product_menu(), None, None, False, None, None, *N
#         return None, None, None, False, None, None, *N

#     # ── PRODUCT SELECT ────────────────────────────────────────────────────────
#     if step == "PRODUCT_SELECT":
#         if raw.isdigit():
#             idx = int(raw) - 1
#             if 0 <= idx < len(PRODUCTS):
#                 product      = PRODUCTS[idx]
#                 msg, options = weight_menu(product)
#                 sessions[phone] = {
#                     "step":           "WEIGHT_SELECT",
#                     "product":        product["name"],
#                     "weight_options": options,
#                 }
#                 return msg, None, None, False, None, None, *N
#         return "❗ Please reply with a valid number.\n\n" + product_menu(), None, None, False, None, None, *N

#     # ── WEIGHT SELECT ─────────────────────────────────────────────────────────
#     if step == "WEIGHT_SELECT":
#         opts = state.get("weight_options", [])
#         if raw.isdigit():
#             matches = [o for o in opts if o["index"] == int(raw)]
#             if matches:
#                 chosen   = matches[0]
#                 order_id = gen_order_id()
#                 sessions[phone] = {
#                     **state,
#                     "step":     "NAME",
#                     "weight":   chosen["weight"],
#                     "price":    chosen["price"],
#                     "order_id": order_id,
#                 }
#                 return (
#                     f"✅ Selected: *{state['product']}*\n"
#                     f"Weight: {chosen['weight']} — Rs.{chosen['price']}/-\n\n"
#                     f"👤 *Please enter your full name:*"
#                 ), None, None, False, None, None, *N
#         return "❗ Please reply with a valid number.", None, None, False, None, None, *N

#     # ── NAME ─────────────────────────────────────────────────────────────────
#     if step == "NAME":
#         if len(raw) < 2:
#             return (
#                 "❗ Name too short.\n"
#                 "Please enter your *full name*."
#             ), None, None, False, None, None, *N
#         sessions[phone] = {**state, "step": "MOBILE", "cust_name": raw}
#         return (
#             f"✅ Name saved: *{raw}*\n\n"
#             f"📱 *Enter your 10-digit mobile number:*"
#         ), None, None, False, None, None, *N

#     # ── MOBILE ────────────────────────────────────────────────────────────────
#     if step == "MOBILE":
#         mobile = re.sub(r'\D', '', raw)   # strip non-digits
#         if len(mobile) != 10:
#             return (
#                 f"❗ *Invalid mobile number!*\n"
#                 f"You entered *{len(mobile)} digit(s)*\n\n"
#                 f"Please enter a *valid 10-digit* mobile number.\n"
#                 f"Example: *9876543210*"
#             ), None, None, False, None, None, *N
#         sessions[phone] = {**state, "step": "ADDRESS", "cust_mobile": mobile}
#         return (
#             f"✅ Mobile saved: *{mobile}*\n\n"
#             f"📍 *Enter your full delivery address:*\n"
#             f"(Include area, city and pincode)"
#         ), None, None, False, None, None, *N

#     # ── ADDRESS ───────────────────────────────────────────────────────────────
#     if step == "ADDRESS":
#         if len(raw) < 10:
#             return (
#                 "❗ Address too short.\n"
#                 "Please enter your *full delivery address* including area and city."
#             ), None, None, False, None, None, *N

#         sessions[phone] = {**state, "step": "PAYMENT_METHOD", "address": raw}

#         reply = (
#             f"✅ *Details saved!*\n\n"
#             f"📋 *Order Summary:*\n"
#             f"• Name     : {state.get('cust_name','')}\n"
#             f"• Mobile   : {state.get('cust_mobile','')}\n"
#             f"• Product  : {state['product']}\n"
#             f"• Weight   : {state['weight']}\n"
#             f"• Amount   : *Rs.{state['price']}/-*\n"
#             f"• Order ID : {state['order_id']}\n\n"
#             f"💳 *Choose Payment Method:*\n\n"
#             f"1. Pay via QR Code 📷\n"
#             f"2. Pay via UPI ID ⌨️\n\n"
#             f"Reply *1* or *2*"
#         )
#         return reply, None, None, False, None, None, *N

#     # ── PAYMENT METHOD SELECTION ──────────────────────────────────────────────
#     if step == "PAYMENT_METHOD":
#         if lower in ("cancel", "quit", "exit"):
#             sessions.pop(phone, None)
#             return "❌ Order cancelled.\nType *Hi* to start again.", None, None, False, None, None, *N

#         if raw == "1":
#             # QR Code payment
#             sessions[phone] = {**state, "step": "PAYMENT"}
#             reply = (
#                 f"📷 *Pay via QR Code*\n\n"
#                 f"Amount   : *Rs.{state['price']}/-*\n"
#                 f"Order ID : {state['order_id']}\n\n"
#                 f"Scan the QR code below 👇\n"
#                 f"After payment reply with your *Transaction ID*"
#             )
#             return reply, None, None, True, state["price"], state["order_id"], *N

#         elif raw == "2":
#             # UPI ID payment
#             sessions[phone] = {**state, "step": "PAYMENT"}
#             reply = (
#                 f"⌨️ *Pay via UPI ID*\n\n"
#                 f"UPI ID : *{UPI_ID}*\n"
#                 f"Name   : Debanka Das\n"
#                 f"Amount : *Rs.{state['price']}/-*\n\n"
#                 f"👉 *Steps to pay:*\n"
#                 f"• Open Google Pay / PhonePe / Paytm\n"
#                 f"• Tap *Pay* or *Send Money*\n"
#                 f"• Enter UPI ID: *{UPI_ID}*\n"
#                 f"• Enter amount: *Rs.{state['price']}/-*\n"
#                 f"• Complete payment\n\n"
#                 f"✅ After payment reply with your\n"
#                 f"*Transaction ID* only\n\n"
#                 f"Example: *TXN123456789*\n"
#                 f"Order ID: {state['order_id']}"
#             )
#             return reply, None, None, False, None, None, *N

#         return (
#             "❗ Please reply *1* for QR Code or *2* for UPI ID\n\n"
#             "1. Pay via QR Code 📷\n"
#             "2. Pay via UPI ID ⌨️"
#         ), None, None, False, None, None, *N

#     # ── PAYMENT — user replies with Transaction ID ────────────────────────────
#     if step == "PAYMENT":
#         if lower in ("cancel", "quit", "exit"):
#             sessions.pop(phone, None)
#             return "❌ Order cancelled.\nType *Hi* to start again.", None, None, False, None, None, *N

#         if is_txn_id(raw):
#             txn_id      = raw.upper()
#             final_state = {
#                 **state,
#                 "step":   "DONE",
#                 "txn_id": txn_id,
#                 "date":   datetime.now().strftime("%d-%m-%Y %H:%M"),
#             }
#             sessions.pop(phone, None)
#             save_order(phone, final_state)

#             log.info(
#                 f"ORDER CONFIRMED | phone={phone} | order={state['order_id']} | "
#                 f"product={state['product']} | weight={state['weight']} | "
#                 f"price=Rs.{state['price']} | txn={txn_id}"
#             )

#             pdf_path  = generate_pdf(final_state, phone)
#             owner_msg = owner_notification(phone, final_state, txn_id)

#             confirm = (
#                 f"✅ *Payment Done! Order Confirmed!* 🎉\n\n"
#                 f"📋 *Order Details:*\n"
#                 f"• Product        : {state['product']}\n"
#                 f"• Weight         : {state['weight']}\n"
#                 f"• Amount Paid    : Rs.{state['price']}/-\n"
#                 f"• Transaction ID : {txn_id}\n"
#                 f"• Order ID       : {state['order_id']}\n\n"
#                 f"🚚 We will deliver to your address soon!\n"
#                 f"Thank you for shopping with *Sujan Dry Fruits* 🙏\n\n"
#                 f"📄 Your order receipt PDF is attached below."
#             )
#             return confirm, pdf_path, None, False, None, None, owner_msg, pdf_path

#         return (
#             f"⏳ Waiting for your *Transaction ID*.\n\n"
#             f"After paying reply with the Transaction ID only.\n"
#             f"Example: *TXN123456789*  or  *316542819234*\n\n"
#             f"To cancel: type *cancel*"
#         ), None, None, False, None, None, *N

#     sessions[phone] = {"step": "IDLE"}
#     return None, None, None, False, None, None, *N


# @app.route("/message", methods=["POST"])
# def message():
#     data  = request.json or {}
#     phone = data.get("phone", "")
#     text  = data.get("text",  "")

#     reply, pdf_path, excel_path, send_upi_qr, amount, order_id, owner_msg, owner_pdf = handle(phone, text)

#     return jsonify({
#         "reply":        reply,
#         "pdf_path":     pdf_path,
#         "excel_path":   excel_path,
#         "send_upi_qr":  send_upi_qr,
#         "amount":       amount,
#         "order_id":     order_id,
#         "owner_msg":    owner_msg,
#         "owner_pdf":    owner_pdf,
#         "owner_number": OWNER_NUMBER,
#     })


# @app.route("/health")
# def health():
#     return jsonify({
#         "status":   "ok",
#         "products": len(PRODUCTS),
#         "sessions": len(sessions),
#         "time":     datetime.now().isoformat(),
#     })


# if __name__ == "__main__":
#     log.info("=" * 60)
#     log.info("  SUJAN DRY FRUITS — WhatsApp Bot Starting")
#     log.info("=" * 60)
#     app.run(host="127.0.0.1", port=5000, debug=False)

"""
Sujan Dry Fruits - WhatsApp Bot (Python)
Payment options: 1. QR Code  2. UPI ID
Owner gets notified on every new order.
"""

"""
Sujan Dry Fruits - WhatsApp Bot (Python)
Payment options: 1. QR Code  2. UPI ID
Owner gets notified on every new order.
"""

from flask import Flask, request, jsonify
from product_loader import load_products
from order_manager  import save_order
from pdf_generator  import generate_pdf
from log_exporter   import export_logs_to_excel
from logger         import get_logger
from datetime       import datetime
import uuid, os, re

app = Flask(__name__)
log = get_logger()

PRODUCTS = load_products()
log.info(f"Loaded {len(PRODUCTS)} products: {[p['name'] for p in PRODUCTS]}")

sessions = {}

UPI_ID        = "debankamvlsi-1@okhdfcbank"
MERCHANT      = "Sujan Dry Foods"
SUPPORT_PHONE = "+916289983761"
OWNER_NUMBER  = "916289983761"
ADMIN_NUMBERS = ["916289983761"]


def product_menu():
    msg  = "🌟 *Welcome to Sujan Dry Fruits!* 🌟\n"
    msg += "We are Happy To Serve You 😊\n\n"
    msg += "🛒 *What do you want to buy?*\n\n"
    for i, p in enumerate(PRODUCTS, 1):
        msg += f"{i}. {p['name']}\n"
    msg += "\nReply with the number of your choice."
    return msg


def weight_menu(product):
    msg     = f"📦 *{product['name']} — Select Weight:*\n\n"
    options = []
    idx     = 1
    for weight, price in product["prices"].items():
        if price:
            msg += f"{idx}. {weight} — Rs.{price}/-\n"
            options.append({"index": idx, "weight": weight, "price": price})
            idx += 1
    msg += "\nReply with the number of your choice."
    return msg, options


def gen_order_id():
    return str(uuid.uuid4())[:8].upper()


def is_txn_id(text):
    """UPI Transaction ID / UTR must be exactly 12 numeric digits."""
    t = text.strip()
    if t.lower() in ("cancel", "quit", "exit", "hi", "hello", "hey", "start"):
        return False
    return bool(re.match(r'^\d{12}$', t))


def txn_error_msg(text):
    t = text.strip()
    if re.search(r"[A-Za-z]", t):
        return ("*Invalid UTR Number!*\n\n"
                "Alphabets are *NOT allowed*.\n"
                "UTR must be *12 numeric digits* only.\n\n"
                "Example: *123456789012*\n\n"
                "To cancel: type *cancel*")
    elif re.search(r"[^0-9]", t):
        return ("*Invalid UTR Number!*\n\n"
                "Special characters are *NOT allowed*.\n"
                "UTR must be *12 numeric digits* only.\n\n"
                "Example: *123456789012*\n\n"
                "To cancel: type *cancel*")
    elif len(t) < 12:
        return (f"*Invalid UTR Number!*\n\n"
                f"You entered *{len(t)} digit(s)* - too short!\n"
                f"UTR must be exactly *12 digits*.\n\n"
                f"Example: *123456789012*\n\n"
                f"To cancel: type *cancel*")
    elif len(t) > 12:
        return (f"*Invalid UTR Number!*\n\n"
                f"You entered *{len(t)} digit(s)* - too long!\n"
                f"UTR must be exactly *12 digits*.\n\n"
                f"Example: *123456789012*\n\n"
                f"To cancel: type *cancel*")
    return None




def owner_notification(phone, state, txn_id):
    return (
        f"🔔 *NEW ORDER RECEIVED!*\n\n"
        f"👤 Name     : {state.get('cust_name','')}\n"
        f"📱 Mobile   : {state.get('cust_mobile','')}\n"
        f"📞 WA No.   : +{phone}\n"
        f"📦 Product  : {state.get('product','')}\n"
        f"⚖️  Weight   : {state.get('weight','')}\n"
        f"💰 Amount   : Rs.{state.get('price','')}/-\n"
        f"🧾 TXN ID   : {txn_id}\n"
        f"🆔 Order ID : {state.get('order_id','')}\n\n"
        f"📍 *Delivery Address:*\n{state.get('address','')}\n\n"
        f"🕐 Time: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
    )


def handle(phone, text):
    """Returns 8-tuple: (reply, pdf_path, excel_path, send_upi_qr, amount, order_id, owner_msg, owner_pdf)"""
    raw   = text.strip()
    lower = raw.lower()
    state = sessions.get(phone, {"step": "IDLE"})
    step  = state.get("step", "IDLE")

    log.info(f"[{phone}] step={step} | msg='{raw}'")

    N = (None, None)  # no owner notification shorthand

    # ── ADMIN: EXPORTLOGS ─────────────────────────────────────────────────────
    if lower.startswith("exportlogs"):
        if phone not in ADMIN_NUMBERS:
            return "❌ Not authorized.", None, None, False, None, None, *N
        parts    = raw.split()
        date_str = parts[1].strip() if len(parts) > 1 else datetime.now().strftime("%Y-%m-%d")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return "❗ Use: EXPORTLOGS YYYY-MM-DD", None, None, False, None, None, *N
        log.info(f"[ADMIN] Export for {date_str}")
        excel_path = export_logs_to_excel(date_str)
        if excel_path:
            return f"📊 Logs for *{date_str}* — sending Excel...", None, excel_path, False, None, None, *N
        return f"❌ No orders found for *{date_str}*", None, None, False, None, None, *N

    # ── IDLE ──────────────────────────────────────────────────────────────────
    if step == "IDLE":
        if lower in ("hi", "hello", "hey", "start"):
            sessions[phone] = {"step": "PRODUCT_SELECT"}
            return product_menu(), None, None, False, None, None, *N
        return None, None, None, False, None, None, *N

    # ── PRODUCT SELECT ────────────────────────────────────────────────────────
    if step == "PRODUCT_SELECT":
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(PRODUCTS):
                product      = PRODUCTS[idx]
                msg, options = weight_menu(product)
                sessions[phone] = {
                    "step":           "WEIGHT_SELECT",
                    "product":        product["name"],
                    "weight_options": options,
                }
                return msg, None, None, False, None, None, *N
        return "❗ Please reply with a valid number.\n\n" + product_menu(), None, None, False, None, None, *N

    # ── WEIGHT SELECT ─────────────────────────────────────────────────────────
    if step == "WEIGHT_SELECT":
        opts = state.get("weight_options", [])
        if raw.isdigit():
            matches = [o for o in opts if o["index"] == int(raw)]
            if matches:
                chosen   = matches[0]
                order_id = gen_order_id()
                sessions[phone] = {
                    **state,
                    "step":     "NAME",
                    "weight":   chosen["weight"],
                    "price":    chosen["price"],
                    "order_id": order_id,
                }
                return (
                    f"✅ Selected: *{state['product']}*\n"
                    f"Weight: {chosen['weight']} — Rs.{chosen['price']}/-\n\n"
                    f"👤 *Please enter your full name:*"
                ), None, None, False, None, None, *N
        return "❗ Please reply with a valid number.", None, None, False, None, None, *N

    # ── NAME ─────────────────────────────────────────────────────────────────
    if step == "NAME":
        if len(raw) < 2:
            return (
                "❗ Name too short.\n"
                "Please enter your *full name*."
            ), None, None, False, None, None, *N
        sessions[phone] = {**state, "step": "MOBILE", "cust_name": raw}
        return (
            f"✅ Name saved: *{raw}*\n\n"
            f"📱 *Enter your 10-digit mobile number:*"
        ), None, None, False, None, None, *N

    # ── MOBILE ────────────────────────────────────────────────────────────────
    if step == "MOBILE":
        mobile = re.sub(r'\D', '', raw)   # strip non-digits
        if len(mobile) != 10:
            return (
                f"❗ *Invalid mobile number!*\n"
                f"You entered *{len(mobile)} digit(s)*\n\n"
                f"Please enter a *valid 10-digit* mobile number.\n"
                f"Example: *9876543210*"
            ), None, None, False, None, None, *N
        sessions[phone] = {**state, "step": "ADDRESS", "cust_mobile": mobile}
        return (
            f"✅ Mobile saved: *{mobile}*\n\n"
            f"📍 *Enter your full delivery address:*\n"
            f"(Include area, city and pincode)"
        ), None, None, False, None, None, *N

    # ── ADDRESS ───────────────────────────────────────────────────────────────
    if step == "ADDRESS":
        if len(raw) < 10:
            return (
                "❗ Address too short.\n"
                "Please enter your *full delivery address* including area and city."
            ), None, None, False, None, None, *N

        sessions[phone] = {**state, "step": "PAYMENT_METHOD", "address": raw}

        reply = (
            f"✅ *Details saved!*\n\n"
            f"📋 *Order Summary:*\n"
            f"• Name     : {state.get('cust_name','')}\n"
            f"• Mobile   : {state.get('cust_mobile','')}\n"
            f"• Product  : {state['product']}\n"
            f"• Weight   : {state['weight']}\n"
            f"• Amount   : *Rs.{state['price']}/-*\n"
            f"• Order ID : {state['order_id']}\n\n"
            f"💳 *Choose Payment Method:*\n\n"
            f"1. Pay via QR Code 📷\n"
            f"2. Pay via UPI ID ⌨️\n\n"
            f"Reply *1* or *2*"
        )
        return reply, None, None, False, None, None, *N

    # ── PAYMENT METHOD SELECTION ──────────────────────────────────────────────
    if step == "PAYMENT_METHOD":
        if lower in ("cancel", "quit", "exit"):
            sessions.pop(phone, None)
            return "❌ Order cancelled.\nType *Hi* to start again.", None, None, False, None, None, *N

        if raw == "1":
            # QR Code payment
            sessions[phone] = {**state, "step": "PAYMENT"}
            reply = (
                f"📷 *Pay via QR Code*\n\n"
                f"Amount   : *Rs.{state['price']}/-*\n"
                f"Order ID : {state['order_id']}\n\n"
                f"Scan the QR code below 👇\n"
                f"After payment reply with your\n"
                f"*UPI Transaction ID / UTR* (12 digits)\n\n"
                f"Example: *123456789012*"
            )
            return reply, None, None, True, state["price"], state["order_id"], *N

        elif raw == "2":
            # UPI ID payment
            sessions[phone] = {**state, "step": "PAYMENT"}
            reply = (
                f"⌨️ *Pay via UPI ID*\n\n"
                f"UPI ID : *{UPI_ID}*\n"
                f"Name   : Debanka Das\n"
                f"Amount : *Rs.{state['price']}/-*\n\n"
                f"👉 *Steps to pay:*\n"
                f"• Open Google Pay / PhonePe / Paytm\n"
                f"• Tap *Pay* or *Send Money*\n"
                f"• Enter UPI ID: *{UPI_ID}*\n"
                f"• Enter amount: *Rs.{state['price']}/-*\n"
                f"• Complete payment\n\n"
                f"✅ After payment reply with your\n"
                f"*UPI Transaction ID / UTR* (12 digits)\n\n"
                f"Example: *123456789012*\n"
                f"Order ID: {state['order_id']}"
            )
            return reply, None, None, False, None, None, *N

        return (
            "❗ Please reply *1* for QR Code or *2* for UPI ID\n\n"
            "1. Pay via QR Code 📷\n"
            "2. Pay via UPI ID ⌨️"
        ), None, None, False, None, None, *N

    # ── PAYMENT — user replies with Transaction ID ────────────────────────────
    if step == "PAYMENT":
        if lower in ("cancel", "quit", "exit"):
            sessions.pop(phone, None)
            return "❌ Order cancelled.\nType *Hi* to start again.", None, None, False, None, None, *N

        if is_txn_id(raw):
            txn_id      = raw.upper()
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

            pdf_path  = generate_pdf(final_state, phone)
            owner_msg = owner_notification(phone, final_state, txn_id)

            confirm = (
                f"✅ *Payment Done! Order Confirmed!* 🎉\n\n"
                f"📋 *Order Details:*\n"
                f"• Product        : {state['product']}\n"
                f"• Weight         : {state['weight']}\n"
                f"• Amount Paid    : Rs.{state['price']}/-\n"
                f"• UTR No.        : {txn_id}\n"
                f"• Order ID       : {state['order_id']}\n\n"
                f"🚚 We will deliver to your address soon!\n"
                f"Thank you for shopping with *Sujan Dry Fruits* 🙏\n\n"
                f"📄 Your order receipt PDF is attached below."
            )
            return confirm, pdf_path, None, False, None, None, owner_msg, pdf_path

        err = txn_error_msg(raw)
        if err:
            return err, None, None, False, None, None, *N
        return (
            "⏳ Please send your *UPI Transaction ID / UTR*\n\n"
            "It must be exactly *12 numeric digits*.\n"
            "Example: *123456789012*\n\n"
            "To cancel: type *cancel*"
        ), None, None, False, None, None, *N

    sessions[phone] = {"step": "IDLE"}
    return None, None, None, False, None, None, *N


@app.route("/message", methods=["POST"])
def message():
    data  = request.json or {}
    phone = data.get("phone", "")
    text  = data.get("text",  "")

    reply, pdf_path, excel_path, send_upi_qr, amount, order_id, owner_msg, owner_pdf = handle(phone, text)

    return jsonify({
        "reply":        reply,
        "pdf_path":     pdf_path,
        "excel_path":   excel_path,
        "send_upi_qr":  send_upi_qr,
        "amount":       amount,
        "order_id":     order_id,
        "owner_msg":    owner_msg,
        "owner_pdf":    owner_pdf,
        "owner_number": OWNER_NUMBER,
    })


@app.route("/health")
def health():
    return jsonify({
        "status":   "ok",
        "products": len(PRODUCTS),
        "sessions": len(sessions),
        "time":     datetime.now().isoformat(),
    })


if __name__ == "__main__":
    log.info("=" * 60)
    log.info("  SUJAN DRY FRUITS — WhatsApp Bot Starting")
    log.info("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=False)
