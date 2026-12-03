# Proyecto Final de Compiladores

Compilador para un lenguaje tipo C, escrito en Python puro (sin PLY, ANTLR, Flex
ni otras librerías de análisis). Recibe un archivo fuente, lo analiza, genera
código intermedio y produce un archivo `.asm` para el simulador MARS 4.5.

## Integrantes

- Daniel Mancia — _carné pendiente_
- Josue Tespan — _carné pendiente_
- Milton Cuadra — _carné pendiente_

## Manual de usuario

### Requisitos

- Python 3.8 o superior (no hay dependencias externas).
- Java 8 o superior y `Mars4_5.jar` para ejecutar el ensamblador.

### Compilar un programa

```bash
python main.py tests/caso_valido.txt
```

El programa recibe la ruta del archivo fuente e imprime los errores léxicos,
sintácticos y semánticos, la tabla de símbolos y, si no hubo errores, el código
intermedio y el ensamblador MIPS. Ningún análisis se detiene ante el primer error.
Termina con código 0 si no hubo errores y 1 si los hubo.

Opciones (se pueden combinar):

| Opción          | Qué imprime además                      |
|-----------------|-----------------------------------------|
| `--tokens`      | La lista de tokens (Fase 1)             |
| `--ast`         | El árbol de sintaxis abstracta (Fase 2) |
| `--cuadruplos`  | La tabla de cuádruplos (Fase 4, parte A) |
| `--asm`         | El ensamblador MIPS (Fase 4, parte B)   |

Si no hubo errores, el ensamblador se guarda junto al archivo fuente con extensión
`.asm`. MIPS solo traduce datos `int` (y textos fijos en `imprimir`); un programa
que opere con `float` o `string` muestra un mensaje y no genera el archivo.

### Ejecutar en MARS

```bash
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

### Pruebas automáticas

```bash
python -m unittest discover -s tests -v
```

## Estructura

```
main.py          Punto de entrada: ejecuta las fases en orden
lexer.py         Fase 1: analizador léxico
sintactico.py    Fase 2: parser descendente recursivo + AST
semantico.py     Fase 3: tabla de símbolos con ámbitos + verificación de tipos
intermedio.py    Fase 4A: código intermedio (cuádruplos)
mips.py          Fase 4B: ensamblador MIPS32
GRAMATICA.md     Gramática en EBNF, precedencia y estrategia de recuperación
docs/            Enunciado y documentación técnica por fase; guía del equipo
tests/
  caso_valido.txt                Promedio de 3 notas con funciones
  caso_valido.asm                Ensamblador generado para caso_valido.txt
  caso_valido_salida.txt         Salida del compilador con --cuadruplos
  caso_recursion.txt             Función recursiva (Fibonacci) en un ciclo for
  caso_error_division.txt        División entre cero en ejecución
  capturas/                      Capturas de MARS de los tres casos anteriores
  caso_valido_completo.txt       Programa completo sin errores
  caso_valido_expresiones.txt    Precedencia, asociatividad y paréntesis
  caso_valido_control.txt        Estructuras de control anidadas
  caso_valido_funciones.txt      Funciones, parámetros, llamadas y recursión
  caso_valido_semantico.txt      Ámbitos, tipos, recursión y ocultamiento
  presentacion/                  Casos para la defensa: éxito y cada tipo de error
  test_sintactico.py             Pruebas automáticas del parser
  test_semantico.py              Pruebas automáticas del semántico
  test_generacion.py             Pruebas de la Fase 4 (usa MARS si está disponible)
```

## Resumen de las fases

```
código fuente ──[lexer]──> tokens ──[sintactico]──> AST ──[semantico]──> AST decorado + tabla de símbolos
```

| Fase | Entrada | Salida | Errores que detecta |
|------|---------|--------|---------------------|
| 1. Léxico | Texto del programa | Lista de tokens | Carácter no reconocido, número mal formado, cadena o comentario sin cerrar |
| 2. Sintáctico | Tokens | AST | Tokens faltantes o inesperados (recupera en modo pánico) |
| 3. Semántico | AST | AST con tipos + tabla de símbolos | Variables/funciones no declaradas, redeclaraciones, tipos incompatibles, argumentos, return |

El análisis sintáctico se ejecuta aunque haya errores léxicos, sobre los tokens
válidos. El semántico solo corre si las fases anteriores terminaron sin errores.
La compilación solo se declara exitosa si no hubo ningún error.

## Fase 1: Análisis léxico

Lee un archivo de código fuente, reconoce los tokens del lenguaje y reporta los
errores léxicos con su línea y columna.

`lexer.py` es la plantilla oficial de la Fase 1 completada. Usa el módulo `re`:
todos los patrones se combinan en una sola expresión regular con grupos
etiquetados, en orden de prioridad, y `tokenize()` recorre las coincidencias
actualizando línea y columna (también dentro de comentarios multilínea).

| Categoría               | Tipo de token                                                    |
|-------------------------|------------------------------------------------------------------|
| Palabras reservadas     | `PR_INT PR_FLOAT PR_STRING PR_VOID PR_IF PR_ELSE PR_WHILE PR_FOR PR_RETURN` |
| Identificadores         | `ID`                                                             |
| Literales               | `INT_LITERAL FLOAT_LITERAL STRING_LITERAL`                       |
| Operadores              | `OP_ARIT (+ - * /)`, `OP_REL (== != < > <= >=)`, `OP_ASSIGN (=)` |
| Delimitadores           | `DELIM_LPAREN DELIM_RPAREN DELIM_LBRACE DELIM_RBRACE DELIM_COMMA DELIM_SEMICOLON` |
| Ignorados               | espacios, tabulaciones, saltos de línea, `// ...`, `/* ... */`   |

