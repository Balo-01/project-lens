import logging
from pathlib import Path
from config.config import LoggerConfig

def get_loggers(logger_config: LoggerConfig) -> (logging.Logger, logging.Logger):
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
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(level)

        fh = logging.FileHandler(file, encoding="utf-8")
        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger
