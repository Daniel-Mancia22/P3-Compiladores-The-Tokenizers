# Fase 3 – Análisis semántico (documentación técnica)

Analizador semántico escrito sobre la plantilla `semantico.py`. Recorre el AST de
la Fase 2, construye la tabla de símbolos y verifica tipos, declaraciones,
llamadas y retornos. Ver también el [enunciado](ASSIGNMENT.md), el
[README principal](../../README.md) y la
[documentación de la Fase 2](../phase-2/TECHNICAL-DOCS.md).

## 1. Objetivo y alcance

Reportar en una sola ejecución los errores de significado de un programa
sintácticamente correcto, y dejar el AST anotado con el tipo de cada expresión
para la Fase 4.

| Archivo | Contenido |
|---------|-----------|
| `semantico.py` | `Symbol`, `SemanticError`, `SymbolTable`, reglas de tipos y `SemanticAnalyzer` |
| `main.py` | Ejecuta las tres fases e imprime errores y tabla |
| `tests/test_semantico.py` | Pruebas automáticas |
| `tests/caso_valido_semantico.txt` | Programa correcto |
| `tests/presentacion/error_semantico.txt` | Programa con errores semánticos |

## 2. Requisitos y cumplimiento

| Requisito | Dónde se cumple |
|-----------|-----------------|
| Un método por tipo de nodo | `visit` y `visit_<Tipo>` |
| Pila de ámbitos | `SymbolTable` |
| Ámbitos de función, bloque y `for` | `visit_Funcion`, `visit_Bloque`, `visit_For` |
| Recursión | la función se declara antes de recorrer su cuerpo |
| `imprimir` predefinida | `SemanticAnalyzer.__init__` |
| Reglas de tipos | `assignable`, `binary_result`, `visit_OpUnaria` |
| Sin errores en cascada | tipo `error` |
| Seis verificaciones obligatorias | sección 6 |
| Omitir si hay errores previos | `main.py` |
| Tabla con todos los símbolos | `all_symbols`, `format_table` |

## 3. Tabla de símbolos y ámbitos

Cada `Symbol` guarda `name`, `category`, `type`, `scope`, `line`, y para las
funciones `params` (tipos de sus parámetros) y `variadic`.

`SymbolTable` es una pila de diccionarios:

| Método | Función |
|--------|---------|
| `open_scope` / `close_scope` | Apilan y desapilan un ámbito |
| `declare` | Guarda en el ámbito actual; si el nombre ya estaba, devuelve el anterior |
| `lookup` | Busca desde el ámbito actual hacia el global |

```mermaid
flowchart BT
    F["for / bloque<br/>main &gt; bloque L12"] --> M["función<br/>main: parámetros y locales"]
    M --> G["global<br/>variables, funciones, imprimir"]
```

Al cerrar un ámbito sus nombres dejan de ser visibles, pero siguen en
`all_symbols` para imprimir la tabla completa.

## 4. Sistema de tipos

| Operación | Resultado |
|-----------|-----------|
| `int op int` (`+ - * /`) | `int` |
| `int op float`, `float op float` | `float` |
| `string + string` | `string` |
| Relacionales e igualdad entre numéricos | `int` |
| `string == string`, `string != string` | `int` |
| `-x` con `int` o `float` | el mismo tipo |
| Guardar `int` en `float` | válido |
| Guardar `float` en `int`, o mezclar con `string` | error |
| Condición de `if`, `while`, `for` | debe ser `int` o `float` |

## 5. Diseño del analizador

```mermaid
flowchart TD
    A[analyze] --> V[visit]
    V --> M["visit_&lt;Tipo&gt;"]
    M -- sentencia --> V
    M -- expresión --> T["retorna su tipo<br/>y se anota en node.type"]
```

| Método | Función |
|--------|---------|
| `visit` | Despacha según `node.kind` y anota `node.type` |
| `value` | Tipo de una expresión usada como valor; rechaza llamadas `void` |
| `declare`, `declare_variable` | Declaran y reportan redeclaraciones |
| `variable_type` | Busca una variable y reporta si no se puede usar |
| `check_assignment` | Compatibilidad en asignación e inicialización |
| `find_function`, `check_arguments` | Validan una llamada |
| `visit_Return` | Compara con la función actual (`current_function`) |
| `check_condition` | Condición numérica (ejemplo resuelto de la plantilla) |

Dos detalles de orden:

- En una declaración, el valor inicial se revisa **antes** de declarar el nombre,
  así que `int a = a;` es error si no hay otra `a` visible.
- En una función, el nombre se declara **antes** del cuerpo (recursión), y los
  parámetros y las variables del cuerpo comparten ámbito.

