"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3

Analizador Semántico: recorre el AST de la Fase 2 con un método visit_<Tipo>
por cada tipo de nodo, mantiene una Tabla de Símbolos con ámbitos anidados y
verifica tipos, declaraciones, llamadas y returns.
"""

from typing import Dict, List, NamedTuple, Optional, Tuple

from syntax_parser import ASTNode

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
    # Promoción numérica permitida: asignar int a float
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
    if op == "-":
        if operand in NUMERIC:
            return operand
        return ERROR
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
    """

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None   # para validar 'return'
        self._block_counter = 0
        # Función predefinida: imprimir(...) acepta cualquier cosa y es void.
        self.table.declare(Symbol("imprimir", "funcion", "void", "-", 0, variadic=True))

    def error(self, message: str, node: ASTNode):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: ASTNode) -> Tuple[SymbolTable, List[SemanticError]]:
        self.visit(ast)
        return self.table, self.errors

    def visit(self, node: ASTNode):
        if node is None:
            return None
        method = getattr(self, f"visit_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"TODO: visit_{node.kind}")
        return method(node)

    def visit_children(self, node: ASTNode):
        for child in getattr(node, "children", ()):
            self.visit(child)

    def _next_block_scope(self, prefix: str = "bloque") -> str:
        self._block_counter += 1
        base = self.current_function.name if self.current_function else self.table.current_scope
        return f"{base}:{prefix}_{self._block_counter}"

    @staticmethod
    def _extract_name(node: ASTNode) -> str:
        for attr in ("name", "value"):
            val = getattr(node, attr, None)
            if isinstance(val, str) and val:
                return val
        children = getattr(node, "children", ())
        for child in children:
            if getattr(child, "kind", None) == "Identificador":
                return SemanticAnalyzer._extract_name(child)
            val = getattr(child, "value", None) or getattr(child, "name", None)
            if isinstance(val, str) and val:
                return val
        return ""

    @staticmethod
    def _extract_op(node: ASTNode) -> str:
        for attr in ("op", "operator", "value"):
            val = getattr(node, attr, None)
            if isinstance(val, str) and val in (ARITHMETIC_OPS | RELATIONAL_OPS):
                return val
        children = getattr(node, "children", ())
        for child in children:
            val = getattr(child, "value", None) or getattr(child, "op", None)
            if isinstance(val, str) and val in (ARITHMETIC_OPS | RELATIONAL_OPS):
                return val
        return ""

    # ---------- Programa y declaraciones ----------

    def visit_Programa(self, node: ASTNode):
        self.visit_children(node)

    def visit_Funcion(self, node: ASTNode):
        """Registra la función antes del cuerpo, abre ámbito, carga parámetros y visita el bloque."""
        children = getattr(node, "children", ())
        func_name = self._extract_name(node)

        # Extraer tipo de retorno, lista de nodos Parametro y bloque/cuerpo
        return_type = getattr(node, "return_type", None) or getattr(node, "type", None)
        param_nodes: List[ASTNode] = []
        body_node: Optional[ASTNode] = None

        for child in children:
            kind = getattr(child, "kind", "")
            if kind in ("Tipo", "TipoRetorno") and not return_type:
                return_type = getattr(child, "value", None) or getattr(child, "name", None)
            elif kind == "Parametros":
                param_nodes = list(getattr(child, "children", ()))
            elif kind == "Parametro":
                param_nodes.append(child)
            elif kind == "Bloque":
                body_node = child

        if not return_type:
            return_type = "void"

        param_types: List[str] = []
        parsed_params: List[Tuple[str, str, ASTNode]] = []
        for p_node in param_nodes:
            p_type = getattr(p_node, "param_type", None) or getattr(p_node, "type", None)
            p_children = getattr(p_node, "children", ())
            if not p_type and p_children:
                p_type = getattr(p_children[0], "value", None) or getattr(p_children[0], "name", None)
            p_type = p_type or ERROR
            p_name = self._extract_name(p_node)
            param_types.append(p_type)
            parsed_params.append((p_type, p_name, p_node))

        func_symbol = Symbol(
            name=func_name,
            category="funcion",
            type=return_type,
            scope=self.table.current_scope,
            line=node.line,
            params=tuple(param_types),
        )
        existing = self.table.declare(func_symbol)
        if existing is not None:
            self.error(
                f"Redeclaración de la función '{func_name}' (ya declarada en línea {existing.line})",
                node,
            )

        prev_function = self.current_function
        self.current_function = func_symbol
        self.table.open_scope(func_name or f"funcion_L{node.line}")

        for p_type, p_name, p_node in parsed_params:
            if p_type == "void":
                self.error(f"El parámetro '{p_name}' no puede ser de tipo 'void'", p_node)
            param_sym = Symbol(
                name=p_name,
                category="parametro",
                type=p_type,
                scope=self.table.current_scope,
                line=p_node.line,
            )
            dup_param = self.table.declare(param_sym)
            if dup_param is not None:
                self.error(
                    f"Parámetro duplicado '{p_name}' en la función '{func_name}'",
                    p_node,
                )

        if body_node is not None:
            for stmt in getattr(body_node, "children", ()):
                self.visit(stmt)
        else:
            for child in children:
                if getattr(child, "kind", "") not in ("Parametros", "Parametro", "Tipo", "TipoRetorno"):
                    self.visit(child)

        self.table.close_scope()
        self.current_function = prev_function

    def visit_Parametros(self, node: ASTNode):
        self.visit_children(node)

    def visit_Parametro(self, node: ASTNode):
        p_type = getattr(node, "param_type", None) or getattr(node, "type", None)
        p_children = getattr(node, "children", ())
        if not p_type and p_children:
            p_type = getattr(p_children[0], "value", None) or getattr(p_children[0], "name", None)
        p_type = p_type or ERROR
        p_name = self._extract_name(node)

        if p_type == "void":
            self.error(f"El parámetro '{p_name}' no puede ser de tipo 'void'", node)

        sym = Symbol(
            name=p_name,
            category="parametro",
            type=p_type,
            scope=self.table.current_scope,
            line=node.line,
        )
        if self.table.declare(sym) is not None:
            self.error(f"Parámetro duplicado '{p_name}'", node)

    def visit_Declaracion(self, node: ASTNode):
        """Declara una o más variables (ej. 'int a = 1, b;')."""
        var_type = getattr(node, "var_type", None) or getattr(node, "type", None)
        children = getattr(node, "children", ())

        if not var_type and children:
            first = children[0]
            if getattr(first, "kind", "") in ("Tipo", "TipoDato"):
                var_type = getattr(first, "value", None) or getattr(first, "name", None)
                children = children[1:]

        var_type = var_type or ERROR
        if var_type == "void":
            self.error("No se puede declarar una variable de tipo 'void'", node)

        for child in children:
            if getattr(child, "kind", "") == "Variable":
                self._declare_variable_node(child, var_type)
            else:
                self.visit(child)

    def _declare_variable_node(self, var_node: ASTNode, var_type: str):
        name = self._extract_name(var_node)
        init_expr: Optional[ASTNode] = getattr(var_node, "init", None)

        if init_expr is None:
            for child in getattr(var_node, "children", ()):
                if getattr(child, "kind", "") != "Identificador":
                    init_expr = child
                    break

        sym = Symbol(
            name=name,
            category="variable",
            type=var_type,
            scope=self.table.current_scope,
            line=var_node.line,
        )
        existing = self.table.declare(sym)
        if existing is not None:
            self.error(
                f"Redeclaración de la variable '{name}' en el ámbito '{self.table.current_scope}'",
                var_node,
            )

        if init_expr is not None:
            init_type = self.visit(init_expr)
            if init_type == "void":
                self.error(
                    f"No se puede inicializar '{name}' con una expresión de tipo 'void'",
                    init_expr,
                )
            elif not assignable(var_type, init_type):
                self.error(
                    f"No se puede asignar un valor de tipo '{init_type}' a la variable '{name}' de tipo '{var_type}'",
                    init_expr,
                )

    def visit_Variable(self, node: ASTNode):
        var_type = getattr(node, "var_type", None) or getattr(node, "type", None) or ERROR
        self._declare_variable_node(node, var_type)

    # ---------- Sentencias y bloques ----------

    def visit_Bloque(self, node: ASTNode):
        self.table.open_scope(self._next_block_scope("bloque"))
        self.visit_children(node)
        self.table.close_scope()

    def check_condition(self, cond: ASTNode, keyword: str):
        """Verifica que la condición de if/while/for sea numérica."""
        children = getattr(cond, "children", ())
        expr = children[0] if children else cond
        t = self.visit(expr)
        if t not in NUMERIC and t != ERROR:
            self.error(
                f"La condición del '{keyword}' debe ser numérica, se encontró '{t}'",
                expr,
            )

    def visit_If(self, node: ASTNode):
        """If -> [Condicion, Entonces, SiNo?]"""
        children = getattr(node, "children", ())
        if children:
            self.check_condition(children[0], "if")
        for branch in children[1:]:
            b_children = getattr(branch, "children", ())
            self.visit(b_children[0] if b_children else branch)

    def visit_While(self, node: ASTNode):
        """While -> [Condicion, Cuerpo]"""
        children = getattr(node, "children", ())
        if len(children) >= 1:
            self.check_condition(children[0], "while")
        if len(children) >= 2:
            c_children = getattr(children[1], "children", ())
            self.visit(c_children[0] if c_children else children[1])

    def visit_For(self, node: ASTNode):
        """For -> abre ámbito propio para inicialización y cuerpo."""
        self.table.open_scope(self._next_block_scope("for"))
        children = getattr(node, "children", ())

        # Soporta estructura posicional [Init, Cond, Step, Body] o atributos directos
        init_node = getattr(node, "init", children[0] if len(children) > 0 else None)
        cond_node = getattr(node, "cond", children[1] if len(children) > 1 else None)
        step_node = getattr(node, "step", children[2] if len(children) > 2 else None)
        body_node = getattr(node, "body", children[3] if len(children) > 3 else None)

        if init_node is not None:
            i_children = getattr(init_node, "children", ())
            if getattr(init_node, "kind", "") == "Init" and i_children:
                for item in i_children:
                    self.visit(item)
            elif getattr(init_node, "kind", "") != "SentenciaVacia":
                self.visit(init_node)

        if cond_node is not None:
            c_children = getattr(cond_node, "children", ())
            if getattr(cond_node, "kind", "") == "Cond" and c_children:
                self.check_condition(cond_node, "for")
            elif getattr(cond_node, "kind", "") != "SentenciaVacia":
                t = self.visit(cond_node)
                if t is not None and t not in NUMERIC and t != ERROR:
                    self.error(
                        f"La condición del 'for' debe ser numérica, se encontró '{t}'",
                        cond_node,
                    )

        if step_node is not None:
            s_children = getattr(step_node, "children", ())
            if getattr(step_node, "kind", "") == "Step" and s_children:
                for item in s_children:
                    self.visit(item)
            elif getattr(step_node, "kind", "") != "SentenciaVacia":
                self.visit(step_node)

        if body_node is not None:
            b_children = getattr(body_node, "children", ())
            if getattr(body_node, "kind", "") == "Cuerpo" and b_children:
                self.visit(b_children[0])
            else:
                self.visit(body_node)

        self.table.close_scope()

    def visit_Return(self, node: ASTNode):
        children = getattr(node, "children", ())
        val_node = getattr(node, "value", children[0] if children else None)

        if self.current_function is None:
            self.error("Sentencia 'return' fuera de una función", node)
            if val_node is not None:
                self.visit(val_node)
            return

        expected = self.current_function.type
        if val_node is None:
            if expected != "void":
                self.error(
                    f"La función '{self.current_function.name}' de tipo '{expected}' debe retornar un valor",
                    node,
                )
            return

        actual = self.visit(val_node)
        if expected == "void":
            if actual != ERROR:
                self.error(
                    f"La función '{self.current_function.name}' es 'void' y no debe retornar un valor",
                    val_node,
                )
        elif not assignable(expected, actual):
            self.error(
                f"Tipo de retorno incompatible en '{self.current_function.name}': se esperaba '{expected}' y se encontró '{actual}'",
                val_node,
            )

    def visit_SentenciaExpresion(self, node: ASTNode):
        children = getattr(node, "children", ())
        expr = getattr(node, "expr", children[0] if children else None)
        if expr is not None:
            self.visit(expr)

    def visit_SentenciaVacia(self, node: ASTNode):
        return None

    # ---------- Expresiones ----------

    def visit_Entero(self, node: ASTNode) -> str:
        return "int"

    def visit_Flotante(self, node: ASTNode) -> str:
        return "float"

    def visit_Cadena(self, node: ASTNode) -> str:
        return "string"

    def visit_Identificador(self, node: ASTNode) -> str:
        name = self._extract_name(node)
        sym = self.table.lookup(name)
        if sym is None:
            self.error(f"Identificador '{name}' no declarado", node)
            return ERROR
        if sym.category == "funcion":
            self.error(f"'{name}' es una función y no puede usarse como variable", node)
            return ERROR
        return sym.type

    def visit_Asignacion(self, node: ASTNode) -> str:
        name = self._extract_name(node)
        children = getattr(node, "children", ())
        rhs = getattr(node, "value", None)

        if rhs is None:
            for child in children:
                if getattr(child, "kind", "") != "Identificador":
                    rhs = child
                    break

        sym = self.table.lookup(name)
        rhs_type = self.visit(rhs) if rhs is not None else ERROR

        if sym is None:
            self.error(f"Variable '{name}' no declarada antes de asignarle valor", node)
            return ERROR

        if sym.category == "funcion":
            self.error(f"No se puede asignar un valor a la función '{name}'", node)
            return ERROR

        if rhs_type == "void":
            self.error(f"No se puede asignar una expresión de tipo 'void' a '{name}'", rhs or node)
            return ERROR

        if not assignable(sym.type, rhs_type):
            self.error(
                f"No se puede asignar '{rhs_type}' a '{name}' de tipo '{sym.type}'",
                rhs or node,
            )
            return ERROR

        return sym.type

    def visit_OpBinaria(self, node: ASTNode) -> str:
        op = self._extract_op(node)
        children = getattr(node, "children", ())
        left_node = getattr(node, "left", children[0] if len(children) >= 1 else None)
        right_node = getattr(node, "right", children[1] if len(children) >= 2 else None)

        left_type = self.visit(left_node) if left_node is not None else ERROR
        right_type = self.visit(right_node) if right_node is not None else ERROR

        if left_type == "void" or right_type == "void":
            self.error(f"No se puede usar una expresión 'void' con el operador '{op}'", node)
            return ERROR

        result = binary_result(op, left_type, right_type)
        if result == ERROR and left_type != ERROR and right_type != ERROR:
            self.error(
                f"Operador '{op}' no válido entre tipos '{left_type}' y '{right_type}'",
                node,
            )
        return result

    def visit_OpUnaria(self, node: ASTNode) -> str:
        op = self._extract_op(node) or "-"
        children = getattr(node, "children", ())
        operand_node = getattr(node, "operand", children[0] if children else None)
        operand_type = self.visit(operand_node) if operand_node is not None else ERROR

        if operand_type == "void":
            self.error(f"No se puede aplicar el operador unario '{op}' a una expresión 'void'", node)
            return ERROR

        result = unary_result(op, operand_type)
        if result == ERROR and operand_type != ERROR:
            self.error(
                f"Operador unario '{op}' no válido para el tipo '{operand_type}'",
                node,
            )
        return result

    def visit_Llamada(self, node: ASTNode) -> str:
        func_name = self._extract_name(node)
        children = getattr(node, "children", ())
        arg_nodes = list(getattr(node, "args", ()))

        if not arg_nodes:
            for child in children:
                kind = getattr(child, "kind", "")
                if kind == "Argumentos":
                    arg_nodes.extend(getattr(child, "children", ()))
                elif kind != "Identificador":
                    arg_nodes.append(child)

        arg_types: List[str] = []
        for arg in arg_nodes:
            arg_t = self.visit(arg)
            if arg_t == "void":
                self.error(f"El argumento de '{func_name}' no puede ser de tipo 'void'", arg)
            arg_types.append(arg_t)

        sym = self.table.lookup(func_name)
        if sym is None:
            self.error(f"Función '{func_name}' no declarada", node)
            return ERROR

        if sym.category != "funcion":
            self.error(f"'{func_name}' no es una función", node)
            return ERROR

        if not sym.variadic:
            expected_params = sym.params
            if len(arg_types) != len(expected_params):
                self.error(
                    f"La función '{func_name}' espera {len(expected_params)} argumento(s), pero recibió {len(arg_types)}",
                    node,
                )
            else:
                for idx, (exp_t, act_t, arg_n) in enumerate(
                    zip(expected_params, arg_types, arg_nodes), start=1
                ):
                    if not assignable(exp_t, act_t):
                        self.error(
                            f"Argumento {idx} de '{func_name}': se esperaba '{exp_t}' y se recibió '{act_t}'",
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