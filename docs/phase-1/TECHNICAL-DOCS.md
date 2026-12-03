# Fase 1 – Análisis léxico (documentación técnica)

Documentación de lo implementado en la Fase 1: un analizador léxico (scanner)
en Python con el módulo estándar `re`. Las indicaciones originales están en el
[enunciado](ASSIGNMENT.md); la visión general del proyecto, en el
[README principal](../../README.md).

## 1. Objetivo y alcance

Leer un archivo de texto con código fuente, reconocer los tokens válidos del
lenguaje asignado y reportar los errores léxicos con su ubicación exacta
(línea y columna), sin detenerse ante el primer error.

Alcance de esta fase: solo análisis léxico. La gramática, el AST y los errores
sintácticos corresponden a la Fase 2.

## 2. Requisitos del enunciado y su cumplimiento

| Requisito | Dónde se cumple | Estado |
|-----------|-----------------|--------|
| Solo Python, implementación propia con `re` | `lexer.py` (único import: `re` y `typing`) | ✔ |
| Prohibido PLY, ANTLR, Flex y similares | No hay dependencias externas | ✔ |
| Recibir la ruta del archivo por `sys.argv` | `main.py` | ✔ |
| Calcular línea y columna dinámicamente | `Lexer.tokenize()` (`line_num`, `line_start`) | ✔ |
| Palabras reservadas | `KEYWORD` + `KEYWORD_MAP` | ✔ |
| Identificadores | `ID` | ✔ |
| Literales: enteros, flotantes y cadenas | `INT_LITERAL`, `FLOAT_LITERAL`, `STRING_LITERAL` | ✔ |
| Operadores aritméticos, relacionales y asignación | `OP_ARIT`, `OP_REL`, `OP_ASSIGN` | ✔ |
| Delimitadores `( ) { } , ;` | `DELIM_*` | ✔ |
| Ignorar espacios, tabulaciones y saltos de línea | `SKIP`, `NEWLINE` | ✔ |
| Ignorar comentarios `//` y `/* */` sin perder línea/columna | `COMMENT_SINGLE`, `COMMENT_MULTI` | ✔ |
| Detectar caracteres no válidos y tokens mal formados | `MISMATCH`, `UNTERMINATED_STRING`, `UNTERMINATED_COMMENT`, `MALFORMED_NUMBER` | ✔ |
| No detenerse ante un error | `tokenize()` registra el error y continúa | ✔ |
| Formato de salida indicado | `main.py` | ✔ |
| `main.py`, `lexer.py` | Raíz del repositorio | ✔ |
| `tests/caso_valido.txt` | `caso_valido_completo.txt`, sin errores léxicos | ✔ |
| `tests/caso_error.txt` (≥ 3 errores) | `presentacion/error_lexico.txt`, 6 errores léxicos | ✔ |
| README documentado | Este documento y el README principal | ✔ |

## 3. Especificación del lenguaje

### Tokens

| Tipo | Patrón (regex) | Ejemplos |
|------|----------------|----------|
| `PR_INT`, `PR_FLOAT`, `PR_STRING`, `PR_VOID` | palabra reservada (tipos) | `int`, `float`, `string`, `void` |
| `PR_IF`, `PR_ELSE`, `PR_WHILE`, `PR_FOR`, `PR_RETURN` | palabra reservada (control) | `if`, `else`, `while`, `for`, `return` |
| `ID` | `[A-Za-z_][A-Za-z0-9_]*` | `limite`, `_x`, `factorial` |
| `INT_LITERAL` | `\d+` | `0`, `100` |
| `FLOAT_LITERAL` | `\d+\.\d+` | `3.14`, `0.5` |
| `STRING_LITERAL` | `"(?:\\.\|[^"\\\n])*"` | `"Hola"`, `"a\"b"` |
| `OP_REL` | `==\|!=\|<=\|>=\|<\|>` | `==`, `<=`, `>` |
| `OP_ASSIGN` | `=` | `=` |
| `OP_ARIT` | `[+\-*/]` | `+`, `-`, `*`, `/` |
| `DELIM_LPAREN` / `DELIM_RPAREN` | `(` / `)` | `(`, `)` |
| `DELIM_LBRACE` / `DELIM_RBRACE` | `{` / `}` | `{`, `}` |
| `DELIM_COMMA` | `,` | `,` |
| `DELIM_SEMICOLON` | `;` | `;` |

### Elementos ignorados

- Espacios, tabulaciones y retornos de carro (`[ \t\r]+`).
- Saltos de línea (se usan para contar líneas).
- Comentarios de una línea `// ...` y multilínea `/* ... */`.

## 4. Diseño e implementación

### Estructuras de datos

- `Token(type, value, line, column)`: token válido; `value` es el lexema.
- `LexicalError(message, char, line, column)`: error con el texto que lo causó.

Ambas son `NamedTuple`, parte de la plantilla base. La Fase 2 consume la lista
de `Token` que devuelve `Lexer(code).tokenize()`.

### Expresión regular maestra y prioridad

`Lexer.TOKEN_SPECIFICATION` es una lista ordenada de pares `(nombre, regex)`.
Se une en un solo regex con grupos nombrados y se recorre con `finditer`; el
atributo `lastgroup` indica qué patrón coincidió. Como Python prueba las
alternativas de izquierda a derecha, **el orden es parte de la lógica**:

| Orden | Patrón | Por qué va en esa posición |
|-------|--------|----------------------------|
| 1 | `NEWLINE`, `SKIP` | Se consumen primero; el salto de línea actualiza la posición |
| 2 | `COMMENT_SINGLE`, `COMMENT_MULTI`, `UNTERMINATED_COMMENT` | Antes de `OP_ARIT`, para que `/` no rompa `//` ni `/*` |
| 3 | `MALFORMED_NUMBER` | Antes de `INT`: `12abc` es un error, no `INT` + `ID` |
| 4 | `FLOAT_LITERAL`, luego `INT_LITERAL` | `3.14` no debe leerse como `3`, error y `14` |
| 5 | `STRING_LITERAL`, luego `UNTERMINATED_STRING` | La cadena completa tiene prioridad sobre la abierta |
| 6 | `KEYWORD`, luego `ID` | `\b` evita que `integer` se lea como `int` + `eger` |
| 7 | `OP_REL`, `OP_ASSIGN`, `OP_ARIT` | Los relacionales de 2 caracteres antes de `<`, `>` y `=` |
| 8 | Delimitadores | Un patrón por carácter |
| 9 | `MISMATCH` (`.`) | Comodín: cualquier otro carácter es error |

### Cálculo de línea y columna

- `line_num` empieza en 1 y `line_start` guarda el índice donde comienza la
  línea actual. La columna de un token es `inicio_del_token - line_start + 1`.
- Cada `NEWLINE` suma una línea y mueve `line_start` justo después del salto.
- Un comentario multilínea (o uno sin cerrar) puede contener varios saltos:
  se suman todos a `line_num` y `line_start` se mueve tras el último, para que
  el código que sigue en esa línea tenga la columna correcta.
- Un error de comentario sin cerrar se reporta en la posición donde abre.

### Flujo de `tokenize()`

```mermaid
flowchart TD
    S([Inicio: código fuente]) --> L{¿Quedan<br/>coincidencias?}
    L -- No --> R([Devolver tokens y errores])
    L -- Sí --> K[Siguiente coincidencia<br/>y su grupo]
    K --> T{¿Qué grupo es?}
    T -- NEWLINE --> N[Sumar línea y<br/>mover line_start]
    T -- SKIP o comentario --> I[Ignorar]
    T -- Comentario multilínea --> M[Contar saltos y<br/>mover line_start]
    T -- KEYWORD --> W[Token con tipo de KEYWORD_MAP]
    T -- Error --> E[Registrar LexicalError]
    T -- Otro --> O[Registrar Token]
    N --> L
    I --> L
    M --> L
    W --> L
    E --> L
    O --> L
```

### Integración con `main.py`

`main.py` lee el archivo en UTF-8 (con o sin BOM). Si no puede abrirlo o no está
en UTF-8, muestra un mensaje de error y termina con código 1, sin traceback.
Luego ejecuta `Lexer(code).tokenize()` y recibe dos listas independientes. Las une, las ordena por (línea, columna) para imprimirlas
en el orden en que aparecen en el código y muestra un resumen final. Los tokens
solo se listan con la opción `--tokens`; los errores se imprimen siempre. Fuerza la
salida a UTF-8 para que la consola de Windows imprima `Línea` y `LÉXICO`. Termina
con código 0 si no hubo errores y 1 si los hubo.

## 5. Manejo de errores léxicos

El análisis nunca se detiene: cada error se registra y el lexer sigue.

| Error | Mensaje | Ejemplo |
|-------|---------|---------|
| Carácter fuera del alfabeto | `Carácter no reconocido` | `$`, `#`, `@`, `!` suelto |
| Cadena sin cerrar (hasta fin de línea) | `Cadena sin cerrar` | `"hola` |
| Comentario multilínea sin cerrar | `Comentario multilínea sin cerrar` | `/* texto` |
| Número pegado a letras | `Número mal formado` | `12abc` |

## 6. Formato de salida

Con `--tokens`:

```
=== ANÁLISIS LÉXICO ===
[TOKEN] Tipo: PR_INT          | Lexema: 'int'       | Posición: [Línea 2, Col 1]
[ERROR LÉXICO] Carácter no reconocido '$' en Posición: [Línea 2, Col 14]
```

Las columnas del tipo y del lexema van alineadas. Al final se imprime un resumen: `Tokens: N | Errores léxicos: M`.

Ejemplo real con `python main.py tests/presentacion/error_lexico.txt --tokens`
(fragmento):

```
[TOKEN] Tipo: PR_INT          | Lexema: 'int'       | Posición: [Línea 2, Col 1]
[TOKEN] Tipo: ID              | Lexema: 'limite'    | Posición: [Línea 2, Col 5]
[TOKEN] Tipo: OP_ASSIGN       | Lexema: '='         | Posición: [Línea 2, Col 12]
[ERROR LÉXICO] Carácter no reconocido '$' en Posición: [Línea 2, Col 14]
[TOKEN] Tipo: INT_LITERAL     | Lexema: '100'       | Posición: [Línea 2, Col 16]
[TOKEN] Tipo: DELIM_SEMICOLON | Lexema: ';'         | Posición: [Línea 2, Col 19]
...
[ERROR LÉXICO] Número mal formado '12abc' en Posición: [Línea 4, Col 13]
[ERROR LÉXICO] Cadena sin cerrar '"hola sin cerrar;' en Posición: [Línea 5, Col 17]
...
Tokens: 36 | Errores léxicos: 6
```

## 7. Casos de prueba

| Archivo | Qué cubre | Resultado esperado |
|---------|-----------|--------------------|
| `tests/caso_valido_completo.txt` | Palabras reservadas, identificadores, literales, operadores, delimitadores, comentarios `//` y `/* */`, función, `if`/`else`, `while` y `for` | 182 tokens, 0 errores |
| `tests/presentacion/error_lexico.txt` | `$`, `12abc`, cadena sin cerrar, `#`, `@` y comentario sin cerrar | 36 tokens, 6 errores; el análisis llega al final del archivo |
| `tests/presentacion/error_sintactico.txt` | `$`, `@` y `#` junto a los errores sintácticos | 3 errores léxicos |

```bash
python main.py tests/caso_valido_completo.txt --tokens
python main.py tests/presentacion/error_lexico.txt --tokens
```

## 8. Decisiones de diseño y limitaciones

**Base:** se partió de la plantilla `lexer.py` entregada (estructuras,
`TOKEN_SPECIFICATION`, `KEYWORD_MAP` y el bucle de `tokenize()`). Se completaron
sus `TODO` y se agregó lo siguiente:

- Se completaron las palabras reservadas del enunciado (`if`, `else`, `while`,
  `return`) y se agregaron `string`, `void` y `for`, porque la Fase 2 las
  necesita.
- Tipos de token específicos: `OP_ARIT` y seis `DELIM_*`.
- Errores extra: comentario sin cerrar y número mal formado.
- Escapes dentro de las cadenas (`\"`).

**Limitaciones conocidas:**

- Las cadenas usan solo comillas dobles y no pueden ocupar varias líneas.
- Los flotantes exigen dígitos a ambos lados del punto (`.5` y `5.` no son
  flotantes). No hay notación científica (`1e5` se reporta como número mal formado).
- Los identificadores solo admiten letras ASCII, dígitos y `_`.
- Una cadena que termina en `\` justo antes del salto de línea genera dos
  errores (cadena sin cerrar y carácter `\`).
