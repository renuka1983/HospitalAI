import logging
import sys
from config.settings import settings


def setup_logging() -> logging.Logger:
    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s"
    )
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format=log_format,
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    logger = logging.getLogger("hospital_analytics")
    logger.info("Logging initialised at %s level", settings.log_level)
    return logger


logger = setup_logging()
