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

const PYTHON_URL   = "http://127.0.0.1:5000";
const AUTH_DIR     = path.join(__dirname, "../auth_info");
const UPI_QR       = path.join(__dirname, "../python/upi_qr.jpeg");
const OWNER_NUMBER = "916289983769";
const BOT_START    = Math.floor(Date.now() / 1000);

let sock = null;

// Store: lid/phone → real sendable JID
// This is populated when we receive messages successfully
const phoneToJid = new Map();

// ── Internal API ──────────────────────────────────────────────────────────────
const apiServer = http.createServer(async (req, res) => {
  if (req.method === "POST" && req.url === "/send") {
    let body = "";
    req.on("data", d => body += d);
    req.on("end", async () => {
      try {
        const { phone, message } = JSON.parse(body);
        const jid = `${phone}@s.whatsapp.net`;
        await sock.sendMessage(jid, { text: message });
        res.writeHead(200); res.end(JSON.stringify({ ok: true }));
      } catch (e) {
        res.writeHead(500); res.end(JSON.stringify({ ok: false, error: e.message }));
      }
    });
  } else { res.writeHead(404); res.end("not found"); }
});
apiServer.listen(5001, "127.0.0.1", () =>
  console.log("  Bridge API on http://127.0.0.1:5001"));

// ── WhatsApp ──────────────────────────────────────────────────────────────────
async function startBridge() {
  fs.mkdirSync(AUTH_DIR, { recursive: true });
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const { version }          = await fetchLatestBaileysVersion();

  sock = makeWASocket({
    version,
    auth:              state,
    printQRInTerminal: false,
    logger:            pino({ level: "silent" }),
  });

  sock.ev.on("connection.update", async ({ connection, qr, lastDisconnect }) => {
    if (qr) {
      await QRCode.toFile(path.join(__dirname,"qr.png"), qr, {width:500});
      console.log("\n  QR saved - scan with WhatsApp\n");
    }
    if (connection === "open") console.log("\n  Sujan Dry Fruits Bot is LIVE!\n");
    if (connection === "close") {
      const code = lastDisconnect?.error?.output?.statusCode;
      if (code !== DisconnectReason.loggedOut) {
        console.log("  Reconnecting..."); setTimeout(startBridge, 3000);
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

      const rawJid = msg.key.remoteJid;
      const isLid  = rawJid.endsWith("@lid");

      const text =
        msg.message?.conversation ||
        msg.message?.extendedTextMessage?.text ||
        msg.message?.imageMessage?.caption || "";

      if (!text.trim()) continue;

      // ── For @lid: we cannot send back to @lid ────────────────────────────
      // @lid is a linked device identifier, NOT a phone JID
      // We need the actual phone number from the message context
      let replyJid = rawJid;
      let phone    = "";

      if (isLid) {
        // Check if we have a stored mapping
        const lidKey = rawJid.split("@")[0];
        if (phoneToJid.has(lidKey)) {
          replyJid = phoneToJid.get(lidKey);
          phone    = replyJid.split("@")[0];
          console.log(`  Resolved @lid from cache -> ${replyJid}`);
        } else {
          // We cannot determine the real JID from @lid alone
          // Log and skip — customer must message from their primary device
          console.log(`  WARNING: @lid message received, cannot reply`);
          console.log(`  This happens when you message from the same account's linked device`);
          console.log(`  Customers on different phones will work fine`);
          continue; // Skip @lid messages we can't resolve
        }
      } else {
        // Normal @s.whatsapp.net — use directly
        replyJid = rawJid;
        phone    = rawJid.replace("@s.whatsapp.net","").replace(/[^0-9]/g,"");
        // Store for future reference
        phoneToJid.set(phone, replyJid);
      }

      console.log(`\n  FROM: ${rawJid}`);
      console.log(`  REPLY TO: ${replyJid}`);
      console.log(`  PHONE: ${phone} | TEXT: "${text}"`);

      try {
        const resp = await axios.post(
          `${PYTHON_URL}/message`,
          { phone, text },
          { timeout: 15000 }
        );
        const data = resp.data;

        // 1. Reply to sender
        if (data.reply) {
          await sock.sendMessage(replyJid, { text: String(data.reply) });
          console.log(`  REPLIED OK`);
        }

        // 2. UPI QR to sender
        if (data.send_upi_qr && data.amount && data.order_id) {
          await new Promise(r => setTimeout(r, 1000));
          const cap =
            `*Payment - Rs.${data.amount}/-*\n\nScan QR via GPay/PhonePe/Paytm\n\n` +
            `After payment reply with *UTR* (12 digits)\nExample: *123456789012*\nOrder: ${data.order_id}`;
          if (fs.existsSync(UPI_QR)) {
            await sock.sendMessage(replyJid, { image: fs.readFileSync(UPI_QR), caption: cap });
          } else {
            await sock.sendMessage(replyJid, { text: `Pay Rs.${data.amount}/- to UPI: debankamvlsi-1@okhdfcbank\nOrder: ${data.order_id}` });
          }
        }

        // 3. PDF to sender
        if (data.pdf_path && fs.existsSync(data.pdf_path)) {
          await new Promise(r => setTimeout(r, 2000));
          await sock.sendMessage(replyJid, {
            document: fs.readFileSync(data.pdf_path),
            mimetype: "application/pdf",
            fileName: path.basename(data.pdf_path),
            caption:  "Your Order Receipt - Sujan Dry Foods",
          });
        }

        // 4. Excel to sender (admin)
        if (data.excel_path && fs.existsSync(data.excel_path)) {
          await new Promise(r => setTimeout(r, 1000));
          await sock.sendMessage(replyJid, {
            document: fs.readFileSync(data.excel_path),
            mimetype: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            fileName: path.basename(data.excel_path),
            caption:  "Order Logs - Sujan Dry Foods",
          });
        }

        // 5. Owner notification — only when customer (not owner) places order
        if (data.msg_type === "order_confirmed" && data.owner_msg) {
          const ownerJid = `${OWNER_NUMBER}@s.whatsapp.net`;
          // Don't notify owner if owner placed the order
          if (phone !== OWNER_NUMBER && !OWNER_NUMBER.endsWith(phone)) {
            await new Promise(r => setTimeout(r, 1500));
            await sock.sendMessage(ownerJid, { text: String(data.owner_msg) });
            if (data.pdf_path && fs.existsSync(data.pdf_path)) {
              await new Promise(r => setTimeout(r, 800));
              await sock.sendMessage(ownerJid, {
                document: fs.readFileSync(data.pdf_path),
                mimetype: "application/pdf",
                fileName: path.basename(data.pdf_path),
                caption:  "New Order Receipt Copy",
              });
            }
            console.log(`  Owner notified`);
          }
        }

        // 6. Customer delivery notification (only to that specific customer)
        if (data.msg_type === "delivery_done" && data.owner_msg && data.customer_notify_phone) {
          if (data.customer_notify_phone !== phone) {
            await new Promise(r => setTimeout(r, 1000));
            await sock.sendMessage(
              `${data.customer_notify_phone}@s.whatsapp.net`,
              { text: String(data.owner_msg) }
            );
            console.log(`  Delivery msg sent to customer: ${data.customer_notify_phone}`);
          }
        }

      } catch (e) {
        console.error(`  ERROR: ${e.message}`);
        if (e.code === "ECONNREFUSED") console.error("  *** PYTHON NOT RUNNING ***");
        try {
          await sock.sendMessage(replyJid, { text: "Something went wrong. Type Hi to start again." });
        } catch(_) {}
      }
    }
  });
}

console.log("\n" + "=".repeat(55));
console.log("  SUJAN DRY FRUITS - WhatsApp Bridge");
console.log("=".repeat(55) + "\n");
startBridge().catch(err => { console.error("Fatal:", err); process.exit(1); });
