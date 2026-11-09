from dataclasses import dataclass
from typing import List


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