"""
MÓDULO: lexer.py
PROYECTO FINAL: COMPILADORES - FASE 1

Analizador léxico (scanner) basado en expresiones regulares del módulo 're'.
"""
import re
from typing import List, NamedTuple, Tuple


# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================
class Token(NamedTuple):
    """Token detectado: tipo, lexema y posición (línea y columna desde 1)."""
    type: str
    value: str
    line: int
    column: int


class LexicalError(NamedTuple):
    """Error léxico detectado, con el texto que lo causó y su posición."""
    message: str
    char: str
    line: int
    column: int


# ==============================================================================
# 2. CLASE PRINCIPAL DEL ANALIZADOR LÉXICO
# ==============================================================================
class Lexer:
    """
    Transforma una cadena de código fuente en una lista de Tokens y otra de
    Errores Léxicos. Nunca se detiene ante un error: lo registra y continúa.
    """

    # El orden importa: Python prueba las alternativas de izquierda a derecha,
    # así que los patrones más específicos deben ir antes que los generales.
    TOKEN_SPECIFICATION = [
        ('NEWLINE', r'\n'),
        ('SKIP', r'[ \t\r]+'),

        # Los comentarios van antes que cualquier operador para que '/' no los rompa.
        ('COMMENT_SINGLE', r'//[^\n]*'),
        ('COMMENT_MULTI', r'/\*[\s\S]*?\*/'),  # '*?' evita pasarse al último '*/'

        # Si no hubo cierre '*/', el comentario llega hasta el fin del archivo.
        ('UNTERMINATED_COMMENT', r'/\*[\s\S]*'),

        # Un número pegado a letras ('12abc') es un error, no un INT seguido de un ID.
        ('MALFORMED_NUMBER', r'\d+[A-Za-z_]\w*'),

        # FLOAT va antes que INT; si no, '3.14' se leería como '3', error y '14'.
        ('FLOAT_LITERAL', r'\d+\.\d+'),
        ('INT_LITERAL', r'\d+'),

        # Cadena entre comillas dobles; admite escapes como \" y no cruza líneas.
        ('STRING_LITERAL', r'"(?:\\.|[^"\\\n])*"'),

        # Comilla de apertura sin cierre en la misma línea.
        ('UNTERMINATED_STRING', r'"(?:\\.|[^"\\\n])*'),

        # KEYWORD antes que ID; el '\b' evita que 'integer' se lea como 'int' + 'eger'.
        ('KEYWORD', r'\b(?:if|else|while|for|return|int|float|string|void)\b'),
        ('ID', r'[A-Za-z_][A-Za-z0-9_]*'),

        # Los relacionales de dos caracteres van antes que '<', '>' y '='.
        ('OP_REL', r'==|!=|<=|>=|<|>'),
        ('OP_ASSIGN', r'='),
        ('OP_ARIT', r'[+\-*/]'),
        ('DELIM_LPAREN', r'\('),
        ('DELIM_RPAREN', r'\)'),
        ('DELIM_LBRACE', r'\{'),
        ('DELIM_RBRACE', r'\}'),
        ('DELIM_COMMA', r','),
        ('DELIM_SEMICOLON', r';'),

        # Comodín: cualquier otro carácter es un error léxico. Siempre al final.
        ('MISMATCH', r'.'),
    ]

    # Tipo exacto de token para cada palabra reservada.
    KEYWORD_MAP = {
        'int': 'PR_INT',
        'float': 'PR_FLOAT',
        'string': 'PR_STRING',
        'void': 'PR_VOID',
        'if': 'PR_IF',
        'else': 'PR_ELSE',
        'while': 'PR_WHILE',
        'for': 'PR_FOR',
        'return': 'PR_RETURN',
    }

    def __init__(self, code: str):
        self.code = code

        # Un solo regex maestro; 'lastgroup' indica qué grupo hizo la coincidencia.
        tok_regex = '|'.join(
            f'(?P<{name}>{pattern})' for name, pattern in self.TOKEN_SPECIFICATION
        )
        self.regex = re.compile(tok_regex)

    def tokenize(self) -> Tuple[List[Token], List[LexicalError]]:
        """Devuelve (tokens válidos, errores léxicos) del código completo."""
        tokens: List[Token] = []
        errors: List[LexicalError] = []

        line_num = 1
        line_start = 0  # índice del primer carácter de la línea actual

        for mo in self.regex.finditer(self.code):
            kind = mo.lastgroup
            value = mo.group()
            col_num = mo.start() - line_start + 1

            if kind == 'NEWLINE':
                line_start = mo.end()
                line_num += 1
            elif kind in ('SKIP', 'COMMENT_SINGLE'):
                continue
            elif kind in ('COMMENT_MULTI', 'UNTERMINATED_COMMENT'):
                if kind == 'UNTERMINATED_COMMENT':
                    # Se reporta en la posición donde abre, antes de contar sus líneas.
                    errors.append(LexicalError(
                        "Comentario multilínea sin cerrar", '/*', line_num, col_num))
                # El comentario puede abarcar varias líneas: hay que contarlas y
                # mover line_start para que la columna posterior sea correcta.
                newlines = value.count('\n')
                if newlines:
                    line_num += newlines
                    line_start = mo.start() + value.rfind('\n') + 1
            elif kind == 'KEYWORD':
                tokens.append(Token(self.KEYWORD_MAP[value], value, line_num, col_num))
            elif kind == 'UNTERMINATED_STRING':
                errors.append(LexicalError("Cadena sin cerrar", value, line_num, col_num))
            elif kind == 'MALFORMED_NUMBER':
                errors.append(LexicalError("Número mal formado", value, line_num, col_num))
            elif kind == 'MISMATCH':
                errors.append(LexicalError("Carácter no reconocido", value, line_num, col_num))
            else:
                tokens.append(Token(kind, value, line_num, col_num))

        return tokens, errors
