/**
 * TEST BRIDGE - Simple echo bot to diagnose the @lid issue
 */
const {
  default: makeWASocket,
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
  isJidUser,
} = require("@whiskeysockets/baileys");

const QRCode = require("qrcode");
const pino   = require("pino");
const path   = require("path");
const fs     = require("fs");

const AUTH_DIR  = path.join(__dirname, "../auth_info");
const BOT_START = Math.floor(Date.now() / 1000);

async function start() {
  fs.mkdirSync(AUTH_DIR, { recursive: true });
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const { version }          = await fetchLatestBaileysVersion();

  const sock = makeWASocket({
    version,
    auth:              state,
    printQRInTerminal: false,
    logger:            pino({ level: "silent" }),
  });

  sock.ev.on("connection.update", async ({ connection, qr }) => {
    if (qr) {
      await QRCode.toFile(path.join(__dirname,"qr.png"), qr, {width:500});
      console.log("QR saved - scan it");
    }
    if (connection === "open") console.log("\nBOT LIVE!\n");
    if (connection === "close") { console.log("Reconnecting..."); setTimeout(start, 3000); }
  });

  sock.ev.on("creds.update", saveCreds);

  sock.ev.on("messages.upsert", async ({ messages, type }) => {
    if (type !== "notify") return;
    for (const msg of messages) {
      if (msg.key.fromMe) continue;
      if (msg.key.remoteJid.endsWith("@g.us")) continue;
      const msgTime = Number(msg.messageTimestamp) || 0;
      if (msgTime < BOT_START) continue;

      const jid  = msg.key.remoteJid;
      const text = msg.message?.conversation ||
                   msg.message?.extendedTextMessage?.text || "";

      console.log("=".repeat(50));
      console.log("remoteJid  :", jid);
      console.log("participant:", msg.key.participant);
      console.log("pushName   :", msg.pushName);
      console.log("text       :", text);
      console.log("isJidUser  :", isJidUser(jid));

      // Try sending echo back
      try {
        await sock.sendMessage(jid, { text: `ECHO: ${text}` });
        console.log("SENT OK to:", jid);
      } catch(e) {
        console.log("SEND FAILED:", e.message);
        // Try with @s.whatsapp.net
        try {
          const digits = jid.replace(/[^0-9]/g,"");
          const altJid = `${digits}@s.whatsapp.net`;
          console.log("Trying alt JID:", altJid);
          await sock.sendMessage(altJid, { text: `ECHO: ${text}` });
          console.log("SENT OK to alt:", altJid);
        } catch(e2) {
          console.log("ALT SEND FAILED:", e2.message);
        }
      }
    }
  });
}

console.log("Starting test bridge...");
start().catch(console.error);
