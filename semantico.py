"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3

Analizador Semántico: recorre el AST de la Fase 2 con un método visit_<Tipo>
por cada tipo de nodo, mantiene una Tabla de Símbolos con ámbitos anidados y
verifica tipos, declaraciones, llamadas y returns.
"""

from typing import Dict, List, NamedTuple, Optional, Tuple

from sintactico import ASTNode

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
        if self.category == 'funcion':
            return f"{self.type}({', '.join(self.params)})"
        return self.type


class SemanticError(NamedTuple):
    message: str
    line: int
    column: int


class SymbolTable:
    """Pila de ámbitos. Cada ámbito es un diccionario nombre -> Symbol."""

    def __init__(self):
        self.scopes: List[Tuple[str, Dict[str, Symbol]]] = [('global', {})]
        self.all_symbols: List[Symbol] = []     # historial para imprimir la tabla

    @property
    def current_scope(self) -> str:
        return self.scopes[-1][0]

    def open_scope(self, name: str):
        self.scopes.append((name, {}))

    def close_scope(self):
        self.scopes.pop()

    def declare(self, symbol: Symbol) -> Optional[Symbol]:
        """Declara en el ámbito actual. Si ya existía ahí, retorna el anterior."""
        symbols = self.scopes[-1][1]
        if symbol.name in symbols:
            return symbols[symbol.name]
        symbols[symbol.name] = symbol
        if symbol.scope != '-':                 # las predefinidas no se listan
            self.all_symbols.append(symbol)
        return None

    def lookup(self, name: str) -> Optional[Symbol]:
        """Busca desde el ámbito actual hacia el global."""
        for _, symbols in reversed(self.scopes):
            if name in symbols:
                return symbols[name]
        return None

# ==============================================================================
# 2. REGLAS DE TIPOS
# ==============================================================================

ERROR = 'error'      # tipo de una expresión que ya generó un error (evita cascadas)
NUMERIC = ('int', 'float')
ARITHMETIC = ('+', '-', '*', '/')
INT_MAX = 2147483647     # mayor int de 32 bits

REDECLARED = {
    'variable': "Variable '{}' ya declarada",
    'parametro': "Parámetro '{}' ya declarado",
    'funcion': "Función '{}' ya declarada",
}


def assignable(target: str, value: str) -> bool:
    """¿Se puede guardar un 'value' en un 'target'?"""
    return target == value or (target == 'float' and value == 'int')


def binary_result(op: str, left: str, right: str) -> str:
    """Tipo que resulta de 'left op right', o ERROR."""
    numbers = left in NUMERIC and right in NUMERIC
    strings = left == right == 'string'
    if op in ARITHMETIC:
        if numbers:
            return 'float' if 'float' in (left, right) else 'int'
        return 'string' if strings and op == '+' else ERROR
    if numbers or (strings and op in ('==', '!=')):     # comparaciones: 1 o 0
        return 'int'
    return ERROR


# ==============================================================================
# 3. ANALIZADOR SEMÁNTICO
# ==============================================================================

class SemanticAnalyzer:
    """
    Recorre el AST con un método visit_<Tipo> por cada tipo de nodo
    (visit_Funcion, visit_Declaracion, visit_Asignacion, visit_OpBinaria...).
    Los métodos de sentencias no retornan nada; los de expresiones retornan
    el tipo calculado: 'int', 'float', 'string', 'void' o ERROR.

    Tipos de nodo que produce el parser de la Fase 2:
      Programa, Funcion, Parametros, Parametro, Declaracion, Variable, Bloque,
      If, While, For, Return, SentenciaExpresion, SentenciaVacia, Asignacion,
      OpBinaria, OpUnaria, Llamada, Identificador, Entero, Flotante, Cadena.

    Si falta un método visit_..., el programa se detiene indicando cuál.
    """

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None   # para validar 'return'
        # Función predefinida: imprimir(...) acepta cualquier cosa y es void.
        self.table.declare(Symbol('imprimir', 'funcion', 'void', '-', 0, variadic=True))

    def error(self, message: str, node: ASTNode):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: ASTNode) -> Tuple[SymbolTable, List[SemanticError]]:
        try:
            self.visit(ast)
        except RecursionError:
            self.error("Se encontró una estructura demasiado anidada", ast)
        return self.table, self.errors

    def visit(self, node: ASTNode):
        method = getattr(self, f"visit_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"Falta el método visit_{node.kind}")
        result = method(node)
        if result is not None:      # solo las expresiones: se anota para la Fase 4
            node.type = result
        return result

    def visit_children(self, node: ASTNode):
        for child in node.children:
            self.visit(child)

    def visit_Programa(self, node: ASTNode):
        self.visit_children(node)

    def value(self, node: ASTNode) -> str:
        """Tipo de una expresión cuyo valor se usa; una llamada void no sirve."""
        type_ = self.visit(node)
        if type_ == 'void':
            self.error(f"La función '{node.value}' es de tipo 'void' y no puede "
                       "usarse en una expresión", node)
            return ERROR
        return type_

    # ---------- Declaraciones ----------
    def declare(self, symbol: Symbol, node: ASTNode):
        """Declara un símbolo y reporta si el nombre ya estaba en el ámbito."""
        previous = self.table.declare(symbol)
        if previous is None:
            return
        if previous.scope == '-':
            self.error(f"'{symbol.name}' es una función predefinida", node)
        else:
            message = REDECLARED[symbol.category].format(symbol.name)
            self.error(f"{message} en este ámbito (Línea {previous.line})", node)

    def declare_variable(self, category: str, type_: str, name: str, node: ASTNode):
        if type_ == 'void':
            self.error(f"'{name}' no puede ser de tipo 'void'", node)
        self.declare(Symbol(name, category, type_, self.table.current_scope, node.line), node)

    def visit_Declaracion(self, node: ASTNode):
        for var in node.children:
            if var.children:        # el valor se revisa antes de declarar: 'int a = a;' falla
                value = self.value(var.children[0])
                if node.value != 'void':    # 'void' ya se reporta al declarar
                    self.check_assignment(node.value, value, var.value, var)
            self.declare_variable('variable', node.value, var.value, var)

    def visit_Funcion(self, node: ASTNode):
        """Funcion -> [Parametros, Bloque]"""
        return_type, name = node.value.split()
        params, body = node.children
        types = tuple(p.value.split()[0] for p in params.children)
        function = Symbol(name, 'funcion', return_type, self.table.current_scope,
                          node.line, types)
        self.declare(function, node)            # antes del cuerpo: permite recursión
        self.table.open_scope(name)
        self.current_function = function
        for param in params.children:
            type_, param_name = param.value.split()
            self.declare_variable('parametro', type_, param_name, param)
        self.visit_children(body)               # parámetros y locales comparten ámbito
        self.current_function = None
        self.table.close_scope()

    # ---------- Sentencias ----------
    def visit_Bloque(self, node: ASTNode):
        self.table.open_scope(f"{self.table.current_scope} > bloque L{node.line}")
        self.visit_children(node)
        self.table.close_scope()

    def visit_For(self, node: ASTNode):
        """For -> [Inicio?, Condicion?, Paso?, cuerpo]"""
        self.table.open_scope(f"{self.table.current_scope} > for L{node.line}")
        for part in node.children[:-1]:
            if part.kind == 'Condicion':
                self.check_condition(part, 'for')
            else:
                self.visit(part.children[0])
        self.visit(node.children[-1])
        self.table.close_scope()

    def visit_While(self, node: ASTNode):
        """While -> [Condicion, cuerpo]"""
        self.check_condition(node.children[0], 'while')
        self.visit(node.children[1])

    def visit_SentenciaExpresion(self, node: ASTNode):
        self.visit_children(node)

    def visit_SentenciaVacia(self, node: ASTNode):
        pass

    def visit_Return(self, node: ASTNode):
        """Return -> [expresion?]"""
        value = self.value(node.children[0]) if node.children else None
        function = self.current_function
        if function is None:
            self.error("'return' fuera de una función", node)
        elif function.type == 'void':
            if value is not None:
                self.error(f"La función '{function.name}' es de tipo 'void' y no puede "
                           "retornar un valor", node)
        elif value is None:
            self.error(f"La función '{function.name}' debe retornar un valor de tipo "
                       f"'{function.type}'", node)
        elif value != ERROR and not assignable(function.type, value):
            self.error(f"La función '{function.name}' debe retornar '{function.type}', "
                       f"se encontró '{value}'", node)

    # ---------- Variables ----------
    def variable_type(self, name: str, node: ASTNode) -> str:
        """Tipo de la variable usada; ERROR si no se puede usar."""
        symbol = self.table.lookup(name)
        if symbol is None:
            self.error(f"Variable '{name}' no declarada", node)
        elif symbol.category == 'funcion':
            self.error(f"'{name}' es una función y no puede usarse como variable", node)
        elif symbol.type != 'void':
            return symbol.type
        return ERROR

    def visit_Identificador(self, node: ASTNode):
        return self.variable_type(node.value, node)

    def check_assignment(self, target: str, value: str, name: str, node: ASTNode) -> bool:
        if ERROR in (target, value):        # ya se reportó
            return False
        if not assignable(target, value):
            self.error(f"Tipos incompatibles: no se puede asignar '{value}' a "
                       f"'{name}' de tipo '{target}'", node)
            return False
        return True

    def visit_Asignacion(self, node: ASTNode):
        target = self.variable_type(node.value, node)
        value = self.value(node.children[0])
        return target if self.check_assignment(target, value, node.value, node) else ERROR

    # ---------- Operadores ----------
    def visit_OpBinaria(self, node: ASTNode):
        left, right = [self.value(child) for child in node.children]
        if ERROR in (left, right):
            return ERROR
        result = binary_result(node.value, left, right)
        if result == ERROR:
            self.error(f"Operador '{node.value}' no aplicable entre "
                       f"'{left}' y '{right}'", node)
        return result

    def visit_OpUnaria(self, node: ASTNode):
        operand = self.value(node.children[0])
        if operand in NUMERIC or operand == ERROR:
            return operand
        self.error(f"Operador '{node.value}' no aplicable a '{operand}'", node)
        return ERROR

    # ---------- Llamadas ----------
    def find_function(self, name: str, node: ASTNode) -> Optional[Symbol]:
        symbol = self.table.lookup(name)
        if symbol is None:
            self.error(f"Función '{name}' no declarada", node)
        elif symbol.category != 'funcion':
            self.error(f"'{name}' no es una función", node)
        else:
            return symbol
        return None

    def check_arguments(self, function: Symbol, args: List[str], node: ASTNode):
        if len(args) != len(function.params):
            self.error(f"La función '{function.name}' espera {len(function.params)} "
                       f"argumento(s) pero recibió {len(args)}", node)
            return
        for i, (param, arg) in enumerate(zip(function.params, args)):
            if param != 'void' and arg != ERROR and not assignable(param, arg):
                self.error(f"El argumento {i + 1} de '{function.name}' debe ser '{param}', "
                           f"se recibió '{arg}'", node.children[i])

    def visit_Llamada(self, node: ASTNode):
        function = self.find_function(node.value, node)
        args = [self.value(child) for child in node.children]
        if function is None:
            return ERROR
        if not function.variadic:           # imprimir acepta cualquier cantidad
            self.check_arguments(function, args, node)
        return function.type

    # ---------- Literales ----------
    def visit_Entero(self, node):
        digits = node.value.lstrip('0') or '0'
        # La longitud va primero: int() falla con miles de dígitos.
        if len(digits) > len(str(INT_MAX)) or int(digits) > INT_MAX:
            self.error(f"El número {node.value} está fuera del rango de 'int'", node)
            return ERROR
        return 'int'

    def visit_Flotante(self, node):
        return 'float'

    def visit_Cadena(self, node):
        return 'string'

    # ---------- EJEMPLO RESUELTO ----------
    def check_condition(self, cond: ASTNode, keyword: str):
        """Verifica que la condición de if/while/for sea numérica."""
        expr = cond.children[0]
        t = self.visit(expr)
        if t not in NUMERIC and t != ERROR:    # ERROR: ya se reportó, no repetir
            self.error(f"La condición del '{keyword}' debe ser numérica, se encontró '{t}'", expr)

    def visit_If(self, node: ASTNode):
        """If -> [Condicion, Entonces, SiNo?]"""
        self.check_condition(node.children[0], 'if')
        for branch in node.children[1:]:          # Entonces y SiNo
            self.visit(branch.children[0])


def format_table(table: SymbolTable) -> str:
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])
