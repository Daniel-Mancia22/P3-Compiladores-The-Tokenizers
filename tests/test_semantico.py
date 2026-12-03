"""Pruebas de la Fase 3. Ejecutar: python -m unittest discover -s tests -v"""
import os
import unittest

from lexer import Lexer
from semantico import SemanticAnalyzer
from sintactico import Parser

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))


def analyze(code):
    """Devuelve (tabla de símbolos, errores) de un código fuente."""
    tokens, _ = Lexer(code).tokenize()
    program, _ = Parser(tokens).parse()
    return SemanticAnalyzer().analyze(program)


def analyze_file(name):
    with open(os.path.join(TESTS_DIR, name), encoding='utf-8') as f:
        return analyze(f.read())


class TestEjemplosDelEnunciado(unittest.TestCase):

    def test_errores(self):
        _, errors = analyze_file('presentacion/error_semantico.txt')
        self.assertEqual([(e.line, e.column, e.message) for e in errors], [
            (10, 5, "La función 'saludar' es de tipo 'void' y no puede retornar un valor"),
            (16, 9, "Variable 'contador' ya declarada en este ámbito (Línea 14)"),
            (17, 22, "Variable 'cantidad' no declarada"),
            (18, 5, "Tipos incompatibles: no se puede asignar 'string' a 'contador' "
                    "de tipo 'int'"),
            (19, 21, "Operador '-' no aplicable entre 'string' y 'string'"),
            (20, 5, "La función 'duplicar' espera 1 argumento(s) pero recibió 2"),
            (21, 13, "La función 'saludar' es de tipo 'void' y no puede usarse "
                     "en una expresión"),
            (22, 9, "La condición del 'if' debe ser numérica, se encontró 'string'"),
            (23, 5, "Función 'edad' no declarada"),
            (24, 5, "La función 'main' debe retornar un valor de tipo 'int'"),
        ])

    def test_valido_y_tabla_de_simbolos(self):
        table, errors = analyze_file('caso_valido_semantico.txt')
        self.assertEqual(errors, [])
        rows = [(s.name, s.category, s.type_label(), s.scope, s.line)
                for s in table.all_symbols]
        self.assertEqual(rows[:9], [
            ('tasa', 'variable', 'float', 'global', 1),
            ('calcularImpuesto', 'funcion', 'float(float)', 'global', 3),
            ('monto', 'parametro', 'float', 'calcularImpuesto', 3),
            ('main', 'funcion', 'int()', 'global', 7),
            ('cantidad', 'variable', 'int', 'main', 8),
            ('precio', 'variable', 'float', 'main', 9),
            ('total', 'variable', 'float', 'main', 10),
            ('mensaje', 'variable', 'string', 'main', 11),
            ('descuento', 'variable', 'float', 'main > bloque L12', 13),
        ])

    def test_casos_de_la_fase_2(self):
        for name in ('caso_valido_expresiones.txt', 'caso_valido_control.txt',
                     'caso_valido_funciones.txt', 'caso_valido_completo.txt'):
            with self.subTest(name):
                _, errors = analyze_file(name)
                self.assertEqual(errors, [])


class TestReglas(unittest.TestCase):

    def assert_errors(self, code, count):
        _, errors = analyze(code)
        self.assertEqual(len(errors), count, [e.message for e in errors])

    def test_sin_errores_en_cascada(self):
        self.assert_errors("int k = (b + 1) * 2;", 1)

    def test_variable_en_su_propio_valor(self):
        self.assert_errors("int a = a + 1;", 1)

    def test_fuera_de_ambito(self):
        self.assert_errors("void f() { { int z; } z = 1; }", 1)

    def test_parametro_redeclarado(self):
        self.assert_errors("void f(int a) { int a; }", 1)

    def test_tipo_de_argumento_y_de_retorno(self):
        self.assert_errors('int f(int a) { return "x"; } void g() { f("a"); }', 2)

    def test_tipo_anotado_en_expresiones(self):
        tokens, _ = Lexer("float r = 2 + 1.5;").tokenize()
        program, _ = Parser(tokens).parse()
        SemanticAnalyzer().analyze(program)
        suma = program.children[0].children[0].children[0]
        self.assertEqual((suma.type, suma.children[0].type), ('float', 'int'))

    def test_ast_decorado(self):
        tokens, _ = Lexer("float r = 2 + 1.5;").tokenize()
        program, _ = Parser(tokens).parse()
        self.assertNotIn('[', program.pretty())
        SemanticAnalyzer().analyze(program)
        self.assertIn('OpBinaria: + [float]', program.pretty())

    def test_entero_fuera_de_rango(self):
        self.assert_errors("int a = 2147483647; int b = 0000000001;", 0)
        self.assert_errors("int a = 2147483648;", 1)
        self.assert_errors("int a = " + "9" * 5000 + ";", 1)

    def test_expresion_demasiado_larga(self):
        self.assert_errors("int x = " + "+".join(["1"] * 6000) + ";", 1)


if __name__ == '__main__':
    unittest.main()
