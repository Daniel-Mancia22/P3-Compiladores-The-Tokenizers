# Fase 2 – Análisis sintáctico (documentación técnica)

Documentación de lo implementado en la Fase 2: un analizador sintáctico (parser)
descendente recursivo escrito a mano, que consume los tokens de la Fase 1,
construye un Árbol de Sintaxis Abstracta (AST) y reporta errores sintácticos con
recuperación en modo pánico. La visión general del proyecto está en el
[README principal](../../README.md) y el análisis léxico en la
[documentación de la Fase 1](../phase-1/TECHNICAL-DOCS.md).

## 1. Objetivo y alcance

Verificar que la lista de tokens producida por `Lexer(code).tokenize()` cumpla la
gramática del lenguaje, construir su AST y reportar **todos** los errores
sintácticos encontrados (con línea y columna) sin detenerse en el primero.

Alcance de esta fase: solo análisis sintáctico. La verificación de tipos y de
declaración de variables corresponde a una fase posterior (análisis semántico).

Archivos de la fase:

| Archivo | Contenido |
|---------|-----------|
| `syntax_parser.py` | Clases `Parser` y `ParseError`; recuperación de errores |
| `ast_nodes.py` | Nodos del AST (`@dataclass`) y la función `dump()` |
| `main.py` | Ejecuta léxico y sintáctico e imprime resultados |
| `test_parser.py` | Pruebas automáticas con `unittest` |
| `tests/fase2/caso_error_sintactico.txt` | Caso con errores sintácticos intencionales |

> El módulo se llama `syntax_parser.py` y no `parser.py` porque en Python 3.8 y
> 3.9 existe un módulo estándar con ese nombre.

## 2. Gramática del lenguaje (EBNF)

Los terminales son los tipos de token de la Fase 1 (`PR_INT`, `ID`,
`INT_LITERAL`, `OP_REL`, etc.); aquí se escriben con su lexema por legibilidad.

```
programa         → declaracion* EOF

declaracion      → tipo ID ( funcion_resto | var_resto )
funcion_resto    → "(" parametros? ")" bloque
parametros       → tipo ID ( "," tipo ID )*
var_resto        → ( "=" expresion )? ( "," ID ( "=" expresion )? )* ";"
tipo             → "int" | "float" | "string" | "void"

bloque           → "{" sentencia* "}"
sentencia        → tipo ID var_resto
                 | sentencia_simple
sentencia_simple → si | mientras | para | retorno | bloque | expr_stmt
si               → "if" "(" expresion ")" sentencia_simple ( "else" sentencia_simple )?
mientras         → "while" "(" expresion ")" sentencia_simple
para             → "for" "(" ( tipo ID var_resto | expresion? ";" )
                             expresion? ";" expresion? ")" sentencia_simple
retorno          → "return" expresion? ";"
expr_stmt        → expresion ";"

expresion        → relacional ( "=" expresion )?          (la izquierda debe ser ID)
relacional       → aditiva ( OP_REL aditiva )*
aditiva          → multiplicativa ( ( "+" | "-" ) multiplicativa )*
multiplicativa   → unaria ( ( "*" | "/" ) unaria )*
unaria           → "-" unaria | llamada
llamada          → primaria ( "(" argumentos? ")" )?       (solo si la primaria es ID)
argumentos       → expresion ( "," expresion )*
primaria         → INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL | ID
                 | "(" expresion ")"
```

## 3. Precedencia y asociatividad

La precedencia está codificada en la estructura de la gramática: cada nivel se
define en términos del nivel inmediatamente superior (más fuerte).

| Nivel (de menor a mayor) | Operadores | Asociatividad |
|--------------------------|------------|---------------|
| Asignación | `=` | Derecha (`a = b = 1` → `a = (b = 1)`) |
| Relacional | `==` `!=` `<` `>` `<=` `>=` | Izquierda |
| Aditivo | `+` `-` | Izquierda |
| Multiplicativo | `*` `/` | Izquierda |
| Unario | `-` (prefijo) | Derecha |
| Llamada / primaria | `f(...)`, literales, `( ... )` | — |

```mermaid
flowchart TD
    E["expression<br/>asignación"] --> R["relational<br/>OP_REL"]
    R --> A["additive<br/>+ -"]
    A --> M["multiplicative<br/>* /"]
    M --> U["unary<br/>- prefijo"]
    U --> C["call<br/>f(args)"]
    C --> P["primary<br/>literal, ID, ( expr )"]
    P -. paréntesis .-> E
```

Los paréntesis vuelven a empezar desde el nivel más bajo, por eso permiten
alterar la precedencia: `(a + b) * 2` produce un árbol distinto de
`a + b * 2`.

## 4. Nodos del AST

Todos los nodos son `@dataclass` que heredan de `Node`, el cual guarda `line` y
`column` (posición donde aparece el nodo en el código). Los campos propios se
reciben después de esos dos en el constructor.

| Nodo | Campos | Representa |
|------|--------|------------|
| `Program` | `body` | Lista de `VarDecl` y `FunctionDecl` globales |
| `FunctionDecl` | `return_type`, `name`, `params`, `body` | Función; `body` es un `Block` |
| `Param` | `param_type`, `name` | Parámetro de función |
| `VarDecl` | `var_type`, `name`, `init` | Una variable (`init` es `None` si no se inicializa) |
| `Block` | `stmts` | `{ ... }` |
| `If` | `cond`, `then`, `otherwise` | `otherwise` es `None` sin `else` |
| `While` | `cond`, `body` | Ciclo `while` |
| `For` | `init`, `cond`, `step`, `body` | `init` puede ser lista de `VarDecl`, expresión o `None` |
| `Return` | `value` | `None` en `return;` |
| `ExprStmt` | `expr` | Expresión usada como sentencia |
| `Assign` | `name`, `value` | Asignación |
| `BinOp` | `op`, `left`, `right` | Operación binaria (aritmética o relacional) |
| `UnaryOp` | `op`, `operand` | Negación `-x` |
| `Call` | `name`, `args` | Llamada a función |
| `Literal` | `kind`, `value` | `kind` es `INT`, `FLOAT` o `STRING` |
| `Identifier` | `name` | Uso de una variable |

`Assign` guarda `name` como texto y no como un nodo `Identifier`, porque el
lado izquierdo de una asignación solo puede ser una variable.

La función `dump(nodo)` recorre el árbol y lo devuelve como texto, un nodo por
línea, con sangría según la profundidad.

## 5. Diseño del parser

### Utilidades básicas

El parser mantiene un índice `pos` sobre la lista de tokens. Al construirse,
agrega un token especial `EOF` al final para no salirse nunca de la lista.

| Método | Función |
|--------|---------|
| `peek()` | Devuelve el token actual sin consumirlo |
| `advance()` | Devuelve el token actual y avanza (no pasa de `EOF`) |
| `check(*tipos)` | ¿El token actual es de alguno de esos tipos? No consume |
| `match(*tipos)` | Si coincide, consume y devuelve el token; si no, `None` |
| `expect(tipo, descripción)` | Exige el token; si no está, lanza `ParseError` |

### Una función por regla

Cada regla de la gramática es un método: `declaration`, `function_rest`,
`var_decl_rest`, `block`, `statement`, `single_statement`, `if_stmt`,
`while_stmt`, `for_stmt`, `return_stmt`, y un método por nivel de expresión
(`expression`, `relational`, `additive`, `multiplicative`, `unary`, `call`,
`primary`).

Los niveles binarios siguen todos la misma plantilla:

```
nodo = siguiente_nivel()
mientras el token actual sea un operador de este nivel:
    op = consumir operador
    nodo = BinOp(op, nodo, siguiente_nivel())
devolver nodo
```

El ciclo `while` es lo que produce la asociatividad a la izquierda:
`10 - 4 - 3` se interpreta como `(10 - 4) - 3`.

`+`, `-`, `*` y `/` comparten el tipo de token `OP_ARIT`, por lo que el parser
distingue el operador por su lexema (`value`).

### `statement()` devuelve una lista

`int a = 1, b;` declara dos variables y genera dos nodos `VarDecl`. Por eso
`statement()` y `declaration()` devuelven siempre una **lista** de nodos, que
quien las llama incorpora con `extend`. En cambio `single_statement()` devuelve
exactamente un nodo y se usa para el cuerpo de `if`, `while` y `for`.

### Detalles de las sentencias

- `else` se une al `if` más cercano; `else if` funciona sin código especial
  porque el `otherwise` es cualquier sentencia, incluido otro `If`.
- Las tres partes del `for` son opcionales (`for (;;)`), y la primera puede ser
  una declaración (`for (int i = 0; ...)`), caso en el que `var_decl_rest` ya
  consume su propio `;`.

## 6. Manejo de errores

Un error sintáctico lanza `ParseError(mensaje, línea, columna)`. El mensaje tiene
la forma `Se esperaba <algo> pero se encontró '<token>'` (o `fin de archivo`).

### Recuperación en modo pánico

El error se **atrapa** en dos puntos donde es posible reanudar: el ciclo de
`parse()` (declaraciones) y el ciclo de `block()` (sentencias). Allí se guarda
en `self.errors` y se llama a `recover()`, que descarta tokens hasta un punto
seguro:

- justo **después de un `;`**, o
- justo **antes** de un token que inicia sentencia (`int`, `float`, `string`,
  `void`, `if`, `while`, `for`, `return`) o de un `}`.

```mermaid
flowchart TD
    S(["Error sintáctico atrapado"]) --> G["Guardar en self.errors"]
    G --> Y{"¿Token actual es punto seguro<br/>y estamos fuera de llaves?"}
    Y -- "Sí" --> F["Fin de synchronize"]
    Y -- "No" --> A["Consumir token"]
    A --> T{"¿Qué token era?"}
    T -- "{" --> D1["profundidad + 1"]
    T -- "}" --> D2["profundidad - 1<br/>si llegó a 0: fin"]
    T -- "; con profundidad 0" --> F
    T -- "otro" --> Y
    D1 --> Y
    D2 --> Y
    F --> P{"¿Se avanzó respecto<br/>al inicio de la sentencia?"}
    P -- "No" --> X["Forzar avance de un token"]
    P -- "Sí" --> R(["Continuar con la siguiente sentencia"])
    X --> R
```

Dos protecciones evitan problemas típicos de la recuperación:

1. **Salto de bloques completos.** Si durante la descarga aparece un `{`, se
   salta todo el bloque hasta su `}` correspondiente (contando la profundidad).
   Sin esto, un error como `if (a > b {` haría que el `}` del `if` cerrara la
   función por error y se generarían errores en cascada falsos.
2. **Avance garantizado.** Si la recuperación no consumió ningún token (por
   ejemplo, un `}` sobrante a nivel global), `recover()` fuerza el avance de
   uno. Sin esto el parser fallaría indefinidamente en el mismo token.

## 7. Integración con el analizador léxico

`main.py` ejecuta primero el léxico (Fase 1) e imprime tokens y errores
léxicos; luego pasa la lista de tokens válidos al parser, imprime los errores
sintácticos y, **solo si no hubo errores de ningún tipo**, imprime el AST.

Formato de un error sintáctico:

```
[ERROR SINTÁCTICO] Se esperaba ';' pero se encontró 'int' en Posición: [Línea 3, Col 1]
```

## 8. Pruebas

### Casos de prueba

| Archivo | Resultado esperado |
|---------|--------------------|
| `tests/caso_valido.txt` | 129 tokens, 0 errores léxicos, 0 errores sintácticos, 6 declaraciones globales (4 variables y 2 funciones) y AST impreso |
| `tests/fase2/caso_error_sintactico.txt` | 7 errores sintácticos, sin errores en cascada, AST no mostrado |
| `tests/caso_error.txt` | 6 errores léxicos y 5 errores sintácticos derivados (ver sección 9) |

Errores esperados en `caso_error_sintactico.txt`:

| Línea, Col | Error detectado |
|------------|-----------------|
| 3, 1 | Falta `;` (se encontró `int`) |
| 4, 17 | Falta `)` al cerrar la expresión (se encontró `;`) |
| 5, 9 | Falta el tipo del parámetro (se encontró `{`) |
| 9, 15 | Falta `)` después de la condición del `if` (se encontró `{`) |
| 12, 9 | Falta una expresión (se encontró `;`) |
| 13, 7 | El lado izquierdo de `=` debe ser una variable |
| 17, 1 | Declaración inesperada (`}` sobrante) |

### Pruebas automáticas

`test_parser.py` usa `unittest` (biblioteca estándar):

```bash
python -m unittest test_parser -v
```

| Prueba | Verifica |
|--------|----------|
| `test_programa_valido` | `caso_valido.txt` produce 0 errores y 6 declaraciones |
| `test_precedencia` | En `x = a + b * c`, la suma es la raíz y el producto queda debajo |
| `test_declaracion_multiple` | `float a = 1.5, b;` produce dos `VarDecl` |
| `test_falta_punto_y_coma` | Un `;` faltante genera 1 error en la posición correcta |
| `test_recuperacion_continua` | Dos errores en líneas distintas se reportan ambos |
| `test_asignacion_invalida` | `3 = a;` genera un error |
| `test_llave_sin_cerrar` | Un bloque sin `}` reporta el error al llegar a fin de archivo |

## 9. Decisiones y limitaciones

- **Errores léxicos y sintácticos.** El lexer descarta los caracteres y
  lexemas inválidos, por lo que el parser analiza una lista de tokens
  incompleta. Esto puede producir errores sintácticos derivados de un error
  léxico (por ejemplo, `int limite = $ 100;` se analiza como
  `int limite = 100;`; en cambio `int valor = 12abc;` se analiza como
  `int valor = ;` y genera un error sintáctico). Se decidió reportar ambos tipos
  de error en lugar de omitir el análisis sintáctico cuando hay errores léxicos.
- **Sin funciones anidadas.** Una función solo puede declararse a nivel global;
  dentro de un bloque solo se admiten variables y sentencias.
- **Cuerpos de `if`, `while` y `for`.** Deben ser una sentencia (normalmente un
  bloque). No se permite una declaración de variable como cuerpo directo sin
  llaves.
- **Recuperación y bloques saltados.** Cuando la recuperación salta un bloque
  completo, los errores que pudiera haber dentro de él no se reportan.
- **Posición de `;` faltante.** El error se reporta en el token que aparece en
  lugar del `;` esperado (por ejemplo, el `int` de la línea siguiente), no al
  final de la línea anterior.
- **Sin análisis semántico.** No se verifica que las variables estén
  declaradas, que los tipos coincidan ni que las llamadas tengan los argumentos
  correctos.
- **Operadores no soportados.** El lenguaje no incluye `&&`, `||`, `!`, `%`,
  incremento (`++`) ni arreglos; esos caracteres se reportan como errores
  léxicos en la Fase 1.