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

let sock = null;

// ── Internal API for Python to push messages ──────────────────────────────────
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
        console.log("❌ Logged out. Delete auth_info folder and restart.");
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
        const { reply, pdf_path, excel_path } = resp.data;

        if (reply) {
          await sock.sendMessage(msg.key.remoteJid, { text: reply });
        }
        // Small delay then send file
        if (pdf_path || excel_path) {
          setTimeout(async () => {
            try {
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
            } catch (e) {
              console.error("File send error:", e.message);
            }
          }, 1500);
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
