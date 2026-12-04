# Comandos para la defensa

Lista para copiar y pegar en PowerShell, desde la carpeta del proyecto. Está
ordenada por fase, según lo que la rúbrica dice que se prueba en cada una.

## 0. Al abrir la terminal (una vez)

Recarga el PATH, por si Python se instaló con VS Code abierto:

```powershell
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
```

Guarda la ruta de MARS. Cámbiala si `Mars4_5.jar` está en otra carpeta:

```powershell
$mars = "C:\Users\oscar\OneDrive\Desktop\Laboratorio\herramientas\Mars4_5.jar"
```

Comprueba que todo responde:

```powershell
python --version
```

```powershell
java -version
```

Las dos variables se pierden al cerrar la terminal; en una terminal nueva hay que
volver a pegarlas.

---

## Fase 1: Léxico

Qué se prueba: tokens con `--tokens`; los caracteres inválidos se reportan con su
línea y el análisis continúa.

Tokens de un programa válido (tipo, lexema, línea y columna):

```powershell
python main.py tests\caso_valido.txt --tokens
```

Errores léxicos: `$`, `#`, `@`, número mal formado `12abc`, cadena sin cerrar y
comentario sin cerrar. El análisis llega hasta el final:

```powershell
python main.py tests\presentacion\error_lexico.txt --tokens
```

> También salen errores sintácticos: aparecen porque los caracteres inválidos se
> descartan y dejan huecos. El semántico se omite porque hubo errores.

---

## Fase 2: Sintáctico

Qué se prueba: AST con `--ast`; varios errores en una sola ejecución (modo
pánico); los 4 casos de referencia del enunciado pasan sin errores.

AST de un programa válido:

```powershell
python main.py tests\caso_valido.txt --ast
```

Caso de referencia 1: precedencia y asociatividad (`c = a + b * 4`, `a = b = c = 0`):

```powershell
python main.py tests\caso_valido_expresiones.txt --ast
```

Caso de referencia 2: estructuras de control anidadas (`else if`, `for(;;)`, bloques):

```powershell
python main.py tests\caso_valido_control.txt --ast
```

Caso de referencia 3: funciones, llamadas anidadas y recursión:

```powershell
python main.py tests\caso_valido_funciones.txt --ast
```

Caso de referencia 4: programa completo:

```powershell
python main.py tests\caso_valido_completo.txt --ast
```

8 errores sintácticos en una corrida (falta `;`, falta `)`, parámetros mal
escritos, expresión vacía, `3 = a`, llave sobrante, `else` sin `if`), más 3 léxicos:

```powershell
python main.py tests\presentacion\error_sintactico.txt
```

---

## Fase 3: Semántico

Qué se prueba: las 6 verificaciones obligatorias en una sola ejecución; los casos
válidos de la Fase 2 siguen pasando.

Las 6 verificaciones en una corrida (Ejemplo 1 del enunciado, 10 errores):

```powershell
python main.py tests\presentacion\error_semantico.txt
```

| # | Verificación obligatoria | Dónde se ve |
|---|--------------------------|-------------|
| 1 | Variable o función no declarada | `cantidad`, `edad` |
| 2 | Declarada dos veces en el mismo ámbito | `contador` |
| 3 | Asignación con tipos incompatibles | `contador = nombre` |
| 4 | Operación con tipos incompatibles | `nombre - "x"` |
| 5 | Cantidad incorrecta de argumentos | `duplicar(1, 2)` |
| 6 | `return` incorrecto | con valor en `saludar` (void), sin valor en `main` (int) |

Los otros 2 errores son verificaciones extra: una función `void` dentro de una
expresión y una condición que no es numérica.

Programa válido con tabla de símbolos, ámbitos, ocultamiento, promoción
`int -> float`, recursión y concatenación (Ejemplo 2 del enunciado):

```powershell
python main.py tests\caso_valido_semantico.txt
```

> El semántico termina sin errores. El mensaje final `no soporta la operación '+'
> con string` es de la generación de MIPS, porque el programa concatena texto; la
> Fase 3 sí lo aceptó.

AST decorado, con el tipo de cada expresión (`OpBinaria: * [float]`):

```powershell
python main.py tests\caso_valido_semantico.txt --ast
```

---

## Fase 4A: Código intermedio

Qué se prueba: cuádruplos con `--cuadruplos` para expresiones, if, while, for y
llamadas.

Promedio de notas: expresiones, if/else, `param` y `call`:

