from lexer import Token
from ast_nodes import Literal, Identifier, BinOp


class ParseError(Exception):
    """Error sintáctico, con su posición."""
    def __init__(self, message, line, column):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column


class Parser:
    def __init__(self, tokens):
        # Copiamos la lista y le agregamos un token especial al final: EOF.
        # Así, si el código termina antes de lo esperado, nunca nos salimos de la lista.
        last = tokens[-1] if tokens else Token('', '', 1, 1)
        self.tokens = list(tokens) + [Token('EOF', '', last.line, last.column)]
        self.pos = 0          # índice del token actual
        self.errors = []      # aquí guardaremos los errores encontrados

    def peek(self):
        """Mira el token actual SIN consumirlo."""
        return self.tokens[self.pos]

    def advance(self):
        """Devuelve el token actual y avanza al siguiente."""
        tok = self.tokens[self.pos]
        if tok.type != 'EOF':      # en EOF nos quedamos, no avanzamos más
            self.pos += 1
        return tok

    def check(self, *types):
        """¿El token actual es de alguno de estos tipos? (no lo consume)"""
        return self.peek().type in types

    def match(self, *types):
        """Si el token actual es de esos tipos, lo consume y lo devuelve; si no, None."""
        if self.check(*types):
            return self.advance()
        return None

    def expect(self, ttype, descripcion):
        """Exige un token de ese tipo. Si no está, lanza un error."""
        if self.check(ttype):
            return self.advance()
        tok = self.peek()
        encontrado = 'fin de archivo' if tok.type == 'EOF' else f"'{tok.value}'"
        raise ParseError(f"Se esperaba {descripcion} pero se encontró {encontrado}",
                         tok.line, tok.column)
    def primary(self):
        tok = self.peek()
        if tok.type in ('INT_LITERAL', 'FLOAT_LITERAL', 'STRING_LITERAL'):
            self.advance()
            # 'INT_LITERAL' -> 'INT'
            return Literal(tok.line, tok.column, tok.type.split('_')[0], tok.value)
        if tok.type == 'ID':
            self.advance()
            return Identifier(tok.line, tok.column, tok.value)
        if tok.type == 'DELIM_LPAREN':
            self.advance()
            expr = self.additive()      # dentro del paréntesis, se empieza de nuevo
            self.expect('DELIM_RPAREN', "')' para cerrar la expresión")
            return expr
        # Ningún caso anterior: no hay una expresión aquí
        encontrado = 'fin de archivo' if tok.type == 'EOF' else f"'{tok.value}'"
        raise ParseError(f"Se esperaba una expresión pero se encontró {encontrado}",
                         tok.line, tok.column)

    def multiplicative(self):
        node = self.primary()
        while self.check('OP_ARIT') and self.peek().value in ('*', '/'):
            op = self.advance()
            node = BinOp(op.line, op.column, op.value, node, self.primary())
        return node

    def additive(self):
        node = self.multiplicative()
        while self.check('OP_ARIT') and self.peek().value in ('+', '-'):
            op = self.advance()
            node = BinOp(op.line, op.column, op.value, node, self.multiplicative())
        return node