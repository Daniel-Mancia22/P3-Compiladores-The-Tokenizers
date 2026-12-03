# Proyecto final: Compiladores – Fase 3: Análisis semántico

> Indicaciones dadas para el entregable 3. Lo implementado se describe en la
> [documentación técnica](TECHNICAL-DOCS.md).

## Objetivo

Diseñar e implementar un Analizador Semántico en Python que recorra el Árbol de
Sintaxis Abstracta (AST) producido por el Analizador Sintáctico de la Fase 2,
construya una Tabla de Símbolos con manejo de ámbitos, verifique la
compatibilidad de tipos y el uso correcto de variables y funciones, y reporte los
errores semánticos encontrados junto con su ubicación exacta (línea y columna).

## Requerimientos de implementación

### Lenguaje y restricciones

- Desarrollado exclusivamente en Python.
- Debe ser una implementación propia. **PROHIBIDO** usar librerías de terceros.
- Debe reutilizar el Analizador Léxico (`lexer.py`) y el Analizador Sintáctico
  (`sintactico.py`) de las fases anteriores.

### Entrada y procesamiento

- El programa debe recibir la ruta de un archivo de texto por línea de comandos
  (`sys.argv`).
- Se ejecutan en orden: análisis léxico, sintáctico y semántico.
- El análisis semántico solo se ejecuta si no hubo errores léxicos ni
  sintácticos. En caso contrario se imprime:
  `Análisis semántico omitido: corrija primero los errores anteriores.`
- El analizador recorre el AST (por ejemplo, con un método por cada tipo de nodo:
  `visit_If`, `visit_Asignacion`, etc.) usando la línea y columna guardadas en
  cada nodo para reportar errores.

### Tabla de símbolos y ámbitos

- Cada símbolo registra: nombre, categoría (`variable`, `parametro` o
  `funcion`), tipo, ámbito y línea de declaración.
- Para las funciones se registra además el tipo de retorno y la lista de tipos de
  sus parámetros.
- Ámbitos anidados (pila de ámbitos):
  - global: variables y funciones declaradas fuera de toda función;
  - de función: sus parámetros y variables locales;
  - cada bloque `{ }` y cada `for` abre uno nuevo, que se cierra al terminar.
- La búsqueda de un nombre va del ámbito actual hacia afuera, hasta el global.
- Se permite declarar en un ámbito interno una variable con el mismo nombre que
  una externa (ocultamiento).
- Una función debe declararse antes de ser llamada. Se permite la recursión (la
  función se registra antes de analizar su cuerpo).
- `imprimir(...)` está predefinida: acepta cualquier cantidad de argumentos de
  cualquier tipo y es `void`.

### Sistema de tipos

Tipos: `int`, `float`, `string` y `void` (solo como tipo de retorno).

| Caso | Regla |
|------|-------|
| `int (+ - * /) int` | `int` |
| `int (+ - * /) float`, `float (+ - * /) float` | `float` |
| `string + string` | `string` (concatenación) |
| Otra combinación con `string` | error |
| Relacionales e igualdad entre numéricos | `int` (1 verdadero, 0 falso) |
| `string == string`, `string != string` | `int` |
| `string` con `<` `>` `<=` `>=`, o comparado con un número | error |
| Menos unario | solo `int` o `float` |
| `int <- int`, `float <- int/float`, `string <- string` | válido |
| `int <- float`, o cualquier mezcla con `string` | error |
| Condiciones de `if`, `while` y `for` | numéricas |

### Verificaciones obligatorias

1. Variable o función usada sin haber sido declarada.
2. Variable, parámetro o función declarada dos veces en el mismo ámbito.
3. Asignación o inicialización con tipos incompatibles.
4. Operación con operandos de tipos incompatibles.
5. Llamada a función con una cantidad incorrecta de argumentos.
6. `return` con valor en una función `void`, o sin valor en una que no lo es.

### Manejo de errores

- El programa no se detiene ante un error: lo reporta y continúa.
- Una expresión con error toma el tipo `error`, y las operaciones con `error` no
  generan mensajes nuevos.

## Salida esperada

