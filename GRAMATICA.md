# Gramática del lenguaje

## 1. Gramática (EBNF)

`{ x }` significa cero o más veces, `[ x ]` significa opcional y `|` separa
alternativas. Los terminales van entre comillas o en MAYÚSCULAS.

```ebnf
programa        = { funcion | sentencia } ;

funcion         = tipo ID "(" parametros ")" bloque ;
parametros      = [ parametro { "," parametro } ] ;
parametro       = tipo ID ;
tipo            = "int" | "float" | "string" | "void" ;

sentencia       = declaracion | bloque | if | while | for | return
                | vacia | sentencia_expr ;
declaracion     = tipo variable { "," variable } ";" ;
variable        = ID [ "=" expresion ] ;
bloque          = "{" { sentencia } "}" ;
if              = "if" "(" expresion ")" sentencia [ "else" sentencia ] ;
while           = "while" "(" expresion ")" sentencia ;
for             = "for" "(" inicio [ expresion ] ";" [ expresion ] ")" sentencia ;
inicio          = declaracion | [ expresion ] ";" ;
return          = "return" [ expresion ] ";" ;
vacia           = ";" ;
sentencia_expr  = expresion ";" ;

expresion       = asignacion ;
asignacion      = ID "=" asignacion | igualdad ;
igualdad        = relacional { ( "==" | "!=" ) relacional } ;
relacional      = aditiva { ( "<" | ">" | "<=" | ">=" ) aditiva } ;
aditiva         = multiplicativa { ( "+" | "-" ) multiplicativa } ;
multiplicativa  = unaria { ( "*" | "/" ) unaria } ;
unaria          = "-" unaria | primaria ;
primaria        = INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL
                | llamada | ID | "(" expresion ")" ;
llamada         = ID "(" [ expresion { "," expresion } ] ")" ;
```

Los terminales `ID`, `INT_LITERAL`, `FLOAT_LITERAL` y `STRING_LITERAL` son los
tokens de la [Fase 1](docs/phase-1/TECHNICAL-DOCS.md).

## 2. Sin recursión por la izquierda ni ambigüedad

- Los operadores asociativos a la izquierda se escriben con repetición `{ }`, no
  con recursión por la izquierda.
- **`else` colgante:** un `else` pertenece al `if` más cercano sin `else`.
- **Función o declaración:** en el programa, `tipo ID "("` inicia una función
  (se miran 2 tokens adelante).
- **Asignación o expresión:** `ID "="` inicia una asignación (1 token adelante).
- `else if` no necesita regla propia: la sentencia del `else` es otro `if`.

## 3. Precedencia y asociatividad

De menor a mayor precedencia:

| Nivel | Operadores | Asociatividad | Método |
|-------|------------|---------------|--------|
| 1 | `=` | derecha | `assignment` |
| 2 | `==` `!=` | izquierda | `equality` |
| 3 | `<` `>` `<=` `>=` | izquierda | `relational` |
| 4 | `+` `-` | izquierda | `additive` |
| 5 | `*` `/` | izquierda | `multiplicative` |
| 6 | `-` unario | derecha | `unary` |
| 7 | `( )`, literales, llamadas | — | `primary` |

## 4. Recuperación de errores (modo pánico)

Al encontrar un error, la regla lanza un `ParseError`. El método `recover` lo
guarda y llama a `synchronize`, que descarta tokens hasta un punto seguro:

- justo después de un `;`;
- antes de `{` o `}`;
- antes del inicio de otra sentencia: `int`, `float`, `string`, `void`, `if`,
  `while`, `for` o `return`;
- el fin del archivo.

Reglas adicionales:

- Si el error ocurrió sin consumir tokens, `synchronize` avanza al menos uno,
  para no caer en un ciclo infinito.
- Si el error está en el encabezado de un `for`, se salta el encabezado completo
  para no generar errores en cadena.
- La recuperación se aplica en el programa y dentro de cada bloque.
