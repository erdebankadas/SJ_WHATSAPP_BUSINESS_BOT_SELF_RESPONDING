import os, logging
from logging.handlers import TimedRotatingFileHandler

BASE     = os.path.dirname(os.path.abspath(__file__))
LOGS_DIR = os.path.join(BASE, "../logs")

def get_logger():
    os.makedirs(LOGS_DIR, exist_ok=True)
    log = logging.getLogger("sujan")
    if log.handlers:
        return log
    log.setLevel(logging.DEBUG)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s", "%Y-%m-%d %H:%M:%S")

    fh = TimedRotatingFileHandler(
        os.path.join(LOGS_DIR, "bot.log"),
        when="midnight", interval=1, backupCount=90, encoding="utf-8"
    )
    fh.suffix = "%Y-%m-%d"
    fh.setFormatter(fmt)

    ch = logging.StreamHandler()
    ch.setFormatter(fmt)

    log.addHandler(fh)
    log.addHandler(ch)
    return log