```powershell
python main.py tests\caso_valido.txt --cuadruplos
```

Ejemplo A del enunciado: while, conversiones `itof` y float (sale idéntico al enunciado):

```powershell
python main.py tests\caso_float.txt --cuadruplos
```

For y recursión:

```powershell
python main.py tests\presentacion\exito.txt --cuadruplos
```

---

## Fase 4B: MIPS y MARS

Qué se prueba: el `.asm` corre en MARS 4.5 con la salida esperada; recursión; los
3 errores de ejecución. En cada caso, primero se compila (genera el `.asm`) y
después se ejecuta.

Promedio de 3 notas (caso de la rúbrica):

```powershell
python main.py tests\caso_valido.txt
```

```powershell
java -jar $mars nc tests\caso_valido.asm
```

Salida: `Nota 1: 8`, `Nota 2: 9`, `Nota 3: 7`, `Promedio: 8`, `Estado: Aprobado`.

Ejemplo B1 del enunciado:

```powershell
python main.py tests\ejemplo_b1.txt
```

```powershell
java -jar $mars nc tests\ejemplo_b1.asm
```

Salida: `Resultado: 16`.

Recursión (Fibonacci dentro de un for):

```powershell
python main.py tests\caso_recursion.txt
```

```powershell
java -jar $mars nc tests\caso_recursion.asm
```

Salida: `Serie de Fibonacci:` y los pares `0 0` a `9 34`.

Programa completo (funciones, if, while, for y recursión):

```powershell
python main.py tests\presentacion\exito.txt
```

```powershell
java -jar $mars nc tests\presentacion\exito.asm
```

Error de ejecución 1, división entre cero:

```powershell
python main.py tests\caso_error_division.txt
```

```powershell
java -jar $mars nc tests\caso_error_division.asm
```

Salida: `Antes de dividir` y `[ERROR DE EJECUCION] Division entre cero`.

Error de ejecución 2, recursión infinita (más de 1000 llamadas):

```powershell
python main.py tests\presentacion\error_ejecucion_recursion.txt
```

```powershell
java -jar $mars nc tests\presentacion\error_ejecucion_recursion.asm
```

Error de ejecución 3, función `int` que termina sin `return`:

```powershell
python main.py tests\presentacion\error_ejecucion_sin_return.txt
```

```powershell
java -jar $mars nc tests\presentacion\error_ejecucion_sin_return.asm
```

Extra, float en MIPS (Ejemplo A del enunciado):

```powershell
python main.py tests\caso_float.txt
```

```powershell
java -jar $mars nc tests\caso_float.asm
```

Salida: `grande 12.0`.

Ver el ensamblador en pantalla:

```powershell
python main.py tests\caso_valido.txt --asm
```

---

## Recorrido por todas las fases

Un mismo programa y lo que produce cada fase: tokens, AST, AST decorado y tabla
de símbolos, cuádruplos y MIPS. `| more` muestra la salida por páginas (Espacio
avanza, Q sale):

```powershell
python main.py tests\caso_valido.txt --tokens --ast --cuadruplos --asm | more
```

```powershell
java -jar $mars nc tests\caso_valido.asm
```

---

## Programa nuevo del docente

Pegar el código en el Bloc de notas y guardar:

```powershell
notepad tests\profe.txt
```

Compilar:

```powershell
python main.py tests\profe.txt
```

Si termina en `Resultado: COMPILACIÓN EXITOSA`, ejecutar en MARS:

```powershell
java -jar $mars nc tests\profe.asm
```

Si el docente da un archivo con otra ruta, se pasa entre comillas; el `.asm` se
crea junto a ese archivo:

```powershell
python main.py "D:\programa del docente.txt"
```

---

## Pruebas automáticas

Deben salir 30 pruebas en `ok`, incluidas las que corren en MARS:

```powershell
$env:MARS_JAR = $mars; python -m unittest discover -s tests -v
```

---

## Cuidado

- `tests\caso_valido_control.txt` trae a propósito un `for(;;)` que no termina:
  no lo corras en MARS, solo compílalo con `--ast`.
- Si MARS o el compilador se traba, `Ctrl+C` lo detiene.
- `Unable to access jarfile`: falta definir `$mars` en esta terminal (paso 0).
- `Python was not found`: falta recargar el PATH (paso 0) o reiniciar VS Code.
- Sin `.asm` no hay nada que correr en MARS: solo se genera si no hubo errores.
