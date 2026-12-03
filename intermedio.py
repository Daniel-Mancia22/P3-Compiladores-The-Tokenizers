"""
MÓDULO: intermedio.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE A)

Generador de Código Intermedio: recorre el AST decorado por la Fase 3 (cada
expresión tiene el atributo .type) y produce Código de Tres Direcciones,
representado internamente como una lista de Cuádruplos (op, arg1, arg2, result).
"""

from typing import Dict, List, NamedTuple, Optional

from sintactico import ASTNode

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Quad(NamedTuple):
    """Cuádruplo: una instrucción de código de tres direcciones."""
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    result: Optional[str] = None

    def __str__(self) -> str:
        op, a1, a2, r = self
        if op == '=':
            return f"{r} = {a1}"
        if op in BINARY_OPS:
            return f"{r} = {a1} {op} {a2}"
        if op == 'neg':
            return f"{r} = -{a1}"
        if op == 'itof':
            return f"{r} = (float) {a1}"
        if op == 'label':
            return f"{r}:"
        if op == 'goto':
            return f"goto {r}"
        if op == 'if_false':
            return f"if_false {a1} goto {r}"
        if op == 'param':
            return f"param {a1}"
        if op == 'call':
            return f"{r} = call {a1}, {a2}" if r else f"call {a1}, {a2}"
        if op == 'return':
            return f"return {a1}" if a1 is not None else "return"
        if op == 'func':
            return f"func {a1}({a2 or ''}):"
        return op                                   # end_func, halt


BINARY_OPS = {'+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!='}
ARITHMETIC_OPS = {'+', '-', '*', '/'}
DEFAULTS = {'int': '0', 'float': '0.0', 'string': '""'}
LITERALS = ('Entero', 'Flotante', 'Cadena')

# ==============================================================================
# 2. GENERADOR
# ==============================================================================

