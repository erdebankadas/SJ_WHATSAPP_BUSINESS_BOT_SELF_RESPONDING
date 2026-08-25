"""
Logger — daily rotating log files saved in logs/ folder.
Creates: logs/bot.log  (rotates daily → bot.log.2026-06-27)
"""

import os
import logging
from logging.handlers import TimedRotatingFileHandler

BASE     = os.path.dirname(os.path.abspath(__file__))
LOGS_DIR = os.path.join(BASE, "../logs")

_logger = None


def get_logger() -> logging.Logger:
    global _logger
    if _logger is not None:
        return _logger

    os.makedirs(LOGS_DIR, exist_ok=True)

    _logger = logging.getLogger("sujan_bot")
    _logger.setLevel(logging.DEBUG)

    if _logger.handlers:
        return _logger

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── File handler — rotates at midnight, keeps 90 days ──────────────────
    fh = TimedRotatingFileHandler(
        os.path.join(LOGS_DIR, "bot.log"),
        when="midnight",
        interval=1,
        backupCount=90,
        encoding="utf-8",
        utc=False,
    )
    fh.suffix = "%Y-%m-%d"
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    # ── Console handler ───────────────────────────────────────────────────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    _logger.addHandler(fh)
    _logger.addHandler(ch)

    return _logger
