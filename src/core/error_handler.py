"""
Модуль обработки ошибок для транслятора Java → C#
Содержит все сообщения об ошибках из таблицы 3 документации
"""

from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional
import re


# ============================================================================
# Базовые классы и перечисления
# ============================================================================

class ErrorSeverity(Enum):
    """Степень серьёзности ошибки"""
    CRITICAL = "critical"   # Критическая - программа не исполняется
    MODERATE = "moderate"   # Средняя - работает некорректно при условиях
    MINOR = "minor"         # Мелкая - не влияет на работоспособность


class ErrorCategory(Enum):
    """Категория ошибки"""
    FILE = "file"           # Ошибки файловой системы
    LEXICAL = "lexical"     # Лексические ошибки
    SYNTAX = "syntax"       # Синтаксические ошибки
    SEMANTIC = "semantic"   # Семантические ошибки
    TYPE = "type"           # Ошибки типов
    SCOPE = "scope"         # Ошибки области видимости


@dataclass
class ErrorInfo:
    """Информация об ошибке"""
    code: int
    message: str
    category: ErrorCategory
    severity: ErrorSeverity
    example: Optional[str] = None


# ============================================================================
# Таблица сообщений об ошибках (из документа tkpris, глава 10)
# ============================================================================

ERROR_MESSAGES = {
    # Ошибки файловой системы (1-6)
    1: ErrorInfo(1, "Выбран файл с неверным расширением!", ErrorCategory.FILE, ErrorSeverity.CRITICAL),
    2: ErrorInfo(2, "Выбран пустой файл!", ErrorCategory.FILE, ErrorSeverity.CRITICAL),
    3: ErrorInfo(3, "Имя файла содержит запрещенные символы!", ErrorCategory.FILE, ErrorSeverity.MODERATE),
    4: ErrorInfo(4, "Недопустимое имя файла!", ErrorCategory.FILE, ErrorSeverity.MODERATE),
    5: ErrorInfo(5, "Недопустимая длина имени файла!", ErrorCategory.FILE, ErrorSeverity.MODERATE),
    6: ErrorInfo(6, "Выбранный файл отсутствует.", ErrorCategory.FILE, ErrorSeverity.CRITICAL),

    # Ошибки оператора IF (7-11)
    7: ErrorInfo(7, "В операторе if отсутствует условие!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    8: ErrorInfo(8, "Перед условием отсутствует открывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    9: ErrorInfo(9, "После условия отсутствует закрывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    10: ErrorInfo(10, "Отсутствует открывающая скобка перед телом цикла!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    11: ErrorInfo(11, "Отсутствует закрывающая скобка после тела цикла!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки цикла FOR (12-19)
    12: ErrorInfo(12, "Отсутствует инициализация цикла!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    13: ErrorInfo(13, "Отсутствует условие цикла!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    14: ErrorInfo(14, "Отсутствует итерация в цикле!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    15: ErrorInfo(15, "Некорректные разделители в цикле!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    16: ErrorInfo(16, "Отсутствует открывающая скобка инструкции цикла!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    17: ErrorInfo(17, "Отсутствует закрывающая скобка инструкции цикла!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    18: ErrorInfo(18, "Отсутствует открывающая скобка перед телом цикла for!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    19: ErrorInfo(19, "Отсутствует закрывающая скобка после тела цикла for!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки цикла WHILE (20-25)
    20: ErrorInfo(20, "В операторе while отсутствует условие!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    21: ErrorInfo(21, "Перед условием отсутствует открывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    22: ErrorInfo(22, "После условия отсутствует закрывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    23: ErrorInfo(23, "Отсутствует открывающая скобка перед телом цикла while!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    24: ErrorInfo(24, "Отсутствует закрывающая скобка после тела цикла while!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    25: ErrorInfo(25, "Отсутствует тело цикла while!", ErrorCategory.SYNTAX, ErrorSeverity.MODERATE),

    # Ошибки цикла DO-WHILE (26-32)
    26: ErrorInfo(26, "Отсутствует ключевое слово do!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    27: ErrorInfo(27, "Отсутствует открывающая скобка перед телом цикла do-while!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    28: ErrorInfo(28, "Отсутствует закрывающая скобка после тела цикла do-while!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    29: ErrorInfo(29, "Перед условием отсутствует открывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    30: ErrorInfo(30, "После условия отсутствует закрывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    31: ErrorInfo(31, "Отсутствует точка с запятой после условия цикла do-while!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    32: ErrorInfo(32, "Отсутствует тело цикла do-while!", ErrorCategory.SYNTAX, ErrorSeverity.MODERATE),

    # Ошибки переменных и типов (33-38)
    33: ErrorInfo(33, "Использована необъявленная переменная!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    34: ErrorInfo(34, "Несоответствие типов данных!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL,
                  example="int x = \"text\";"),
    35: ErrorInfo(35, "Несоответствие типов данных!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL,
                  example="boolean flag = 123;"),
    36: ErrorInfo(36, "Неверный формат строки!", ErrorCategory.LEXICAL, ErrorSeverity.CRITICAL,
                  example="String s = aaa;"),
    37: ErrorInfo(37, "Несоответствие типов данных!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL,
                  example="String s = 123;"),
    38: ErrorInfo(38, "Отсутствует точка с запятой!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки выражений (39-43)
    39: ErrorInfo(39, "Обнаружено деление на ноль!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    40: ErrorInfo(40, "Несовместимые типы в выражении!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL,
                  example="int x = 10 + true;"),
    41: ErrorInfo(41, "Несовместимые типы в выражении!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL,
                  example="int y = 5 - \"str\";"),
    42: ErrorInfo(42, "Пропущен операнд в выражении!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    43: ErrorInfo(43, "Неверный синтаксис выражения!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки ввода-вывода (44-52)
    44: ErrorInfo(44, "Несоответствие типов при чтении данных!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL),
    45: ErrorInfo(45, "Неверный синтаксис команды вывода!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    46: ErrorInfo(46, "Неверный синтаксис команды вывода!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    47: ErrorInfo(47, "Отсутствуют круглые скобки при вызове метода!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    48: ErrorInfo(48, "Неверный формат строки!", ErrorCategory.LEXICAL, ErrorSeverity.CRITICAL),
    49: ErrorInfo(49, "Неверный формат строки!", ErrorCategory.LEXICAL, ErrorSeverity.CRITICAL),
    50: ErrorInfo(50, "Ресурс Scanner не закрыт!", ErrorCategory.SEMANTIC, ErrorSeverity.MINOR),

    # Ошибки методов (51-56)
    51: ErrorInfo(51, "Несоответствие количества аргументов метода!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    52: ErrorInfo(52, "Несоответствие количества аргументов метода!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    53: ErrorInfo(53, "Вызов несуществующего метода!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    54: ErrorInfo(54, "Неоднозначность вызова метода!", ErrorCategory.SEMANTIC, ErrorSeverity.MODERATE),
    55: ErrorInfo(55, "Отсутствует оператор return!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    56: ErrorInfo(56, "Неверный возврат значения из void-метода!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),

    # Ошибки массивов (57-62)
    57: ErrorInfo(57, "Несоответствие типа элемента массива!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL),
    58: ErrorInfo(58, "Выход за границы массива!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    59: ErrorInfo(59, "Отрицательный индекс массива!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    60: ErrorInfo(60, "Неверное объявление массива!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    61: ErrorInfo(61, "Неверная инициализация массива!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    62: ErrorInfo(62, "Неверный синтаксис доступа к элементу массива!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки ООП (63-68)
    63: ErrorInfo(63, "Вызов нестатического метода из статического контекста!", ErrorCategory.SCOPE, ErrorSeverity.CRITICAL),
    64: ErrorInfo(64, "Нельзя изменить final-переменную!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    65: ErrorInfo(65, "Нет доступа к private-методу!", ErrorCategory.SCOPE, ErrorSeverity.CRITICAL),
    66: ErrorInfo(66, "Множественное наследование классов запрещено!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    67: ErrorInfo(67, "Не реализован метод интерфейса!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    68: ErrorInfo(68, "Неверное использование extends для интерфейса!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки импорта (69-71)
    69: ErrorInfo(69, "Импорт несуществующего класса/пакета!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    70: ErrorInfo(70, "Отсутствует точка с запятой после импорта!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    71: ErrorInfo(71, "Неверный синтаксис инструкции импорта!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки метода main (72-77)
    72: ErrorInfo(72, "Отсутствует модификатор static в методе main!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    73: ErrorInfo(73, "Неверный возвращаемый тип метода main!", ErrorCategory.SEMANTIC, ErrorSeverity.CRITICAL),
    74: ErrorInfo(74, "Неверный тип аргумента метода main!", ErrorCategory.TYPE, ErrorSeverity.CRITICAL),
    75: ErrorInfo(75, "Неверное объявление аргумента метода main!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    76: ErrorInfo(76, "Перед списком параметров отсутствует открывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),
    77: ErrorInfo(77, "После списка параметров отсутствует закрывающая скобка!", ErrorCategory.SYNTAX, ErrorSeverity.CRITICAL),

    # Ошибки комментариев (78-80)
    78: ErrorInfo(78, "Незакрытый многострочный комментарий!", ErrorCategory.LEXICAL, ErrorSeverity.CRITICAL),
    79: ErrorInfo(79, "Недопустимые вложенные многострочные комментарии!", ErrorCategory.LEXICAL, ErrorSeverity.MODERATE),
    80: ErrorInfo(80, "Неверный порядок символов комментария!", ErrorCategory.LEXICAL, ErrorSeverity.CRITICAL),
}


# ============================================================================
# Валидатор Java кода
# ============================================================================

class JavaCodeValidator:
    """Валидатор Java кода для обнаружения ошибок"""

    def __init__(self):
        self.errors: List[Tuple[int, int, ErrorInfo]] = []

    def validate(self, code: str) -> List[Tuple[int, int, ErrorInfo]]:
        """Выполнить полную валидацию кода"""
        self.errors = []
        lines = code.split('\n')

        for line_num, line in enumerate(lines, 1):
            self._check_line(line, line_num)

        return self.errors

    def _check_line(self, line: str, line_num: int):
        """Проверить одну строку кода"""
        stripped = line.strip()

        if not stripped or stripped.startswith('//'):
            return

        self._check_if_statement(line, line_num)
        self._check_for_loop(line, line_num)
        self._check_while_loop(line, line_num)
        self._check_semicolon(line, line_num)
        self._check_variable_declaration(line, line_num)
        self._check_print_statement(line, line_num)

    def _check_if_statement(self, line: str, line_num: int):
        if 'if' in line and not line.strip().startswith('//'):
            if 'if ()' in line:
                self._add_error(line_num, 7)

    def _check_for_loop(self, line: str, line_num: int):
        if 'for' in line and not line.strip().startswith('//'):
            if 'for (;;)' in line:
                self._add_error(line_num, 12)
                self._add_error(line_num, 13)
                self._add_error(line_num, 14)

    def _check_while_loop(self, line: str, line_num: int):
        if 'while' in line and not line.strip().startswith('//'):
            if 'while ()' in line:
                self._add_error(line_num, 20)

    def _check_semicolon(self, line: str, line_num: int):
        stripped = line.strip()
        if stripped and not any(x in line for x in ['{', '}', 'if', 'for', 'while', 'class']):
            if not stripped.endswith(';') and not stripped.endswith('{') and not stripped.endswith('}'):
                self._add_error(line_num, 38)

    def _check_variable_declaration(self, line: str, line_num: int):
        if re.search(r'int\s+\w+\s*=\s*"[^"]+"', line):
            self._add_error(line_num, 34)
        if re.search(r'boolean\s+\w+\s*=\s*\d+', line):
            self._add_error(line_num, 35)

    def _check_print_statement(self, line: str, line_num: int):
        if 'System.out.println' in line:
            if 'Systemout.println' in line or 'System.outprintln' in line:
                self._add_error(line_num, 45)

    def _add_error(self, line_num: int, error_code: int):
        if error_code in ERROR_MESSAGES:
            self.errors.append((line_num, 0, ERROR_MESSAGES[error_code]))


# ============================================================================
# Репортер ошибок
# ============================================================================

class ErrorReporter:
    """Класс для формирования отчета об ошибках"""

    def __init__(self):
        self.errors: List[Tuple[int, int, ErrorInfo]] = []
        self.warnings: List[Tuple[int, int, ErrorInfo]] = []

    def add_error(self, line: int, column: int, error_info: ErrorInfo):
        if error_info.severity == ErrorSeverity.MINOR:
            self.warnings.append((line, column, error_info))
        else:
            self.errors.append((line, column, error_info))

    def format_message(self, line: int, column: int, error_info: ErrorInfo) -> str:
        severity_str = {
            ErrorSeverity.CRITICAL: "КРИТИЧЕСКАЯ",
            ErrorSeverity.MODERATE: "СРЕДНЯЯ",
            ErrorSeverity.MINOR: "МЕЛКАЯ",
        }.get(error_info.severity, "ОШИБКА")

        location = f"строка {line}"
        return f"[{severity_str}] {location}: {error_info.message}"

    def get_report(self) -> str:
        report_lines = []

        if self.errors:
            report_lines.append("\n" + "=" * 60)
            report_lines.append("ОБНАРУЖЕНЫ ОШИБКИ:")
            report_lines.append("=" * 60)
            for line, col, error in self.errors:
                report_lines.append(self.format_message(line, col, error))

        if self.warnings:
            report_lines.append("\n" + "=" * 60)
            report_lines.append("ПРЕДУПРЕЖДЕНИЯ:")
            report_lines.append("=" * 60)
            for line, col, warning in self.warnings:
                report_lines.append(self.format_message(line, col, warning))

        if not self.errors and not self.warnings:
            return "✓ Ошибок не обнаружено"

        return "\n".join(report_lines)

    def has_critical_errors(self) -> bool:
        return any(err.severity == ErrorSeverity.CRITICAL for _, _, err in self.errors)


def get_error_message(code: int) -> str:
    """Получить сообщение об ошибке по коду"""
    if code in ERROR_MESSAGES:
        return ERROR_MESSAGES[code].message
    return f"Неизвестная ошибка (код: {code})"