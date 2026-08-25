"""
Logger - datewise rotating log files in logs/ directory.
Creates: logs/bot_YYYY-MM-DD.log
"""

import os
import logging
from logging.handlers import TimedRotatingFileHandler

LOGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../logs")


def setup_logger():
    os.makedirs(LOGS_DIR, exist_ok=True)

    logger = logging.getLogger("sujan_bot")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger  # Already configured

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # ── File handler (daily rotation) ───────────────────────────────────────
    log_file = os.path.join(LOGS_DIR, "bot.log")
    file_handler = TimedRotatingFileHandler(
        log_file,
        when="midnight",
        interval=1,
        backupCount=90,      # keep 90 days
        encoding="utf-8",
        utc=False
    )
    file_handler.suffix = "%Y-%m-%d"
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    # ── Console handler ──────────────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
