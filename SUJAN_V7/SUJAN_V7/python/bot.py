"""
Sujan Dry Fruits - WhatsApp Bot v6
Features: OTP on order, FORGOT flow, DELIVERYOTP, DELIVERYNOOTP
"""

from flask import Flask, request, jsonify
from product_loader import load_products
from order_manager  import save_order, get_orders_by_mobile, update_delivery_status
from pdf_generator  import generate_pdf
from log_exporter   import export_logs_to_excel
from logger         import get_logger
from datetime       import datetime
import uuid, os, re, random

app = Flask(__name__)
log = get_logger()

PRODUCTS      = load_products()
log.info(f"Loaded {len(PRODUCTS)} products: {[p['name'] for p in PRODUCTS]}")

sessions      = {}
UPI_ID        = "debankamvlsi-1@okhdfcbank"
MERCHANT      = "Sujan Dry Foods"
SUPPORT_PHONE = "+916289983769"
OWNER_NUMBER  = "916289983769"
ADMIN_NUMBERS = ["916289983769"]


def product_menu():
    msg = "*Welcome to Sujan Dry Fruits!*\nWe are Happy To Serve You\n\n*What do you want to buy?*\n\n"
    for i, p in enumerate(PRODUCTS, 1):
        msg += f"{i}. {p['name']}\n"
    msg += "\nReply with the number of your choice."
    return msg


def weight_menu(product):
    msg, options, idx = f"*{product['name']} - Select Weight:*\n\n", [], 1
    for weight, price in product["prices"].items():
        if price:
            msg += f"{idx}. {weight} - Rs.{price}/-\n"
            options.append({"index": idx, "weight": weight, "price": price})
            idx += 1
    msg += "\nReply with the number of your choice."
    return msg, options


def gen_order_id(): return str(uuid.uuid4())[:8].upper()
def gen_otp():      return str(random.randint(100000, 999999))


def is_valid_mobile(text):
    return bool(re.match(r'^\d{10}$', text.strip()))


def is_txn_id(text):
    t = text.strip()
    if t.lower() in ("cancel","quit","exit","hi","hello","hey","start","forgot","deliveryotp","deliverynootp"):
        return False
    return bool(re.match(r'^\d{12}$', t))


def txn_error(text):
    t = text.strip()
    if re.search(r'[A-Za-z]', t):
        return "*Invalid UTR!*\nAlphabets NOT allowed.\nUTR must be *12 numeric digits*.\nExample: *123456789012*\nTo cancel: type *cancel*"
    if re.search(r'[^0-9]', t):
        return "*Invalid UTR!*\nSpecial characters NOT allowed.\nUTR must be *12 numeric digits*.\nExample: *123456789012*\nTo cancel: type *cancel*"
    if len(t) < 12:
        return f"*Invalid UTR!*\nYou entered *{len(t)} digit(s)* - too short!\nMust be exactly *12 digits*.\nExample: *123456789012*\nTo cancel: type *cancel*"
    if len(t) > 12:
        return f"*Invalid UTR!*\nYou entered *{len(t)} digit(s)* - too long!\nMust be exactly *12 digits*.\nExample: *123456789012*\nTo cancel: type *cancel*"
    return None


def owner_notification(phone, state, txn_id):
    return (f"*NEW ORDER RECEIVED!*\n\n"
            f"Name     : {state.get('cust_name','')}\n"
            f"Mobile   : {state.get('cust_mobile','')}\n"
            f"WA No.   : +{phone}\n"
            f"Product  : {state.get('product','')}\n"
            f"Weight   : {state.get('weight','')}\n"
            f"Amount   : Rs.{state.get('price','')}/-\n"
            f"UTR No.  : {txn_id}\n"
            f"Order ID : {state.get('order_id','')}\n"
            f"OTP      : {state.get('otp','')}\n\n"
            f"*Delivery Address:*\n{state.get('address','')}\n\n"
            f"Time: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")


