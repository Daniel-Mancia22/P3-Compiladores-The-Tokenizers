# Proyecto final: Compiladores – Fase 2: Análisis sintáctico

> Indicaciones dadas para el entregable 2. Lo implementado se describe en la
> [documentación técnica](TECHNICAL-DOCS.md).

## Objetivo

Diseñar e implementar un Analizador Sintáctico (Parser) en Python que reciba la
secuencia de tokens producida por el Analizador Léxico de la Fase 1, verifique
que el programa cumple con la gramática del lenguaje asignado, construya un Árbol
de Sintaxis Abstracta (AST) y reporte los errores sintácticos encontrados junto
con su ubicación exacta (línea y columna).

## Requerimientos de implementación

### Lenguaje y restricciones

- Desarrollado exclusivamente en Python.
- Debe ser una implementación propia del tipo Descendente Recursivo (un método o
  función por cada regla de la gramática).
- **PROHIBIDO** usar generadores automáticos o librerías de terceros (PLY, ANTLR,
  Bison, Lark, etc.).
- Debe reutilizar el Analizador Léxico de la Fase 1 (`lexer.py`) como fuente de
  tokens: la lista de `Token(type, value, line, column)` que retorna
  `Lexer(code).tokenize()`.
- Se proporciona la plantilla `sintactico.py` con las estructuras de datos
  (`ASTNode`, `ParseError`), las funciones auxiliares (`current`, `peek`,
  `check`, `advance`, `expect`) y una regla de ejemplo resuelta (`if_statement`).
  La gramática, el resto de las reglas y la recuperación de errores deben ser
  implementadas por el equipo en los métodos marcados con TODO.

### Entrada y procesamiento

- El programa debe recibir la ruta de un archivo de texto por línea de comandos
  (`sys.argv`).
- Primero se ejecuta el análisis léxico; los errores léxicos se reportan como en
  la Fase 1.
- Luego el parser consume la lista de tokens, avanzando token por token y
  utilizando como máximo 2 o 3 tokens de anticipación (lookahead) cuando sea
  necesario.

### Gramática

- Cada equipo debe definir formalmente la gramática de su lenguaje en notación
  BNF o EBNF.
- La gramática no debe contener recursión por la izquierda ni ambigüedades.
- La precedencia y asociatividad de los operadores debe quedar codificada en la
  gramática, de menor a mayor precedencia:
  - asignación (`=`), asociativa a la derecha;
  - igualdad (`==`, `!=`), asociativa a la izquierda;
  - relacionales (`<`, `>`, `<=`, `>=`), asociativa a la izquierda;
  - aditivos (`+`, `-`), asociativa a la izquierda;
  - multiplicativos (`*`, `/`), asociativa a la izquierda;
  - mayor precedencia: menos unario (`-`) y paréntesis.

### Construcciones a reconocer

- Declaración de variables, con o sin inicialización y múltiples en una línea
  (ej. `int a = 1, b;`).
- Asignaciones (ej. `x = y + 2;`).
- Expresiones aritméticas y relacionales con paréntesis.
- Estructuras de control: `if`, `if-else`, `while` y `for`.
- Bloques delimitados por llaves `{ }`.
- Declaración de funciones con parámetros y tipo de retorno.
- Llamadas a funciones con argumentos.
- Sentencia `return` (con o sin valor).

### Árbol de Sintaxis Abstracta (AST)

- El parser debe construir un AST que represente la estructura del programa.
- Si el programa no tiene errores, el AST debe imprimirse en consola de forma
  jerárquica (con sangría).
- El AST será la entrada de la Fase 3 (Análisis Semántico), por lo que cada nodo
  debe conservar la línea y columna de su token de origen.

### Manejo de errores sintácticos

- Identificar tokens inesperados o faltantes (ej. punto y coma faltante,
  paréntesis o llaves sin cerrar, expresiones incompletas, `else` sin `if`).
- Cada mensaje debe indicar qué se esperaba y qué se encontró.
- El programa no debe detenerse ante el primer error. Debe implementar
  recuperación de errores en Modo Pánico: descartar tokens hasta un punto de
  sincronización (ej. `;`, `}` o el inicio de una nueva sentencia) y continuar
  analizando el resto del archivo.

## Salida esperada

Caso con errores:

```
[ERROR SINTÁCTICO] Se esperaba ';' pero se encontró 'int' en Posición: [Línea 3, Col 10]
[ERROR SINTÁCTICO] Se esperaba ')' pero se encontró '{' en Posición: [Línea 6, Col 22]
[ERROR SINTÁCTICO] Se esperaba una expresión pero se encontró '*' en Posición: [Línea 11, Col 17]
[ERROR SINTÁCTICO] 'else' sin 'if' correspondiente en Posición: [Línea 19, Col 5]
Errores sintácticos: 4
```

Caso válido: el programa debe confirmar el éxito e imprimir el AST. Ejemplo para
la entrada `int x = factorial(5);`:

```
Análisis sintáctico completado sin errores.
Programa
└── Declaracion: int
    └── Variable: x
        └── Llamada: factorial
            └── Entero: 5
```

## Entregables

- **Código fuente:** `main.py` (ejecuta el análisis léxico y luego el
  sintáctico), `lexer.py` (con las correcciones necesarias) y `sintactico.py`
  (plantilla completada).
- **Gramática (`GRAMATICA.md`):** gramática completa en BNF o EBNF, tabla de
  precedencia y asociatividad, y descripción de la estrategia de recuperación de
  errores (puntos de sincronización).
- **Casos de prueba (`/tests`):**
  - `caso_valido.txt`: programa correcto que use todas las construcciones e
    imprima el AST sin errores. El parser debe aceptar además los casos válidos
    de referencia.
  - `caso_error.txt`: al menos 5 errores sintácticos de distinto tipo, todos
    reportados en una sola ejecución.
- **Documentación (`README.md`):** agregar la sección de la Fase 2 con
  instrucciones de ejecución, construcciones soportadas, ejemplo de salida y
  decisiones de diseño.

## Casos válidos de referencia

| Caso | Tema | Archivo |
|------|------|---------|
| 1 | Precedencia, asociatividad y paréntesis | [`caso_valido_expresiones.txt`](../../tests/caso_valido_expresiones.txt) |
| 2 | Estructuras de control anidadas | [`caso_valido_control.txt`](../../tests/caso_valido_control.txt) |
| 3 | Funciones, parámetros, llamadas anidadas y recursión | [`caso_valido_funciones.txt`](../../tests/caso_valido_funciones.txt) |
| 4 | Programa completo | [`caso_valido_completo.txt`](../../tests/caso_valido_completo.txt) |

Notas del enunciado: `else if` no requiere una regla especial; las partes del
`for` son opcionales y `;` sola es una sentencia vacía válida; `imprimir` no es
palabra reservada.

Salida esperada al final:

```
Análisis sintáctico completado sin errores.
...
Errores sintácticos: 0
Resultado: COMPILACIÓN EXITOSA
```
