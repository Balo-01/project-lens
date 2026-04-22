from config.config import LoggerConfig
from utils.logging_setup import get_loggers


def _get_module_loggers():
    return get_loggers(LoggerConfig())


class _LoggerProxy:
    def __init__(self, which: str):
        self._which = which

    def __getattr__(self, item: str):
        logger_info, logger_error = _get_module_loggers()
        target = logger_info if self._which == "info" else logger_error
        return getattr(target, item)


info_logger = _LoggerProxy("info")
error_logger = _LoggerProxy("error")
