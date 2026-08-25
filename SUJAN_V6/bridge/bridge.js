/**
 * Sujan Dry Fruits - WhatsApp Bridge v6
 * Handles: orders, OTP, delivery notifications, forgot flow
 */

const {
  default: makeWASocket,
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
} = require("@whiskeysockets/baileys");

const QRCode = require("qrcode");
const pino   = require("pino");
const axios  = require("axios");
const path   = require("path");
const fs     = require("fs");
const http   = require("http");

const PYTHON_URL = "http://127.0.0.1:5000";
const AUTH_DIR   = path.join(__dirname, "../auth_info");
const UPI_QR     = path.join(__dirname, "../python/upi_qr.jpeg");
const BOT_START  = Math.floor(Date.now() / 1000);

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
          await sock.sendMessage(jid, { document: fs.readFileSync(pdf_path), mimetype: "application/pdf", fileName: path.basename(pdf_path), caption: "Your Order Receipt" });
        } else if (excel_path && fs.existsSync(excel_path)) {
          await sock.sendMessage(jid, { document: fs.readFileSync(excel_path), mimetype: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", fileName: path.basename(excel_path), caption: "Order Logs Export" });
        } else if (message) {
          await sock.sendMessage(jid, { text: message });
        }
        res.writeHead(200); res.end(JSON.stringify({ ok: true }));
      } catch (e) {
        res.writeHead(500); res.end(JSON.stringify({ ok: false, error: e.message }));
      }
    });
  } else { res.writeHead(404); res.end("Not found"); }
});
apiServer.listen(5001, "127.0.0.1", () => console.log("  Bridge API on http://127.0.0.1:5001"));

// ── Send UPI QR image ─────────────────────────────────────────────────────────
async function sendUpiQR(jid, amount, orderId) {
  if (!fs.existsSync(UPI_QR)) {
    await sock.sendMessage(jid, { text: `Pay Rs.${amount}/- via UPI\nUPI ID: debankamvlsi-1@okhdfcbank\nAfter payment reply with UTR (12 digits)\nOrder ID: ${orderId}` });
    return;
  }
  await sock.sendMessage(jid, {
    image: fs.readFileSync(UPI_QR),
    caption:
      `*Payment Details - Rs.${amount}/-*\n\n` +
      `Scan QR above using GPay/PhonePe/Paytm\n\n` +
      `After payment reply with your\n` +
      `*UPI Transaction ID / UTR* (12 digits)\n\n` +
      `Example: *123456789012*\n` +
      `Order ID: \`${orderId}\``,
  });
}

// ── WhatsApp Connection ───────────────────────────────────────────────────────
async function startBridge() {
  fs.mkdirSync(AUTH_DIR, { recursive: true });
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const { version }          = await fetchLatestBaileysVersion();

  sock = makeWASocket({ version, auth: state, printQRInTerminal: false, logger: pino({ level: "silent" }) });

  sock.ev.on("connection.update", async (update) => {
    const { connection, lastDisconnect, qr } = update;
    if (qr) {
      const qrFile = path.join(__dirname, "qr.png");
      await QRCode.toFile(qrFile, qr, { width: 500 });
      console.log("\n  QR Code saved - open and scan:");
      console.log("  " + qrFile + "\n");
    }
    if (connection === "open")  { console.log("\n  Sujan Dry Fruits Bot is LIVE!\n"); }
    if (connection === "close") {
      const code = lastDisconnect?.error?.output?.statusCode;
      if (code !== DisconnectReason.loggedOut) {
        console.log("  Reconnecting...");
        setTimeout(startBridge, 3000);
      } else {
        console.log("  Logged out. Delete auth_info and restart.");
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

      // Clean phone number
      let phone = msg.key.remoteJid
        .replace("@s.whatsapp.net", "")
        .replace("@lid", "");
      if (phone.length > 15 || !/^[0-9]+$/.test(phone)) {
        phone = (msg.key.participant || msg.key.remoteJid)
          .replace("@s.whatsapp.net", "")
          .replace("@lid", "");
      }

      const text =
        msg.message?.conversation ||
        msg.message?.extendedTextMessage?.text ||
        msg.message?.imageMessage?.caption || "";

      if (!text.trim()) continue;
      console.log(`  [${phone}] -> "${text}"`);

      try {
        const resp = await axios.post(`${PYTHON_URL}/message`, { phone, text }, { timeout: 15000 });
        const { reply, pdf_path, excel_path, send_upi_qr, amount, order_id, owner_msg, owner_extra, owner_number } = resp.data;

        // 1. Send reply to customer
        if (reply) await sock.sendMessage(msg.key.remoteJid, { text: reply });

        // 2. Send UPI QR if payment step
        if (send_upi_qr && amount && order_id) {
          await new Promise(r => setTimeout(r, 800));
          await sendUpiQR(msg.key.remoteJid, amount, order_id);
        }

        // 3. Send PDF to customer
        if (pdf_path && fs.existsSync(pdf_path)) {
          await new Promise(r => setTimeout(r, 1500));
          await sock.sendMessage(msg.key.remoteJid, {
            document: fs.readFileSync(pdf_path),
            mimetype: "application/pdf",
            fileName: path.basename(pdf_path),
            caption: "Your Order Receipt - Sujan Dry Foods",
          });
        }

        // 4. Send Excel to admin
        if (excel_path && fs.existsSync(excel_path)) {
          await new Promise(r => setTimeout(r, 1000));
          await sock.sendMessage(msg.key.remoteJid, {
            document: fs.readFileSync(excel_path),
            mimetype: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            fileName: path.basename(excel_path),
            caption: "Order Logs - Sujan Dry Foods",
          });
        }

        // 5. Send owner notification
        if (owner_msg && owner_number) {
          await new Promise(r => setTimeout(r, 1000));
          const ownerJid = `${owner_number}@s.whatsapp.net`;

          // Check if owner_extra is a phone (delivery notification to customer)
          // or a pdf_path (order notification to owner)
          if (owner_extra && owner_extra.length < 20 && /^[0-9]+$/.test(owner_extra)) {
            // It's a customer phone — send delivery done message to customer
            const custJid = `${owner_extra}@s.whatsapp.net`;
            await sock.sendMessage(custJid, { text: owner_msg });
            console.log(`  Delivery notification sent to customer: ${owner_extra}`);
          } else {
            // It's a pdf path or order notification — send to owner
            await sock.sendMessage(ownerJid, { text: owner_msg });
            if (owner_extra && fs.existsSync(owner_extra)) {
              await new Promise(r => setTimeout(r, 800));
              await sock.sendMessage(ownerJid, {
                document: fs.readFileSync(owner_extra),
                mimetype: "application/pdf",
                fileName: path.basename(owner_extra),
                caption: "Order Receipt Copy",
              });
            }
          }
        }

      } catch (e) {
        console.error(`  Error for ${phone}: ${e.message}`);
        try {
          await sock.sendMessage(msg.key.remoteJid, { text: "Something went wrong. Type Hi to start again." });
        } catch (_) {}
      }
    }
  });
}

console.log("\n" + "=".repeat(55));
console.log("  SUJAN DRY FRUITS - WhatsApp Bridge v6");
console.log("=".repeat(55));
startBridge().catch(err => { console.error("Fatal:", err); process.exit(1); });
