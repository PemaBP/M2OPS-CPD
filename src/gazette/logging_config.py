import json
import logging
from datetime import UTC, datetime


def get_logger():
    logger = logging.getLogger("gazette")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(message)s")
        )
        logger.addHandler(handler)

    return logger


def log_event(logger, level=logging.INFO, **fields):
    event = {
        "timestamp": datetime.now(UTC).isoformat(),
        **fields,
    }

    logger.log(
        level,
        json.dumps(event, ensure_ascii=False),
    )