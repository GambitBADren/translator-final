"""
Генератор C# кода из AST
"""

from .ast_nodes import *


class CSharpGenerator(ASTVisitor):
    """Генератор C# кода"""

    def __init__(self, indent_size: int = 4):
        self.indent_size = indent_size
        self.current_indent = 0
        self.lines = []

    def generate(self, ast: ASTNode) -> str:
        """Генерация C# кода из AST"""
        self.lines = []
        self.current_indent = 0
        self.visit(ast)
        return '\n'.join(self.lines)

    def visit_compilation_unit(self, node: ASTNode):
        # Using директивы
        imports = node.data.get("imports", [])
        if imports:
            for imp in imports:
                self._generate_import(imp)
            self._add_empty_line()

        # Namespace из package
        package = node.data.get("package")
        if package:
            namespace = package.data.get("name", "")
            self._add_line(f"namespace {namespace}")
            self._add_line("{")
            self._increase_indent()

        # Типы
        types = node.data.get("types", [])
        for i, type_decl in enumerate(types):
            self.visit(type_decl)
            if i < len(types) - 1:
                self._add_empty_line()

        # Закрываем namespace
        if package:
            self._decrease_indent()
            self._add_line("}")

    def visit_import(self, node: ASTNode):
        name = node.data.get("name", "")
        is_wildcard = node.data.get("is_wildcard", False)

        if is_wildcard:
            self._add_line(f"using {name}.*;")
        else:
            self._add_line(f"using {name};")

    def visit_class(self, node: ASTNode):
        # Модификаторы
        modifiers = ' '.join(node.data.get("modifiers", []))
        if modifiers:
            modifiers += ' '

        # Наследование
        inheritance = self._generate_inheritance(
            node.data.get("extends"),
            node.data.get("implements", [])
        )

        # Объявление класса
        class_name = node.data.get("name", "Unknown")
        self._add_line(f"{modifiers}class {class_name}{inheritance}")
        self._add_line("{")
        self._increase_indent()

        # Члены класса
        members = node.data.get("members", [])
        for i, member in enumerate(members):
            self.visit(member)
            if i < len(members) - 1:
                self._add_empty_line()

        self._decrease_indent()
        self._add_line("}")

    def visit_interface(self, node: ASTNode):
        modifiers = ' '.join(node.data.get("modifiers", []))
        if modifiers:
            modifiers += ' '

        inheritance = ""
        extends = node.data.get("extends", [])
        if extends:
            inheritance = f" : {', '.join(extends)}"

        interface_name = node.data.get("name", "Unknown")
        self._add_line(f"{modifiers}interface {interface_name}{inheritance}")
        self._add_line("{")
        self._increase_indent()

        methods = node.data.get("methods", [])
        for i, method in enumerate(methods):
            self.visit(method)
            if i < len(methods) - 1:
                self._add_empty_line()

        self._decrease_indent()
        self._add_line("}")

    def visit_method(self, node: ASTNode):
        modifiers = ' '.join(node.data.get("modifiers", []))
        if modifiers:
            modifiers += ' '

        method_name = node.data.get("name", "Unknown")
        return_type = node.data.get("return_type", "void")

        # Параметры
        parameters = []
        for param in node.data.get("parameters", []):
            parameters.append(self._generate_parameter(param))
        params_str = ', '.join(parameters)

        self._add_line(f"{modifiers}{return_type} {method_name}({params_str})")

        # Тело метода
        body = node.data.get("body")
        if body:
            self.visit(body)
        else:
            self._add_line("{")
            self._increase_indent()
            self._add_line("throw new System.NotImplementedException();")
            self._decrease_indent()
            self._add_line("}")

    def visit_constructor(self, node: ASTNode):
        modifiers = ' '.join(node.data.get("modifiers", []))
        if modifiers:
            modifiers += ' '

        class_name = node.data.get("name", "Unknown")

        # Параметры
        parameters = []
        for param in node.data.get("parameters", []):
            parameters.append(self._generate_parameter(param))
        params_str = ', '.join(parameters)

        self._add_line(f"{modifiers}{class_name}({params_str})")

        body = node.data.get("body")
        if body:
            self.visit(body)
        else:
            self._add_line("{")
            self._increase_indent()
            self._add_line("// TODO: Инициализация")
            self._decrease_indent()
            self._add_line("}")

    def visit_field(self, node: ASTNode):
        modifiers = ' '.join(node.data.get("modifiers", []))
        if modifiers:
            modifiers += ' '

        field_name = node.data.get("name", "Unknown")
        field_type = node.data.get("type", "object")
        initializer = node.data.get("initializer")

        line = f"{modifiers}{field_type} {field_name}"
        if initializer:
            line += f" = {initializer.data.get('value', '')}"
        line += ";"

        self._add_line(line)

    def _generate_import(self, node: ASTNode):
        """Генерация using директивы"""
        name = node.data.get("name", "")
        is_wildcard = node.data.get("is_wildcard", False)

        if is_wildcard:
            self._add_line(f"using {name}.*;")
        else:
            self._add_line(f"using {name};")

    def _generate_parameter(self, node: ASTNode) -> str:
        """Генерация параметра метода"""
        param_name = node.data.get("name", "")
        param_type = node.data.get("type", "object")
        modifiers = ' '.join(node.data.get("modifiers", []))

        if modifiers:
            return f"{modifiers} {param_type} {param_name}"
        return f"{param_type} {param_name}"

    def _generate_inheritance(self, extends: Optional[str], implements: list) -> str:
        """Генерация строки наследования"""
        inheritance = ""

        if extends:
            inheritance = f" : {extends}"
            if implements:
                inheritance += f", {', '.join(implements)}"
        elif implements:
            inheritance = f" : {', '.join(implements)}"

        return inheritance

    def _add_line(self, text: str):
        """Добавление строки с отступом"""
        indent = ' ' * (self.current_indent * self.indent_size)
        self.lines.append(f"{indent}{text}")

    def _add_empty_line(self):
        """Добавление пустой строки"""
        self.lines.append('')

    def _increase_indent(self):
        """Увеличение отступа"""
        self.current_indent += 1

    def _decrease_indent(self):
        """Уменьшение отступа"""
        self.current_indent -= 1