def format_orders_customer(orders):
    if not orders:
        return "No orders found for this mobile number."
    msg = f"*Your Orders ({len(orders)}):*\n\n"
    for i, o in enumerate(orders, 1):
        msg += (f"*Order {i}:*\n"
                f"  Order ID : {o.get('order_id','')}\n"
                f"  Product  : {o.get('product','')}\n"
                f"  Weight   : {o.get('weight','')}\n"
                f"  Amount   : Rs.{o.get('price','')}/-\n"
                f"  OTP      : *{o.get('otp','')}*\n"
                f"  Status   : {o.get('delivery_status','Pending')}\n"
                f"  Date     : {o.get('date','')}\n\n")
    msg += "_Save your OTP for delivery verification._"
    return msg


def handle(phone, text):
    raw, lower = text.strip(), text.strip().lower()
    state = sessions.get(phone, {"step": "IDLE"})
    step  = state.get("step", "IDLE")
    log.info(f"[{phone}] step={step} | msg='{raw}'")
    N = (None, None)

    # ── ADMIN EXPORTLOGS ──────────────────────────────────────────────────────
    if lower.startswith("exportlogs"):
        if phone not in ADMIN_NUMBERS:
            return "Not authorized.", None, None, False, None, None, *N
        parts    = raw.split()
        date_str = parts[1].strip() if len(parts) > 1 else datetime.now().strftime("%Y-%m-%d")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return "Use: EXPORTLOGS YYYY-MM-DD", None, None, False, None, None, *N
        excel_path = export_logs_to_excel(date_str)
        if excel_path:
            return f"Logs for *{date_str}* - sending Excel...", None, excel_path, False, None, None, *N
        return f"No orders found for *{date_str}*", None, None, False, None, None, *N

    # ── FORGOT OTP ────────────────────────────────────────────────────────────
    if lower == "forgot":
        sessions[phone] = {"step": "FORGOT_MOBILE"}
        return "*Order Lookup*\n\nEnter your *10-digit mobile number* used while ordering:", None, None, False, None, None, *N

    if step == "FORGOT_MOBILE":
        if not is_valid_mobile(raw):
            return f"Invalid! Enter a valid *10-digit mobile number*.", None, None, False, None, None, *N
        orders = get_orders_by_mobile(raw.strip())
        sessions.pop(phone, None)
        if not orders:
            return f"No orders found for *{raw.strip()}*.\nContact support: {SUPPORT_PHONE}", None, None, False, None, None, *N
        return format_orders_customer(orders), None, None, False, None, None, *N

    # ── DELIVERYOTP ───────────────────────────────────────────────────────────
    if lower == "deliveryotp":
        sessions[phone] = {"step": "DELIV_OTP_MOBILE"}
        return "*Delivery with OTP*\n\nEnter customer's *10-digit mobile number:*", None, None, False, None, None, *N

    if step == "DELIV_OTP_MOBILE":
        if not is_valid_mobile(raw):
            return "Invalid! Enter a valid *10-digit mobile number*.", None, None, False, None, None, *N
        orders  = get_orders_by_mobile(raw.strip())
        pending = [o for o in orders if o.get("delivery_status","Pending") == "Pending"]
        if not pending:
            sessions.pop(phone, None)
            return f"No pending orders for *{raw.strip()}*.", None, None, False, None, None, *N
        sessions[phone] = {"step": "DELIV_OTP_VERIFY", "delivery_mobile": raw.strip(), "pending_orders": pending}
        order_list = "\n".join([f"  {i+1}. {o['order_id']} | {o['product']} {o['weight']}" for i,o in enumerate(pending)])
        return (f"Found *{len(pending)} pending order(s)* for {raw.strip()}:\n\n{order_list}\n\nEnter customer's *OTP:*"), None, None, False, None, None, *N

    if step == "DELIV_OTP_VERIFY":
        pending = state.get("pending_orders", [])
        mobile  = state.get("delivery_mobile", "")
        matched = [o for o in pending if str(o.get("otp","")) == raw.strip()]
        if not matched:
            return "*OTP does not match!*\nPlease enter the correct *6-digit OTP*.", None, None, False, None, None, *N
        for o in matched:
            update_delivery_status(o["order_id"], "Delivered with OTP")
            log.info(f"DELIVERED WITH OTP | order={o['order_id']} | mobile={mobile}")
        sessions.pop(phone, None)
        order_info  = "\n".join([f"  {o['order_id']} | {o['product']} {o['weight']}" for o in matched])
        cust_phone  = matched[0].get("phone","")
        cust_notify = (f"*Your order has been delivered!*\n\n"
                       f"Order ID : {matched[0].get('order_id','')}\n"
                       f"Product  : {matched[0].get('product','')}\n"
                       f"Status   : *Delivered with OTP*\n\n"
                       f"Thank you for shopping with *Sujan Dry Fruits!*")
        reply = (f"*Delivery Confirmed!*\n\nMobile: {mobile}\nOTP Verified: {raw.strip()}\n\nDelivered:\n{order_info}\n\nStatus: *Delivered with OTP*")
        return reply, None, None, False, None, None, cust_notify, cust_phone

    # ── DELIVERYNOOTP ─────────────────────────────────────────────────────────
    if lower == "deliverynootp":
        sessions[phone] = {"step": "DELIV_NOOTP_MOBILE"}
        return "*Delivery without OTP*\n\nEnter customer's *10-digit mobile number:*", None, None, False, None, None, *N

    if step == "DELIV_NOOTP_MOBILE":
        if not is_valid_mobile(raw):
            return "Invalid! Enter a valid *10-digit mobile number*.", None, None, False, None, None, *N
        orders  = get_orders_by_mobile(raw.strip())
        pending = [o for o in orders if o.get("delivery_status","Pending") == "Pending"]
        if not pending:
            sessions.pop(phone, None)
            return f"No pending orders for *{raw.strip()}*.", None, None, False, None, None, *N
        for o in pending:
            update_delivery_status(o["order_id"], "Delivered without OTP")
            log.info(f"DELIVERED WITHOUT OTP | order={o['order_id']} | mobile={raw.strip()}")
        sessions.pop(phone, None)
        order_info  = "\n".join([f"  {o['order_id']} | {o['product']} {o['weight']}" for o in pending])
        cust_phone  = pending[0].get("phone","")
        cust_notify = (f"*Your order has been delivered!*\n\n"
                       f"Order ID : {pending[0].get('order_id','')}\n"
                       f"Product  : {pending[0].get('product','')}\n"
                       f"Status   : *Delivered without OTP*\n\n"
                       f"Thank you for shopping with *Sujan Dry Fruits!*")
        reply = (f"*Delivery Confirmed!*\n\nMobile: {raw.strip()}\n\nDelivered:\n{order_info}\n\nStatus: *Delivered without OTP*")
        return reply, None, None, False, None, None, cust_notify, cust_phone

    # ── IDLE ──────────────────────────────────────────────────────────────────
    if step == "IDLE":
        if lower in ("hi","hello","hey","start"):
            sessions[phone] = {"step": "PRODUCT_SELECT"}
            return product_menu(), None, None, False, None, None, *N
        return None, None, None, False, None, None, *N

    # ── PRODUCT SELECT ────────────────────────────────────────────────────────
    if step == "PRODUCT_SELECT":
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(PRODUCTS):
                product = PRODUCTS[idx]
                msg, options = weight_menu(product)
                sessions[phone] = {"step":"WEIGHT_SELECT","product":product["name"],"weight_options":options}
                return msg, None, None, False, None, None, *N
        return "Please reply with a valid number.\n\n" + product_menu(), None, None, False, None, None, *N

    # ── WEIGHT SELECT ─────────────────────────────────────────────────────────
    if step == "WEIGHT_SELECT":
        opts = state.get("weight_options", [])
        if raw.isdigit():
            matches = [o for o in opts if o["index"] == int(raw)]
            if matches:
                chosen = matches[0]
                sessions[phone] = {**state,"step":"NAME","weight":chosen["weight"],"price":chosen["price"],"order_id":gen_order_id()}
                return f"Selected: *{state['product']}* - {chosen['weight']} @ Rs.{chosen['price']}/-\n\nEnter your *full name:*", None, None, False, None, None, *N
        return "Please reply with a valid number.", None, None, False, None, None, *N

    # ── NAME ──────────────────────────────────────────────────────────────────
    if step == "NAME":
        if len(raw) < 2:
            return "Name too short. Please enter your *full name*.", None, None, False, None, None, *N
        sessions[phone] = {**state,"step":"MOBILE","cust_name":raw}
        return f"Name saved: *{raw}*\n\nEnter your *10-digit mobile number:*", None, None, False, None, None, *N

    # ── MOBILE ────────────────────────────────────────────────────────────────
    if step == "MOBILE":
        mobile = re.sub(r'\D','',raw)
        if len(mobile) != 10:
            return f"*Invalid mobile!*\nYou entered *{len(mobile)} digit(s)*.\nPlease enter a valid *10-digit mobile number*.\nExample: *9876543210*", None, None, False, None, None, *N
        sessions[phone] = {**state,"step":"ADDRESS","cust_mobile":mobile}
        return f"Mobile saved: *{mobile}*\n\nEnter your *full delivery address:*\n(Include area, city and pincode)", None, None, False, None, None, *N

    # ── ADDRESS ───────────────────────────────────────────────────────────────
    if step == "ADDRESS":
        if len(raw) < 10:
            return "Address too short.\nPlease enter your *full delivery address* including area and city.", None, None, False, None, None, *N
        sessions[phone] = {**state,"step":"PAYMENT_METHOD","address":raw}
        reply = (f"*Address saved!*\n\n*Order Summary:*\n"
                 f"  Name     : {state.get('cust_name','')}\n"
                 f"  Mobile   : {state.get('cust_mobile','')}\n"
                 f"  Product  : {state['product']}\n"
                 f"  Weight   : {state['weight']}\n"
                 f"  Amount   : *Rs.{state['price']}/-*\n"
                 f"  Order ID : {state['order_id']}\n\n"
                 f"*Choose Payment Method:*\n\n"
                 f"1. Pay via QR Code\n"
                 f"2. Pay via UPI ID\n\nReply *1* or *2*")
        return reply, None, None, False, None, None, *N

    # ── PAYMENT METHOD ────────────────────────────────────────────────────────
    if step == "PAYMENT_METHOD":
        if lower in ("cancel","quit","exit"):
            sessions.pop(phone, None)
            return "Order cancelled.\nType *Hi* to start again.", None, None, False, None, None, *N
        if raw == "1":
            sessions[phone] = {**state,"step":"PAYMENT"}
            return (f"*Pay via QR Code*\n\nAmount   : *Rs.{state['price']}/-*\nOrder ID : {state['order_id']}\n\nScan QR below\nAfter payment reply with your\n*UPI Transaction ID / UTR* (12 digits)\nExample: *123456789012*"), None, None, True, state["price"], state["order_id"], *N
        elif raw == "2":
            sessions[phone] = {**state,"step":"PAYMENT"}
            return (f"*Pay via UPI ID*\n\nUPI ID : *{UPI_ID}*\nName   : Debanka Das\nAmount : *Rs.{state['price']}/-*\n\nOpen GPay/PhonePe/Paytm\nEnter UPI ID and pay Rs.{state['price']}/-\n\nAfter payment reply with your\n*UPI Transaction ID / UTR* (12 digits)\nExample: *123456789012*\nOrder ID: {state['order_id']}"), None, None, False, None, None, *N
        return "Please reply *1* for QR Code or *2* for UPI ID", None, None, False, None, None, *N

    # ── PAYMENT ───────────────────────────────────────────────────────────────
    if step == "PAYMENT":
        if lower in ("cancel","quit","exit"):
            sessions.pop(phone, None)
            return "Order cancelled.\nType *Hi* to start again.", None, None, False, None, None, *N

        if is_txn_id(raw):
            txn_id = raw.upper()
            otp    = gen_otp()
            final_state = {**state,"step":"DONE","txn_id":txn_id,"otp":otp,
                           "date":datetime.now().strftime("%d-%m-%Y %H:%M"),
                           "delivery_status":"Pending"}
            sessions.pop(phone, None)
            save_order(phone, final_state)
            log.info(f"ORDER CONFIRMED | phone={phone} | order={state['order_id']} | product={state['product']} | weight={state['weight']} | price=Rs.{state['price']} | txn={txn_id} | otp={otp}")
            pdf_path  = generate_pdf(final_state, phone)
            owner_msg = owner_notification(phone, final_state, txn_id)
            confirm = (f"*Payment Done! Order Confirmed!*\n\n"
                       f"*Order Details:*\n"
                       f"  Product  : {state['product']}\n"
                       f"  Weight   : {state['weight']}\n"
                       f"  Amount   : Rs.{state['price']}/-\n"
                       f"  UTR No.  : {txn_id}\n"
                       f"  Order ID : {state['order_id']}\n"
                       f"  *OTP     : {otp}*\n\n"
                       f"_Please save this OTP for future reference_\n"
                       f"_and present it at the time of delivery._\n\n"
                       f"We will deliver to your address soon!\n"
                       f"Thank you for shopping with *Sujan Dry Fruits!*\n\n"
                       f"Your order receipt PDF is attached below.\n\n"
                       f"_Forgot OTP? Type *forgot* anytime._")
            return confirm, pdf_path, None, False, None, None, owner_msg, pdf_path

        err = txn_error(raw)
        if err:
            return err, None, None, False, None, None, *N
        return "Please send your *UPI Transaction ID / UTR*\nMust be exactly *12 numeric digits*.\nExample: *123456789012*\n\nTo cancel: type *cancel*", None, None, False, None, None, *N

    sessions[phone] = {"step":"IDLE"}
    return None, None, None, False, None, None, *N


