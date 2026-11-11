from dataclasses import dataclass, fields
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

def dump(node, indent=0):
    """Devuelve el árbol como texto, un nodo por línea, con sangría."""
    pad = '  ' * indent
    if isinstance(node, list):
        return ''.join(dump(n, indent) for n in node)
    if not isinstance(node, Node):
        return f"{pad}{node!r}\n"

    # Campos simples (texto, números): van en la misma línea del nodo
    simples = [f"{f.name}={getattr(node, f.name)!r}" for f in fields(node)
               if f.name not in ('line', 'column')
               and not isinstance(getattr(node, f.name), (Node, list))
               and getattr(node, f.name) is not None]
    salida = f"{pad}{type(node).__name__}({', '.join(simples)})\n"

    # Campos que son nodos o listas: se imprimen debajo, más indentados
    for f in fields(node):
        valor = getattr(node, f.name)
        if isinstance(valor, (Node, list)) and valor != []:
            salida += f"{pad}  {f.name}:\n" + dump(valor, indent + 2)
    return salida