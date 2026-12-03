"""
MÓDULO: main.py
PROYECTO FINAL: COMPILADORES

Punto de entrada del programa. Uso:
    python main.py <archivo_fuente> [--tokens] [--ast] [--cuadruplos] [--asm]

Fase 1: análisis léxico (tokens y errores léxicos).
Fase 2: análisis sintáctico (errores sintácticos y AST).
Fase 3: análisis semántico (errores semánticos y tabla de símbolos).
Fase 4: código intermedio y ensamblador MIPS (.asm), solo si no hubo errores.

Termina con código 0 si no hubo errores y 1 si los hubo.
"""
import os
import sys

from intermedio import IntermediateCodeGenerator, format_code, format_quads
from lexer import Lexer
from mips import MipsError, MipsGenerator
from semantico import SemanticAnalyzer, format_table
from sintactico import Parser

# Permite árboles profundos, como muchos 'else if' seguidos.
RECURSION_LIMIT = 3000
OPTIONS = {'--tokens', '--ast', '--cuadruplos', '--asm'}
USAGE = "Uso: python main.py <archivo_fuente> [--tokens] [--ast] [--cuadruplos] [--asm]"


def parse_args(args):
    """Retorna (ruta, opciones), o None si los argumentos no son válidos."""
    paths = [a for a in args if not a.startswith('--')]
    options = {a for a in args if a.startswith('--')}
    if len(paths) != 1 or options - OPTIONS:
        return None
    return paths[0], options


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


def print_lexical(tokens, errors, show_tokens: bool) -> None:
    """Imprime errores léxicos y, si se piden, los tokens, en orden de aparición."""
    events = [(t.line, t.column, 'token', t) for t in tokens] if show_tokens else []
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

    if events:
        print()
    print(f"Tokens: {len(tokens)} | Errores léxicos: {len(errors)}")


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


def run_semantic(program, show_ast: bool) -> int:
    """Imprime errores y tabla de símbolos; retorna cuántos errores hubo."""
    table, errors = SemanticAnalyzer().analyze(program)
    for err in errors:
        print(f"[ERROR SEMÁNTICO] {err.message} en "
              f"Posición: [Línea {err.line}, Col {err.column}]")
    if not errors:
        print("Análisis semántico completado sin errores.")
    print("\n=== TABLA DE SÍMBOLOS ===")
    print(format_table(table))
    if show_ast:
        print("\n=== AST DECORADO ===")
        print_ast(program)
    print(f"\nErrores semánticos: {len(errors)}")
    return len(errors)


def run_intermediate(program, show_quads: bool):
    """Imprime el código intermedio; retorna (generador, cuádruplos) o None."""
    print("\n=== CÓDIGO INTERMEDIO (TRES DIRECCIONES) ===")
    generator = IntermediateCodeGenerator()
    try:
        code = generator.generate(program)
    except RecursionError:
        print("Error: el programa es demasiado profundo para generar código")
        return None
    print(format_code(code))
    if show_quads:
        print("\n=== CUÁDRUPLOS ===")
        print(format_quads(code))
    print()
    return generator, code


def run_mips(generator, code, source: str, show_asm: bool) -> int:
    """Guarda el ensamblador junto al fuente; retorna cuántos errores hubo."""
    print("=== CÓDIGO MIPS ===")
    if source.lower().endswith('.asm'):
        print("Error: el archivo fuente no puede tener extensión .asm")
        return 1
    target = os.path.splitext(source)[0] + '.asm'
    try:
        assembly = MipsGenerator(code, generator.types, generator.return_types).generate()
        with open(target, 'w', encoding='utf-8', newline='\n') as f:
            f.write(assembly)
    except MipsError as exc:
        print(f"Error: {exc}")
        return 1
    except OSError as exc:
        print(f"Error: no se pudo escribir '{target}': {exc.strerror}")
        return 1
    if show_asm:
        print(assembly)
    print(f"Ensamblador generado: {target} ({len(assembly.splitlines())} líneas)")
    print(f"Para ejecutarlo:  java -jar Mars4_5.jar nc {target}\n")
    return 0


def main() -> int:
    # La consola de Windows puede no usar UTF-8 y fallaría con 'Línea' o 'LÉXICO'.
    sys.stdout.reconfigure(encoding='utf-8')
    sys.setrecursionlimit(RECURSION_LIMIT)

    arguments = parse_args(sys.argv[1:])
    if arguments is None:
        print(USAGE)
        return 1

    path, options = arguments
    source = read_source(path)
    print("=== ANÁLISIS LÉXICO ===")
    tokens, lexical_errors = Lexer(source).tokenize()
    print_lexical(tokens, lexical_errors, '--tokens' in options)

    print("\n=== ANÁLISIS SINTÁCTICO ===")
    program, syntax_errors = Parser(tokens).parse()
    if not syntax_errors:
        print("Análisis sintáctico completado sin errores.")
        if '--ast' in options:
            print_ast(program)
    print_syntax_errors(syntax_errors)

    print("\n=== ANÁLISIS SEMÁNTICO ===")
    errors = len(lexical_errors) + len(syntax_errors)
    if errors:
        print("Análisis semántico omitido: corrija primero los errores anteriores.")
    else:
        errors = run_semantic(program, '--ast' in options)
    if not errors:
        generated = run_intermediate(program, '--cuadruplos' in options)
        errors = run_mips(*generated, path, '--asm' in options) if generated else 1

    if errors:
        print(f"Resultado: {errors} error(es) encontrados")
        return 1
    print("Resultado: COMPILACIÓN EXITOSA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