Errores léxicos detectados (el análisis continúa después de cada uno): carácter
no reconocido, número mal formado, cadena sin cerrar y comentario multilínea sin
cerrar.

Salida con `--tokens`:

```
=== ANÁLISIS LÉXICO ===
[TOKEN] Tipo: PR_INT          | Lexema: 'int'       | Posición: [Línea 1, Col 1]
[TOKEN] Tipo: ID              | Lexema: 'limite'    | Posición: [Línea 1, Col 5]
[ERROR LÉXICO] Carácter no reconocido '$' en Posición: [Línea 1, Col 14]
```

Al final se imprime un resumen: `Tokens: N | Errores léxicos: M`.

## Fase 2: Análisis sintáctico

Verifica que el programa cumpla la gramática, construye el árbol y reporta los
errores sintácticos.

Parser **descendente recursivo** escrito a mano: cada regla de la gramática
([`GRAMATICA.md`](GRAMATICA.md)) es un método de la clase `Parser`. Se usa así:
`ast, errores = Parser(tokens).parse()`.

Operadores, delimitadores y palabras reservadas se comparan por su lexema
(`token.value`), por lo que el parser funciona aunque el lexer use otros nombres
de tipo (por ejemplo `OP_EQ` en lugar de `OP_REL`). Identificadores y literales
se comparan por tipo (`ID`, `INT_LITERAL`, `FLOAT_LITERAL`, `STRING_LITERAL`).
Consume la lista de tokens del lexer y construye un **Árbol de Sintaxis Abstracta
(AST)**, que se imprime con `--ast` cuando el programa es correcto y es la entrada
del análisis semántico. Cada nodo guarda su línea y columna.

Construcciones soportadas: declaraciones de variables (múltiples y con
inicialización), asignaciones, funciones con parámetros y tipo de retorno,
llamadas a funciones, `if/else`, `while`, `for` (con partes opcionales),
`return`, bloques, la sentencia vacía `;` y expresiones con precedencia correcta.
Se admiten sentencias en el nivel global.

La precedencia está codificada en la cadena de métodos, de la asignación a los
primarios. Ante un error, se reporta con su posición y el parser se **recupera en
modo pánico** (descarta tokens hasta `;`, `}`, `{` o el inicio de otra
sentencia) para seguir encontrando errores en la misma ejecución.

### Ejemplo de salida con errores

Fragmento de `python main.py tests/presentacion/error_sintactico.txt`:

```
=== ANÁLISIS SINTÁCTICO ===
[ERROR SINTÁCTICO] Se esperaba ';' al final de la declaración pero se encontró 'int' en Posición: [Línea 2, Col 10]
[ERROR SINTÁCTICO] Se esperaba ')' al cerrar la expresión pero se encontró ';' en Posición: [Línea 4, Col 17]
[ERROR SINTÁCTICO] Se esperaba el tipo del parámetro pero se encontró '{' en Posición: [Línea 5, Col 9]
...
Errores sintácticos: 8
```

### Ejemplo de AST

Para `int x = factorial(5);`, con `--ast`:

```
=== ANÁLISIS SINTÁCTICO ===
Análisis sintáctico completado sin errores.
Programa
└── Declaracion: int
    └── Variable: x
        └── Llamada: factorial
            └── Entero: 5
Errores sintácticos: 0
```

## Fase 3: Análisis semántico

`semantico.py` recorre el AST con un método `visit_<Tipo>` por cada tipo de
nodo. Solo se ejecuta si no hubo errores léxicos ni sintácticos. Cada expresión
queda anotada con su tipo (`node.type`).

**Ámbitos.** La `SymbolTable` es una pila: global → función (parámetros y
variables del cuerpo comparten ámbito) → cada bloque `{ }` y cada `for`. La
búsqueda va del ámbito actual hacia afuera, así que una variable interna puede
ocultar a una externa. Las funciones se registran antes de analizar su cuerpo
para permitir recursión. `imprimir(...)` es predefinida, variádica y `void`.

**Reglas de tipos.**

| Operación                  | Resultado                                           |
|----------------------------|-----------------------------------------------------|
| `int op int` (`+ - * /`)   | `int`                                               |
| `int op float`             | `float` (promoción)                                 |
| `string + string`          | `string` (concatenación)                            |
| relacionales / igualdad    | `int`; strings solo con `==` y `!=`                 |
| `float x = 1;`             | válido (promoción)                                  |
| `int x = 1.5;`             | error (pérdida de precisión)                        |

**Verificaciones.** Las seis obligatorias: uso sin declarar, redeclaración en el
mismo ámbito, asignación incompatible, operandos incompatibles, cantidad de
argumentos y `return` según el tipo de la función. Además: condición no numérica,
tipo de los argumentos y del `return`, `void` dentro de una expresión y confundir
una variable con una función.

**Errores en cascada.** Una expresión con error toma el tipo `error`, y las
operaciones con `error` no reportan nada más: `(b + 1) * 2` con `b` sin
declarar produce un solo mensaje.

Fragmento de `python main.py tests/presentacion/error_semantico.txt`:

```
=== ANÁLISIS SEMÁNTICO ===
[ERROR SEMÁNTICO] Variable 'cantidad' no declarada en Posición: [Línea 17, Col 22]
[ERROR SEMÁNTICO] La función 'duplicar' espera 1 argumento(s) pero recibió 2 en Posición: [Línea 20, Col 5]
...

=== TABLA DE SÍMBOLOS ===
Nombre   | Categoría | Tipo     | Ámbito   | Línea
---------+-----------+----------+----------+-------
contador | variable  | int      | global   | 1
duplicar | funcion   | int(int) | global   | 5
n        | parametro | int      | duplicar | 5
...

Errores semánticos: 10
Resultado: 10 error(es) encontrados
```

## Casos de prueba

| Caso | Salida esperada en MARS | Captura |
|------|-------------------------|---------|
| `tests/caso_valido.txt` | `Nota 1: 8`, `Nota 2: 9`, `Nota 3: 7`, `Promedio: 8`, `Estado: Aprobado` | `tests/capturas/caso_valido.png` |
| `tests/caso_recursion.txt` | `Serie de Fibonacci:` y los pares `0 0` a `9 34` | `tests/capturas/caso_recursion.png` |
| `tests/caso_error_division.txt` | `Antes de dividir` y `[ERROR DE EJECUCION] Division entre cero` | `tests/capturas/caso_error_division.png` |

Los `tests/caso_valido_*.txt` son casos de las fases anteriores: no tienen errores
de análisis, pero los que operan con `float` no generan `.asm`.

`test_generacion.py` ejecuta MARS si hay Java y encuentra `Mars4_5.jar` en
`../herramientas/` o en la ruta de la variable `MARS_JAR`; si no, omite esa prueba.

### Casos para la presentación (`tests/presentacion/`)

| Archivo | Qué muestra |
|---------|-------------|
| `exito.txt` | Funciones, if/else, while, for y recursión; se ejecuta en MARS |
| `error_lexico.txt` | 6 errores léxicos; el análisis llega al final del archivo |
| `error_sintactico.txt` | 8 errores sintácticos (y 3 léxicos) en una sola corrida |
| `error_semantico.txt` | Las verificaciones semánticas: 10 errores en una sola corrida |
| `error_ejecucion_division.txt` | División entre cero en MARS |
| `error_ejecucion_recursion.txt` | Recursión infinita (más de 1000 llamadas) en MARS |
| `error_ejecucion_sin_return.txt` | Función `int` que termina sin `return` en MARS |

> **Nota:** el parser está en `sintactico.py` y no en `parser.py` porque en
> Python 3.8 y 3.9 existe un módulo estándar llamado `parser` que tiene
> prioridad y rompería el `import`.

## Estado del proyecto

| Fase | Descripción | Estado |
|------|-------------|--------|
| 1 | Analizador léxico (`lexer.py`) | Completa |
| 2 | Analizador sintáctico (`sintactico.py`) | Completa |
| 3 | Analizador semántico (`semantico.py`) | Completa |
| 4 | Código intermedio y MIPS (`intermedio.py`, `mips.py`) | Implementada; falta su documentación |

## Documentación

| Fase | Enunciado | Documentación técnica |
|------|-----------|-----------------------|
| 1 | [Fase 1](docs/phase-1/ASSIGNMENT.md) | [Léxico](docs/phase-1/TECHNICAL-DOCS.md) |
| 2 | [Fase 2](docs/phase-2/ASSIGNMENT.md) | [Sintáctico](docs/phase-2/TECHNICAL-DOCS.md) |
| 3 | [Fase 3](docs/phase-3/ASSIGNMENT.md) | [Semántico](docs/phase-3/TECHNICAL-DOCS.md) |

## Para desarrolladores

Ramas personales: `jmancia` (Daniel), `jIsrael` (Josue) y `jMilton` (Milton).
Consulta la [guía de desarrollo](docs/devs/README.md) y las
[normas de contribución](docs/devs/CONTRIBUTING.md) antes de empezar a trabajar.
