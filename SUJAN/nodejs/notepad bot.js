/**
 * Sujan Dry Fruits - WhatsApp Bot (Node.js)
 * Uses whatsapp-web.js — connects directly to your WhatsApp number
 * No Twilio needed! Scan QR code once to connect.
 *
 * npm install whatsapp-web.js qrcode-terminal xlsx pdfkit
 */

const { Client, LocalAuth, MessageMedia } = require("whatsapp-web.js");
const qrcode   = require("qrcode-terminal");
const path     = require("path");
const fs       = require("fs");
const XLSX     = require("xlsx");
const Logger   = require("./logger");
const PDFGen   = require("./pdfGenerator");
const Orders   = require("./orderManager");

// ─── Config ──────────────────────────────────────────────────────────────────
const CONFIG = {
  UPI_ID:       "debankamvlsi-1@okhdfcbank",
  MERCHANT:     "Sujan Dry Foods",
  ADDRESS:      "Your Shop Address, City - 700001",
  PHONE:        "+916289983761",
  EXCEL_PATH:   path.join(__dirname, "../data/products.xlsx"),
};

const logger = new Logger();

// ─── In-Memory DB (sessions + products) ──────────────────────────────────────
const sessions = new Map();   // phone → state object
let   products = [];           // loaded from Excel on start/restart

// ─── Load Products from Excel ─────────────────────────────────────────────────
function loadProducts() {
  try {
    const wb = XLSX.readFile(CONFIG.EXCEL_PATH);
    const ws = wb.Sheets[wb.SheetNames[0]];
    const rows = XLSX.utils.sheet_to_json(ws);
    products = rows.map(r => ({
      name: r["Product"],
      prices: {
        "100 Grms": r["100 Grms"] || null,
        "250 Grms": r["250 Grms"] || null,
        "500 Grms": r["500 Grms"] || null,
        "750 Grms": r["750 Grms"] || null,
        "1Kg":      r["1Kg"]      || null,
      }
    }));
    logger.info(`Loaded ${products.length} products: ${products.map(p=>p.name).join(", ")}`);
  } catch (e) {
    logger.warn(`Excel load failed: ${e.message}. Using defaults.`);
    products = [
      { name: "Khajoor", prices: { "100 Grms":50, "250 Grms":200, "500 Grms":250, "750 Grms":null, "1Kg":400 } },
      { name: "Badam",   prices: { "100 Grms":60, "250 Grms":250, "500 Grms":null, "750 Grms":300, "1Kg":500 } },
      { name: "Akhrot",  prices: { "100 Grms":100,"250 Grms":190, "500 Grms":300, "750 Grms":null, "1Kg":600 } },
    ];
  }
}

// ─── Message Builders ──────────────────────────────────────────────────────────
function buildProductMenu() {
  let msg = `🌟 *Welcome to Sujan Dry Fruits!* 🌟\nWe are Happy To Serve You 😊\n\n`;
  msg += `🛒 *What do you want to buy?*\n\n`;
  products.forEach((p, i) => { msg += `${i+1}. ${p.name}\n`; });
  msg += `\nReply with the number of your choice.`;
  return msg;
}

function buildWeightMenu(product) {
  let msg = `📦 *${product.name} - Select Weight:*\n\n`;
  const options = [];
  let idx = 1;
  for (const [weight, price] of Object.entries(product.prices)) {
    if (price) {
      msg += `${idx}. ${weight} - ₹${price}/-\n`;
      options.push({ index: idx, weight, price });
      idx++;
    }
  }
  msg += `\nReply with the number of your choice.`;
  return { msg, options };
}

function buildPaymentMsg(state) {
  return (
    `💳 *Payment Details*\n\n` +
    `Amount: ₹${state.price}/-\n` +
    `UPI ID: \`${CONFIG.UPI_ID}\`\n\n` +
    `👉 Pay via:\n` +
    `• Google Pay / PhonePe / Paytm\n` +
    `• Search UPI ID: *${CONFIG.UPI_ID}*\n\n` +
    `After payment, reply:\n` +
    `*PAID <Transaction ID>*\n\n` +
    `Example: PAID TXN123456789\n\n` +
    `Order ID: \`${state.orderId}\``
  );
}

function genOrderId() {
  return Math.random().toString(36).substr(2, 8).toUpperCase();
}

