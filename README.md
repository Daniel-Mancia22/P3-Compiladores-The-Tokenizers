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
| 1 | Analizador léxico (`lexer.py`) | Pendiente |
| 2 | Analizador sintáctico (`sintactico.py`) | Pendiente |

## Requisitos

- Python 3.8 o superior.
- Sin dependencias externas (solo la biblioteca estándar).

## Cómo ejecutar

```bash
python main.py <ruta_del_archivo_fuente>
```

Ejemplo (cuando las fases estén implementadas):

```bash
python main.py tests/caso_valido.txt
```

Actualmente `main.py` solo imprime un mensaje de prueba.

## Especificaciones técnicas

- **Entrada:** ruta de un archivo de texto por línea de comandos (`sys.argv`).
- **Tokens (Fase 1):** palabras reservadas, identificadores, literales (entero,
  flotante, cadena), operadores (aritméticos, relacionales, asignación) y
  delimitadores. Se ignoran espacios, tabulaciones, saltos de línea y
  comentarios (`//` y `/* */`).
- **Formato de salida léxica:**
  `[TOKEN] Tipo: PR_INT| Lexema: 'int'| Posición: [Línea 1, Col 1]`
- **Errores:** el programa nunca se detiene ante un error; lo reporta y continúa.
- **Gramática (Fase 2):** se documentará en `GRAMATICA.md`.

## Estructura del repositorio

```
P3 Compiladores – The Tokenizers/
├── docs/
│   └── devs/
│       ├── README.md          # Guía para desarrolladores
│       └── CONTRIBUTING.md    # Flujo de trabajo con Git y convenciones
├── tests/
│   ├── caso_valido.txt        # Programa sin errores
│   └── caso_error.txt         # Programa con errores intencionales
├── main.py                    # Punto de entrada
├── .gitattributes
├── .gitignore
└── README.md
```

Los módulos `lexer.py`, `sintactico.py` y `GRAMATICA.md` se agregarán
progresivamente en cada fase.

## Equipo

| Integrante | Rama |
|------------|------|
| Daniel Mancia | `jmancia` |
| _(por completar)_ | _(por completar)_ |
| _(por completar)_ | _(por completar)_ |

## Para desarrolladores

Consulta la [guía de desarrollo](docs/devs/README.md) y las
[normas de contribución](docs/devs/CONTRIBUTING.md) antes de empezar a trabajar.
