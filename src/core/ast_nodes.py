from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class ASTNode:
    """Базовый узел AST"""
    type: str
    data: Dict[str, Any] = field(default_factory=dict)


# Константы для типов узлов
COMPILATION_UNIT = "COMPILATION_UNIT"
PACKAGE = "PACKAGE"
IMPORT = "IMPORT"
CLASS = "CLASS"
INTERFACE = "INTERFACE"
METHOD = "METHOD"
FIELD = "FIELD"
CONSTRUCTOR = "CONSTRUCTOR"
PARAMETER = "PARAMETER"
BLOCK = "BLOCK"
STATEMENT = "STATEMENT"
EXPRESSION = "EXPRESSION"


# Фабричные функции для создания узлов
def create_package(name: str) -> ASTNode:
    return ASTNode(type=PACKAGE, data={"name": name})


def create_import(name: str, is_static=False, is_wildcard=False) -> ASTNode:
    return ASTNode(type=IMPORT, data={
        "name": name,
        "is_static": is_static,
        "is_wildcard": is_wildcard
    })


def create_class(name: str, modifiers=None, extends=None, implements=None) -> ASTNode:
    return ASTNode(type=CLASS, data={
        "name": name,
        "modifiers": modifiers or [],
        "extends": extends,
        "implements": implements or [],
        "members": []
    })


def create_interface(name: str, modifiers=None, extends=None) -> ASTNode:
    return ASTNode(type=INTERFACE, data={
        "name": name,
        "modifiers": modifiers or [],
        "extends": extends or [],
        "methods": []
    })


def create_method(name: str, return_type: str, parameters=None, modifiers=None, throws=None) -> ASTNode:
    return ASTNode(type=METHOD, data={
        "name": name,
        "return_type": return_type,
        "parameters": parameters or [],
        "modifiers": modifiers or [],
        "throws": throws or [],
        "body": None
    })


def create_constructor(name: str, parameters=None, modifiers=None, throws=None) -> ASTNode:
    return ASTNode(type=CONSTRUCTOR, data={
        "name": name,
        "parameters": parameters or [],
        "modifiers": modifiers or [],
        "throws": throws or [],
        "body": None
    })


def create_field(name: str, field_type: str, modifiers=None, initializer=None) -> ASTNode:
    return ASTNode(type=FIELD, data={
        "name": name,
        "type": field_type,
        "modifiers": modifiers or [],
        "initializer": initializer
    })


def create_parameter(name: str, param_type: str, modifiers=None) -> ASTNode:
    return ASTNode(type=PARAMETER, data={
        "name": name,
        "type": param_type,
        "modifiers": modifiers or []
    })


def create_block() -> ASTNode:
    return ASTNode(type=BLOCK, data={"statements": []})


def create_compilation_unit() -> ASTNode:
    return ASTNode(type=COMPILATION_UNIT, data={
        "package": None,
        "imports": [],
        "types": []
    })


class ASTVisitor:
    """Посетитель для обхода AST"""

    def visit(self, node: ASTNode):
        method_name = f'visit_{node.type.lower()}'
        if hasattr(self, method_name):
            return getattr(self, method_name)(node)
        return node

    def visit_compilation_unit(self, node: ASTNode):
        if node.data.get("package"):
            self.visit(node.data["package"])
        for imp in node.data.get("imports", []):
            self.visit(imp)
        for type_decl in node.data.get("types", []):
            self.visit(type_decl)
        return node

    def visit_package(self, node: ASTNode):
        return node

    def visit_import(self, node: ASTNode):
        return node

    def visit_class(self, node: ASTNode):
        for member in node.data.get("members", []):
            self.visit(member)
        return node

    def visit_interface(self, node: ASTNode):
        for method in node.data.get("methods", []):
            self.visit(method)
        return node

    def visit_method(self, node: ASTNode):
        if node.data.get("body"):
            self.visit(node.data["body"])
        return node

    def visit_constructor(self, node: ASTNode):
        if node.data.get("body"):
            self.visit(node.data["body"])
        return node

    def visit_field(self, node: ASTNode):
        return node

    def visit_parameter(self, node: ASTNode):
        return node

    def visit_block(self, node: ASTNode):
        for stmt in node.data.get("statements", []):
            self.visit(stmt)
        return node