// ─── Main Message Handler ──────────────────────────────────────────────────────
async function handleMessage(phone, text, client) {
  const raw   = text.trim();
  const lower = raw.toLowerCase();
  const state = sessions.get(phone) || { step: "IDLE" };

  logger.info(`[${phone}] step=${state.step} | msg='${raw}'`);

  // GREETING / RESTART
  if (lower === "hi" || lower === "hello" || lower === "start" || state.step === "IDLE") {
    sessions.set(phone, { step: "PRODUCT_SELECT" });
    return buildProductMenu();
  }

  // PRODUCT SELECT
  if (state.step === "PRODUCT_SELECT") {
    const n = parseInt(raw);
    if (!isNaN(n) && n >= 1 && n <= products.length) {
      const product = products[n - 1];
      const { msg, options } = buildWeightMenu(product);
      sessions.set(phone, { step: "WEIGHT_SELECT", product: product.name, weightOptions: options });
      return msg;
    }
    return `❗ Please reply with a valid number.\n\n${buildProductMenu()}`;
  }

  // WEIGHT SELECT
  if (state.step === "WEIGHT_SELECT") {
    const n = parseInt(raw);
    const opts = state.weightOptions || [];
    const chosen = opts.find(o => o.index === n);
    if (chosen) {
      const orderId = genOrderId();
      sessions.set(phone, { ...state, step: "ADDRESS", weight: chosen.weight, price: chosen.price, orderId });
      return (
        `✅ Selected: *${state.product}* - ${chosen.weight} @ ₹${chosen.price}/-\n\n` +
        `📍 *Please enter your delivery address:*`
      );
    }
    return `❗ Please reply with a valid number.`;
  }

  // ADDRESS
  if (state.step === "ADDRESS") {
    if (raw.length < 10) return `❗ Address too short. Please enter your full delivery address.`;
    sessions.set(phone, { ...state, step: "PAYMENT", address: raw });
    return buildPaymentMsg({ ...state, address: raw });
  }

  // PAYMENT
  if (state.step === "PAYMENT") {
    if (lower === "cancel" || lower === "quit") {
      sessions.delete(phone);
      return `❌ Order cancelled. Type *Hi* to start again.`;
    }
    if (lower.startsWith("paid")) {
      const parts = raw.split(/\s+/);
      const txnId = parts[1] || "UNKNOWN";
      const now   = new Date();

      const finalState = {
        ...state,
        step: "DONE",
        txnId,
        date: now.toLocaleString("en-IN"),
      };
      sessions.delete(phone);

      // Save order
      Orders.save(phone, finalState);
      logger.info(
        `ORDER CONFIRMED | phone=${phone} | order=${state.orderId} | ` +
        `product=${state.product} | weight=${state.weight} | ` +
        `price=₹${state.price} | txn=${txnId}`
      );

      // Send confirmation
      const confirmMsg =
        `✅ *Payment Done! Order Confirmed!* 🎉\n\n` +
        `📋 *Order Summary:*\n` +
        `• Product: ${state.product}\n` +
        `• Weight: ${state.weight}\n` +
        `• Amount: ₹${state.price}/-\n` +
        `• Transaction ID: ${txnId}\n` +
        `• Order ID: ${state.orderId}\n\n` +
        `🚚 We will deliver to your address soon!\n` +
        `Thank you for shopping with *Sujan Dry Fruits* 🙏\n\n` +
        `📄 Sending your order receipt PDF...`;

      // Generate & send PDF
      setTimeout(async () => {
        try {
          const pdfPath = await PDFGen.generate(finalState, phone);
          const media = MessageMedia.fromFilePath(pdfPath);
          await client.sendMessage(`${phone}@c.us`, media, {
            caption: `🧾 Order Receipt - ${state.orderId}`,
          });
          logger.info(`PDF sent to ${phone}`);
        } catch (err) {
          logger.error(`PDF send error: ${err.message}`);
        }
      }, 2000);

      return confirmMsg;
    }
    return (
      `⏳ Waiting for your payment confirmation.\n\n` +
      `After paying, reply: *PAID <Transaction ID>*\n` +
      `Example: \`PAID TXN123456789\`\n\n` +
      `To cancel: type *cancel*`
    );
  }

  return `Type *Hi* to start shopping! 🛒`;
}

// ─── WhatsApp Client Setup ─────────────────────────────────────────────────────
loadProducts();
const client = new Client({
  authStrategy: new LocalAuth({ clientId: "sujan-dryfruits" }),
  webVersionCache: {
    type: "remote",
    remotePath: "https://raw.githubusercontent.com/wppconnect-team/wa-version/main/html/2.3000.1015901926-alpha.html",
  },
  puppeteer: {
    headless: true,
    args: ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
    protocolTimeout: 60000,
  },
});

client.on("qr", (qr) => {
  console.log("\n📱 SCAN THIS QR CODE WITH YOUR WHATSAPP:\n");
  qrcode.generate(qr, { small: true });
  logger.info("QR code generated — scan with WhatsApp");
});

client.on("ready", () => {
  console.log("✅ Sujan Dry Fruits Bot is LIVE!");
  logger.info("WhatsApp client ready");
});

client.on("message", async (msg) => {
  if (msg.isGroupMsg) return;  // Ignore group messages
  const phone = msg.from.replace("@c.us", "");
  try {
    const reply = await handleMessage(phone, msg.body, client);
    if (reply) await msg.reply(reply);
  } catch (err) {
    logger.error(`Handler error for ${phone}: ${err.message}`);
    await msg.reply("❗ Something went wrong. Please try again or type *Hi*.");
  }
});

client.on("auth_failure", () => {
  logger.error("WhatsApp auth failed — delete .wwebjs_auth folder and restart");
});

client.initialize();

// ─── Graceful Shutdown ─────────────────────────────────────────────────────────
process.on("SIGINT", async () => {
  logger.info("Shutting down...");
  await client.destroy();
  process.exit(0);
});
