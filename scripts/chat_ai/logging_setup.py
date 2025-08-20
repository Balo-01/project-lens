import logging

def setup_loggers():
    # Success logger
    success_logger = logging.getLogger("success_logger")
    if not success_logger.handlers:   # avoid adding duplicate handlers
        success_logger.setLevel(logging.INFO)
        success_handler = logging.FileHandler("chat_success.log", encoding="utf-8")
        success_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
        success_logger.addHandler(success_handler)

    # Error logger
    error_logger = logging.getLogger("error_logger")
    if not error_logger.handlers:
        error_logger.setLevel(logging.ERROR)
        error_handler = logging.FileHandler("chat_errors.log", encoding="utf-8")
        error_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
        error_logger.addHandler(error_handler)

    return success_logger, error_logger
