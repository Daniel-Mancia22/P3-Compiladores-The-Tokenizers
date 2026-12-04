# Proyecto final: Compiladores – Fase 4: Generación de código

> Indicaciones dadas para el entregable 4. Lo implementado se describe en la
> [documentación técnica](TECHNICAL-DOCS.md).

## Objetivo

Diseñar e implementar el generador de código del compilador en dos partes:

- **A)** Un generador de código intermedio que recorra el AST validado y decorado
  con tipos por el analizador semántico de la Fase 3 y lo traduzca a código de
  tres direcciones, representado con cuádruplos.
- **B)** Un generador de código objeto que traduzca esos cuádruplos a ensamblador
  MIPS32, ejecutable en el simulador MARS.

Con esta fase se integran todas las etapas en un compilador completo: recibe un
archivo fuente, lo analiza, lo traduce y produce un archivo `.asm` que se ejecuta
en MARS.

## Requerimientos de implementación

### Lenguaje y restricciones

- Desarrollado exclusivamente en Python.
- Debe ser una implementación propia. **PROHIBIDO** usar librerías de terceros.
- Debe reutilizar `lexer.py`, `sintactico.py` y `semantico.py` de las fases anteriores.
- El ensamblador generado debe ejecutarse en MARS 4.5 (simulador gratuito en Java),
  desde consola o desde su interfaz gráfica (*Assemble* y *Run*):

```
java -jar Mars4_5.jar nc programa.asm
```

### Entrada y procesamiento

- El programa recibe la ruta de un archivo fuente por línea de comandos (`sys.argv`).
- Se ejecutan en orden: análisis léxico, sintáctico, semántico, código intermedio
  y ensamblador MIPS.
- La generación de código solo se ejecuta si no hubo errores en las fases anteriores.
- El analizador semántico debe guardar en cada nodo de expresión del AST su tipo
  calculado (ej. `node.type = 'float'`). El generador usa ese tipo para insertar
  las conversiones implícitas.
- El ensamblador se guarda junto al archivo fuente con extensión `.asm`
  (ej. `programa.txt` -> `programa.asm`). Con la opción `--asm` también se imprime.

## Parte A: Código intermedio

### A.1 Representación: cuádruplos

Cada instrucción se guarda como un cuádruplo `(op, arg1, arg2, resultado)`. Los
operandos son nombres de variables, temporales (`t1`, `t2`, ...) o constantes
(`10`, `2.5`, `"hola"`). Las etiquetas se nombran `L1`, `L2`, ...

```
Cuádruplo                          Texto (tres direcciones)        Significado
---------------------------------  ------------------------------  ---------------------------------------
(=, a, -, x)                       x = a                           Copia / asignación
(op, a, b, t)  op en + - * /       t = a op b                      Operación aritmética
(op, a, b, t)  op en < > <= >=     t = a op b                      Comparación (1 verdadero, 0 falso)
               == !=
(neg, a, -, t)                     t = -a                          Menos unario
(itof, a, -, t)                    t = (float) a                   Conversión implícita int -> float
(label, -, -, L)                   L:                              Etiqueta
(goto, -, -, L)                    goto L                          Salto incondicional
(if_false, a, -, L)                if_false a goto L               Salta a L si a vale 0
(param, a, -, -)                   param a                         Pasa un argumento
(call, f, n, t)                    t = call f, n                   Llama a f con n argumentos (t opcional)
(return, a, -, -)                  return a                        Retorna (a opcional)
(func, f, params, -)               func f(p1, p2):                 Inicio de la función f
(end_func, -, -, -)                end_func                        Fin de la función
(halt, -, -, -)                    halt                            Fin del programa
```

### A.2 Esquemas de traducción

```
a) Expresiones: cada operación genera un temporal nuevo. Ej. a + b * c:
     t1 = b * c
     t2 = a + t1
b) Conversiones implícitas: cuando la Fase 3 aceptó una promoción int -> float (operación mixta, asignación a float, argumento o return), se genera 'itof' antes de usar el valor.
c) if / if-else:
     <código de la condición -> t>          <código de la condición -> t>
     if_false t goto L1                     if_false t goto L1
     <sentencia>                            <sentencia del if>
     L1:                                    goto L2
                                            L1:
                                            <sentencia del else>
                                            L2:
d) while:                                  e) for (inicio; condición; paso):
     L1:                                    <inicio>
     <código de la condición -> t>          L1:
     if_false t goto L2                     <condición -> t>
     <cuerpo>                               if_false t goto L2
     goto L1                                <cuerpo>
     L2:                                    <paso>
                                            goto L1
                                            L2:
f) Llamadas: primero se evalúan TODOS los argumentos y después se emiten los 'param' en orden, seguidos del 'call'. Así una llamada anidada como f(g(x), y) no mezcla sus parámetros.
g) Declaraciones sin valor inicial: se inicializan con el valor por defecto del tipo (int 0, float 0.0, string "").
```

