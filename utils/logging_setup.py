import logging
from pathlib import Path
from config.config import LoggerConfig

def get_logger(logger_config: LoggerConfig) -> logging.Logger:
    """
        Creates and configures a logger instance based on the provided LoggerConfig.

        Args:
            logger_config (LoggerConfig): Configuration settings for the logger.

        Returns:
            logging.Logger: The configured logger instance.
    """
    logger = logging.getLogger(logger_config.LOG_NAME)
    if not logger.handlers:
        logger.setLevel(logger_config.LOG_LEVEL)

        base_dir = Path('logs')
        base_dir.mkdir(parents=True, exist_ok=True)

        fh = logging.FileHandler(base_dir / f'{logger_config.LOG_FILE}', encoding="utf-8")
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger
