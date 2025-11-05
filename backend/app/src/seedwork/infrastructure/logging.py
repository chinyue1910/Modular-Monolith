import logging
import os
from logging.config import dictConfig


class LoggerFactory:
    _configured = False

    @classmethod
    def configure(cls, logger_name: str = "app", log_filename="./logs/app.log"):
        cls.logger_name = logger_name
        cls.log_filename = log_filename
        os.makedirs(os.path.dirname(log_filename), exist_ok=True)
        cls._configured = True

    @classmethod
    def create_logger(cls) -> logging.Logger:
        if not cls._configured:
            cls.configure()
        logging_config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {"format": "%(asctime)s %(name)-12s %(levelname)-8s %(message)s"},
                "colored": {
                    "()": "colorlog.ColoredFormatter",
                    "format": "%(log_color)s%(asctime)s %(white)s%(name)-12s %(log_color)s%(levelname)-8s %(blue)s%(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                },
                "colored_console": {
                    "class": "logging.StreamHandler",
                    "formatter": "colored",
                },
                "file_handler": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "formatter": "default",
                    "filename": cls.log_filename,
                    "maxBytes": 10485760,
                    "backupCount": 5,
                    "encoding": "utf8",
                },
            },
            "loggers": {
                "uvicorn.access": {
                    "level": "INFO",
                    "handlers": ["console"],
                    "propagate": False,
                },
                "uvicorn.error": {
                    "level": "INFO",
                    "handlers": ["console"],
                    "propagate": False,
                },
                cls.logger_name: {
                    "level": "DEBUG",
                    "handlers": ["colored_console", "file_handler"],
                    "propagate": False,
                },
            },
        }
        dictConfig(logging_config)
        return logging.getLogger(cls.logger_name)


logger = LoggerFactory.create_logger()
