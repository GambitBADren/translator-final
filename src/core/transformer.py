"""
Трансформатор Java AST в C# AST
"""

from typing import Optional
from .ast_nodes import *


class JavaToCSharpTransformer(ASTVisitor):
    """Трансформатор Java → C#"""

    def __init__(self):
        self.type_map = {
            # Примитивные типы и их объектные обертки
            'boolean': 'bool',
            'Boolean': 'bool?',
            'Integer': 'int?',
            'int': 'int',
            'long': 'long',
            'Long': 'long?',
            'float': 'float',
            'Float': 'float?',
            'double': 'double',
            'Double': 'double?',
            'char': 'char',
            'Character': 'char?',
            'byte': 'byte',
            'Byte': 'byte?',
            'short': 'short',
            'Short': 'short?',

            # Ссылочные типы
            'String': 'string',
            'Object': 'object',
            'Void': 'void',
            'void': 'void',
        }

        self.collection_map = {
            'List': 'System.Collections.Generic.List',
            'ArrayList': 'System.Collections.Generic.List',
            'LinkedList': 'System.Collections.Generic.LinkedList',
            'HashMap': 'System.Collections.Generic.Dictionary',
            'HashSet': 'System.Collections.Generic.HashSet',
            'TreeMap': 'System.Collections.Generic.SortedDictionary',
            'Map': 'System.Collections.Generic.Dictionary',
            'Set': 'System.Collections.Generic.HashSet',
            'Collection': 'System.Collections.Generic.ICollection',
            'Iterable': 'System.Collections.Generic.IEnumerable',
            'Iterator': 'System.Collections.Generic.IEnumerator',
        }

        self.modifier_map = {
            'final': 'readonly',
            'extends': ':',  # Для наследования
        }

        self.keyword_map = {
            'public': 'public',
            'private': 'private',
            'protected': 'protected',
            'static': 'static',
            'abstract': 'abstract',
            'sealed': 'sealed',  # Аналог final для классов в C#
            'volatile': 'volatile',
            'transient': '',  # В C# нет точного аналога
            'native': '',  # В C# нет native методов
            'synchronized': 'lock',  # Контекстно-зависимая замена
        }

    def transform(self, java_ast: ASTNode) -> ASTNode:
        """Трансформация Java AST в C# AST"""
        if java_ast is None:
            return create_compilation_unit()
        return self.visit(java_ast)

    def visit_compilation_unit(self, node: ASTNode) -> ASTNode:
        """Трансформация единицы компиляции"""
        csharp_unit = create_compilation_unit()

        # В C# нет прямого аналога package, используем namespace
        if node.data.get("package"):
            package_name = node.data["package"].data.get("name", "") if hasattr(node.data["package"], "data") else str(node.data["package"])
            csharp_unit.data["namespace"] = package_name

        # Преобразуем imports в using
        imports = []
        for imp in node.data.get("imports", []):
            if hasattr(imp, "data"):
                csharp_import = self._convert_import(imp)
                if csharp_import:
                    imports.append(csharp_import)

        # Добавляем стандартные using для C#
        imports.extend(self._get_default_csharp_imports())

        # Удаляем дубликаты
        unique_imports = []
        seen = set()
        for imp in imports:
            imp_key = imp.data.get("name", "") if hasattr(imp, "data") else str(imp)
            if imp_key not in seen:
                seen.add(imp_key)
                unique_imports.append(imp)

        csharp_unit.data["imports"] = unique_imports

        # Преобразуем типы
        types = []
        for type_decl in node.data.get("types", []):
            if hasattr(type_decl, "type"):
                if type_decl.type == CLASS:
                    types.append(self.visit_class(type_decl))
                elif type_decl.type == INTERFACE:
                    types.append(self.visit_interface(type_decl))
                elif type_decl.type == ENUM:
                    types.append(self.visit_enum(type_decl))

        csharp_unit.data["types"] = types

        return csharp_unit

    def visit_class(self, node: ASTNode) -> ASTNode:
        """Трансформация класса"""
        # Преобразуем модификаторы
        modifiers = []
        for mod in node.data.get("modifiers", []):
            converted = self._convert_modifier(mod)
            if converted:  # Добавляем только непустые модификаторы
                modifiers.append(converted)

        # Преобразуем extends/implements
        extends = node.data.get("extends")
        if extends:
            extends = self._convert_type(extends)

        implements = []
        for impl in node.data.get("implements", []):
            converted_impl = self._convert_type(impl)
            if converted_impl:
                implements.append(converted_impl)

        # Создаем C# класс
        csharp_class = create_class(
            name=node.data.get("name", "UnknownClass"),
            modifiers=modifiers,
            extends=extends,
            implements=implements
        )

        # Преобразуем члены класса
        members = []
        for member in node.data.get("members", []):
            if hasattr(member, "type"):
                if member.type == METHOD:
                    members.append(self.visit_method(member))
                elif member.type == FIELD:
                    members.append(self.visit_field(member))
                elif member.type == CONSTRUCTOR:
                    members.append(self.visit_constructor(member))

        csharp_class.data["members"] = members

        return csharp_class

    def visit_interface(self, node: ASTNode) -> ASTNode:
        """Трансформация интерфейса"""
        modifiers = []
        for mod in node.data.get("modifiers", []):
            converted = self._convert_modifier(mod)
            if converted:
                modifiers.append(converted)

        extends = []
        for ext in node.data.get("extends", []):
            converted_ext = self._convert_type(ext)
            if converted_ext:
                extends.append(converted_ext)

        csharp_interface = create_interface(
            name=node.data.get("name", "UnknownInterface"),
            modifiers=modifiers,
            extends=extends
        )

        # Преобразуем методы интерфейса (в C# интерфейсы могут содержать только методы и свойства)
        members = []
        for member in node.data.get("members", []):
            if hasattr(member, "type"):
                if member.type == METHOD:
                    members.append(self.visit_method(member))
                elif member.type == FIELD:
                    # В C# интерфейсах не может быть полей, только свойства
                    field = self.visit_field(member)
                    # Преобразуем поле в свойство, если это константа
                    if 'const' in member.data.get("modifiers", []) or 'final' in member.data.get("modifiers", []):
                        property_node = self._convert_field_to_property(field)
                        members.append(property_node)
                    else:
                        # Игнорируем обычные поля в интерфейсах
                        pass

        csharp_interface.data["members"] = members

        return csharp_interface

    def visit_enum(self, node: ASTNode) -> ASTNode:
        """Трансформация enum"""
        # В C# enum отличается от Java enum
        csharp_enum = create_enum(
            name=node.data.get("name", "UnknownEnum"),
            modifiers=node.data.get("modifiers", []),
            values=node.data.get("values", [])
        )
        return csharp_enum

    def visit_method(self, node: ASTNode) -> ASTNode:
        """Трансформация метода"""
        # Преобразуем модификаторы
        modifiers = []
        for mod in node.data.get("modifiers", []):
            converted = self._convert_modifier(mod)
            if converted:
                modifiers.append(converted)

        # Преобразуем тип возвращаемого значения
        return_type = self._convert_type(node.data.get("return_type", "void"))

        # Преобразуем параметры
        parameters = []
        for param in node.data.get("parameters", []):
            if hasattr(param, "data"):
                parameters.append(self.visit_parameter(param))

        # Преобразуем имя метода (в C# принято PascalCase)
        method_name = node.data.get("name", "")
        if method_name and method_name[0].islower():
            method_name = method_name[0].upper() + method_name[1:]

        # В C# нет throws, поэтому игнорируем
        csharp_method = create_method(
            name=method_name,
            return_type=return_type,
            parameters=parameters,
            modifiers=modifiers,
            throws=[]
        )

        # Копируем тело если есть
        if node.data.get("body"):
            csharp_method.data["body"] = node.data["body"]

        return csharp_method

    def visit_constructor(self, node: ASTNode) -> ASTNode:
        """Трансформация конструктора"""
        modifiers = []
        for mod in node.data.get("modifiers", []):
            converted = self._convert_modifier(mod)
            if converted:
                modifiers.append(converted)

        parameters = []
        for param in node.data.get("parameters", []):
            if hasattr(param, "data"):
                parameters.append(self.visit_parameter(param))

        # В C# конструктор имеет имя класса
        class_name = node.data.get("name", "UnknownClass")

        csharp_constructor = create_constructor(
            name=class_name,
            parameters=parameters,
            modifiers=modifiers,
            throws=[]
        )

        if node.data.get("body"):
            csharp_constructor.data["body"] = node.data["body"]

        return csharp_constructor

    def visit_field(self, node: ASTNode) -> ASTNode:
        """Трансформация поля"""
        modifiers = []
        for mod in node.data.get("modifiers", []):
            converted = self._convert_modifier(mod)
            if converted:
                modifiers.append(converted)

        field_type = self._convert_type(node.data.get("type", ""))

        # Преобразуем имя поля (в C# принято camelCase или _camelCase)
        field_name = node.data.get("name", "")

        csharp_field = create_field(
            name=field_name,
            field_type=field_type,
            modifiers=modifiers,
            initializer=node.data.get("initializer")
        )

        return csharp_field

    def visit_parameter(self, node: ASTNode) -> ASTNode:
        """Трансформация параметра"""
        param_type = self._convert_type(node.data.get("type", ""))

        return create_parameter(
            name=node.data.get("name", ""),
            param_type=param_type,
            modifiers=node.data.get("modifiers", [])
        )

    def _convert_field_to_property(self, field_node: ASTNode) -> ASTNode:
        """Преобразование поля в свойство C#"""
        property_name = field_node.data.get("name", "")
        if property_name and property_name[0].islower():
            property_name = property_name[0].upper() + property_name[1:]

        property_node = create_property(
            name=property_name,
            property_type=field_node.data.get("field_type", ""),
            modifiers=field_node.data.get("modifiers", []),
            getter=True,
            setter=False,  # Для констант только getter
            initializer=field_node.data.get("initializer")
        )

        return property_node

    def _convert_type(self, java_type: str) -> str:
        """Преобразование типа Java в C#"""
        if not java_type:
            return java_type

        # Убираем возможные пробелы
        java_type = java_type.strip()

        # Простые типы
        if java_type in self.type_map:
            return self.type_map[java_type]

        # Дженерики
        if '<' in java_type:
            base_type = java_type[:java_type.find('<')].strip()
            generic_part = java_type[java_type.find('<'):]

            # Преобразуем базовый тип если нужно
            if base_type in self.collection_map:
                converted_base = self.collection_map[base_type]

                # Преобразуем generic параметры
                generic_part = self._convert_generic_parameters(generic_part)

                return f"{converted_base}{generic_part}"
            else:
                # Преобразуем generic параметры даже для неизвестных типов
                generic_part = self._convert_generic_parameters(generic_part)
                return f"{base_type}{generic_part}"

        # Массивы
        if java_type.endswith('[]'):
            element_type = java_type[:-2].strip()
            converted_element = self._convert_type(element_type)
            return f"{converted_element}[]"

        return java_type

    def _convert_generic_parameters(self, generic_part: str) -> str:
        """Преобразование generic параметров"""
        result = generic_part

        # Заменяем типы внутри <>
        replacements = {
            'Integer': 'int?',
            'String': 'string',
            'Boolean': 'bool?',
            'Long': 'long?',
            'Double': 'double?',
            'Float': 'float?',
            'Character': 'char?',
            'Byte': 'byte?',
            'Short': 'short?',
            'Object': 'object',
            'Void': 'void',
        }

        for old, new in replacements.items():
            result = result.replace(old, new)

        return result

    def _convert_modifier(self, java_modifier: str) -> str:
        """Преобразование модификатора"""
        return self.modifier_map.get(java_modifier, java_modifier)

    def _convert_import(self, java_import: ASTNode) -> Optional[ASTNode]:
        """Преобразование импорта"""
        if not hasattr(java_import, "data"):
            return None

        name = java_import.data.get("name", "")
        is_static = java_import.data.get("is_static", False)
        is_wildcard = java_import.data.get("is_wildcard", False)

        # В C# нет статических импортов в том же смысле, что в Java
        if is_static:
            return None  # Игнорируем статические импорты

        if name.startswith('java.'):
            # Преобразуем Java пакеты
            csharp_name = name \
                .replace('java.util.', 'System.Collections.Generic.') \
                .replace('java.io.', 'System.IO.') \
                .replace('java.lang.', 'System.') \
                .replace('java.math.', 'System.Numerics.') \
                .replace('java.net.', 'System.Net.') \
                .replace('java.text.', 'System.Globalization.') \
                .replace('java.time.', 'System.') \
                .replace('java.nio.', 'System.IO.')

            # Удаляем начальный System. если это java.lang
            if name.startswith('java.lang.') and csharp_name.startswith('System.'):
                csharp_name = csharp_name[7:]  # Убираем "System."

            if csharp_name and csharp_name != name:
                # В C# using для generic типов обычно без generic параметров
                if '<' in csharp_name:
                    csharp_name = csharp_name.split('<')[0]

                return create_import(
                    csharp_name.rstrip('.*') if is_wildcard else csharp_name,
                    False,  # В C# нет статических using в Java-стиле
                    is_wildcard
                )

        # Для не-Java импортов, возможно, это пользовательские классы
        return create_import(
            name.rstrip('.*') if is_wildcard else name,
            False,
            is_wildcard
        )

    def _get_default_csharp_imports(self) -> list:
        """Стандартные using для C#"""
        return [
            create_import("System"),
            create_import("System.Collections.Generic"),
            create_import("System.Linq"),
            create_import("System.Text"),
        ]


# Дополнительные функции, которых может не быть в ast_nodes
def create_enum(name: str, modifiers: list, values: list) -> ASTNode:
    """Создание AST узла для enum"""
    node = ASTNode()
    node.type = ENUM
    node.data = {
        "name": name,
        "modifiers": modifiers,
        "values": values
    }
    return node


def create_property(name: str, property_type: str, modifiers: list,
                   getter: bool, setter: bool, initializer: str = None) -> ASTNode:
    """Создание AST узла для свойства C#"""
    node = ASTNode()
    node.type = PROPERTY
    node.data = {
        "name": name,
        "type": property_type,
        "modifiers": modifiers,
        "getter": getter,
        "setter": setter,
        "initializer": initializer
    }
    return node


# Константы типов узлов (должны быть определены в ast_nodes)
CLASS = "CLASS"
INTERFACE = "INTERFACE"
ENUM = "ENUM"
METHOD = "METHOD"
FIELD = "FIELD"
CONSTRUCTOR = "CONSTRUCTOR"
PROPERTY = "PROPERTY"