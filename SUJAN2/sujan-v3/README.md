# 🌰 Sujan Dry Fruits - WhatsApp Bot v3

## Architecture
```
WhatsApp ↔ Node.js Bridge ↔ Python Bot
              (port 5001)    (port 5000)
```
- **Node.js bridge**: ONLY handles WhatsApp connection (QR scan, send/receive)
- **Python bot**: ALL business logic (menus, orders, PDF, logs)

## Folder Structure
```
sujan-v3/
├── START.bat          ← Double-click to start everything
├── data/
│   └── products.xlsx  ← Edit prices here, restart to reload
├── logs/              ← Daily log files auto-created
├── orders/            ← Daily order JSON files
├── pdfs/              ← Generated order PDFs
├── auth_info/         ← WhatsApp session (auto-created)
├── python/
│   ├── bot.py
│   ├── product_loader.py
│   ├── order_manager.py
│   ├── pdf_generator.py
│   ├── logger.py
│   └── requirements.txt
└── bridge/
    ├── bridge.js
    └── package.json
```

## First Time Setup

### Step 1 - Install Python packages
```cmd
cd python
pip install -r requirements.txt
```

### Step 2 - Install Node packages
```cmd
cd bridge
npm install
```

### Step 3 - Start the bot
Double-click `START.bat`

OR manually open two cmd windows:

**Window 1 - Python:**
```cmd
cd python
python bot.py
```

**Window 2 - Bridge:**
```cmd
cd bridge
node bridge.js
```

### Step 4 - Scan QR
- Bridge window will say: "QR Code saved! Open and scan: bridge\qr.png"
- Open `bridge\qr.png` and scan with WhatsApp
- Done! Bot is live.

## Key Feature - Only responds to Hi
Bot IGNORES all messages unless someone sends Hi/Hello first.
No spam to existing contacts.

## Update Prices
1. Edit `data/products.xlsx`
2. Stop both windows (Ctrl+C)
3. Run `START.bat` again

## Daily Logs
`logs/bot_YYYY-MM-DD.log` — full conversation + order logs

## Orders
`orders/orders_YYYY-MM-DD.json` — all confirmed orders
