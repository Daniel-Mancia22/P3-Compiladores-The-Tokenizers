# Fase 4 – Código intermedio y MIPS (documentación técnica)

Generador de código escrito sobre las plantillas `intermedio.py` y `mips.py`.
Recibe el AST decorado por la Fase 3, produce cuádruplos y los traduce a
ensamblador MIPS32 para MARS 4.5. Ver también el [enunciado](ASSIGNMENT.md), el
[README principal](../../README.md) y la
[documentación de la Fase 3](../phase-3/TECHNICAL-DOCS.md).

## 1. Objetivo y alcance

Convertir un programa sin errores de análisis en un archivo `.asm` ejecutable.
El código intermedio maneja `int`, `float` y `string`; MIPS traduce datos `int`,
`float` (extra opcional) y textos fijos dentro de `imprimir`.

| Archivo | Contenido |
|---------|-----------|
| `intermedio.py` | `Quad`, `IntermediateCodeGenerator`, `format_code`, `format_quads` |
| `mips.py` | `MipsGenerator`, `MipsError` y las rutinas de apoyo (runtime) |
| `main.py` | Imprime el código intermedio y guarda el `.asm` |
| `tests/test_generacion.py` | Pruebas automáticas |

## 2. Requisitos y cumplimiento

| Requisito | Dónde se cumple |
|-----------|-----------------|
| Cuádruplos y temporales | `Quad`, `emit`, `new_temp`, `new_label` |
| Conversiones `int` -> `float` | `convert` |
| `if`, `while`, `for` | `stmt_If`, `stmt_While`, `stmt_For` |
| Argumentos antes que los `param` | `call` |
| Valor por defecto de las variables | `stmt_Declaracion` y `DEFAULTS` |
| Renombrado de variables ocultas | `declare`, `resolve` |
| Tipos por función para MIPS | `types`, `return_types` |
| Operaciones, comparaciones y menos unario | `MipsGenerator.binary`, `translate` |
| `if_false` | `MipsGenerator.translate` |
| División entre cero | `binary` y `__err_div` |
| Extra: `float` en MIPS | `binary_float`, `jump_if_zero`, `FLOAT_OPS`, `FLOAT_CMP` |
| Opciones `--cuadruplos` y `--asm` | `main.py` |

## 3. Código intermedio

`generate` emite primero el código global, después `call main, 0` (si existe
`main`) y `halt`, y al final cada función. Cada sentencia tiene su método
`stmt_<Tipo>` y cada expresión devuelve el operando donde queda su resultado.

| Nodo | Qué se emite |
|------|--------------|
| `Declaracion` | el valor (o el valor por defecto) y `=` |
| `Asignacion` | el valor y `=`; el resultado es la variable |
| `OpBinaria` | convierte a `float` si se mezclan tipos; temporal nuevo |
| `OpUnaria` | `neg` en un temporal nuevo |
| `Llamada` | evalúa todos los argumentos, un `param` por cada uno y `call` |
| `Return` | convierte al tipo de la función y `return` |
| `Bloque` | abre un ámbito de nombres y lo cierra |
| `If` | `if_false` hacia el `else` o el final; con `else`, un `goto` al final |
| `While` | etiqueta, condición, `if_false`, cuerpo, `goto` |
| `For` | inicio, etiqueta, condición, cuerpo, paso, `goto`; ámbito propio |

**Nombres.** `declare` agrega un número (`x.1`) cuando la variable oculta a otra
que está visible o a una global, cuando su nombre parece un temporal (`t1`) y
cuando la función ya usó ese nombre con otro tipo en un bloque anterior.

## 4. Generación de MIPS

El `.asm` tiene la sección `.data` (globales `g_<nombre>`, textos `str<n>`,
mensajes de error), el punto de entrada `main:` con el código global, las
funciones `f_<nombre>` y las rutinas de apoyo.

