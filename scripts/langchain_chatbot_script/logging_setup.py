import logging
from scripts.langchain_chatbot_script.config import LoggerConfig


def get_logger(logger_config: LoggerConfig) -> logging.Logger:

    logger = logging.getLogger(logger_config.log_name)
    if not logger.handlers:
        logger.setLevel(logger_config.log_level)
        fh = logging.FileHandler(logger_config.log_file, encoding="utf-8")
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger
