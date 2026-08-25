# 🌰 Sujan Dry Fruits — WhatsApp Bot

Automated WhatsApp ordering bot with full product menu, order flow, UPI payment, PDF receipts, and daily logs.

---

## 📁 Project Structure

```
sujan-dryfruits-bot/
├── data/
│   └── products.xlsx          ← Edit prices here, restart bot to reload
├── logs/
│   └── bot_YYYY-MM-DD.log    ← Daily rotating logs
├── orders/
│   └── orders_YYYY-MM-DD.json ← All confirmed orders by date
├── pdfs/
│   └── order_XXXXX.pdf        ← Generated order receipts
│
├── python/                    ← Python bot (Flask + Twilio)
│   ├── bot.py
│   ├── product_loader.py
│   ├── pdf_generator.py
│   ├── order_manager.py
│   ├── database.py
│   ├── logger.py
│   ├── requirements.txt
│   └── .env.example
│
└── nodejs/                    ← Node.js bot (whatsapp-web.js — RECOMMENDED)
    ├── bot.js
    ├── pdfGenerator.js
    ├── orderManager.js
    ├── logger.js
    └── package.json
```

---

## 🤖 Two Options — Choose ONE

### ✅ OPTION A: Node.js (RECOMMENDED — uses your actual WA number)

**Pros:** Uses your real WhatsApp number (+916289983761). No Twilio account needed. Free.
**Cons:** Your phone must stay connected to internet.

#### Setup:

```bash
cd nodejs
npm install

# Start the bot
node bot.js
```

First run shows a **QR code** in terminal.
👉 Open WhatsApp on your phone → Settings → Linked Devices → Scan QR code.

Bot is now live on **+916289983761**!

**To update prices:**
1. Edit `data/products.xlsx`
2. Stop bot (Ctrl+C)
3. Restart: `node bot.js`

---

### OPTION B: Python (Flask + Twilio — needs Twilio account)

**Pros:** More scalable, works on a server, Twilio handles reliability.
**Cons:** Requires Twilio account + paid WhatsApp Business API (or sandbox for testing).

#### Setup:

```bash
cd python
pip install -r requirements.txt

# Copy and fill in credentials
cp .env.example .env
# Edit .env with your Twilio credentials

python bot.py
```

Then expose with ngrok:
```bash
ngrok http 5000
```
Set the ngrok URL as your Twilio WhatsApp webhook:
`https://xxxx.ngrok.io/webhook`

---

## 💬 Bot Conversation Flow

```
User: Hi
Bot:  🌟 Welcome to Sujan Dry Fruits! ...
      What do you want to buy?
      1. Khajoor
      2. Badam
      3. Akhrot

User: 1
Bot:  📦 Khajoor - Select Weight:
      1. 100 Grms - ₹50/-
      2. 250 Grms - ₹200/-
      3. 500 Grms - ₹250/-
      4. 1Kg - ₹400/-

User: 2
Bot:  ✅ Selected: Khajoor - 250 Grms @ ₹200/-
      📍 Please enter your delivery address:

User: 123 Main Street, Kolkata - 700001
Bot:  💳 Payment Details
      Amount: ₹200/-
      UPI ID: debankamvlsi-1@okhdfcbank
      ...
      After payment reply: PAID <Transaction ID>

User: PAID TXN9876543210
Bot:  ✅ Payment Done! Order Confirmed! 🎉
      [PDF receipt sent automatically]
```

---

## 🛒 Products & Pricing (from Excel)

| Product | 100g | 250g | 500g | 750g | 1Kg |
|---------|------|------|------|------|-----|
| Khajoor | ₹50 | ₹200 | ₹250 | — | ₹400 |
| Badam   | ₹60 | ₹250 | — | ₹300 | ₹500 |
| Akhrot  | ₹100| ₹190 | ₹300| — | ₹600 |

To change prices: edit `data/products.xlsx` and restart the bot.

---

## 📄 PDF Receipt Format

```
         Sujan Dry Foods
    Your Shop Address, City
         +916289983761
─────────────────────────────
         ORDER RECEIPT

Order ID:  ABC12345
Date:      27-06-2025 14:30
Customer:  +916XXXXXXXXX

Order For:
┌─────────┬─────────┬────────┐
│ Product │ Weight  │ Amount │
├─────────┼─────────┼────────┤
│ Khajoor │ 250 Grms│ ₹200/- │
└─────────┴─────────┴────────┘

Delivery Address: 123 Main St...

Payment Details:
Payment Via:     UPI
UPI ID:          debankamvlsi-1@okhdfcbank
Transaction No.: TXN9876543210
Amount Paid:     ₹200/-
Date:            27-06-2025 14:30
─────────────────────────────
  Thank you for shopping with
       Sujan Dry Foods! 🙏
```

---

## 📊 Daily Logs

Logs are saved in `logs/bot_YYYY-MM-DD.log`:
```
2025-06-27 14:30:01 | INFO    | Loaded 3 products from Excel
2025-06-27 14:31:05 | INFO    | [+916XXXXXXXX] step=IDLE | msg='Hi'
2025-06-27 14:31:10 | INFO    | [+916XXXXXXXX] step=PRODUCT_SELECT | msg='1'
2025-06-27 14:32:00 | INFO    | ORDER CONFIRMED | phone=+916XXXXXXXX | order=ABC12345 | product=Khajoor | weight=250 Grms | price=₹200 | txn=TXN9876543210
```

Orders are saved in `orders/orders_YYYY-MM-DD.json`.

---

## ⚠️ Important Notes

1. **Payment verification is manual** — bot trusts whatever TXN ID the user sends. For production, integrate Razorpay/PayU webhooks to auto-verify.
2. **Node.js bot requires phone to stay online** (or run on a VPS with your WA linked).
3. **PDF sending** via Node.js works natively (whatsapp-web.js sends files). Python version needs a file hosting URL (Cloudinary/S3).
4. **Group messages** are ignored — bot only responds to private chats.

---

## 🔧 Run on a Server (VPS/Cloud)

```bash
# Install pm2 for auto-restart
npm install -g pm2
pm2 start bot.js --name "sujan-bot"
pm2 startup    # Auto-start on reboot
pm2 save
```

---

*Built for Sujan Dry Fruits | WhatsApp: +916289983761 | UPI: debankamvlsi-1@okhdfcbank*
