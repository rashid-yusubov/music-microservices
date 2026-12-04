import json
import logging
import os

from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "subscription-service",
            "level": record.levelname,
            "message": record.getMessage(),
            "method": getattr(record, "method", None),
            "path": getattr(record, "path", None),
            "status": getattr(record, "status", None),
            "duration_ms": getattr(record, "duration_ms", None),
        }, ensure_ascii=False)


def setup_logging():
    log_path = os.getenv("LOG_FILE_PATH", "logs/app.log")

    os.makedirs(
        os.path.dirname(log_path) or ".",
        exist_ok=True,
    )

    logger = logging.getLogger("subscription-service")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        formatter = JsonFormatter()

        file_handler = logging.FileHandler(
            log_path, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger
