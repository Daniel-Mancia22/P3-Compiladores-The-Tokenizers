"""
MÓDULO: sintactico.py
PROYECTO FINAL: COMPILADORES - FASE 2

Analizador sintáctico descendente recursivo.
"""
from typing import Callable, List, Optional, Tuple

from lexer import Token


# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================
class ASTNode:
    """Nodo del Árbol de Sintaxis Abstracta (AST)."""

    def __init__(self, kind: str, value: Optional[str] = None,
                 children: Optional[List['ASTNode']] = None,
                 line: int = 0, column: int = 0):
        self.kind = kind
        self.value = value
        self.children = children or []
        self.line = line
        self.column = column

    def pretty(self, prefix: str = "", is_last: bool = True, is_root: bool = True) -> str:
        """Devuelve el árbol como texto con sangría."""
        label = self.kind if self.value is None else f"{self.kind}: {self.value}"
        if is_root:
            lines, child_prefix = [label], ""
        else:
            lines = [prefix + ("└── " if is_last else "├── ") + label]
            child_prefix = prefix + ("    " if is_last else "│   ")
        for i, child in enumerate(self.children):
            lines.append(child.pretty(child_prefix, i == len(self.children) - 1, False))
        return "\n".join(lines)


class ParseError(Exception):
    """Error sintáctico y su posición."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column


# ==============================================================================
# 2. CONSTANTES DE LA GRAMÁTICA
# ==============================================================================
LITERALS = {'INT_LITERAL': 'Entero', 'FLOAT_LITERAL': 'Flotante', 'STRING_LITERAL': 'Cadena'}


# ==============================================================================
# 3. CLASE PRINCIPAL DEL ANALIZADOR SINTÁCTICO
# ==============================================================================
class Parser:
    """Recibe los tokens y construye el AST."""

    def __init__(self, tokens: List[Token]):
        # Token EOF para marcar el final.
        last = tokens[-1] if tokens else Token('EOF', '', 1, 1)
        eof = Token('EOF', '', last.line, last.column + len(last.value))
        self.tokens = list(tokens) + [eof]
        self.pos = 0
        self.errors: List[ParseError] = []

    # ---------------------------- Utilidades ----------------------------
    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, k: int = 1) -> Token:
        """Mira k tokens adelante sin consumirlos."""
        return self.tokens[min(self.pos + k, len(self.tokens) - 1)]

    def check(self, *values: str) -> bool:
        """¿El token actual es alguno de estos lexemas?"""
        tok = self.current
        return tok.type not in ('ID', 'EOF') and tok.type not in LITERALS and tok.value in values

    def at_end(self) -> bool:
        return self.current.type == 'EOF'

    def advance(self) -> Token:
        tok = self.current
        if not self.at_end():
            self.pos += 1
        return tok

    @staticmethod
    def describe(tok: Token) -> str:
        return "fin de archivo" if tok.type == 'EOF' else f"'{tok.value}'"

    def error(self, message: str, tok: Optional[Token] = None) -> ParseError:
        tok = tok or self.current
        return ParseError(message, tok.line, tok.column)

    def expect(self, value: str, context: str = "") -> Token:
        """Consume el lexema esperado o lanza un ParseError."""
        if self.check(value):
            return self.advance()
        detail = f" {context}" if context else ""
        msg = f"Se esperaba '{value}'{detail} pero se encontró {self.describe(self.current)}"
        # ';' y ')' se señalan justo después del token anterior.
        if value in (';', ')') and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            raise ParseError(msg, prev.line, prev.column + len(prev.value))
        raise self.error(msg)

    def expect_id(self, context: str = "") -> Token:
        if self.current.type == 'ID':
            return self.advance()
        detail = f" {context}" if context else ""
        raise self.error(f"Se esperaba un identificador{detail} "
                         f"pero se encontró {self.describe(self.current)}")

    # ------------------------------ Programa ------------------------------
    def parse(self) -> Tuple[ASTNode, List[ParseError]]:
        """programa -> sentencia*"""
        program = ASTNode('Programa', line=1, column=1)
        while not self.at_end():
            program.children.append(self.statement())
        return program, self.errors

    # ----------------------------- Sentencias -----------------------------
    def statement(self) -> ASTNode:
        """sentencia -> if | sentencia_expresion"""
        if self.check('if'):
            return self.if_statement()
        return self.expression_statement()

    def if_statement(self) -> ASTNode:
        """if -> 'if' '(' expresion ')' sentencia ('else' sentencia)?"""
        tok = self.advance()
        self.expect('(', "después de 'if'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'if'")
        children = [ASTNode('Condicion', children=[cond], line=cond.line, column=cond.column),
                    self.branch('Entonces')]
        if self.check('else'):  # se asocia al if más cercano
            self.advance()
            children.append(self.branch('SiNo'))
        return ASTNode('If', children=children, line=tok.line, column=tok.column)

    def branch(self, kind: str) -> ASTNode:
        """Envuelve la sentencia de una rama del if."""
        body = self.statement()
        return ASTNode(kind, children=[body], line=body.line, column=body.column)

    def expression_statement(self) -> ASTNode:
        """sentencia_expresion -> expresion ';'"""
        start = self.current
        expr = self.expression()
        self.expect(';', "al final de la sentencia")
        return ASTNode('SentenciaExpresion', children=[expr],
                       line=start.line, column=start.column)

    # ---------------------------- Expresiones ----------------------------
    # De menor a mayor precedencia.
    def expression(self) -> ASTNode:
        """expresion -> asignacion"""
        return self.assignment()

    def assignment(self) -> ASTNode:
        """asignacion -> ID '=' asignacion | igualdad"""
        if self.current.type == 'ID' and self.peek().value == '=':
            name = self.advance()
            self.advance()
            return ASTNode('Asignacion', name.value, [self.assignment()],
                           name.line, name.column)
        node = self.equality()
        if self.check('='):
            raise self.error("Se esperaba una variable a la izquierda de '=' "
                             "pero se encontró una expresión")
        return node

    def equality(self) -> ASTNode:
        """igualdad -> relacional (('==' | '!=') relacional)*"""
        return self.left_associative(self.relational, '==', '!=')

    def relational(self) -> ASTNode:
        """relacional -> aditiva (('<' | '>' | '<=' | '>=') aditiva)*"""
        return self.left_associative(self.additive, '<', '>', '<=', '>=')

    def additive(self) -> ASTNode:
        """aditiva -> multiplicativa (('+' | '-') multiplicativa)*"""
        return self.left_associative(self.multiplicative, '+', '-')

    def multiplicative(self) -> ASTNode:
        """multiplicativa -> unaria (('*' | '/') unaria)*"""
        return self.left_associative(self.unary, '*', '/')

    def left_associative(self, operand: Callable[[], ASTNode], *operators: str) -> ASTNode:
        """operando (operador operando)*, asociativo a la izquierda."""
        node = operand()
        while self.check(*operators):
            op = self.advance()
            node = ASTNode('OpBinaria', op.value, [node, operand()], op.line, op.column)
        return node

    def unary(self) -> ASTNode:
        """unaria -> '-' unaria | primaria"""
        if self.check('-'):
            op = self.advance()
            return ASTNode('OpUnaria', op.value, [self.unary()], op.line, op.column)
        return self.primary()

    def primary(self) -> ASTNode:
        """primaria -> literal | llamada | ID | '(' expresion ')'"""
        tok = self.current
        if tok.type in LITERALS:
            self.advance()
            return ASTNode(LITERALS[tok.type], tok.value, line=tok.line, column=tok.column)
        if tok.type == 'ID':
            if self.peek().value == '(':
                return self.call()
            self.advance()
            return ASTNode('Identificador', tok.value, line=tok.line, column=tok.column)
        if self.check('('):
            self.advance()
            expr = self.expression()
            self.expect(')', "al cerrar la expresión")
            return expr
        raise self.error(f"Se esperaba una expresión pero se encontró {self.describe(tok)}")

    def call(self) -> ASTNode:
        """llamada -> ID '(' (expresion (',' expresion)*)? ')'"""
        name = self.advance()
        self.advance()
        args = []
        if not self.check(')'):
            args.append(self.expression())
            while self.check(','):
                self.advance()
                args.append(self.expression())
        self.expect(')', "al cerrar la llamada")
        return ASTNode('Llamada', name.value, args, name.line, name.column)