class IntermediateCodeGenerator:

    def __init__(self):
        self.code: List[Quad] = []
        self.temp_count = 0
        self.label_count = 0
        self.scopes: List[Dict[str, str]] = [{}]       # nombre fuente -> nombre en el código
        self.rename_count: Dict[str, int] = {}
        self.global_names = set()
        self.functions: Dict[str, ASTNode] = {}
        self.current_return_type: Optional[str] = None
        # Tipo de cada variable y temporal, por función ('' = código global).
        # La generación de MIPS lo necesita para elegir instrucciones de enteros o de float.
        self.current_function = ''
        self.types: Dict[str, Dict[str, str]] = {'': {}}
        self.return_types: Dict[str, str] = {}

    # ---------- utilidades ----------
    def emit(self, op, arg1=None, arg2=None, result=None):
        self.code.append(Quad(op, arg1, arg2, result))

    def new_temp(self, type_: str) -> str:
        self.temp_count += 1
        name = f"t{self.temp_count}"
        self.types[self.current_function][name] = type_
        return name

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def declare(self, name: str, type_: str) -> str:
        """Da a cada variable un nombre único cuando oculta a otra (limite -> limite.1)."""
        visible = any(name in s for s in self.scopes) or \
            (len(self.scopes) > 1 and name in self.global_names)
        looks_temp = name[0] == 't' and name[1:].isdigit()   # 't1' chocaría con un temporal
        reused = self.types[self.current_function].get(name, type_) != type_   # otro tipo
        if visible or looks_temp or reused:
            self.rename_count[name] = self.rename_count.get(name, 0) + 1
            ir_name = f"{name}.{self.rename_count[name]}"
        else:
            ir_name = name
        self.scopes[-1][name] = ir_name
        self.types[self.current_function][ir_name] = type_
        return ir_name

    def resolve(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    def convert(self, operand: str, from_type: str, to_type: str) -> str:
        """Inserta la conversión implícita int -> float que validó la Fase 3."""
        if from_type == 'int' and to_type == 'float':
            t = self.new_temp('float')
            self.emit('itof', operand, None, t)
            return t
        return operand

    # ---------- programa ----------
    def generate(self, ast: ASTNode) -> List[Quad]:
        """
        Estructura del código generado:
          1. Código global (variables globales y sentencias fuera de funciones)
          2. call main, 0  (si existe main)  y  halt
          3. Cada función: func nombre(params): ... end_func
        """
        functions = [n for n in ast.children if n.kind == 'Funcion']
        for n in ast.children:
            if n.kind == 'Declaracion':
                self.global_names.update(v.value for v in n.children)
        for f in functions:
            self.functions[f.value.split()[1]] = f

        for n in ast.children:
            if n.kind != 'Funcion':
                self.statement(n)
        if 'main' in self.functions:
            self.emit('call', 'main', '0')
        self.emit('halt')
        for f in functions:
            self.function(f)
        return self.code

    def function(self, node: ASTNode):
        return_type, name = node.value.split()
        params, body = node.children
        self.scopes.append({})
        self.current_function = name
        self.current_return_type = return_type
        self.return_types[name] = return_type
        self.types[name] = {}
        names = []
        for param in params.children:
            type_, param_name = param.value.split()
            names.append(self.declare(param_name, type_))
        self.emit('func', name, ', '.join(names))
        for child in body.children:
            self.statement(child)
        self.emit('end_func')
        self.scopes.pop()
        self.current_function = ''

    # ---------- sentencias ----------
    def statement(self, node: ASTNode):
        method = getattr(self, f"stmt_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"Falta el método stmt_{node.kind}")
        method(node)

    def stmt_Declaracion(self, node: ASTNode):
        for var in node.children:
            if var.children:        # el valor se calcula antes de declarar el nombre
                value = var.children[0]
                operand = self.convert(self.expr(value), value.type, node.value)
            else:
                operand = DEFAULTS[node.value]
            self.emit('=', operand, None, self.declare(var.value, node.value))

    def discard(self, node: ASTNode):
        """Expresión usada como sentencia: su resultado no se guarda."""
        if node.kind == 'Llamada':
            self.call(node, want_result=False)
        else:
            self.expr(node)

    def stmt_SentenciaExpresion(self, node: ASTNode):
        self.discard(node.children[0])

    def stmt_SentenciaVacia(self, node: ASTNode):
        pass

    def stmt_Bloque(self, node: ASTNode):
        self.scopes.append({})
        for child in node.children:
            self.statement(child)
        self.scopes.pop()

    def stmt_If(self, node: ASTNode):
        """If -> [Condicion, Entonces, SiNo?]"""
        cond = self.expr(node.children[0].children[0])
        false_label = self.new_label()
        self.emit('if_false', cond, None, false_label)
        self.statement(node.children[1].children[0])
        if len(node.children) == 2:                  # sin else
            self.emit('label', None, None, false_label)
            return
        end = self.new_label()
        self.emit('goto', None, None, end)
        self.emit('label', None, None, false_label)
        self.statement(node.children[2].children[0])
        self.emit('label', None, None, end)

    # ---------- EJEMPLO RESUELTO ----------
    def stmt_While(self, node: ASTNode):
        start, end = self.new_label(), self.new_label()
        self.emit('label', None, None, start)
        cond = self.expr(node.children[0].children[0])
        self.emit('if_false', cond, None, end)
        self.statement(node.children[1])
        self.emit('goto', None, None, start)
        self.emit('label', None, None, end)

    def stmt_For(self, node: ASTNode):
        """For -> [Inicio?, Condicion?, Paso?, cuerpo]"""
        parts = {part.kind: part.children[0] for part in node.children[:-1]}
        self.scopes.append({})
        init = parts.get('Inicio')
        if init:
            if init.kind == 'Declaracion':
                self.statement(init)
            else:
                self.discard(init)
        start, end = self.new_label(), self.new_label()
        self.emit('label', None, None, start)
        if 'Condicion' in parts:
            self.emit('if_false', self.expr(parts['Condicion']), None, end)
        self.statement(node.children[-1])
        if 'Paso' in parts:
            self.discard(parts['Paso'])
        self.emit('goto', None, None, start)
        self.emit('label', None, None, end)
        self.scopes.pop()

    def stmt_Return(self, node: ASTNode):
        if not node.children:
            self.emit('return')
            return
        value = node.children[0]
        operand = self.convert(self.expr(value), value.type, self.current_return_type)
        self.emit('return', operand)

    # ---------- expresiones: retornan el operando que tiene el resultado ----------
    def expr(self, node: ASTNode) -> str:
        if node.kind in LITERALS:
            return node.value
        if node.kind == 'Identificador':
            return self.resolve(node.value)
        if node.kind == 'Llamada':
            return self.call(node, want_result=True)
        return getattr(self, f"expr_{node.kind}")(node)

    def expr_Asignacion(self, node: ASTNode) -> str:
        value = node.children[0]
        operand = self.convert(self.expr(value), value.type, node.type)
        target = self.resolve(node.value)
        self.emit('=', operand, None, target)
        return target

    def expr_OpUnaria(self, node: ASTNode) -> str:
        operand = self.expr(node.children[0])
        temp = self.new_temp(node.type)
        self.emit('neg', operand, None, temp)
        return temp

    def expr_OpBinaria(self, node: ASTNode) -> str:
        left, right = node.children
        a, b = self.expr(left), self.expr(right)
        if 'float' in (left.type, right.type):       # operación mixta
            a = self.convert(a, left.type, 'float')
            b = self.convert(b, right.type, 'float')
        temp = self.new_temp(node.type)
        self.emit(node.value, a, b, temp)
        return temp

    def call(self, node: ASTNode, want_result: bool) -> Optional[str]:
        function = self.functions.get(node.value)    # None: es 'imprimir'
        operands = []
        for i, arg in enumerate(node.children):
            operand = self.expr(arg)
            if function:
                param_type = function.children[0].children[i].value.split()[0]
                operand = self.convert(operand, arg.type, param_type)
            operands.append(operand)
        for operand in operands:                     # los 'param' van todos juntos
            self.emit('param', operand)
        result = self.new_temp(node.type) if want_result else None
        self.emit('call', node.value, str(len(operands)), result)
        return result


def format_code(code: List[Quad]) -> str:
    """Código de tres direcciones numerado; el cuerpo de las funciones va con sangría."""
    lines, inside = [], False
    for i, q in enumerate(code):
        if q.op == 'func':
            inside = True
        indent = "" if q.op in ('func', 'end_func', 'label') or not inside else "    "
        lines.append(f"{i:>4}: {indent}{q}")
        if q.op == 'end_func':
            inside = False
    return "\n".join(lines)


def format_quads(code: List[Quad]) -> str:
    """Tabla de cuádruplos: # | op | arg1 | arg2 | resultado."""
    rows = [(str(i), q.op, q.arg1 or "", q.arg2 or "", q.result or "") for i, q in enumerate(code)]
    headers = ("#", "op", "arg1", "arg2", "resultado")
    widths = [max([len(h)] + [len(r[c]) for r in rows]) for c, h in enumerate(headers)]
    fmt = lambda r: " | ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip()
    return "\n".join([fmt(headers), "-+-".join("-" * w for w in widths)] + [fmt(r) for r in rows])