### A.3 Estructura del programa generado

1. Código global: inicialización de las variables globales y sentencias fuera de funciones.
2. `call main, 0` (solo si el programa declara una función `main`) y luego `halt`.
3. Cada función, en el orden en que fue declarada: `func nombre(params): ... end_func`.

### A.4 Nombres y ámbitos

- Una variable que oculta a otra con el mismo nombre (ámbito interno o variable
  local con el nombre de una global) se renombra agregando un número:
  `limite` -> `limite.1`, `limite.2`. El punto no es válido en identificadores del
  lenguaje, así que nunca choca con un nombre del programador.
- Los temporales y las etiquetas se numeran de forma consecutiva en todo el programa.
- El generador debe registrar el tipo (`int`, `float` o `string`) de cada
  variable, parámetro y temporal, por función, y el tipo de retorno de cada
  función. La Parte B lo usa para elegir entre instrucciones de enteros y de punto
  flotante.

## Parte B: Ensamblador MIPS

### B.1 Alcance

- Solo se traducen a MIPS programas con datos de tipo `int` (el código intermedio
  de la Parte A sí maneja `int`, `float` y `string`).
- Los `string` se usan únicamente como texto fijo dentro de `imprimir(...)`,
  por ejemplo `imprimir("Promedio:", prom)`.
- Traducir `float` y operaciones con `string` a MIPS es un extra opcional.

### B.2 Modelo de memoria

- Variables globales: en la sección `.data` con etiqueta `g_<nombre>`.
- Textos de `imprimir`: en `.data` con `.asciiz`.
- Locales, parámetros y temporales: en el registro de activación de la función,
  direccionados con `$fp`.
- Cada valor ocupa 8 bytes (el `int` usa los primeros 4). Así queda espacio para
  agregar `float` como extra sin cambiar el diseño.
- Traducción simple: cada cuádruplo carga sus operandos de memoria a registros
  (`$t0`, `$t1`), opera y guarda el resultado en memoria. No se pide asignación de
  registros.

### B.3 Convención de llamadas (ya resuelta en la plantilla)

- `param a`: reserva 8 bytes en la pila (`$sp -= 8`) y guarda el valor. El primer
  argumento queda en la dirección más alta.
- `call f, n`: `jal f_<nombre>`; al regresar se liberan los argumentos
  (`$sp += 8*n`) y el resultado se toma de `$v0`.
- Las funciones del programa se etiquetan `f_<nombre>` para no chocar con la
  etiqueta `main` del punto de entrada.
- Registro de activación (prólogo de cada función):

```asm
addi $sp, $sp, -16
sw   $ra, 8($sp)
sw   $fp, 0($sp)
move $fp, $sp
addi $sp, $sp, -8*L        (L = locales + temporales de la función)
```

```
Dirección               Contenido
----------------------  -----------------------------------------
$fp + 16 + 8*(n-1-k)    parámetro k (0 = primero) de n
$fp + 8                 $ra guardado
$fp + 0                 $fp del llamador
$fp - 8*(i+1)           local o temporal número i
```

- `return a`: deja el valor en `$v0` y salta al epílogo `f_<nombre>_ret`, que
  restaura `$sp`, `$fp` y `$ra` y hace `jr $ra`.
- La recursión funciona porque cada llamada crea su propio registro de activación.

Aunque esta parte viene resuelta, el equipo debe entenderla y explicarla en el README.

### B.4 Traducción a MIPS (lo que debe implementar el equipo)

```
Cuádruplo              Instrucciones MIPS
---------------------  ---------------------------------------------------------
t = a + b              lw $t0, a  /  lw $t1, b  /  add $t0, $t0, $t1  /  sw $t0, t
t = a - b              ... sub
t = a * b              ... mul
t = a / b              ... beq $t1, $zero, __err_div  /  div $t0, $t1  /  mflo $t0
t = a < b              ... slt          t = a > b    ... sgt
t = a <= b             ... sle          t = a >= b   ... sge
t = a == b             ... seq          t = a != b   ... sne
t = -a                 lw $t0, a  /  neg $t0, $t0  /  sw $t0, t
if_false a goto L      lw $t0, a  /  beq $t0, $zero, L
```

- Las constantes se cargan con `li` (ej. `li $t1, 3`) en lugar de `lw`.
- La división trunca hacia cero (así funciona `div` en MIPS: 7 / 2 = 3).
- Las comparaciones dejan 1 (verdadero) o 0 (falso), que es lo que usa `if_false`.
- Cada cuádruplo se escribe como comentario (`# ...`) antes de sus instrucciones.

