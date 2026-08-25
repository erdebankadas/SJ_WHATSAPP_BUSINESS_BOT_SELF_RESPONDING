# 🌰 Sujan Dry Fruits — WhatsApp Bot (Complete Guide)

## Architecture
```
Customer WhatsApp
      ↕
Node.js Bridge  (bridge/bridge.js)   — port 5001
      ↕  HTTP
Python Bot      (python/bot.py)      — port 5000
      ↕
Excel / PDF / Logs
```

## Folder Structure
```
SUJAN_COMPLETE/
│
├── START.bat                 ← Double-click to start everything
│
├── python/
│   ├── bot.py                ← Main bot logic
│   ├── product_loader.py     ← Reads products.xlsx
│   ├── order_manager.py      ← Saves orders to JSON
│   ├── pdf_generator.py      ← Generates order receipt PDFs
│   ├── log_exporter.py       ← Exports orders to Excel
│   ├── exportlogs.py         ← VS Code CLI tool
│   ├── logger.py             ← Daily rotating log files
│   ├── requirements.txt      ← Python packages
│   └── upi_qr.jpeg           ← Your UPI QR image (keep here)
│
├── bridge/
│   ├── bridge.js             ← WhatsApp connection handler
│   ├── package.json          ← Node.js packages list
│   └── qr.png                ← Auto-generated on start (scan this)
│
├── data/
│   └── products.xlsx         ← Edit prices here
│
├── logs/                     ← Daily log files (auto-created)
├── orders/                   ← Daily order JSON files (auto-created)
├── pdfs/                     ← Order receipt PDFs (auto-created)
├── exports/                  ← Excel exports (auto-created)
└── auth_info/                ← WhatsApp session (auto-created)
```

---

## First Time Setup

### Step 1 — Install Python packages
```cmd
cd python
pip install -r requirements.txt
```

### Step 2 — Install Node.js packages
```cmd
cd bridge
npm install
```

### Step 3 — Set your admin number in bot.py
Open `python\bot.py`, find line:
```python
ADMIN_NUMBERS = ["916289983761"]
```
This is your number without + sign. Keep it as is.

### Step 4 — Start the bot
Double-click `START.bat`

Two windows open:
- **Window 1** = Python Bot
- **Window 2** = WhatsApp Bridge

### Step 5 — Scan QR
- Bridge window says: "QR Code saved! Open: bridge\qr.png"
- Open `bridge\qr.png`
- WhatsApp → Linked Devices → Link a Device → Scan
- Bot goes LIVE on your number!

---

## Customer Flow
```
Customer: Hi
Bot: 🌟 Welcome! What do you want to buy?
     1. Khajoor
     2. Badam
     3. Akhrot

Customer: 1
Bot: 📦 Khajoor - Select Weight:
     1. 100 Grms - Rs.50/-
     2. 250 Grms - Rs.200/-
     3. 500 Grms - Rs.250/-
     4. 1Kg - Rs.400/-

Customer: 2
Bot: ✅ Selected: Khajoor - 250 Grms @ Rs.200/-
     📍 Please enter your delivery address:

Customer: 123 Main Street, Kolkata - 700001
Bot: ✅ Address saved!
     📋 Order Summary:
     • Product: Khajoor
     • Weight: 250 Grms
     • Amount: Rs.200/-
     • Order ID: AB12CD34
     👇 Scan QR below to pay Rs.200/-

Bot: [sends your UPI QR image]

Customer: TXN123456789
Bot: ✅ Payment Done! Order Confirmed! 🎉
Bot: [sends PDF receipt]
```

---

## Update Prices
1. Open `data\products.xlsx`
2. Change any price (empty cell = not available)
3. Save file
4. Close both bot windows
5. Double-click `START.bat` again

---

## Export Logs

### Option 1 — VS Code terminal
```
cd python
python exportlogs.py 2026-06-27
python exportlogs.py 2026-06-25 2026-06-27
```
Excel auto-opens. Saved at `exports\logs_YYYY-MM-DD.xlsx`

### Option 2 — WhatsApp (admin only)
Send from your WhatsApp to the bot number:
```
EXPORTLOGS 2026-06-27
```
Bot sends Excel file back to you.

---

## Check Logs
Open `logs\bot.log` in Notepad, or in VS Code terminal:
```
powershell Get-Content logs\bot.log -Wait
```

## View Orders
Open `orders\orders_2026-06-27.json` in Notepad.

---

## Important Notes
- Keep both windows open — closing stops the bot
- WhatsApp must stay connected on your phone
- Bot ONLY responds to Hi/Hello — no spam to contacts
- Old messages (before bot start) are ignored automatically
- Payment is manual — user sends Transaction ID after paying
