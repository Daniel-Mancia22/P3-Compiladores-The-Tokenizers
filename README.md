# P3 Compiladores – The Tokenizers

Proyecto final de la asignatura de Compiladores: un compilador por fases escrito
**exclusivamente en Python**, con implementación propia (sin generadores
automáticos ni librerías de terceros como PLY, ANTLR, Flex, Bison o Lark).

## Objetivos

- **Fase 1 – Análisis léxico:** leer un archivo de código fuente, reconocer los
  tokens del lenguaje y reportar errores léxicos con línea y columna exactas.
- **Fase 2 – Análisis sintáctico:** verificar la gramática con un parser
  descendente recursivo, construir un Árbol de Sintaxis Abstracta (AST) y
  reportar errores sintácticos con recuperación en modo pánico.

## Estado del proyecto

| Fase | Descripción | Estado |
|------|-------------|--------|
| 1 | Analizador léxico (`lexer.py`) | Completa ([documentación](docs/phase-1/TECHNICAL-DOCS.md)) |
| 2 | Analizador sintáctico (`syntax_parser.py`, `ast_nodes.py`) | Completa ([documentación](docs/phase-2/TECHNICAL-DOCS.md)) |

## Requisitos

- Python 3.8 o superior.
- Sin dependencias externas (solo la biblioteca estándar).

## Cómo ejecutar

```bash
python main.py <ruta_del_archivo_fuente>
```

Ejemplos:

```bash
python main.py tests/caso_valido.txt
python main.py tests/caso_error.txt
```
```bash
python -m unittest test_parser -v
```

Salida de ejemplo (Fase 1):

```
[TOKEN] Tipo: PR_INT| Lexema: 'int'| Posición: [Línea 2, Col 1]
[TOKEN] Tipo: ID| Lexema: 'limite'| Posición: [Línea 2, Col 5]
[TOKEN] Tipo: OP_ASSIGN| Lexema: '='| Posición: [Línea 2, Col 12]
[ERROR LÉXICO] Carácter no reconocido '$' en Posición: [Línea 2, Col 14]
[TOKEN] Tipo: INT_LITERAL| Lexema: '100'| Posición: [Línea 2, Col 16]
```

Al final del análisis léxico se muestra un resumen: `Tokens: N | Errores léxicos: M`.
A continuación `main.py` ejecuta el análisis sintáctico: imprime los errores sintácticos con su posición y, si el programa no tiene errores de ningún tipo, muestra el AST con sangría.

Salida de ejemplo (Fase 2):

## Especificaciones técnicas

- **Entrada:** ruta de un archivo de texto por línea de comandos (`sys.argv`).
- **Tokens (Fase 1):** palabras reservadas, identificadores, literales (entero,
  flotante, cadena), operadores (aritméticos, relacionales, asignación) y
  delimitadores. Se ignoran espacios, tabulaciones, saltos de línea y
  comentarios (`//` y `/* */`).
- **Formato de salida léxica:**
  `[TOKEN] Tipo: PR_INT| Lexema: 'int'| Posición: [Línea 1, Col 1]`
- **Errores:** el programa nunca se detiene ante un error; lo reporta y continúa.
- **Gramática (Fase 2):** parser descendente recursivo con precedencia de operadores, AST y recuperación de errores en modo pánico. La gramática completa está en la [documentación técnica de la Fase 2](docs/phase-2/TECHNICAL-DOCS.md).
- **Formato de errores sintácticos:**
  `[ERROR SINTÁCTICO] Se esperaba ';' pero se encontró 'int' en Posición: [Línea 3, Col 1]`

## Estructura del repositorio

## Estructura del repositorio

```
P3-Compiladores-The-Tokenizers/
├── docs/
│   ├── phase-1/
│   │   ├── ASSIGNMENT.md      # Indicaciones del entregable
│   │   └── TECHNICAL-DOCS.md  # Lo implementado en la Fase 1
│   ├── phase-2/
│   │   └── TECHNICAL-DOCS.md  # Lo implementado en la Fase 2
│   └── devs/
│       ├── README.md          # Guía para desarrolladores
│       └── CONTRIBUTING.md    # Flujo de trabajo con Git y convenciones
├── tests/
│   ├── caso_valido.txt        # Programa sin errores
│   ├── caso_error.txt         # Programa con errores léxicos intencionales
│   └── fase2/
│       └── caso_error_sintactico.txt  # Programa con errores sintácticos
├── lexer.py                   # Analizador léxico (Fase 1)
├── syntax_parser.py           # Analizador sintáctico (Fase 2)
├── ast_nodes.py               # Nodos del AST (Fase 2)
├── test_parser.py             # Pruebas automáticas de la Fase 2
├── main.py                    # Punto de entrada
├── .gitattributes
├── .gitignore
└── README.md
```

## Documentación de las fases

- **Fase 1 – Análisis léxico**
  - [Enunciado](docs/phase-1/ASSIGNMENT.md): indicaciones del entregable.
  - [Documentación técnica](docs/phase-1/TECHNICAL-DOCS.md): requisitos,
    tokens, diseño, errores, pruebas y decisiones.
- **Fase 2 – Análisis sintáctico**
  - [Documentación técnica](docs/phase-2/TECHNICAL-DOCS.md): gramática,
    precedencia, nodos del AST, recuperación de errores, pruebas y decisiones.

## Equipo

| Integrante | Rama |
|------------|------|
| Daniel Mancia | `jmancia` |
| Josue Tespan  | `jIsrael` |
| Milton Cuadra | _(por completar)_ |

## Para desarrolladores

Consulta la [guía de desarrollo](docs/devs/README.md) y las
[normas de contribución](docs/devs/CONTRIBUTING.md) antes de empezar a trabajar.
