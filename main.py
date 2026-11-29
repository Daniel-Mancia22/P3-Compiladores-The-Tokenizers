"""
MÓDULO: main.py
PROYECTO FINAL: COMPILADORES

Punto de entrada del programa. Uso:
    python main.py <ruta_del_archivo_fuente>

Fase 1: análisis léxico (tokens y errores léxicos).
Fase 2: análisis sintáctico (errores sintácticos y AST).
Fase 3: análisis semántico (errores semánticos y tabla de símbolos).
"""
import sys

from ast_nodes import dump
from lexer import Lexer
from semantico import SemanticAnalyzer, format_table
from syntax_parser import Parser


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


def main() -> None:
    # La consola de Windows puede no usar UTF-8 y fallaría con 'Línea' o 'LÉXICO'.
    sys.stdout.reconfigure(encoding='utf-8')

    if len(sys.argv) != 2:
        print("Uso: python main.py <archivo_fuente>")
        sys.exit(1)

    # ---------------- Fase 1: análisis léxico ----------------
    tokens, errors = Lexer(read_source(sys.argv[1])).tokenize()

    # El lexer devuelve dos listas; se unen y ordenan para imprimir en orden de aparición.
    events = [(t.line, t.column, 'token', t) for t in tokens]
    events += [(e.line, e.column, 'error', e) for e in errors]
    events.sort(key=lambda ev: (ev[0], ev[1]))

    for line, col, kind, item in events:
        if kind == 'token':
            print(f"[TOKEN] Tipo: {item.type}| Lexema: '{item.value}'| "
                  f"Posición: [Línea {line}, Col {col}]")
        else:
            print(f"[ERROR LÉXICO] {item.message} '{item.char}' en "
                  f"Posición: [Línea {line}, Col {col}]")

    print(f"\nTokens: {len(tokens)} | Errores léxicos: {len(errors)}")

    # ---------------- Fase 2: análisis sintáctico ----------------
    program, syntax_errors = Parser(tokens).parse()

    print("\n=== ANÁLISIS SINTÁCTICO ===")
    for err in syntax_errors:
        print(f"[ERROR SINTÁCTICO] {err.message} en "
              f"Posición: [Línea {err.line}, Col {err.column}]")
    print(f"Errores sintácticos: {len(syntax_errors)}")

    # ---------------- Fase 3: análisis semántico ----------------
    table, semantic_errors = SemanticAnalyzer().analyze(program)

    print("\n=== ANÁLISIS SEMÁNTICO ===")
    for err in semantic_errors:
        print(f"[ERROR SEMÁNTICO] {err.message} en "
              f"Posición: [Línea {err.line}, Col {err.column}]")
    print(f"Errores semánticos: {len(semantic_errors)}")

    if not errors and not syntax_errors and not semantic_errors:
        print("\n=== TABLA DE SÍMBOLOS ===")
        print(format_table(table))
        print("\n=== AST ===")
        print(dump(program), end="")
    else:
        print("\n(AST y tabla final no mostrados: el programa tiene errores)")


if __name__ == "__main__":
    main()