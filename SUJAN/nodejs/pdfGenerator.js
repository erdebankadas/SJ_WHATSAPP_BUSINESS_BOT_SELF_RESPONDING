/**
 * PDF Generator for Sujan Dry Fruits order receipts (Node.js)
 * Uses pdfkit
 */

const PDFDocument = require("pdfkit");
const fs          = require("fs");
const path        = require("path");

const PDFS_DIR      = path.join(__dirname, "../pdfs");
const MERCHANT      = "Sujan Dry Foods";
const MERCHANT_ADDR = "Your Shop Address, City - 700001";
const PHONE         = "+916289983761";
const UPI_ID        = "debankamvlsi-1@okhdfcbank";

async function generate(state, phone) {
  fs.mkdirSync(PDFS_DIR, { recursive: true });
  const filename = `order_${state.orderId}_${phone.slice(-4)}.pdf`;
  const filepath = path.join(PDFS_DIR, filename);

  return new Promise((resolve, reject) => {
    const doc = new PDFDocument({ margin: 50, size: "A4" });
    const stream = fs.createWriteStream(filepath);
    doc.pipe(stream);

    const BROWN = "#8B4513";
    const LIGHT = "#FDF5E6";

    // ── Header ──────────────────────────────────────────────────────────────
    doc.fillColor(BROWN).fontSize(24).font("Helvetica-Bold")
       .text(MERCHANT, { align: "center" });
    doc.fillColor("#555").fontSize(10).font("Helvetica")
       .text(MERCHANT_ADDR, { align: "center" })
       .text(`Phone: ${PHONE}`, { align: "center" });

    doc.moveDown(0.5);
    doc.moveTo(50, doc.y).lineTo(545, doc.y).strokeColor(BROWN).lineWidth(2).stroke();
    doc.moveDown(0.5);

    // ── Title ────────────────────────────────────────────────────────────────
    doc.fillColor(BROWN).fontSize(16).font("Helvetica-Bold")
       .text("ORDER RECEIPT", { align: "center" });
    doc.moveDown(0.5);

    // ── Order Info ────────────────────────────────────────────────────────────
    const now = new Date().toLocaleString("en-IN");
    const rows = [
      ["Order ID",    state.orderId],
      ["Date",        state.date || now],
      ["Customer Ph", phone],
    ];
    rows.forEach(([label, val]) => {
      doc.fillColor(BROWN).fontSize(10).font("Helvetica-Bold").text(label + ": ", { continued: true });
      doc.fillColor("#333").font("Helvetica").text(val);
    });

    doc.moveDown(0.5);
    doc.moveTo(50, doc.y).lineTo(545, doc.y).strokeColor("#ccc").lineWidth(1).stroke();
    doc.moveDown(0.5);

    // ── Order Details ─────────────────────────────────────────────────────────
    doc.fillColor(BROWN).fontSize(12).font("Helvetica-Bold").text("Order For:");
    doc.moveDown(0.3);

    // Table header
    const tableTop = doc.y;
    doc.rect(50, tableTop, 495, 24).fill(BROWN);
    doc.fillColor("white").fontSize(10).font("Helvetica-Bold");
    doc.text("Product",  60, tableTop + 7);
    doc.text("Weight",  240, tableTop + 7);
    doc.text("Amount",  400, tableTop + 7);

    // Table row
    const rowY = tableTop + 24;
    doc.rect(50, rowY, 495, 28).fill(LIGHT);
    doc.fillColor("#333").fontSize(10).font("Helvetica");
    doc.text(state.product || "",        60, rowY + 9);
    doc.text(state.weight  || "",       240, rowY + 9);
    doc.text(`Rs.${state.price}/-`,     400, rowY + 9);
    doc.rect(50, tableTop, 495, 52).strokeColor("#ccc").lineWidth(0.5).stroke();

    doc.y = rowY + 40;
    doc.moveDown(0.5);

    // ── Address ───────────────────────────────────────────────────────────────
    doc.fillColor(BROWN).fontSize(12).font("Helvetica-Bold").text("Delivery Address:");
    doc.fillColor("#333").fontSize(10).font("Helvetica")
       .text(state.address || "", { indent: 10 });
    doc.moveDown(0.5);

    doc.moveTo(50, doc.y).lineTo(545, doc.y).strokeColor("#ccc").lineWidth(1).stroke();
    doc.moveDown(0.5);

    // ── Payment ───────────────────────────────────────────────────────────────
    doc.fillColor(BROWN).fontSize(12).font("Helvetica-Bold").text("Payment Details:");
    doc.moveDown(0.3);
    const payRows = [
      ["Payment Via",     "UPI"],
      ["UPI ID",          UPI_ID],
      ["Transaction No.", state.txnId || ""],
      ["Amount Paid",     `Rs.${state.price}/-`],
      ["Date",            state.date || now],
    ];
    payRows.forEach(([label, val]) => {
      doc.fillColor(BROWN).fontSize(10).font("Helvetica-Bold").text(label + ": ", { continued: true });
      doc.fillColor("#333").font("Helvetica").text(val);
    });

    // ── Footer ────────────────────────────────────────────────────────────────
    doc.moveDown(1.5);
    doc.moveTo(50, doc.y).lineTo(545, doc.y).strokeColor(BROWN).lineWidth(2).stroke();
    doc.moveDown(0.5);
    doc.fillColor("#777").fontSize(9).font("Helvetica")
       .text("Thank you for shopping with Sujan Dry Foods! 🙏", { align: "center" })
       .text(`For queries: ${PHONE}`, { align: "center" });

    doc.end();
    stream.on("finish", () => resolve(filepath));
    stream.on("error",  reject);
  });
}

module.exports = { generate };
