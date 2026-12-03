"""
MÓDULO: main.py
PROYECTO FINAL: COMPILADORES

Punto de entrada del programa. Uso:
    python main.py <ruta_del_archivo_fuente>

Fase 1: análisis léxico (tokens y errores léxicos).
Fase 2: análisis sintáctico (errores sintácticos y AST).

Termina con código 0 si no hubo errores y 1 si los hubo.
"""
import sys

from lexer import Lexer
from sintactico import Parser

# Permite árboles profundos, como muchos 'else if' seguidos.
RECURSION_LIMIT = 3000


def read_source(path: str) -> str:
    """Lee el archivo fuente en UTF-8; termina el programa si no se puede leer."""
    try:
        # 'utf-8-sig' descarta el BOM que agregan algunos editores de Windows.
        with open(path, encoding='utf-8-sig') as f:
            return f.read()
    except OSError as exc:
        print(f"Error: no se pudo leer '{path}': {exc.strerror}")
    except UnicodeDecodeError:
        print(f"Error: no se pudo leer '{path}': el archivo no está codificado en UTF-8")
    sys.exit(1)


def print_lexical(tokens, errors) -> None:
    """Imprime tokens y errores léxicos en orden de aparición."""
    events = [(t.line, t.column, 'token', t) for t in tokens]
    events += [(e.line, e.column, 'error', e) for e in errors]
    events.sort(key=lambda ev: (ev[0], ev[1]))

    for line, col, kind, item in events:
        if kind == 'token':
            lexeme = f"'{item.value}'"
            print(f"[TOKEN] Tipo: {item.type:<16}| Lexema: {lexeme:<12}| "
                  f"Posición: [Línea {line}, Col {col}]")
        else:
            print(f"[ERROR LÉXICO] {item.message} '{item.char}' en "
                  f"Posición: [Línea {line}, Col {col}]")

    print(f"\nTokens: {len(tokens)} | Errores léxicos: {len(errors)}")


def print_syntax_errors(errors) -> None:
    for err in errors:
        print(f"[ERROR SINTÁCTICO] {err.message} en "
              f"Posición: [Línea {err.line}, Col {err.column}]")
    print(f"Errores sintácticos: {len(errors)}")


def print_ast(program) -> None:
    try:
        print(program.pretty())
    except RecursionError:
        print("Error: el árbol es demasiado profundo para imprimirlo")


def main() -> int:
    # La consola de Windows puede no usar UTF-8 y fallaría con 'Línea' o 'LÉXICO'.
    sys.stdout.reconfigure(encoding='utf-8')
    sys.setrecursionlimit(RECURSION_LIMIT)

    if len(sys.argv) != 2:
        print("Uso: python main.py <archivo_fuente>")
        return 1

    source = read_source(sys.argv[1])
    print("=== ANÁLISIS LÉXICO ===")
    tokens, lexical_errors = Lexer(source).tokenize()
    print_lexical(tokens, lexical_errors)

    print("\n=== ANÁLISIS SINTÁCTICO ===")
    program, syntax_errors = Parser(tokens).parse()
    if not syntax_errors:
        print("Análisis sintáctico completado sin errores.")
        print_ast(program)
    print_syntax_errors(syntax_errors)

    if lexical_errors or syntax_errors:
        return 1
    print("Resultado: COMPILACIÓN EXITOSA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
