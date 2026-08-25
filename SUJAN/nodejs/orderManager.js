/**
 * Order Manager - persists orders to orders/orders_YYYY-MM-DD.json
 */

const fs   = require("fs");
const path = require("path");

const ORDERS_DIR = path.join(__dirname, "../orders");

function save(phone, state) {
  fs.mkdirSync(ORDERS_DIR, { recursive: true });
  const today    = new Date().toISOString().slice(0, 10);
  const filepath = path.join(ORDERS_DIR, `orders_${today}.json`);

  const order = {
    orderId:   state.orderId,
    phone,
    product:   state.product,
    weight:    state.weight,
    price:     state.price,
    address:   state.address,
    txnId:     state.txnId,
    timestamp: new Date().toISOString(),
  };

  let orders = [];
  if (fs.existsSync(filepath)) {
    try { orders = JSON.parse(fs.readFileSync(filepath, "utf8")); }
    catch { orders = []; }
  }
  orders.push(order);
  fs.writeFileSync(filepath, JSON.stringify(orders, null, 2), "utf8");
  return order;
}

function getByDate(dateStr) {
  const filepath = path.join(ORDERS_DIR, `orders_${dateStr}.json`);
  if (!fs.existsSync(filepath)) return [];
  return JSON.parse(fs.readFileSync(filepath, "utf8"));
}

module.exports = { save, getByDate };
