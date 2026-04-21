# src/core/translator.py
import os
import re
from src.utils.file_handler import FileHandler
from .java_parser import JavaParser
from .error_handler import ErrorReporter, get_error_message, JavaCodeValidator


class JavaToCSharpTranslator:
    """Основной класс для трансляции Java кода в C#"""

    def __init__(self):
        self.parser = JavaParser()
        self.mapping = {
            'System.out.println': 'Console.WriteLine',
            'System.out.print': 'Console.Write',
            'ArrayList': 'List',
            'HashMap': 'Dictionary',
            'HashSet': 'HashSet',
        }

    def translate_file(self, input_file, output_file=None):
        """Трансляция одного файла с проверкой ошибок (по таблице 3)"""
        reporter = ErrorReporter()

        # ====================================================================
        # 1. ПРОВЕРКИ ФАЙЛА (ошибки 1-6 из таблицы 3)
        # ====================================================================

        # Ошибка №1: неверное расширение
        if not input_file.endswith(('.java', '.java.txt', '.txt')):
            reporter.add_error(0, 0, get_error_message(1))
            return False, reporter.get_report()

        # Ошибка №6: файл не существует
        if not os.path.exists(input_file):
            reporter.add_error(0, 0, get_error_message(6))
            return False, reporter.get_report()

        # Ошибка №2: пустой файл
        if os.path.getsize(input_file) == 0:
            reporter.add_error(0, 0, get_error_message(2))
            return False, reporter.get_report()

        # Ошибка №3: запрещенные символы в имени файла
        filename = os.path.basename(input_file)
        forbidden_chars = ['/', ':', '*', '?', '"', '<', '>', '|']
        if any(c in filename for c in forbidden_chars):
            reporter.add_error(0, 0, get_error_message(3))
            return False, reporter.get_report()

        # Ошибка №4: пробел в имени файла
        if ' ' in filename:
            reporter.add_error(0, 0, get_error_message(4))
            return False, reporter.get_report()

        # Ошибка №5: слишком длинное имя файла
        if len(filename) > 255:
            reporter.add_error(0, 0, get_error_message(5))
            return False, reporter.get_report()

        # ====================================================================
        # 2. ЧТЕНИЕ ФАЙЛА
        # ====================================================================

        try:
            java_code = FileHandler.read_java_file(input_file)
        except Exception:
            # Ошибка чтения файла (не из таблицы, но необходима)
            return False, "Ошибка чтения файла"

        # ====================================================================
        # 3. ВАЛИДАЦИЯ JAVA КОДА (ошибки 7-80 из таблицы 3)
        # ====================================================================

        validator = JavaCodeValidator()
        validation_errors = validator.validate(java_code)

        for line, col, error in validation_errors:
            reporter.add_error(line, col, error)

        # Если есть критические ошибки - останавливаем трансляцию
        if reporter.has_critical_errors():
            return False, reporter.get_report()

        # ====================================================================
        # 4. ТРАНСЛЯЦИЯ
        # ====================================================================

        try:
            csharp_code = self.translate_code(java_code)
        except Exception:
            return False, reporter.get_report() if reporter.errors else "Ошибка трансформации"

        # ====================================================================
        # 5. СОХРАНЕНИЕ РЕЗУЛЬТАТА
        # ====================================================================

        try:
            if not output_file:
                output_file = FileHandler.create_output_path(input_file)

            FileHandler.write_csharp_file(output_file, csharp_code)

            if reporter.warnings:
                return True, f"Успешно\n\n{reporter.get_report()}"
            return True, "Успешно"

        except Exception:
            return False, "Ошибка сохранения файла"

    def translate_directory(self, input_dir, output_dir=None):
        """Трансляция всех файлов в директории"""
        try:
            java_files = FileHandler.find_java_files(input_dir)
            if not java_files:
                return 0, 0, [("", "Java файлы не найдены")]

            success_count = 0
            errors = []

            for java_file in java_files:
                try:
                    output_file = FileHandler.create_output_path(java_file, output_dir)
                    success, message = self.translate_file(java_file, output_file)
                    if success:
                        success_count += 1
                        print(f"✓ {os.path.basename(java_file)}")
                    else:
                        errors.append((java_file, message))
                except Exception as e:
                    errors.append((java_file, str(e)))

            return success_count, len(java_files), errors

        except Exception as e:
            return 0, 0, [("", str(e))]

    def translate_code(self, java_code):
        """Основная функция трансляции кода"""
        if not java_code:
            return ""

        # Удаляем package
        code = re.sub(r'^\s*package\s+[\w\.]+\s*;', '', java_code, flags=re.MULTILINE)

        # Заменяем импорты
        lines = code.split('\n')
        result_lines = []

        for line in lines:
            if line.strip().startswith('import'):
                line = line.replace('import', 'using')
                if line.endswith('.*;'):
                    line = line[:-3] + ';'
            result_lines.append(line)

        code = '\n'.join(result_lines)

        # Заменяем типы данных
        code = code.replace('boolean', 'bool')
        code = code.replace('String', 'string')

        # Заменяем System.out.println и подобные
        for java, csharp in self.mapping.items():
            code = code.replace(java, csharp)

        # Заменяем ArrayList<Type> на List<Type>
        code = re.sub(r'ArrayList\s*<([^>]+)>', r'List<\1>', code)
        code = re.sub(r'new\s+ArrayList\s*<([^>]*)>\(\)', r'new List<\1>()', code)

        # Добавляем using System; если есть Console
        if 'using System;' not in code and 'Console.' in code:
            code = 'using System;\n' + code

        return code

    def create_examples(self):
        """Создание примеров файлов"""
        os.makedirs('examples/input', exist_ok=True)
        os.makedirs('examples/output', exist_ok=True)

        java_example = """package com.example;

import java.util.ArrayList;
import java.util.List;

public class Example {
    private String name;
    private List<Integer> numbers;

    public Example(String name) {
        this.name = name;
        this.numbers = new ArrayList<>();
    }

    public void addNumber(int number) {
        numbers.add(number);
        System.out.println("Added: " + number);
    }

    public void printAll() {
        System.out.println("Name: " + name);
        for (Integer num : numbers) {
            System.out.println("Number: " + num);
        }
    }
}"""

        input_file = 'examples/input/Example.java.txt'
        with open(input_file, 'w', encoding='utf-8') as f:
            f.write(java_example)

        output_file = 'examples/output/Example.cs.txt'
        self.translate_file(input_file, output_file)

        print(f"Создан пример в: {input_file}")
        print(f"Результат трансляции в: {output_file}")