## 6. Verificaciones y mensajes

| # | Verificación | Mensaje |
|---|--------------|---------|
| 1 | Sin declarar | `Variable 'x' no declarada`, `Función 'f' no declarada` |
| 2 | Redeclaración | `Variable 'x' ya declarada en este ámbito (Línea N)` |
| 3 | Asignación | `Tipos incompatibles: no se puede asignar 'string' a 'x' de tipo 'int'` |
| 4 | Operandos | `Operador '-' no aplicable entre 'string' y 'string'` |
| 5 | Argumentos | `La función 'f' espera 1 argumento(s) pero recibió 2` |
| 6 | `return` | `La función 'f' es de tipo 'void' y no puede retornar un valor`, `La función 'f' debe retornar un valor de tipo 'int'` |

Verificaciones adicionales implementadas:

| Verificación | Mensaje |
|--------------|---------|
| Condición no numérica | `La condición del 'if' debe ser numérica, se encontró 'string'` |
| Tipo de argumento | `El argumento 1 de 'f' debe ser 'int', se recibió 'string'` |
| Tipo del `return` | `La función 'f' debe retornar 'int', se encontró 'string'` |
| `void` en una expresión | `La función 'f' es de tipo 'void' y no puede usarse en una expresión` |
| Función usada como variable | `'f' es una función y no puede usarse como variable` |
| Variable usada como función | `'x' no es una función` |
| Variable o parámetro `void` | `'x' no puede ser de tipo 'void'` |
| `return` global | `'return' fuera de una función` |
| Redeclarar `imprimir` en el global | `'imprimir' es una función predefinida` |
| Entero mayor que `2147483647` | `El número 3000000000 está fuera del rango de 'int'` |

## 7. Integración con `main.py`

Si hubo errores léxicos o sintácticos se imprime
`Análisis semántico omitido: corrija primero los errores anteriores.` Si no,
`run_semantic` imprime los errores, la tabla, con `--ast` el árbol decorado
(`OpBinaria: * [float]`) y su total; sin errores sigue la generación de código
intermedio. El resultado final es
`COMPILACIÓN EXITOSA` (código 0) o `N error(es) encontrados` (código 1).

## 8. Salida

```
=== ANÁLISIS SEMÁNTICO ===
[ERROR SEMÁNTICO] Variable 'b' no declarada en Posición: [Línea 1, Col 10]

=== TABLA DE SÍMBOLOS ===
Nombre | Categoría | Tipo   | Ámbito | Línea
-------+-----------+--------+--------+-------
k      | variable  | int    | global | 1

Errores semánticos: 1
Resultado: 1 error(es) encontrados
```

Corresponde al programa `int k = (b + 1) * 2;`.

## 9. Pruebas

```bash
python -m unittest discover -s tests -v
```

| Prueba de `test_semantico.py` | Verifica |
|-------------------------------|----------|
| `test_errores` | Los 10 errores del Ejemplo 1, con posición y mensaje |
| `test_valido_y_tabla_de_simbolos` | El Ejemplo 2 sin errores y sus filas |
| `test_casos_de_la_fase_2` | Los 4 casos válidos siguen pasando |
| `test_sin_errores_en_cascada` | Un solo mensaje para `(b + 1) * 2` |
| `test_variable_en_su_propio_valor` | `int a = a + 1;` es error |
| `test_fuera_de_ambito` | Una variable de bloque no existe fuera |
| `test_parametro_redeclarado` | Parámetro y local comparten ámbito |
| `test_tipo_de_argumento_y_de_retorno` | Los dos errores de tipo |
| `test_tipo_anotado_en_expresiones` | `node.type` queda anotado |
| `test_ast_decorado` | El árbol muestra los tipos solo tras el análisis |
| `test_entero_fuera_de_rango` | Límite de `int`, ceros a la izquierda y miles de dígitos |
| `test_expresion_demasiado_larga` | Un error, no una excepción |

## 10. Decisiones y limitaciones

- **Sin control de `return` en todos los caminos.** Una función no `void` que
  termina sin `return` se detecta en ejecución (Fase 4).
- **Sin advertencias.** No se avisa de variables sin usar ni de división entre
  cero constante.
- **Menor `int`.** `-2147483648` se reporta fuera de rango, porque el literal sin
  el signo ya lo está.
- **Cuerpo sin llaves.** `if (x) int a = 1;` declara `a` en el ámbito actual.
- **Valor inicial y ocultamiento.** En `int x = x;` dentro de una función, la `x`
  de la derecha es la externa, si existe.
- **Expresiones muy largas.** Miles de términos se reportan como estructura
  demasiado anidada.
