from lexer import Token
from ast_nodes import (Literal, Identifier, BinOp, UnaryOp, Call, Assign,
                       VarDecl, ExprStmt, Return, Block, If, While, For,
                       Param, FunctionDecl, Program)

TYPE_TOKENS = ('PR_INT', 'PR_FLOAT', 'PR_STRING', 'PR_VOID')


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
        self.tokens = list(tokens) + [Token('EOF', '', last.line, last.column + len(last.value))]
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
            expr = self.expression()      # dentro del paréntesis, se empieza de nuevo
            self.expect('DELIM_RPAREN', "')' para cerrar la expresión")
            return expr
        # Ningún caso anterior: no hay una expresión aquí
        encontrado = 'fin de archivo' if tok.type == 'EOF' else f"'{tok.value}'"
        raise ParseError(f"Se esperaba una expresión pero se encontró {encontrado}",
                         tok.line, tok.column)

    def multiplicative(self):
        node = self.unary()
        while self.check('OP_ARIT') and self.peek().value in ('*', '/'):
            op = self.advance()
            node = BinOp(op.line, op.column, op.value, node, self.unary())
        return node

    def additive(self):
        node = self.multiplicative()
        while self.check('OP_ARIT') and self.peek().value in ('+', '-'):
            op = self.advance()
            node = BinOp(op.line, op.column, op.value, node, self.multiplicative())
        return node

    def call(self):
        node = self.primary()
        # Solo un identificador puede llamarse como función
        if isinstance(node, Identifier) and self.check('DELIM_LPAREN'):
            self.advance()                       # consume '('
            args = []
            if not self.check('DELIM_RPAREN'):   # ¿hay argumentos?
                args.append(self.expression())
                while self.match('DELIM_COMMA'):
                    args.append(self.expression())
            self.expect('DELIM_RPAREN', "')' al cerrar la llamada")
            return Call(node.line, node.column, node.name, args)
        return node

    def unary(self):
        if self.check('OP_ARIT') and self.peek().value == '-':
            op = self.advance()
            return UnaryOp(op.line, op.column, '-', self.unary())
        return self.call()

    def relational(self):
        node = self.additive()
        while self.check('OP_REL'):
            op = self.advance()
            node = BinOp(op.line, op.column, op.value, node, self.additive())
        return node

    def expression(self):
        left = self.relational()
        if self.check('OP_ASSIGN'):
            eq = self.advance()
            if not isinstance(left, Identifier):
                raise ParseError("El lado izquierdo de '=' debe ser una variable",
                                 eq.line, eq.column)
            return Assign(left.line, left.column, left.name, self.expression())
        return left

    def var_decl_rest(self, type_tok, name_tok):
        """Parsea lo que sigue a 'tipo nombre': [= expr] {, nombre [= expr]} ';'
        Devuelve una LISTA de VarDecl."""
        decls = []
        while True:
            init = self.expression() if self.match('OP_ASSIGN') else None
            decls.append(VarDecl(name_tok.line, name_tok.column,
                                 type_tok.value, name_tok.value, init))
            if not self.match('DELIM_COMMA'):
                break
            name_tok = self.expect('ID', "un identificador")
        self.expect('DELIM_SEMICOLON', "';' al final de la declaración")
        return decls

    def return_stmt(self):
        kw = self.advance()                      # consume 'return'
        value = None if self.check('DELIM_SEMICOLON') else self.expression()
        self.expect('DELIM_SEMICOLON', "';' después de 'return'")
        return Return(kw.line, kw.column, value)

    def single_statement(self):
        """Una sentencia que produce UN solo nodo."""
        tok = self.peek()
        if tok.type == 'PR_IF':
            return self.if_stmt()
        if tok.type == 'PR_WHILE':
            return self.while_stmt()
        if tok.type == 'PR_FOR':
            return self.for_stmt()
        if tok.type == 'PR_RETURN':
            return self.return_stmt()
        if tok.type == 'DELIM_LBRACE':
            return self.block()
        expr = self.expression()                 # sentencia de expresión
        self.expect('DELIM_SEMICOLON', "';' al final de la sentencia")
        return ExprStmt(tok.line, tok.column, expr)

    def statement(self):
        """Una sentencia dentro de un bloque. Devuelve una LISTA de nodos."""
        if self.check(*TYPE_TOKENS):
            type_tok = self.advance()
            name_tok = self.expect('ID', "un identificador")
            return self.var_decl_rest(type_tok, name_tok)
        return [self.single_statement()]

    def block(self):
        lbrace = self.expect('DELIM_LBRACE', "'{'")
        stmts = []
        while not self.check('DELIM_RBRACE', 'EOF'):
            start = self.pos
            try:
                stmts.extend(self.statement())
            except ParseError as err:
                self.errors.append(err)
                self.recover(start)
        self.expect('DELIM_RBRACE', "'}' para cerrar el bloque")
        return Block(lbrace.line, lbrace.column, stmts)

    def if_stmt(self):
        kw = self.advance()                                   # consume 'if'
        self.expect('DELIM_LPAREN', "'(' después de 'if'")
        cond = self.expression()
        self.expect('DELIM_RPAREN', "')' después de la condición")
        then = self.single_statement()
        otherwise = self.single_statement() if self.match('PR_ELSE') else None
        return If(kw.line, kw.column, cond, then, otherwise)

    def while_stmt(self):
        kw = self.advance()                                   # consume 'while'
        self.expect('DELIM_LPAREN', "'(' después de 'while'")
        cond = self.expression()
        self.expect('DELIM_RPAREN', "')' después de la condición")
        return While(kw.line, kw.column, cond, self.single_statement())

    def for_stmt(self):
        kw = self.advance()                                   # consume 'for'
        self.expect('DELIM_LPAREN', "'(' después de 'for'")

        # Parte 1: inicialización
        if self.check(*TYPE_TOKENS):                          # for (int i = 0; ...
            type_tok = self.advance()
            name_tok = self.expect('ID', "un identificador")
            init = self.var_decl_rest(type_tok, name_tok)     # ya consume el ';'
        else:                                                 # for (i = 0; ... o for (;
            init = None if self.check('DELIM_SEMICOLON') else self.expression()
            self.expect('DELIM_SEMICOLON', "';' después de la inicialización del for")

        # Parte 2: condición
        cond = None if self.check('DELIM_SEMICOLON') else self.expression()
        self.expect('DELIM_SEMICOLON', "';' después de la condición del for")

        # Parte 3: paso
        step = None if self.check('DELIM_RPAREN') else self.expression()
        self.expect('DELIM_RPAREN', "')' al final del for")

        return For(kw.line, kw.column, init, cond, step, self.single_statement())

    def parse(self):
        """Punto de entrada: devuelve (Program, lista_de_errores)."""
        body = []
        while not self.check('EOF'):
            start = self.pos
            try:
                body.extend(self.declaration())
            except ParseError as err:
                self.errors.append(err)
                self.recover(start)
        return Program(1, 1, body), self.errors

    def declaration(self):
        """Declaración global. Devuelve una LISTA (por 'int a, b;')."""
        if not self.check(*TYPE_TOKENS):
            tok = self.peek()
            raise ParseError(f"Se esperaba una declaración (tipo de dato) pero se encontró '{tok.value}'",
                             tok.line, tok.column)
        type_tok = self.advance()
        name_tok = self.expect('ID', "un identificador")
        if self.check('DELIM_LPAREN'):
            return [self.function_rest(type_tok, name_tok)]
        return self.var_decl_rest(type_tok, name_tok)

    def function_rest(self, type_tok, name_tok):
        self.expect('DELIM_LPAREN', "'('")
        params = []
        if not self.check('DELIM_RPAREN'):            # ¿hay parámetros?
            while True:
                if not self.check(*TYPE_TOKENS):
                    tok = self.peek()
                    raise ParseError(f"Se esperaba el tipo del parámetro pero se encontró '{tok.value}'",
                                     tok.line, tok.column)
                ptype = self.advance()
                pname = self.expect('ID', "el nombre del parámetro")
                params.append(Param(pname.line, pname.column, ptype.value, pname.value))
                if not self.match('DELIM_COMMA'):
                    break
        self.expect('DELIM_RPAREN', "')' después de los parámetros")
        body = self.block()
        return FunctionDecl(type_tok.line, type_tok.column, type_tok.value,
                            name_tok.value, params, body)

    def synchronize(self):
        """Descarta tokens hasta un punto seguro."""
        depth = 0
        while not self.check('EOF'):
            # Fuera de llaves, un inicio de sentencia o un '}' es punto seguro
            if depth == 0 and self.check(*TYPE_TOKENS, 'PR_IF', 'PR_WHILE',
                                         'PR_FOR', 'PR_RETURN', 'DELIM_RBRACE'):
                return
            tok = self.advance()
            if tok.type == 'DELIM_LBRACE':
                depth += 1                      # entramos a un bloque: lo saltamos entero
            elif tok.type == 'DELIM_RBRACE':
                depth -= 1
                if depth == 0:
                    return
            elif tok.type == 'DELIM_SEMICOLON' and depth == 0:
                return                          # terminó la sentencia

    def recover(self, start_pos):
        """Sincroniza y garantiza que el parser avance (evita bucles infinitos)."""
        self.synchronize()
        if self.pos == start_pos and not self.check('EOF'):
            self.advance()