@app.route("/message", methods=["POST"])
def message():
    data  = request.json or {}
    phone = data.get("phone","")
    text  = data.get("text","")
    result = handle(phone, text)
    reply, pdf_path, excel_path, send_upi_qr, amount, order_id, owner_msg, owner_extra = result

    msg_type = None
    customer_notify_phone = None
    if owner_msg and owner_extra:
        if re.match(r"^[0-9]{10,15}$", str(owner_extra)):
            msg_type = "delivery_done"
            customer_notify_phone = owner_extra
        else:
            msg_type = "order_confirmed"

    return jsonify({
        "reply":                 reply,
        "pdf_path":              pdf_path,
        "excel_path":            excel_path,
        "send_upi_qr":           send_upi_qr,
        "amount":                amount,
        "order_id":              order_id,
        "owner_msg":             owner_msg,
        "owner_extra":           owner_extra,
        "owner_number":          OWNER_NUMBER,
        "msg_type":              msg_type,
        "customer_notify_phone": customer_notify_phone,
    })


@app.route("/health")
def health():
    return jsonify({"status":"ok","products":len(PRODUCTS),"sessions":len(sessions),"time":datetime.now().isoformat()})


if __name__ == "__main__":
    log.info("="*60)
    log.info("  SUJAN DRY FRUITS - WhatsApp Bot v6")
    log.info("="*60)
    app.run(host="127.0.0.1", port=5000, debug=False)
