"""
Логирование
"""

import logging
from typing import Optional
from .config import TranslatorConfig


class TranslationLogger:
    """Логгер транслятора"""

    def __init__(self, config: TranslatorConfig):
        self.logger = logging.getLogger('JavaToCSharp')
        self.logger.setLevel(getattr(logging, config.log_level))

        # Форматтер
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

        # Консольный обработчик
        if config.log_to_console:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)

        # Файловый обработчик
        if config.log_file:
            file_handler = logging.FileHandler(config.log_file, encoding='utf-8')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)

    def info(self, message: str):
        self.logger.info(message)

    def debug(self, message: str):
        self.logger.debug(message)

    def warning(self, message: str):
        self.logger.warning(message)

    def error(self, message: str, exc_info: bool = False):
        self.logger.error(message, exc_info=exc_info)