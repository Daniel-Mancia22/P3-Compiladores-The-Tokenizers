# Proyecto final: Compiladores – Fase 1: Análisis léxico

> Indicaciones dadas para trabajar el entregable 1, lo implementado se describe en la [documentación técnica](TECHNICAL-DOCS.md).

## Objetivo

Diseñar e implementar un Analizador Léxico (Scanner) en Python que lea un
archivo de texto con código fuente, reconozca los tokens válidos del lenguaje
asignado y reporte los errores léxicos encontrados junto con su ubicación exacta
(línea y columna).

## Requerimientos de implementación

### Lenguaje y restricciones

- Desarrollado exclusivamente en Python.
- Debe ser una implementación propia (utilizando lectura de caracteres o
  expresiones regulares mediante el módulo nativo `re`).
- **PROHIBIDO** usar generadores automáticos o librerías de terceros (PLY,
  ANTLR, Flex, etc.).

### Entrada y procesamiento

- El programa debe recibir la ruta de un archivo de texto por línea de comandos
  (`sys.argv`).
- Debe calcular y actualizar dinámicamente la posición actual: número de línea
  y columna.

### Componentes a reconocer

- **Palabras reservadas:** `if`, `else`, `while`, `return`, `int`, `float`, etc.
- **Identificadores:** nombres de variables y funciones.
- **Literales:** números enteros, flotantes y cadenas de texto (strings).
- **Operadores:**
  - Aritméticos: `+`, `-`, `*`, `/`
  - Relacionales: `==`, `!=`, `<`, `>`, `<=`, `>=`
  - Asignación: `=`
- **Delimitadores:** paréntesis `()`, llaves `{}`, comas `,` y puntos y comas `;`.

### Elementos ignorados

- Espacios en blanco, tabulaciones y saltos de línea.
- Comentarios de una línea (`// ...`) y multilínea (`/* ... */`).

> Nota: deben procesarse internamente para mantener el conteo correcto de
> líneas y columnas.

### Manejo de errores léxicos

- Identificar caracteres no pertenecientes al alfabeto del lenguaje o tokens mal
  formados (ej. cadenas sin cerrar).
- El programa no debe detenerse ante un error. Debe imprimir el error y
  continuar procesando el resto del archivo.

## Salida esperada

El programa debe imprimir en consola cada token o error detectado en el
siguiente formato:

```
[TOKEN] Tipo: PR_INT| Lexema: 'int'| Posición: [Línea 1, Col 1]
[TOKEN] Tipo: ID| Lexema: 'limite'| Posición: [Línea 1, Col 5]
[TOKEN] Tipo: OP_ASSIGN| Lexema: '='| Posición: [Línea 1, Col 12]
[ERROR LÉXICO] Carácter no reconocido '$' en Posición: [Línea 1, Col 14]
[TOKEN] Tipo: INT_LITERAL | Lexema: '100'| Posición: [Línea 1, Col 16]
```

## Entregables

Cada equipo deberá subir a su repositorio lo siguiente:

### Código fuente

- `main.py`: punto de entrada del programa.
- `lexer.py`: módulo con la lógica del analizador léxico.

### Casos de prueba (carpeta `/tests`)

- `caso_valido.txt`: archivo de código con sintaxis correcta que ejecute sin
  errores léxicos.
- `caso_error.txt`: archivo de código que contenga al menos 3 errores léxicos
  intencionales.

### Documentación (`README.md`)

- Completar la plantilla proporcionada adjunta en las instrucciones.