### B.5 Errores de ejecución

El código generado detecta estos errores, imprime el mensaje y termina el programa.
El primero lo implementa el equipo al traducir `/`; los otros dos ya vienen
resueltos en la plantilla.

1. División entre cero: `[ERROR DE EJECUCION] Division entre cero`
2. Más de 1000 llamadas anidadas:
   `[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas`
3. Función no `void` que llega a su final sin `return`:
   `[ERROR DE EJECUCION] La funcion 'nombre' termino sin retornar un valor`

## Salida esperada

En consola, el compilador muestra las fases anteriores y luego:

```
=== CÓDIGO INTERMEDIO (TRES DIRECCIONES) ===
<código numerado>                          (con --cuadruplos, también la tabla de cuádruplos)

=== CÓDIGO MIPS ===
Ensamblador generado: programa.asm (N líneas)
Para ejecutarlo:  java -jar Mars4_5.jar nc programa.asm

Resultado: COMPILACIÓN EXITOSA
```

Si hubo errores en fases anteriores, no se genera código y se muestra el resumen
de errores como en la Fase 3.

### Ejemplo A: código intermedio

Entrada:

```c
int limite = 4;

float area(float base, int altura) {
    return base * altura / 2;
}

void main() {
    int i = 0;
    float suma = 0;
    while (i < limite) {
        suma = suma + area(i, 4);
        i = i + 1;
    }
    if (suma > 10) imprimir("grande", suma);
    else imprimir("pequeña");
}
```

Salida esperada:

```
=== CÓDIGO INTERMEDIO (TRES DIRECCIONES) ===
   0: limite = 4
   1: call main, 0
   2: halt
   3: func area(base, altura):
   4:     t1 = (float) altura
   5:     t2 = base * t1
   6:     t3 = (float) 2
   7:     t4 = t2 / t3
   8:     return t4
   9: end_func
  10: func main():
  11:     i = 0
  12:     t5 = (float) 0
  13:     suma = t5
  14: L1:
  15:     t6 = i < limite
  16:     if_false t6 goto L2
  17:     t7 = (float) i
  18:     param t7
  19:     param 4
  20:     t8 = call area, 2
  21:     t9 = suma + t8
  22:     suma = t9
  23:     t10 = i + 1
  24:     i = t10
  25:     goto L1
  26: L2:
  27:     t11 = (float) 10
  28:     t12 = suma > t11
  29:     if_false t12 goto L3
  30:     param "grande"
  31:     param suma
  32:     call imprimir, 2
  33:     goto L4
  34: L3:
  35:     param "pequeña"
  36:     call imprimir, 1
  37: L4:
  38: end_func
```

Observaciones:

- Instrucción 4: `altura` es `int` y se multiplica por un `float`, por eso se convierte primero.
- Instrucción 12: `float suma = 0` necesita convertir la constante 0 a `float`.
- Instrucciones 17 a 20: el argumento `i` (`int`) se convierte porque el parámetro `base` es `float`.
- La función `imprimir` es predefinida: solo se llama, no se genera su código.

Fragmento de la tabla de cuádruplos (opción `--cuadruplos`):

```
=== CUÁDRUPLOS ===
#  | op       | arg1      | arg2         | resultado
---+----------+-----------+--------------+----------
0  | =        | 4         |              | limite
1  | call     | main      | 0            |
2  | halt     |           |              |
3  | func     | area      | base, altura |
4  | itof     | altura    |              | t1
5  | *        | base      | t1           | t2
6  | itof     | 2         |              | t3
7  | /        | t2        | t3           | t4
8  | return   | t4        |              |
9  | end_func |           |              |
10 | func     | main      |              |
11 | =        | 0         |              | i
12 | itof     | 0         |              | t5
13 | =        | t5        |              | suma
14 | label    |           |              | L1
15 | <        | i         | limite       | t6
16 | if_false | t6        |              | L2
17 | itof     | i         |              | t7
18 | param    | t7        |              |
19 | param    | 4         |              |
...
```

### Ejemplo B1: traducción de una función a MIPS

```c
int cuadrado(int n) {
    return n * n;
}

void main() {
    int x = cuadrado(4);
    imprimir("Resultado:", x);
}
```

Ensamblador generado (sin las rutinas de apoyo del final):

