const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } = require("@whiskeysockets/baileys");
const QRCode = require("qrcode");
const pino   = require("pino");
const axios  = require("axios");
const path   = require("path");
const fs     = require("fs");
const http   = require("http");

const PYTHON_URL = "http://127.0.0.1:5000";
const AUTH_DIR   = path.join(__dirname, "../auth_info");
const BOT_START  = Math.floor(Date.now() / 1000);
const UPI_QR     = path.join(__dirname, "../python/upi_qr.jpeg");

let sock = null;

// ── Internal API ──────────────────────────────────────────────────────────────
const apiServer = http.createServer(async (req, res) => {
  if (req.method === "POST" && req.url === "/send") {
    let body = "";
    req.on("data", d => body += d);
    req.on("end", async () => {
      try {
        const { phone, message, pdf_path, excel_path } = JSON.parse(body);
        const jid = `${phone}@s.whatsapp.net`;
        if (pdf_path && fs.existsSync(pdf_path)) {
          await sock.sendMessage(jid, {
            document: fs.readFileSync(pdf_path),
            mimetype: "application/pdf",
            fileName: path.basename(pdf_path),
            caption: "🧾 Your Order Receipt",
          });
        } else if (excel_path && fs.existsSync(excel_path)) {
          await sock.sendMessage(jid, {
            document: fs.readFileSync(excel_path),
            mimetype: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            fileName: path.basename(excel_path),
            caption: "📊 Order Logs Export",
          });
        } else if (message) {
          await sock.sendMessage(jid, { text: message });
        }
        res.writeHead(200);
        res.end(JSON.stringify({ ok: true }));
      } catch (e) {
        res.writeHead(500);
        res.end(JSON.stringify({ ok: false, error: e.message }));
      }
    });
  } else {
    res.writeHead(404); res.end("Not found");
  }
});
apiServer.listen(5001, "127.0.0.1", () => {
  console.log("Bridge API on http://127.0.0.1:5001");
});

// ── Send UPI QR image only (user chose QR option) ────────────────────────────
async function sendUpiQR(jid, amount, orderId) {
  if (!fs.existsSync(UPI_QR)) {
    console.warn("UPI QR image not found at:", UPI_QR);
    await sock.sendMessage(jid, {
      text:
        `💳 *Payment Details — Rs.${amount}/-*\n\n` +
        `━━━━━━━━━━━━━━━━━━━━\n` +
        `📱 *Scan QR*\n` +
        `━━━━━━━━━━━━━━━━━━━━\n` +
        `Open GPay / PhonePe / Paytm\n` +
        `Tap Scan QR → scan QR image\n\n` +
        `✅ After payment reply with\n` +
        `your *Transaction ID* only\n\n` +
        `Example: *TXN123456789*\n` +
        `Order ID: \`${orderId}\``,
    });
    return;
  }

  await sock.sendMessage(jid, {
    image:   fs.readFileSync(UPI_QR),
    caption:
      `💳 *Payment Details — Rs.${amount}/-*\n\n` +
      `━━━━━━━━━━━━━━━━━━━━\n` +
      `📱 *Scan QR*\n` +
      `━━━━━━━━━━━━━━━━━━━━\n` +
      `Open GPay / PhonePe / Paytm\n` +
      `Tap *Scan QR* → scan above image\n\n` +
      `✅ After payment reply with\n` +
      `your *Transaction ID* only\n\n` +
      `Example: *123456789012*\n` +
      `(12 numeric digits only)\n` +
      `Order ID: \`${orderId}\``,
  });
}

// ── WhatsApp ──────────────────────────────────────────────────────────────────
async function startBridge() {
  fs.mkdirSync(AUTH_DIR, { recursive: true });
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const { version }          = await fetchLatestBaileysVersion();

  sock = makeWASocket({
    version,
    auth: state,
    printQRInTerminal: false,
    logger: pino({ level: "silent" }),
  });

  sock.ev.on("connection.update", async (update) => {
    const { connection, lastDisconnect, qr } = update;
    if (qr) {
      const qrFile = path.join(__dirname, "qr.png");
      await QRCode.toFile(qrFile, qr, { width: 500 });
      console.log("\n📱 QR Code saved — open and scan:");
      console.log("   " + qrFile + "\n");
    }
    if (connection === "open")  { console.log("\n✅ Sujan Dry Fruits Bot is LIVE!\n"); }
    if (connection === "close") {
      const code = lastDisconnect?.error?.output?.statusCode;
      if (code !== DisconnectReason.loggedOut) {
        console.log("🔄 Reconnecting...");
        setTimeout(startBridge, 3000);
      } else {
        console.log("❌ Logged out. Delete auth_info and restart.");
      }
    }
  });

  sock.ev.on("creds.update", saveCreds);

  sock.ev.on("messages.upsert", async ({ messages, type }) => {
    if (type !== "notify") return;

    for (const msg of messages) {
      if (msg.key.fromMe) continue;
      if (msg.key.remoteJid.endsWith("@g.us")) continue;
      const msgTime = Number(msg.messageTimestamp) || 0;
      if (msgTime < BOT_START) continue;

      const phone = msg.key.remoteJid.replace("@s.whatsapp.net", "");
      const text  =
        msg.message?.conversation ||
        msg.message?.extendedTextMessage?.text || "";

      if (!text) continue;
      console.log(`📨 From ${phone}: ${text}`);

      try {
        const resp = await axios.post(`${PYTHON_URL}/message`, { phone, text }, { timeout: 15000 });
        const { reply, pdf_path, excel_path, send_upi_qr, amount, order_id } = resp.data;

        // Send text reply first
        if (reply) {
          await sock.sendMessage(msg.key.remoteJid, { text: reply });
        }

        // Send UPI QR image if payment step
        if (send_upi_qr && amount && order_id) {
          await new Promise(r => setTimeout(r, 800));
          await sendUpiQR(msg.key.remoteJid, amount, order_id);
        }

        // Send PDF or Excel file
        if (pdf_path || excel_path) {
          await new Promise(r => setTimeout(r, 1500));
          if (pdf_path && fs.existsSync(pdf_path)) {
            await sock.sendMessage(msg.key.remoteJid, {
              document: fs.readFileSync(pdf_path),
              mimetype: "application/pdf",
              fileName: path.basename(pdf_path),
              caption: "🧾 Your Order Receipt",
            });
          }
          if (excel_path && fs.existsSync(excel_path)) {
            await sock.sendMessage(msg.key.remoteJid, {
              document: fs.readFileSync(excel_path),
              mimetype: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
              fileName: path.basename(excel_path),
              caption: "📊 Order Logs Export",
            });
          }
        }

      } catch (e) {
        console.error(`Error: ${e.message}`);
        await sock.sendMessage(msg.key.remoteJid, {
          text: "❗ Something went wrong. Type *Hi* to start again.",
        });
      }
    }
  });
}

startBridge().catch(console.error);
