import logging
from utils.log_safety import sanitize_log_value
from pathlib import Path
from config.config import LoggerConfig

class SafeLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = sanitize_log_value(record.msg)

        if isinstance(record.args, tuple):
            record.args = tuple(sanitize_log_value(a) for a in record.args)
        elif isinstance(record.args, dict):
            record.args = {k: sanitize_log_value(v) for k, v in record.args.items()}
        elif record.args:
            record.args = sanitize_log_value(record.args)

        return True


def get_loggers(logger_config: LoggerConfig) -> tuple[logging.Logger, logging.Logger]:
    """
        Sets up and returns info and error loggers based on the provided LoggerConfig.

        Args:
            logger_config (LoggerConfig): Configuration for the loggers.

        Returns:
            tuple: A tuple containing the info logger and error logger.
    """
    base_dir = Path('logs')
    base_dir.mkdir(parents=True, exist_ok=True)

    return (
        create_or_get_logger(
            name=logger_config.LOG_NAME_INFO,
            file=base_dir / f'{logger_config.LOG_FILE_INFO}',
            level=20
        ),
        create_or_get_logger(
            name=logger_config.LOG_NAME_ERROR,
            file=base_dir / f'{logger_config.LOG_FILE_ERROR}',
            level=40
        )
    )


def create_or_get_logger(
        name: str,
        file: Path,
        level: int
) -> logging.Logger:
    """
        Creates or retrieves a logger with the specified name, file, and level.

        Args:
            name (str): The name of the logger.
            file (Path): The file path where logs will be written.
            level (int): The logging level (e.g., logging.INFO, logging.ERROR).

        Returns:
            logging.Logger: The configured logger instance.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(level)
        logger.addFilter(SafeLogFilter())
        fh = logging.FileHandler(file, encoding="utf-8")
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger
