# Fase 2 – Análisis sintáctico (documentación técnica)

Documentación de lo implementado en la Fase 2: un analizador sintáctico (parser)
descendente recursivo escrito a mano sobre la plantilla `sintactico.py`. Consume
los tokens de la Fase 1, construye un Árbol de Sintaxis Abstracta (AST) y reporta
errores sintácticos con recuperación en modo pánico. Ver también el
[enunciado](ASSIGNMENT.md), la [gramática](../../GRAMATICA.md), el
[README principal](../../README.md) y la
[documentación de la Fase 1](../phase-1/TECHNICAL-DOCS.md).

## 1. Objetivo y alcance

Verificar que la lista de tokens de `Lexer(code).tokenize()` cumpla la gramática
del lenguaje, construir su AST y reportar **todos** los errores sintácticos
encontrados (con línea y columna) sin detenerse en el primero.

Alcance de esta fase: solo análisis sintáctico. La verificación de tipos y de
declaración de variables corresponde a la Fase 3.

Archivos de la fase:

| Archivo | Contenido |
|---------|-----------|
| `sintactico.py` | `ASTNode`, `ParseError` y `Parser`; recuperación de errores |
| `main.py` | Ejecuta léxico y sintáctico e imprime resultados |
| `GRAMATICA.md` | Gramática, precedencia y puntos de sincronización |
| `tests/test_sintactico.py` | Pruebas automáticas con `unittest` |
| `tests/presentacion/error_sintactico.txt` | Caso con errores sintácticos intencionales |

> El módulo se llama `sintactico.py` y no `parser.py` porque en Python 3.8 y
> 3.9 existe un módulo estándar con ese nombre.

## 2. Requisitos y cumplimiento

| Requisito | Dónde se cumple |
|-----------|-----------------|
| Solo Python, sin librerías de análisis | `sintactico.py` |
| Descendente recursivo, un método por regla | clase `Parser` |
| Reutiliza el lexer de la Fase 1 | `main.py` |
| Lookahead máximo de 2 tokens | `peek()` |
| Precedencia y asociatividad en la gramática | `assignment` … `primary` |
| Declaraciones, asignaciones, expresiones | `declaration`, `assignment` |
| `if`, `else`, `while`, `for`, bloques | `*_statement`, `block` |
| Funciones, parámetros, llamadas, `return` | `function`, `parameters`, `call`, `return_statement` |
| AST con línea y columna, impreso con sangría | `ASTNode.pretty` |
| Mensajes "se esperaba / se encontró" | `expect`, `error` |
| Modo pánico | `recover`, `synchronize` |
| `GRAMATICA.md` y casos de prueba | raíz y `tests/` |

## 3. Gramática, precedencia y asociatividad

La gramática completa en EBNF está en [`GRAMATICA.md`](../../GRAMATICA.md). La
precedencia está codificada en su estructura: cada nivel se define en términos del
nivel inmediatamente superior (más fuerte).

| Nivel (de menor a mayor) | Operadores | Asociatividad |
|--------------------------|------------|---------------|
| Asignación | `=` | Derecha (`a = b = 1` → `a = (b = 1)`) |
| Igualdad | `==` `!=` | Izquierda |
| Relacional | `<` `>` `<=` `>=` | Izquierda |
| Aditivo | `+` `-` | Izquierda |
| Multiplicativo | `*` `/` | Izquierda |
| Unario | `-` (prefijo) | Derecha |
| Llamada / primaria | `f(...)`, literales, `( ... )` | — |

```mermaid
flowchart TD
    E["assignment<br/>="] --> Q["equality<br/>== !="]
    Q --> R["relational<br/>&lt; &gt; &lt;= &gt;="]
    R --> A["additive<br/>+ -"]
    A --> M["multiplicative<br/>* /"]
    M --> U["unary<br/>- prefijo"]
    U --> P["primary<br/>literal, ID, ( expr )"]
    P --> C["call<br/>f(args)"]
    P -. paréntesis .-> E
```

Los paréntesis vuelven a empezar desde el nivel más bajo, por eso permiten
alterar la precedencia: `(a + b) * 2` produce un árbol distinto de
`a + b * 2`.

## 4. Nodos del AST

Todos son instancias de `ASTNode(kind, value, children, line, column)`; la línea
y la columna son las del token de origen.

| Nodo | `value` | Hijos |
|------|---------|-------|
| `Programa` | — | funciones y sentencias |
| `Funcion` | `"tipo nombre"` | `Parametros`, `Bloque` |
| `Parametros` | — | `Parametro` |
| `Parametro` | `"tipo nombre"` | — |
| `Declaracion` | tipo | `Variable` |
| `Variable` | nombre | valor inicial (opcional) |
| `Bloque` | — | sentencias |
| `If` | — | `Condicion`, `Entonces`, `SiNo` (opcional) |
| `While` | — | `Condicion`, cuerpo |
| `For` | — | `Inicio`, `Condicion`, `Paso` (opcionales), cuerpo |
| `Return` | — | expresión (opcional) |
| `SentenciaExpresion` | — | expresión |
| `SentenciaVacia` | — | — |
| `Asignacion` | variable | expresión |
| `OpBinaria` | operador | izquierda, derecha |
| `OpUnaria` | `-` | operando |
| `Llamada` | función | argumentos |
| `Identificador`, `Entero`, `Flotante`, `Cadena` | lexema | — |

Estos nombres son los que esperan las plantillas de las fases 3 y 4.

`Asignacion` guarda el nombre de la variable en `value` y no como un hijo
`Identificador`, porque el lado izquierdo solo puede ser una variable.

El método `pretty()` recorre el árbol y lo devuelve como texto, un nodo por línea,
con sangría según la profundidad.

## 5. Diseño del parser

```mermaid
flowchart TD
    P[parse] --> R[recover]
    R --> D{¿tipo ID '(' ?}
    D -- Sí --> F[function]
    D -- No --> S[statement]
    S --> E[expression]
    F --> B[block]
    B --> R
    R -- ParseError --> Y[synchronize]
```

### Utilidades básicas

El parser mantiene un índice `pos` sobre la lista de tokens. Al construirse,
agrega un token especial `EOF` al final para no salirse nunca de la lista.

| Método | Función |
|--------|---------|
| `current` | Token actual, sin consumirlo |
| `peek(k)` | Token que está `k` posiciones adelante |
| `check(*lexemas)` | ¿El token actual es alguno de esos lexemas? No consume |
| `at_end()` | ¿Se llegó a `EOF`? |
| `advance()` | Devuelve el token actual y avanza (no pasa de `EOF`) |
| `expect(lexema, contexto)` | Exige el lexema; si no está, lanza `ParseError` |
| `expect_id(contexto)` | Exige un identificador |
| `error(mensaje, token)` | Crea un `ParseError` con la posición del token |
| `describe(token)` | Texto del token para los mensajes (o `fin de archivo`) |

`check` compara por lexema, así que operadores, delimitadores y palabras
reservadas no dependen del nombre del tipo de token. Identificadores y literales
se distinguen por tipo (`ID`, `INT_LITERAL`, `FLOAT_LITERAL`, `STRING_LITERAL`).

### Una función por regla

Cada regla de la gramática es un método: `declaration_or_statement`, `function`,
`parameters`, `parameter`, `statement`, `declaration`, `variable`, `block`,
`if_statement`, `while_statement`, `for_statement`, `for_init`,
`return_statement`, `empty_statement`, `expression_statement`, y un método por
nivel de expresión (`expression`, `assignment`, `equality`, `relational`,
`additive`, `multiplicative`, `unary`, `primary`, `call`).

Los cuatro niveles binarios comparten `left_associative`:

```
nodo = siguiente_nivel()
mientras el token actual sea un operador de este nivel:
    op = consumir operador
    nodo = OpBinaria(op, nodo, siguiente_nivel())
devolver nodo
```

El ciclo es lo que produce la asociatividad a la izquierda: `10 - 4 - 3` se
interpreta como `(10 - 4) - 3`.

`assignment` es recursivo por la derecha: si ve `ID =`, consume ambos y se llama
a sí mismo para el lado derecho.

### Detalles de las sentencias

- `else` se une al `if` más cercano; `else if` funciona sin código especial
  porque el cuerpo del `else` es cualquier sentencia, incluido otro `if`.
- Las tres partes del `for` son opcionales (`for (;;)`), y la primera puede ser
  una declaración (`for (int i = 0; ...)`), caso en el que `declaration` ya
  consume su propio `;`.
- `int a = 1, b;` genera un solo nodo `Declaracion` con dos hijos `Variable`.

## 6. Manejo de errores

Un error sintáctico lanza `ParseError(mensaje, línea, columna)` y se imprime así:

```
[ERROR SINTÁCTICO] Se esperaba ';' al final de la declaración pero se encontró 'int' en Posición: [Línea 2, Col 10]
```

Cuando falta un `;` o un `)`, la posición señalada es la que sigue al token
anterior, es decir, donde debía escribirse.

### Recuperación en modo pánico

El error se **atrapa** en `recover`, que se usa en los dos puntos donde es posible
reanudar: el ciclo de `parse()` (nivel global) y el ciclo de `block()`. Allí se
guarda en `self.errors` y `synchronize` descarta tokens hasta un punto seguro:

- justo **después de un `;`**,
- justo **antes** de `{` o `}`,
- justo **antes** de un token que inicia sentencia (`int`, `float`, `string`,
  `void`, `if`, `while`, `for`, `return`), o
- el fin del archivo.

```mermaid
flowchart TD
    S(["Error sintáctico atrapado"]) --> G["Guardar en self.errors"]
    G --> A{"¿Se consumió algún token?"}
    A -- "No" --> X["Avanzar un token"]
    A -- "Sí" --> H
    X --> H{"¿Falló el encabezado de un for?"}
    H -- "Sí" --> K["Saltar hasta cerrar sus paréntesis<br/>(o hasta una llave)"]
    K --> F(["Continuar con la siguiente sentencia"])
    H -- "No" --> L{"¿Token actual es llave,<br/>inicio de sentencia o EOF?"}
    L -- "Sí" --> F
    L -- "No" --> M{"¿El anterior fue ';'?"}
    M -- "Sí" --> F
    M -- "No" --> N["Consumir token"]
    N --> L
```

Dos protecciones evitan problemas típicos de la recuperación:

1. **Avance garantizado.** Si la regla falló sin consumir ningún token (por
   ejemplo, un `}` sobrante a nivel global), `synchronize` avanza uno. Sin esto
   el parser fallaría indefinidamente en el mismo token.
2. **Encabezado del `for`.** Sus dos `;` no son puntos seguros: si el error está
   en el encabezado, se salta completo (`skip_header`) para no generar errores en
   cadena.

### Tipos de error

| Error | Ejemplo de mensaje |
|-------|--------------------|
| `;` faltante | `Se esperaba ';' al final de la declaración pero se encontró 'int'` |
| `)` faltante | `Se esperaba ')' al cerrar la condición del 'if' pero se encontró '{'` |
| Expresión incompleta | `Se esperaba una expresión pero se encontró ';'` |
| Parámetro sin tipo | `Se esperaba el tipo del parámetro pero se encontró '{'` |
| Asignación inválida | `Se esperaba una variable a la izquierda de '=' pero se encontró una expresión` |
| Llave sin cerrar | `Se esperaba '}' para cerrar el bloque pero se encontró fin de archivo` |
| `else` suelto | `'else' sin 'if' correspondiente` |

## 7. Integración con el analizador léxico

`main.py` ejecuta primero el léxico (Fase 1) e imprime los errores léxicos (y los
tokens con `--tokens`); luego pasa la lista de tokens válidos al parser e imprime
los errores sintácticos. El AST se imprime con `--ast` y solo si no hubo errores
sintácticos. Después corre la
[Fase 3](../phase-3/TECHNICAL-DOCS.md) y al final se imprime el resultado, con
código 0 sin errores o 1 con errores.

## 8. Salida

Programa válido (`int x = factorial(5);`) con `--ast`, después de la salida léxica:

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

Con errores no se imprime el AST:

```
=== ANÁLISIS SINTÁCTICO ===
[ERROR SINTÁCTICO] Se esperaba ';' al final de la declaración pero se encontró 'int' en Posición: [Línea 1, Col 10]
[ERROR SINTÁCTICO] Se esperaba ')' al cerrar la condición del 'if' pero se encontró '{' en Posición: [Línea 3, Col 10]
[ERROR SINTÁCTICO] 'else' sin 'if' correspondiente en Posición: [Línea 4, Col 1]
Errores sintácticos: 3
```

## 9. Pruebas

### Casos de prueba

| Archivo en `tests/` | Resultado esperado |
|---------------------|--------------------|
| `caso_valido_completo.txt` | Programa completo: 0 errores (AST con `--ast`) |
| `caso_valido_expresiones.txt` | Precedencia, asociatividad y paréntesis: 0 errores |
| `caso_valido_control.txt` | Estructuras de control anidadas: 0 errores |
| `caso_valido_funciones.txt` | Funciones, parámetros y llamadas: 0 errores |
| `presentacion/error_sintactico.txt` | 8 errores sintácticos en una ejecución (y 3 léxicos) |

Errores sintácticos esperados en `error_sintactico.txt`:

| Línea, Col | Error detectado |
|------------|-----------------|
| 2, 10 | Falta `;` al final de la declaración |
| 4, 17 | Falta `)` al cerrar la expresión |
| 5, 9 | Parámetro sin tipo (se encontró `{`) |
| 9, 14 | Falta `)` en la condición del `if` |
| 12, 9 | Falta una expresión (se encontró `;`) |
| 13, 7 | El lado izquierdo de `=` no es una variable |
| 17, 1 | Llave `}` sobrante |
| 19, 1 | `else` sin `if` |

### Pruebas automáticas

```bash
python -m unittest discover -s tests -v
```

| Prueba | Verifica |
|--------|----------|
| `test_casos_de_referencia` | Los 4 casos válidos producen 0 errores |
| `test_precedencia` | En `c = a + b * 4`, la suma es la raíz y el producto queda debajo |
| `test_asignacion_asociativa_a_la_derecha` | `a = b = c = 0` anida hacia la derecha |
| `test_declaracion_multiple` | `float a = 1.5, b;` produce dos `Variable` |
| `test_falta_punto_y_coma` | Un `;` faltante genera 1 error en la posición correcta |
| `test_recuperacion_continua` | Dos errores en líneas distintas se reportan ambos |
| `test_asignacion_invalida` | `3 = a;` genera un error |
| `test_llave_sin_cerrar` | Un bloque sin `}` reporta el error al llegar a fin de archivo |
| `test_else_sin_if` | Mensaje propio para un `else` suelto |
| `test_anidamiento_extremo` | 5000 paréntesis dan un error, no una excepción |
| `test_archivo_error_sintactico` | `error_sintactico.txt` reporta las 8 líneas esperadas |

## 10. Decisiones y limitaciones

- **Errores léxicos y sintácticos.** El lexer descarta los lexemas inválidos, así
  que el parser analiza una lista incompleta. Un error léxico puede producir
  errores sintácticos derivados: `int limite = $ 100;` se analiza como
  `int limite = 100;`, pero `int valor = 12abc;` queda como `int valor = ;` y
  genera además un error sintáctico. Se reportan ambos.
- **Sentencias globales.** Se aceptan en el nivel global (incluido `return`),
  como exigen los casos de referencia.
- **Sin funciones anidadas.** Una función solo puede declararse a nivel global.
- **Cuerpos de `if`, `while` y `for`.** Son cualquier sentencia, incluida una
  declaración sin llaves.
- **Un error por sentencia.** Al sincronizar se descarta el resto de la
  sentencia, así que un segundo error en ella no se reporta.
- **Error derivado con `else`.** Si falta el `)` de un `if` que tiene `else`,
  además se reporta `'else' sin 'if' correspondiente`.
- **Anidamiento extremo.** Miles de niveles se reportan como error en lugar de
  detener el programa con una excepción.
- **Solo sintaxis.** El parser no verifica declaraciones, tipos ni argumentos:
  eso lo hace la [Fase 3](../phase-3/TECHNICAL-DOCS.md).
- **Operadores no soportados.** No existen `&&`, `||`, `!`, `%` ni arreglos: sus
  caracteres se reportan como errores léxicos. Tampoco existe `++`; `i++` es un
  error sintáctico.
