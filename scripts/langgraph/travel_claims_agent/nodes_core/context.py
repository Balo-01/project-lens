from config.config import LoggerConfig
from utils.logging_setup import get_loggers

info_logger, error_logger = get_loggers(LoggerConfig())
