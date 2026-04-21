"""
Управление конфигурацией
"""

import yaml
import os
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class TranslatorConfig:
    """Конфигурация транслятора"""
    # Файлы
    java_input_extension: str = ".java.txt"
    csharp_output_extension: str = ".cs.txt"

    # Директории
    input_dir: str = "./input"
    output_dir: str = "./output"
    examples_dir: str = "./examples"

    # Парсер
    use_javalang: bool = False
    strict_mode: bool = False

    # Генератор
    indent_size: int = 4
    add_comments: bool = True
    backup_files: bool = True

    # Преобразования
    transform_collections: bool = True
    transform_annotations: bool = True
    transform_exceptions: bool = True
    transform_generics: bool = True
    transform_types: bool = True

    # Логирование
    log_level: str = "INFO"
    log_file: str = "translation.log"
    log_to_console: bool = True

    @classmethod
    def from_yaml(cls, file_path: str = "config.yaml"):
        """Загрузка из YAML"""
        if not os.path.exists(file_path):
            return cls()

        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        if not data or 'translator' not in data:
            return cls()

        t = data['translator']

        return cls(
            java_input_extension=t.get('file_extensions', {}).get('java_input', '.java.txt'),
            csharp_output_extension=t.get('file_extensions', {}).get('csharp_output', '.cs.txt'),

            input_dir=t.get('directories', {}).get('input', './input'),
            output_dir=t.get('directories', {}).get('output', './output'),
            examples_dir=t.get('directories', {}).get('examples', './examples'),

            use_javalang=t.get('parser', {}).get('use_javalang', False),
            strict_mode=t.get('parser', {}).get('strict_mode', False),

            indent_size=t.get('generator', {}).get('indent_size', 4),
            add_comments=t.get('generator', {}).get('add_comments', True),
            backup_files=t.get('generator', {}).get('backup_files', True),

            transform_collections=t.get('transformations', {}).get('collections', True),
            transform_annotations=t.get('transformations', {}).get('annotations', True),
            transform_exceptions=t.get('transformations', {}).get('exceptions', True),
            transform_generics=t.get('transformations', {}).get('generics', True),
            transform_types=t.get('transformations', {}).get('types', True),

            log_level=t.get('logging', {}).get('level', 'INFO'),
            log_file=t.get('logging', {}).get('file', 'translation.log'),
            log_to_console=t.get('logging', {}).get('console', True),
        )


class ConfigManager:
    """Менеджер конфигурации"""

    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_config(cls, reload: bool = False) -> TranslatorConfig:
        """Получение конфигурации"""
        if cls._config is None or reload:
            cls._config = TranslatorConfig.from_yaml()
        return cls._config