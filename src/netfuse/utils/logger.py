import logging
from logging.handlers import RotatingFileHandler

from netfuse.utils.paths import app_data_dir


def get_logger() -> logging.Logger:
    logger = logging.getLogger("netfuse")
    if not logger.handlers:
        handler = RotatingFileHandler(
            app_data_dir() / "netfuse.log",
            maxBytes=1_000_000,
            backupCount=2,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
