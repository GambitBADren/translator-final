# src/utils/file_handler.py
import os
import re


class FileHandler:
    """Класс для работы с файлами Java и C#"""
    
    @staticmethod
    def read_java_file(filepath):
        """Чтение Java файла"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            with open(filepath, 'r', encoding='cp1251') as f:
                return f.read()
    
    @staticmethod
    def write_csharp_file(filepath, content):
        """Запись C# файла"""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    @staticmethod
    def validate_java_syntax(code):
        """Базовая проверка синтаксиса Java кода"""
        errors = []
        
        if not code or not code.strip():
            errors.append("Пустой файл")
            return False, errors
        
        # Проверяем основные конструкции Java
        if "public class" not in code and "class" not in code:
            errors.append("Не найден класс (отсутствует 'class' или 'public class')")
        
        # Проверяем наличие фигурных скобок
        if code.count('{') != code.count('}'):
            errors.append("Несбалансированные фигурные скобки")
        
        # Проверяем наличие точки с запятой в конце строк (базовая проверка)
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped and not stripped.startswith('//') and not stripped.startswith('*'):
                # Проверяем некоторые типичные конструкции Java
                patterns = [
                    r'^\s*(public|private|protected|static|final|abstract)\s+',
                    r'^\s*(int|double|float|String|boolean|char|byte|short|long|void)\s+\w+\s*[=;]',
                    r'^\s*\w+\s+[\w<>]+\s+\w+\s*\(.*\)\s*[^{]',
                ]
                for pattern in patterns:
                    if re.match(pattern, stripped) and not stripped.strip().endswith(';') and not stripped.strip().endswith('{'):
                        # Проверяем, что это не начало метода
                        if not stripped.strip().endswith(')'):
                            errors.append(f"Возможная ошибка в строке {i}: отсутствует ';' или '{{'")
                        break
        
        return len(errors) == 0, errors
    
    @staticmethod
    def find_java_files(directory):
        """Поиск всех .txt файлов с Java кодом в директории"""
        java_files = []
        for root, dirs, files in os.walk(directory):
            for file in files:
                if file.endswith('.java.txt') or file.endswith('.java'):
                    java_files.append(os.path.join(root, file))
        return java_files
    
    @staticmethod
    def create_output_path(input_path, output_dir=None):
        """Создание пути для выходного файла C#"""
        if output_dir:
            output_path = os.path.join(output_dir, os.path.basename(input_path))
        else:
            output_path = os.path.join('output', os.path.basename(input_path))
        
        # Меняем расширение на .cs или .cs.txt
        if output_path.endswith('.java.txt'):
            output_path = output_path.replace('.java.txt', '.cs.txt')
        elif output_path.endswith('.java'):
            output_path = output_path.replace('.java', '.cs')
        else:
            output_path = output_path + '.cs.txt'
        
        return output_path