```asm
.data
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_cuadrado: .asciiz "[ERROR DE EJECUCION] La funcion 'cuadrado' termino sin retornar un valor"
str1: .asciiz "Resultado:"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    # call main, 0
    jal f_main
    # halt
    li $v0, 10
    syscall
    # func cuadrado(n):
f_cuadrado:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -8
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t1 = n * n
    lw $t0, 16($fp)
    lw $t1, 16($fp)
    mul $t0, $t0, $t1
    sw $t0, -8($fp)
    # return t1
    lw $v0, -8($fp)
    j f_cuadrado_ret
    # end_func
    la $a0, __noret_cuadrado
    j __error
f_cuadrado_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -16
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # param 4
    addi $sp, $sp, -8
    li $t0, 4
    sw $t0, 0($sp)
    # t2 = call cuadrado, 1
    jal f_cuadrado
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -8($fp)
    # x = t2
    lw $t0, -8($fp)
    sw $t0, -16($fp)
    # param "Resultado:"
    addi $sp, $sp, -8
    la $t0, str1
    sw $t0, 0($sp)
    # param x
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
    lw $a0, 8($sp)
    li $v0, 4                  # print_string
    syscall
    li $a0, 32
    li $v0, 11                 # espacio
    syscall
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 16           # saca los argumentos
    # end_func
f_main_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
```

Salida en MARS:

```
Resultado: 16
```

### Ejemplo B2: promedio de 3 notas

```c
// Fase 4: promedio de 3 notas (solo enteros)
int promedio(int n1, int n2, int n3) {
    return (n1 + n2 + n3) / 3;
}

int aprobado(int nota) {
    if (nota >= 6) return 1;
    return 0;
}

void main() {
    int nota1 = 8;
    int nota2 = 9;
    int nota3 = 7;
    int prom = promedio(nota1, nota2, nota3);
    imprimir("Nota 1:", nota1);
    imprimir("Nota 2:", nota2);
    imprimir("Nota 3:", nota3);
    imprimir("Promedio:", prom);
    if (aprobado(prom)) imprimir("Estado: Aprobado");
    else imprimir("Estado: Reprobado");
}
```

Salida en MARS:

```
Nota 1: 8
Nota 2: 9
Nota 3: 7
Promedio: 8
Estado: Aprobado
```

### Ejemplo B3: error de ejecución

```c
int dividir(int a, int b) {
    return a / b;
}

void main() {
    imprimir("Antes de dividir");
    imprimir(dividir(10, 0));
    imprimir("Esto ya no se imprime");
}
```

Salida en MARS:

```
Antes de dividir
[ERROR DE EJECUCION] Division entre cero
```

## Entregables

1. **Código fuente (compilador completo):**
   - `main.py`: punto de entrada final. Opciones: `--tokens`, `--ast`, `--cuadruplos`, `--asm`.
   - `lexer.py`, `sintactico.py` y `semantico.py`: de las fases anteriores
     (`semantico.py` debe guardar el tipo en cada expresión).
   - `intermedio.py`: plantilla completada. Trae resueltos los cuádruplos, las
     utilidades (`emit`, `new_temp`, `new_label`, `convert`), la impresión y la
     traducción del `while` como ejemplo.
   - `mips.py`: plantilla completada. Trae resueltos el manejo de memoria, la
     estructura del programa, la convención de llamadas, `imprimir` y los saltos.
     El equipo implementa las operaciones aritméticas, las comparaciones, el menos
     unario y el `if_false`.
2. **Casos de prueba (carpeta `/tests`):**
   - `caso_valido.txt` y su `caso_valido.asm`: promedio de 3 notas con funciones
     (como el Ejemplo B2), con su código intermedio impreso.
   - `caso_recursion.txt`: función recursiva y un ciclo (ej. factorial o Fibonacci).
   - `caso_error_division.txt`: programa que provoque una división entre cero.
   - Capturas de pantalla de MARS ejecutando los tres casos.
3. **Documentación (`README.md`):**
   - Manual de usuario: cómo compilar un programa y cómo ejecutarlo en MARS.
   - Conjunto de instrucciones del código intermedio y un ejemplo de salida comentado.
   - Convención de llamadas con el diagrama del registro de activación.
   - Resumen de todas las fases: código fuente -> tokens -> AST -> AST decorado +
     tabla de símbolos -> cuádruplos -> ensamblador MIPS.

## Extras opcionales (puntos adicionales)

- Plegado de constantes en el código intermedio (ej. `t1 = 2 * 3` -> `6`).
- Soporte de `float` en MIPS: valores double en registros `$f` (`l.d`, `s.d`,
  `add.d`, `c.lt.d`, `bc1t`...) y la conversión con `mtc1` + `cvt.d.w`.
- Soporte de `string` en MIPS: concatenación con `+` y comparación con `==` y `!=`
  (la plantilla ya trae las rutinas `__concat` y `__strequal`).
- Optimización mirilla (peephole): eliminar pares `sw`/`lw` redundantes sobre la
  misma dirección.
