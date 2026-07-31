import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(parents=True, exist_ok=True)

MAX_BYTES = 10 * 1024 * 1024  # 10 MB per file
BACKUP_COUNT = 5


def setup_logger() -> None:
    """Configures local rotating log files under ./logs/."""
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s"
    )

    # General backend logger
    backend_handler = RotatingFileHandler(
        LOGS_DIR / "backend.log", maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT
    )
    backend_handler.setFormatter(formatter)
    backend_handler.setLevel(logging.INFO)

    # Error logger
    error_handler = RotatingFileHandler(
        LOGS_DIR / "errors.log", maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT
    )
    error_handler.setFormatter(formatter)
    error_handler.setLevel(logging.ERROR)

    # Interview process specific logger
    interview_handler = RotatingFileHandler(
        LOGS_DIR / "interview.log", maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT
    )
    interview_handler.setFormatter(formatter)
    interview_handler.setLevel(logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(backend_handler)
    root_logger.addHandler(error_handler)

    interview_logger = logging.getLogger("interview")
    interview_logger.addHandler(interview_handler)
