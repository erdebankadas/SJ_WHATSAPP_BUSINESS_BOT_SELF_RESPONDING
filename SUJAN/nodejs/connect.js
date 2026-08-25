const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } = require("@whiskeysockets/baileys");
const QRCode = require("qrcode");
const path = require("path");
const fs = require("fs");
const pino = require("pino");

async function startBot() {
  fs.mkdirSync("./auth_info", { recursive: true });
  const { state, saveCreds } = await useMultiFileAuthState("./auth_info");
  const { version } = await fetchLatestBaileysVersion();
  const sock = makeWASocket({ version, auth: state, printQRInTerminal: false, logger: pino({ level: "silent" }) });

  sock.ev.on("connection.update", async (update) => {
    const { connection, lastDisconnect, qr } = update;
    if (qr) {
      // Save QR as image file
      await QRCode.toFile("qr.png", qr, { width: 400 });
      console.log("\n✅ QR Code saved! Open this file and scan it:");
      console.log("📁 " + path.resolve("qr.png"));
      console.log("\nFile location: D:\\CODE_PY\\27.06.2026\\SUJAN\\nodejs\\qr.png\n");
    }
    if (connection === "open") {
      console.log("✅ Bot is LIVE! Now run: node bot.js");
      process.exit(0);
    }
    if (connection === "close") {
      const shouldReconnect = lastDisconnect?.error?.output?.statusCode !== DisconnectReason.loggedOut;
      if (shouldReconnect) setTimeout(startBot, 3000);
    }
  });
  sock.ev.on("creds.update", saveCreds);
}
startBot();
