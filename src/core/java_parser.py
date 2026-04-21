"""
Упрощенный парсер Java кода в AST
"""

import re
from typing import Optional, Tuple
from .error_handler import JavaCodeValidator, ErrorReporter, get_error_message

# Импортируем AST узлы (обрабатываем возможные ошибки импорта)
try:
    from .ast_nodes import *
except ImportError:
    # Для тестирования или если модуль в другом месте
    try:
        from ast_nodes import *
    except ImportError:
        # Заглушка для тестирования
        class ASTNode:
            pass

        def create_compilation_unit(): return ASTNode()
        def create_package(name): return ASTNode()
        def create_import(name, is_static, is_wildcard): return ASTNode()
        def create_class(name, modifiers, extends, implements): return ASTNode()
        def create_interface(name, modifiers, extends): return ASTNode()
        def create_method(name, return_type, parameters, modifiers, throws): return ASTNode()
        def create_field(name, field_type, modifiers): return ASTNode()
        def create_parameter(name, param_type): return ASTNode()


class JavaParser:
    """Парсер Java кода в AST"""

    def __init__(self):
        self.java_keywords = {
            'public', 'private', 'protected', 'static', 'final', 'abstract',
            'class', 'interface', 'enum', 'extends', 'implements', 'void', 'int',
            'long', 'float', 'double', 'boolean', 'char', 'String', 'byte',
            'short', 'if', 'else', 'for', 'while', 'do', 'switch', 'case',
            'default', 'break', 'continue', 'return', 'try', 'catch',
            'finally', 'throw', 'throws', 'new', 'this', 'super', 'package',
            'import', 'instanceof', 'null', 'true', 'false', 'assert',
            'transient', 'volatile', 'native', 'synchronized', 'strictfp',
            'const', 'goto'
        }

        # Регулярные выражения для парсинга с поддержкой генериков
        self.package_regex = re.compile(r'^\s*package\s+([\w\.]+)\s*;')
        self.import_regex = re.compile(r'^\s*import\s+(?:static\s+)?([\w\.\*]+)\s*;')
        self.class_regex = re.compile(r'^\s*(?:(\w+\s+)*)?class\s+(\w+)')
        self.interface_regex = re.compile(r'^\s*(?:(\w+\s+)*)?interface\s+(\w+)')
        self.extends_regex = re.compile(r'extends\s+([\w\.<>,\s]+?)(?:\s+implements|\s*\{|$)')
        self.implements_regex = re.compile(r'implements\s+([\w\.<>,\s]+?)(?:\s*\{|$)')

    def parse(self, java_code: str) -> ASTNode:
        """Парсинг Java кода в AST"""
        # Предварительная обработка: удаление многострочных комментариев
        java_code = self._remove_comments(java_code)

        unit = create_compilation_unit()
        lines = java_code.split('\n')

        current_class = None
        current_interface = None
        current_class_name = None
        in_type_declaration = False
        brace_count = 0
        in_string = False
        string_char = None

        i = 0
        while i < len(lines):
            line = lines[i].rstrip()
            original_line = line

            # Обработка многострочных строковых литералов
            line, in_string, string_char = self._process_string_literals(line, in_string, string_char)

            # Пропускаем пустые строки и однострочные комментарии
            if not line.strip() or line.strip().startswith('//'):
                i += 1
                continue

            # Удаляем однострочные комментарии из конца строки
            line = line.split('//')[0].rstrip()

            # Если внутри строкового литерала, переходим к следующей строке
            if in_string:
                i += 1
                continue

            # Пропускаем аннотации (они начинаются с @)
            if line.strip().startswith('@'):
                i += 1
                continue

            # Парсим package
            package_match = self.package_regex.match(line)
            if package_match:
                package_name = package_match.group(1)
                unit.data["package"] = create_package(package_name)
                i += 1
                continue

            # Парсим import
            import_match = self.import_regex.match(line)
            if import_match:
                import_line = import_match.group(1)
                is_static = 'static' in original_line
                is_wildcard = import_line.endswith('.*')

                if is_wildcard:
                    import_line = import_line[:-2]

                unit.data["imports"].append(
                    create_import(import_line, is_static, is_wildcard)
                )
                i += 1
                continue

            # Парсим class
            class_match = self.class_regex.match(line)
            if class_match and not in_type_declaration:
                current_class = self._parse_class_declaration(original_line)
                current_class_name = current_class.data["name"] if hasattr(current_class.data, "get") else current_class.data.get("name", "Unknown")
                unit.data["types"].append(current_class)
                in_type_declaration = True
                current_interface = None

            # Парсим interface
            interface_match = self.interface_regex.match(line)
            if interface_match and not in_type_declaration:
                current_interface = self._parse_interface_declaration(original_line)
                unit.data["types"].append(current_interface)
                in_type_declaration = True
                current_class = None
                current_class_name = None

            # Если внутри объявления типа, парсим члены
            if in_type_declaration:
                # Подсчитываем фигурные скобки, игнорируя те, что внутри строк
                clean_line = self._remove_strings(line)
                open_braces = clean_line.count('{')
                close_braces = clean_line.count('}')

                brace_count += open_braces - close_braces

                # Если вышли из объявления типа
                if brace_count == 0 and (open_braces > 0 or close_braces > 0):
                    in_type_declaration = False
                    current_class = None
                    current_interface = None
                    current_class_name = None
                    i += 1
                    continue

                # Парсим методы внутри класса
                if current_class and self._looks_like_method(line):
                    method = self._parse_method(line, current_class_name)
                    if method:
                        current_class.data["members"].append(method)

                # Парсим методы внутри интерфейса
                elif current_interface and self._looks_like_method(line):
                    method = self._parse_method(line, None, is_interface=True)
                    if method:
                        current_interface.data["members"].append(method)

                # Парсим поля внутри класса
                if current_class and self._looks_like_field(line):
                    field = self._parse_field(line)
                    if field:
                        current_class.data["members"].append(field)

                # Парсим константы внутри интерфейса
                elif current_interface and self._looks_like_constant(line):
                    field = self._parse_field(line, is_interface=True)
                    if field:
                        current_interface.data["members"].append(field)

            i += 1

        return unit

    def _remove_comments(self, code: str) -> str:
        """Удаляет многострочные комментарии из кода"""
        lines = code.split('\n')
        result = []
        in_comment = False
        in_string = False
        string_char = None
        esc_char = False

        for line in lines:
            i = 0
            new_line = []
            while i < len(line):
                char = line[i]

                # Обработка escape-символов
                if esc_char:
                    esc_char = False
                    if not in_comment:
                        new_line.append(char)
                elif char == '\\':
                    esc_char = True
                    if not in_comment:
                        new_line.append(char)

                # Обработка строковых литералов
                elif not in_comment and not in_string and char in ('"', "'"):
                    in_string = True
                    string_char = char
                    new_line.append(char)
                elif not in_comment and in_string and char == string_char and not esc_char:
                    in_string = False
                    string_char = None
                    new_line.append(char)

                # Обработка комментариев
                elif not in_string and not in_comment and i + 1 < len(line) and line[i:i+2] == '/*':
                    in_comment = True
                    i += 1  # Пропускаем следующий символ
                elif in_comment and i + 1 < len(line) and line[i:i+2] == '*/':
                    in_comment = False
                    i += 1  # Пропускаем следующий символ

                # Добавляем символ, если не в комментарии
                elif not in_comment and not (in_string and esc_char):
                    new_line.append(char)

                i += 1

            # Если строка не пустая или мы не в комментарии, добавляем её
            if not in_comment or new_line:
                result.append(''.join(new_line))

        return '\n'.join(result)

    def _process_string_literals(self, line: str, in_string: bool, string_char: str) -> Tuple[str, bool, str]:
        """Обрабатывает строковые литералы в строке"""
        result = []
        i = 0
        esc_char = False

        while i < len(line):
            char = line[i]

            if esc_char:
                esc_char = False
                result.append(char)
            elif char == '\\':
                esc_char = True
                result.append(char)
            elif not in_string and char in ('"', "'"):
                in_string = True
                string_char = char
                result.append(char)
            elif in_string and char == string_char and not esc_char:
                in_string = False
                string_char = None
                result.append(char)
            else:
                result.append(char)

            i += 1

        return ''.join(result), in_string, string_char

    def _remove_strings(self, line: str) -> str:
        """Удаляет строковые литералы из строки для анализа скобок"""
        result = []
        in_string = False
        string_char = None
        esc_char = False

        for char in line:
            if esc_char:
                esc_char = False
            elif char == '\\':
                esc_char = True
            elif not in_string and char in ('"', "'"):
                in_string = True
                string_char = char
            elif in_string and char == string_char and not esc_char:
                in_string = False
                string_char = None
            elif not in_string:
                result.append(char)

        return ''.join(result)

    def _parse_class_declaration(self, line: str) -> ASTNode:
        """Парсинг объявления класса"""
        line = line.split('//')[0].strip()

        # Извлекаем имя класса
        match = re.search(r'class\s+(\w+)', line)
        class_name = match.group(1) if match else "Unknown"

        # Извлекаем модификаторы
        modifiers = []
        modifier_keywords = ['public', 'private', 'protected', 'static', 'final', 'abstract']
        for mod in modifier_keywords:
            if re.search(r'\b' + mod + r'\b', line.split('class')[0]):
                modifiers.append(mod)

        # Извлекаем extends (с поддержкой генериков)
        extends = None
        extends_match = self.extends_regex.search(line)
        if extends_match:
            extends = extends_match.group(1).strip()

        # Извлекаем implements (с поддержкой генериков)
        implements = []
        implements_match = self.implements_regex.search(line)
        if implements_match:
            impl_part = implements_match.group(1).strip()
            # Разделяем с учетом генериков
            implements = self._split_with_generics(impl_part)

        return create_class(class_name, modifiers, extends, implements)

    def _parse_interface_declaration(self, line: str) -> ASTNode:
        """Парсинг объявления интерфейса"""
        line = line.split('//')[0].strip()

        match = re.search(r'interface\s+(\w+)', line)
        interface_name = match.group(1) if match else "Unknown"

        modifiers = []
        modifier_keywords = ['public', 'private', 'protected', 'static', 'final', 'abstract']
        for mod in modifier_keywords:
            if re.search(r'\b' + mod + r'\b', line.split('interface')[0]):
                modifiers.append(mod)

        extends = []
        extends_match = self.extends_regex.search(line)
        if extends_match:
            ext_part = extends_match.group(1).strip()
            extends = self._split_with_generics(ext_part)

        return create_interface(interface_name, modifiers, extends)

    def _parse_method(self, line: str, current_class_name: Optional[str] = None, is_interface: bool = False) -> Optional[ASTNode]:
        """Парсинг метода"""
        line = line.strip()

        # Пропускаем аннотации
        if line.startswith('@'):
            return None

        # Игнорируем строки с фигурными скобками (тело метода)
        if '{' in line or line.startswith('{') or line.endswith('{'):
            if '(' in line and ')' in line and '{' in line.split(')')[-1]:
                line = line.split('{')[0].strip()
            else:
                return None

        # Проверяем, что это похоже на объявление метода
        if '(' not in line or ')' not in line:
            return None

        # Игнорируем вызовы методов и другие конструкции
        if line.endswith(';') and not is_interface:
            return None

        # Удаляем throws
        throws = []
        if ' throws ' in line:
            throws_part = line.split(' throws ')[1].split('{')[0].strip()
            line = line.split(' throws ')[0]
            throws = [t.strip() for t in re.split(r',\s*', throws_part) if t.strip()]

        # Ищем открывающую скобку параметров
        paren_start = line.find('(')
        paren_end = line.find(')', paren_start)

        if paren_start == -1 or paren_end == -1:
            return None

        # Извлекаем часть до скобок
        before_paren = line[:paren_start].strip()

        # Разделяем на части
        parts = before_paren.split()
        if len(parts) < 2:
            return None

        # Имя метода - последнее слово перед скобками
        method_name = parts[-1]

        # Определяем тип возврата
        return_type = None
        if len(parts) >= 2:
            # Проверяем, не конструктор ли это
            if current_class_name and method_name == current_class_name:
                return_type = None  # Конструктор
            else:
                # Ищем тип возврата (последнее не-модификатор слово)
                for i in range(len(parts) - 2, -1, -1):
                    if parts[i] not in ['public', 'private', 'protected', 'static', 'final',
                                       'abstract', 'synchronized', 'native', 'default']:
                        return_type = parts[i]
                        break

        # Если тип возврата не найден, предполагаем void
        if return_type is None:
            return_type = 'void'

        # Модификаторы
        modifiers = []
        modifier_keywords = ['public', 'private', 'protected', 'static', 'final',
                           'abstract', 'default', 'synchronized', 'native']
        for mod in modifier_keywords:
            if mod in parts:
                modifiers.append(mod)

        # Параметры
        params_str = line[paren_start + 1:paren_end].strip()
        parameters = []

        if params_str:
            param_parts = self._split_parameters(params_str)
            for param in param_parts:
                if param:
                    # Удаляем аннотации и final
                    param_clean = re.sub(r'@\w+|final\s+', '', param).strip()
                    param_words = param_clean.split()
                    if len(param_words) >= 2:
                        # Обработка varargs и массивов
                        if param_words[-1] == '...':
                            param_type = ' '.join(param_words[:-2]) + '...'
                            param_name = param_words[-2]
                        elif param_words[-1].endswith('[]'):
                            param_type = ' '.join(param_words[:-1])
                            param_name = param_words[-1].rstrip('[]')
                        elif param_words[-1].endswith('...'):
                            param_type = ' '.join(param_words[:-1])
                            param_name = param_words[-1].rstrip('...')
                        else:
                            param_type = ' '.join(param_words[:-1])
                            param_name = param_words[-1]

                        parameters.append(create_parameter(param_name, param_type))

        return create_method(method_name, return_type, parameters, modifiers, throws)

    def _parse_field(self, line: str, is_interface: bool = False) -> Optional[ASTNode]:
        """Парсинг поля"""
        line = line.strip().rstrip(';')

        # Игнорируем методы
        if '(' in line:
            return None

        # Удаляем инициализацию
        if '=' in line:
            line = line.split('=')[0].strip().rstrip()

        # Разделяем на части
        parts = line.split()
        if len(parts) < 2:
            return None

        # Имя поля - последнее слово
        field_name = parts[-1]

        # Тип поля - всё от первого не-модификатора до последнего слова
        start_idx = 0
        for i, part in enumerate(parts):
            if part not in ['public', 'private', 'protected', 'static', 'final',
                          'volatile', 'transient', '@NonNull', '@Nullable']:
                start_idx = i
                break

        field_type = ' '.join(parts[start_idx:-1])

        # Модификаторы
        modifiers = []
        modifier_keywords = ['public', 'private', 'protected', 'static', 'final',
                           'volatile', 'transient']
        if is_interface:
            modifier_keywords = ['public', 'static', 'final']

        for mod in modifier_keywords:
            if mod in parts:
                modifiers.append(mod)

        # В интерфейсах все поля по умолчанию public static final
        if is_interface:
            for mod in ['public', 'static', 'final']:
                if mod not in modifiers:
                    modifiers.append(mod)

        return create_field(field_name, field_type, modifiers)

    def _looks_like_method(self, line: str) -> bool:
        """Проверяет, похожа ли строка на объявление метода"""
        line = line.strip()

        if not line or line.startswith('//') or line.startswith('/*'):
            return False

        # Должна содержать скобки
        if '(' not in line or ')' not in line:
            return False

        # Не должна быть вызовом метода или конструкцией управления
        if line.endswith(';') and '{' not in line:
            return False

        # Проверяем управляющие конструкции
        control_keywords = ['if', 'for', 'while', 'do', 'switch', 'try',
                           'catch', 'finally', 'synchronized']
        for keyword in control_keywords:
            if re.match(rf'^\s*{keyword}\s*\(', line):
                return False

        return True

    def _looks_like_field(self, line: str) -> bool:
        """Проверяет, похожа ли строка на объявление поля"""
        line = line.strip()

        if not line:
            return False

        # Не должно содержать скобок (кроме генериков)
        if '(' in line and ')' in line and not re.search(r'<\w+>', line):
            return False

        # Должно заканчиваться точкой с запятой
        if not line.endswith(';'):
            return False

        return True

    def _looks_like_constant(self, line: str) -> bool:
        """Проверяет, похожа ли строка на константу в интерфейсе"""
        line = line.strip()

        if not line or ';' not in line:
            return False

        # Константы часто в UPPER_CASE
        if '=' in line and any(c.isupper() for c in line.split('=')[0].strip()):
            return True

        return self._looks_like_field(line)

    def _split_with_generics(self, text: str) -> list:
        """Разделяет строку с учетом генериков"""
        result = []
        current = []
        depth = 0

        for char in text:
            if char == '<':
                depth += 1
                current.append(char)
            elif char == '>':
                depth -= 1
                current.append(char)
            elif char == ',' and depth == 0:
                result.append(''.join(current).strip())
                current = []
            else:
                current.append(char)

        if current:
            result.append(''.join(current).strip())

        return result

    def _split_parameters(self, params_str: str) -> list:
        """Разделяет параметры метода с учетом генериков"""
        result = []
        current = []
        depth = 0

        for char in params_str:
            if char == '<':
                depth += 1
                current.append(char)
            elif char == '>':
                depth -= 1
                current.append(char)
            elif char == ',' and depth == 0:
                result.append(''.join(current).strip())
                current = []
            else:
                current.append(char)

        if current:
            result.append(''.join(current).strip())

        return result

    def parse_with_validation(self, code: str):
        """
        Выполнить парсинг с предварительной валидацией

        Returns:
            tuple: (ast, error_reporter, has_errors)
        """
        reporter = ErrorReporter()

        # 1. Валидация кода
        validator = JavaCodeValidator()
        errors = validator.validate(code)

        for line, col, error in errors:
            reporter.add_error(line, col, error)

        # 2. Если есть критические ошибки - не парсим
        if reporter.has_critical_errors():
            return None, reporter, True

        # 3. Парсинг
        try:
            tree = self.parse(code)
            return tree, reporter, False
        except Exception as e:
            # Ошибка парсинга - код 43 "Неверный синтаксис выражения"
            error_info = get_error_message(43)
            if error_info:
                reporter.add_error(0, 0, error_info)
            return None, reporter, True