```
[ERROR SEMÁNTICO] <mensaje> en Posición: [Línea L, Col C]
```

Al terminar se imprime la tabla de símbolos con **todos** los símbolos declarados
(incluidos los de ámbitos ya cerrados) y el resumen:

```
Errores semánticos: N
Resultado: COMPILACIÓN EXITOSA      (o bien: Resultado: N error(es) encontrados)
```

### Ejemplo 1: programa con errores

El programa está en
[`error_semantico.txt`](../../tests/presentacion/error_semantico.txt).

```
=== ANÁLISIS SEMÁNTICO ===
[ERROR SEMÁNTICO] La función 'saludar' es de tipo 'void' y no puede retornar un valor en Posición: [Línea 10, Col 5]
[ERROR SEMÁNTICO] Variable 'contador' ya declarada en este ámbito (Línea 14) en Posición: [Línea 16, Col 9]
[ERROR SEMÁNTICO] Variable 'cantidad' no declarada en Posición: [Línea 17, Col 22]
[ERROR SEMÁNTICO] Tipos incompatibles: no se puede asignar 'string' a 'contador' de tipo 'int' en Posición: [Línea 18, Col 5]
[ERROR SEMÁNTICO] Operador '-' no aplicable entre 'string' y 'string' en Posición: [Línea 19, Col 21]
[ERROR SEMÁNTICO] La función 'duplicar' espera 1 argumento(s) pero recibió 2 en Posición: [Línea 20, Col 5]
[ERROR SEMÁNTICO] La función 'saludar' es de tipo 'void' y no puede usarse en una expresión en Posición: [Línea 21, Col 13]
[ERROR SEMÁNTICO] La condición del 'if' debe ser numérica, se encontró 'string' en Posición: [Línea 22, Col 9]
[ERROR SEMÁNTICO] Función 'edad' no declarada en Posición: [Línea 23, Col 5]
[ERROR SEMÁNTICO] La función 'main' debe retornar un valor de tipo 'int' en Posición: [Línea 24, Col 5]
```

Notas del enunciado: los errores de las líneas 21 y 22 son verificaciones
opcionales; la línea 14 no es error (oculta a la global); la línea 17 genera un
solo error; la posición de cada error es la del nodo del AST correspondiente.

### Ejemplo 2: programa correcto

Las primeras 19 líneas de
[`caso_valido_semantico.txt`](../../tests/caso_valido_semantico.txt). Sus nueve
primeras filas de la tabla:

```
Nombre             | Categoría  | Tipo            | Ámbito               | Línea
-------------------+------------+-----------------+----------------------+------
tasa               | variable   | float           | global               | 1
calcularImpuesto   | funcion    | float(float)    | global               | 3
monto              | parametro  | float           | calcularImpuesto     | 3
main               | funcion    | int()           | global               | 7
cantidad           | variable   | int             | main                 | 8
precio             | variable   | float           | main                 | 9
total              | variable   | float           | main                 | 10
mensaje            | variable   | string          | main                 | 11
descuento          | variable   | float           | main > bloque L12    | 13
```

## Entregables

- **Código fuente:** `main.py` (léxico → sintáctico → semántico), `lexer.py`,
  `sintactico.py` y `semantico.py` (plantilla completada).
- **Casos de prueba (`/tests`):**
  - `caso_valido.txt`: programa correcto con variables globales y locales,
    ocultamiento, funciones con parámetros, recursión, promoción `int -> float` y
    concatenación de cadenas.
  - `caso_error.txt`: al menos un error de cada verificación obligatoria, todos
    en una sola ejecución.
  - Los casos válidos de la Fase 2 deben seguir pasando.
- **Documentación (`README.md`):** reglas de tipos, manejo de ámbitos, lista de
  verificaciones implementadas y ejemplos de salida.

## Extras opcionales

- Verificaciones: condición no numérica; argumentos de tipo incompatible;
  función `void` dentro de una expresión; `return` con tipo incompatible; usar
  una variable como función o una función como variable.
- Advertencias `[ADVERTENCIA]`: variables sin usar, usadas antes de recibir un
  valor y división entre la constante 0.
- Opción `--ast` que muestre el tipo de cada expresión.