- **Registro de activación.** Los parámetros quedan en desplazamientos positivos
  desde `$fp` (los puso el llamador); las locales y temporales, en negativos.
  Cada valor ocupa 8 bytes. El diagrama está en el
  [README](../../README.md#convención-de-llamadas-y-registro-de-activación).
- **Código global.** Sus temporales también viven en la pila; las variables
  globales, en `.data`.
- **Operaciones.** `binary` carga los operandos en `$t0` y `$t1`, opera y guarda.
  `INT_OPS` relaciona cada operador con su instrucción; `/` comprueba antes el
  divisor.
- **`float` (extra).** Si el operando es `float`, `binary` pasa a
  `binary_float`, que carga los dos `double` en `$f0` y `$f2` y usa `FLOAT_OPS`
  (`add.d`, `sub.d`, `mul.d`, `div.d`). Las comparaciones (`FLOAT_CMP`) usan
  `c.lt.d`, `c.le.d` o `c.eq.d` y dejan 1 o 0 en `$t0` con `movf`/`movt`; `>` y
  `>=` intercambian los operandos. El menos unario usa `neg.d`, e `if_false` y la
  división comparan contra `0.0` con `jump_if_zero`.
- **Tipos no soportados.** `require_number` lanza `MipsError` ante una operación,
  un menos unario o una condición con `string`.
- **Ya resuelto en la plantilla.** Copia, `itof`, `param`, `call`, `return`,
  `imprimir`, prólogo, epílogo y runtime.

## 5. Errores de ejecución

| Error | Cómo se detecta |
|-------|-----------------|
| División entre cero | `beq $t1, $zero, __err_div` antes de cada `div`; con `float`, `c.eq.d` contra `0.0` y `bc1t __err_div` |
| Más de 1000 llamadas anidadas | el prólogo cuenta en `__depth` |
| Función no `void` sin `return` | al llegar a `end_func` |

Cada uno imprime su mensaje y termina el programa.

## 6. Integración con `main.py`

La generación solo corre si no hubo errores. `run_intermediate` imprime el código
(y la tabla con `--cuadruplos`); `run_mips` guarda el `.asm` junto al fuente y lo
imprime con `--asm`. Un `MipsError` o un fallo al escribir se muestra como mensaje
y el compilador termina con código 1, sin traceback.

## 7. Salida

Final de `python main.py tests/caso_valido.txt`:

```
=== CÓDIGO MIPS ===
Ensamblador generado: tests/caso_valido.asm (365 líneas)
Para ejecutarlo:  java -jar Mars4_5.jar nc tests/caso_valido.asm

Resultado: COMPILACIÓN EXITOSA
```

Programa que concatena `string` (no se traduce a MIPS):

```
=== CÓDIGO MIPS ===
Error: la generación de MIPS no soporta la operación '+' con string
Resultado: 1 error(es) encontrados
```

## 8. Pruebas

```bash
python -m unittest discover -s tests -v
```

| Prueba de `test_generacion.py` | Verifica |
|--------------------------------|----------|
| `test_codigo_intermedio` | Primeras instrucciones de `caso_valido.txt` |
| `test_ensamblador_entregado_al_dia` | `caso_valido.asm` coincide con el generado |
| `test_ceros_a_la_izquierda` | `010` se carga como 10, no como octal |
| `test_float_usa_double` | Las operaciones `float` usan instrucciones `.d` |
| `test_string_no_soportado` | Concatenar `string` da `MipsError` |
| `test_salidas` | Salida en MARS de los ocho casos ejecutables (incluye `caso_float.txt`) |
| `test_operaciones_float` | En MARS: cada operación `float`, comparaciones, menos unario, condiciones y división entre `0.0` |

`test_salidas` necesita Java y `Mars4_5.jar` (en `../herramientas/` o en la
variable `MARS_JAR`); si no están, se omite. Si se cambia `mips.py`, hay que
volver a generar `tests/caso_valido.asm`.

## 9. Decisiones y limitaciones

- **`float` en MIPS (extra).** Se implementó con `double`. La división entre
  `0.0` se trata como error de ejecución, igual que con `int`, en vez de dar
  infinito.
- **Sin operaciones con `string` en MIPS.** Es un extra opcional que no se hizo;
  `__concat` y `__strequal` siguen en el runtime de la plantilla.
- **Sin asignación de registros ni optimización.** Cada cuádruplo lee y escribe
  en memoria, como pide el enunciado.
- **Desbordamiento aritmético.** `add` y `sub` detienen el programa en MARS con
  `arithmetic overflow`; `mul` recorta el resultado a 32 bits.
- **Constantes mayores que `int`.** No llegan a MIPS: la Fase 3 las reporta como
  error.
- **Nombres `x` y `x_ret`.** Si existen ambas funciones, MARS rechaza el `.asm`
  porque la etiqueta del epílogo de `x` se repite.
- **`main` con parámetros.** Se llama sin argumentos, así que no reciben un valor
  definido.
- **Asignación dentro de los argumentos.** En `imprimir(x, x = 5)` se imprime
  `5 5`, porque el `param` se emite después de evaluar todos.
