"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3

Analizador Semántico: recorre el AST de ast_nodes.py con métodos visit_<Clase>,
mantiene una Tabla de Símbolos con ámbitos anidados y verifica tipos,
declaraciones, llamadas y returns.
"""

from typing import Dict, List, NamedTuple, Optional, Tuple

from ast_nodes import (
    Assign,
    BinOp,
    Block,
    Call,
    ExprStmt,
    For,
    FunctionDecl,
    Identifier,
    If,
    Literal,
    Node,
    Param,
    Program,
    Return,
    UnaryOp,
    VarDecl,
    While,
)

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================


class Symbol(NamedTuple):
    """Entrada de la Tabla de Símbolos."""

    name: str
    category: str                   # 'variable', 'parametro' o 'funcion'
    type: str                       # tipo de la variable o tipo de retorno de la función
    scope: str                      # nombre del ámbito donde se declaró
    line: int
    params: Tuple[str, ...] = ()    # solo funciones: tipos de los parámetros
    variadic: bool = False          # solo funciones predefinidas como imprimir(...)

    def type_label(self) -> str:
        if self.category == "funcion":
            return f"{self.type}({', '.join(self.params)})"
        return self.type


class SemanticError(NamedTuple):
    message: str
    line: int
    column: int


class SymbolTable:
    """Pila de ámbitos. Cada ámbito es un diccionario nombre -> Symbol."""

    def __init__(self):
        self.scopes: List[Tuple[str, Dict[str, Symbol]]] = [("global", {})]
        self.all_symbols: List[Symbol] = []     # historial para imprimir la tabla

    @property
    def current_scope(self) -> str:
        return self.scopes[-1][0]

    def open_scope(self, name: str):
        self.scopes.append((name, {}))

    def close_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    def declare(self, symbol: Symbol) -> Optional[Symbol]:
        """Declara en el ámbito actual. Si ya existía ahí, retorna el anterior."""
        _, current_map = self.scopes[-1]
        if symbol.name in current_map:
            return current_map[symbol.name]

        current_map[symbol.name] = symbol
        if symbol.scope != "-":
            self.all_symbols.append(symbol)
        return None

    def lookup(self, name: str) -> Optional[Symbol]:
        """Busca desde el ámbito actual hacia el global."""
        for _, scope_map in reversed(self.scopes):
            if name in scope_map:
                return scope_map[name]
        return None


# ==============================================================================
# 2. REGLAS DE TIPOS
# ==============================================================================

ERROR = "error"      # tipo de una expresión que ya generó un error (evita cascadas)
NUMERIC = ("int", "float")
RELATIONAL_OPS = {"==", "!=", "<", ">", "<=", ">="}
ARITHMETIC_OPS = {"+", "-", "*", "/"}


def assignable(target: str, value: str) -> bool:
    """Indica si un valor de tipo `value` puede asignarse o pasarse a `target`."""
    if target == ERROR or value == ERROR:
        return True
    if target == "void" or value == "void":
        return False
    if target == value:
        return True
    if target == "float" and value == "int":
        return True
    return False


def binary_result(op: str, left: str, right: str) -> str:
    """Calcula el tipo resultante de una operación binaria o devuelve ERROR."""
    if left == ERROR or right == ERROR:
        return ERROR

    if op in RELATIONAL_OPS:
        if left == "string" or right == "string":
            if left == right and op in ("==", "!="):
                return "int"
            return ERROR
        if left in NUMERIC and right in NUMERIC:
            return "int"
        return ERROR

    if op in ARITHMETIC_OPS:
        if op == "+" and left == "string" and right == "string":
            return "string"
        if left in NUMERIC and right in NUMERIC:
            if "float" in (left, right):
                return "float"
            return "int"
        return ERROR

    return ERROR


def unary_result(op: str, operand: str) -> str:
    """Calcula el tipo resultante de una operación unaria o devuelve ERROR."""
    if operand == ERROR:
        return ERROR
    if op == "-" and operand in NUMERIC:
        return operand
    return ERROR


# ==============================================================================
# 3. ANALIZADOR SEMÁNTICO
# ==============================================================================


class SemanticAnalyzer:
    """
    Recorre el AST de ast_nodes.py con un método visit_<Clase> por cada tipo
    de nodo. Los métodos de sentencias no retornan nada; los de expresiones
    retornan el tipo calculado: 'int', 'float', 'string', 'void' o ERROR.
    """

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None
        self._block_counter = 0
        # Función predefinida: imprimir(...) acepta cualquier cosa y es void.
        self.table.declare(Symbol("imprimir", "funcion", "void", "-", 0, variadic=True))

    def error(self, message: str, node: Node):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: Node) -> Tuple[SymbolTable, List[SemanticError]]:
        self.visit(ast)
        return self.table, self.errors

    def visit(self, node: Optional[Node]):
        if node is None:
            return None
        method_name = f"visit_{type(node).__name__}"
        method = getattr(self, method_name, None)
        if method is None:
            raise NotImplementedError(f"TODO: {method_name}")
        return method(node)

    def _next_block_scope(self, prefix: str = "bloque") -> str:
        self._block_counter += 1
        base = self.current_function.name if self.current_function else self.table.current_scope
        return f"{base}:{prefix}_{self._block_counter}"

    # ---------- Programa y declaraciones ----------

    def visit_Program(self, node: Program):
        for item in node.body:
            self.visit(item)

    def visit_FunctionDecl(self, node: FunctionDecl):
        param_types = tuple(p.param_type for p in node.params)
        func_symbol = Symbol(
            name=node.name,
            category="funcion",
            type=node.return_type,
            scope=self.table.current_scope,
            line=node.line,
            params=param_types,
        )
        existing = self.table.declare(func_symbol)
        if existing is not None:
            self.error(
                f"Redeclaración de la función '{node.name}' (ya declarada en línea {existing.line})",
                node,
            )

        prev_function = self.current_function
        self.current_function = func_symbol
        self.table.open_scope(node.name)

        for param in node.params:
            self.visit(param)

        for stmt in node.body.stmts:
            self.visit(stmt)

        self.table.close_scope()
        self.current_function = prev_function

    def visit_Param(self, node: Param):
        if node.param_type == "void":
            self.error(f"El parámetro '{node.name}' no puede ser de tipo 'void'", node)
        sym = Symbol(
            name=node.name,
            category="parametro",
            type=node.param_type,
            scope=self.table.current_scope,
            line=node.line,
        )
        if self.table.declare(sym) is not None:
            self.error(f"Parámetro duplicado '{node.name}'", node)

    def visit_VarDecl(self, node: VarDecl):
        if node.var_type == "void":
            self.error(f"No se puede declarar la variable '{node.name}' de tipo 'void'", node)

        sym = Symbol(
            name=node.name,
            category="variable",
            type=node.var_type,
            scope=self.table.current_scope,
            line=node.line,
        )
        existing = self.table.declare(sym)
        if existing is not None:
            self.error(
                f"Redeclaración de la variable '{node.name}' en el ámbito '{self.table.current_scope}'",
                node,
            )

        if node.init is not None:
            init_type = self.visit(node.init)
            if init_type == "void":
                self.error(
                    f"No se puede inicializar '{node.name}' con una expresión de tipo 'void'",
                    node.init,
                )
            elif not assignable(node.var_type, init_type):
                self.error(
                    f"No se puede asignar un valor de tipo '{init_type}' a '{node.name}' de tipo '{node.var_type}'",
                    node.init,
                )

    # ---------- Sentencias y bloques ----------

    def visit_Block(self, node: Block):
        self.table.open_scope(self._next_block_scope("bloque"))
        for stmt in node.stmts:
            self.visit(stmt)
        self.table.close_scope()

    def check_condition(self, cond: Optional[Node], keyword: str):
        if cond is None:
            return
        t = self.visit(cond)
        if t is not None and t not in NUMERIC and t != ERROR:
            self.error(
                f"La condición del '{keyword}' debe ser numérica, se encontró '{t}'",
                cond,
            )

    def visit_If(self, node: If):
        self.check_condition(node.cond, "if")
        self.visit(node.then)
        if node.otherwise is not None:
            self.visit(node.otherwise)

    def visit_While(self, node: While):
        self.check_condition(node.cond, "while")
        self.visit(node.body)

    def visit_For(self, node: For):
        self.table.open_scope(self._next_block_scope("for"))
        if isinstance(node.init, list):
            for decl in node.init:
                self.visit(decl)
        elif node.init is not None:
            self.visit(node.init)

        self.check_condition(node.cond, "for")

        if node.step is not None:
            self.visit(node.step)

        self.visit(node.body)
        self.table.close_scope()

    def visit_Return(self, node: Return):
        if self.current_function is None:
            self.error("Sentencia 'return' fuera de una función", node)
            if node.value is not None:
                self.visit(node.value)
            return

        expected = self.current_function.type
        if node.value is None:
            if expected != "void":
                self.error(
                    f"La función '{self.current_function.name}' de tipo '{expected}' debe retornar un valor",
                    node,
                )
            return

        actual = self.visit(node.value)
        if expected == "void":
            if actual != ERROR:
                self.error(
                    f"La función '{self.current_function.name}' es 'void' y no debe retornar un valor",
                    node.value,
                )
        elif not assignable(expected, actual):
            self.error(
                f"Tipo de retorno incompatible en '{self.current_function.name}': se esperaba '{expected}' y se encontró '{actual}'",
                node.value,
            )

    def visit_ExprStmt(self, node: ExprStmt):
        self.visit(node.expr)

    # ---------- Expresiones ----------

    def visit_Literal(self, node: Literal) -> str:
        mapping = {"INT": "int", "FLOAT": "float", "STRING": "string"}
        return mapping.get(node.kind, ERROR)

    def visit_Identifier(self, node: Identifier) -> str:
        sym = self.table.lookup(node.name)
        if sym is None:
            self.error(f"Identificador '{node.name}' no declarado", node)
            return ERROR
        if sym.category == "funcion":
            self.error(f"'{node.name}' es una función y no puede usarse como variable", node)
            return ERROR
        return sym.type

    def visit_Assign(self, node: Assign) -> str:
        rhs_type = self.visit(node.value)
        sym = self.table.lookup(node.name)

        if sym is None:
            self.error(f"Variable '{node.name}' no declarada antes de asignarle valor", node)
            return ERROR
        if sym.category == "funcion":
            self.error(f"No se puede asignar un valor a la función '{node.name}'", node)
            return ERROR
        if rhs_type == "void":
            self.error(f"No se puede asignar una expresión de tipo 'void' a '{node.name}'", node.value)
            return ERROR
        if not assignable(sym.type, rhs_type):
            self.error(
                f"No se puede asignar '{rhs_type}' a '{node.name}' de tipo '{sym.type}'",
                node.value,
            )
            return ERROR
        return sym.type

    def visit_BinOp(self, node: BinOp) -> str:
        left_type = self.visit(node.left)
        right_type = self.visit(node.right)

        if left_type == "void" or right_type == "void":
            self.error(f"No se puede usar una expresión 'void' con el operador '{node.op}'", node)
            return ERROR

        result = binary_result(node.op, left_type, right_type)
        if result == ERROR and left_type != ERROR and right_type != ERROR:
            self.error(
                f"Operador '{node.op}' no válido entre tipos '{left_type}' y '{right_type}'",
                node,
            )
        return result

    def visit_UnaryOp(self, node: UnaryOp) -> str:
        operand_type = self.visit(node.operand)
        if operand_type == "void":
            self.error(f"No se puede aplicar el operador unario '{node.op}' a una expresión 'void'", node)
            return ERROR

        result = unary_result(node.op, operand_type)
        if result == ERROR and operand_type != ERROR:
            self.error(
                f"Operador unario '{node.op}' no válido para el tipo '{operand_type}'",
                node,
            )
        return result

    def visit_Call(self, node: Call) -> str:
        arg_types: List[str] = []
        for arg in node.args:
            arg_t = self.visit(arg)
            if arg_t == "void":
                self.error(f"El argumento de '{node.name}' no puede ser de tipo 'void'", arg)
            arg_types.append(arg_t)

        sym = self.table.lookup(node.name)
        if sym is None:
            self.error(f"Función '{node.name}' no declarada", node)
            return ERROR
        if sym.category != "funcion":
            self.error(f"'{node.name}' no es una función", node)
            return ERROR

        if not sym.variadic:
            expected_params = sym.params
            if len(arg_types) != len(expected_params):
                self.error(
                    f"La función '{node.name}' espera {len(expected_params)} argumento(s), pero recibió {len(arg_types)}",
                    node,
                )
            else:
                for idx, (exp_t, act_t, arg_n) in enumerate(
                    zip(expected_params, arg_types, node.args), start=1
                ):
                    if not assignable(exp_t, act_t):
                        self.error(
                            f"Argumento {idx} de '{node.name}': se esperaba '{exp_t}' y se recibió '{act_t}'",
                            arg_n,
                        )

        return sym.type


def format_table(table: SymbolTable) -> str:
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])