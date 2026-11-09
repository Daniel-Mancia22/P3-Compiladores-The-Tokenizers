from dataclasses import dataclass
from typing import Any, List, Optional

@dataclass
class Node:
    """Base de todos los nodos: guarda dónde apareció en el código."""
    line: int
    column: int


@dataclass
class Literal(Node):
    kind: str       # 'INT', 'FLOAT' o 'STRING'
    value: str      # el texto tal cual: '5', '3.14', '"hola"'


@dataclass
class Identifier(Node):
    name: str       # nombre de la variable


@dataclass
class UnaryOp(Node):
    op: str         # por ahora solo '-'
    operand: Node


@dataclass
class BinOp(Node):
    op: str         # '+', '-', '*', '/', '<', '==', etc.
    left: Node
    right: Node


@dataclass
class Assign(Node):
    name: str       # variable a la que se asigna
    value: Node     # expresión que se asigna


@dataclass
class Call(Node):
    name: str           # nombre de la función
    args: List[Node]    # lista de argumentos (cada uno es una expresión)

@dataclass
class VarDecl(Node):
    var_type: str            # 'int', 'float', ...
    name: str
    init: Optional[Node]     # None si no tiene valor inicial


@dataclass
class ExprStmt(Node):
    expr: Node


@dataclass
class Return(Node):
    value: Optional[Node]    # None en 'return;'


@dataclass
class Block(Node):
    stmts: List[Node]

@dataclass
class If(Node):
    cond: Node
    then: Node
    otherwise: Optional[Node]    # None si no hay else


@dataclass
class While(Node):
    cond: Node
    body: Node


@dataclass
class For(Node):
    init: Any                    # lista de VarDecl, una expresión o None
    cond: Optional[Node]
    step: Optional[Node]
    body: Node

@dataclass
class Param(Node):
    param_type: str
    name: str


@dataclass
class FunctionDecl(Node):
    return_type: str
    name: str
    params: List[Param]
    body: Node               # un Block


@dataclass
class Program(Node):
    body: List[Node]         # VarDecl y FunctionDecl globales