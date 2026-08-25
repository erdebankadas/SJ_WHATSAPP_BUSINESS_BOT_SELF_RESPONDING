/**
 * Logger - creates daily log files in logs/
 * logs/bot_YYYY-MM-DD.log
 */

const fs   = require("fs");
const path = require("path");

const LOGS_DIR = path.join(__dirname, "../logs");

class Logger {
  constructor() {
    fs.mkdirSync(LOGS_DIR, { recursive: true });
  }

  _logFile() {
    const d = new Date().toISOString().slice(0, 10);
    return path.join(LOGS_DIR, `bot_${d}.log`);
  }

  _write(level, msg) {
    const ts  = new Date().toLocaleString("en-IN");
    const line = `${ts} | ${level.padEnd(7)} | ${msg}\n`;
    process.stdout.write(line);
    fs.appendFileSync(this._logFile(), line, "utf8");
  }

  info(msg)  { this._write("INFO",  msg); }
  warn(msg)  { this._write("WARN",  msg); }
  error(msg) { this._write("ERROR", msg); }
  debug(msg) { this._write("DEBUG", msg); }
}

module.exports = Logger;
