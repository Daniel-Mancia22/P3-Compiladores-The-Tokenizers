"""Pruebas de la Fase 2. Ejecutar: python -m unittest discover -s tests -v"""
import os
import unittest

from lexer import Lexer
from sintactico import Parser

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))


def parse(code):
    """Devuelve (AST, errores) de un código fuente."""
    tokens, _ = Lexer(code).tokenize()
    return Parser(tokens).parse()


def parse_file(name):
    with open(os.path.join(TESTS_DIR, name), encoding='utf-8') as f:
        return parse(f.read())


class TestCasosValidos(unittest.TestCase):

    def test_casos_de_referencia(self):
        for name in ('caso_valido_expresiones.txt', 'caso_valido_control.txt',
                     'caso_valido_funciones.txt', 'caso_valido_completo.txt'):
            with self.subTest(name):
                _, errors = parse_file(name)
                self.assertEqual(errors, [])

    def test_precedencia(self):
        program, _ = parse("c = a + b * 4;")
        suma = program.children[0].children[0].children[0]
        self.assertEqual(suma.value, '+')
        self.assertEqual(suma.children[1].value, '*')

    def test_asignacion_asociativa_a_la_derecha(self):
        program, _ = parse("a = b = c = 0;")
        node = program.children[0].children[0]
        for name in ('a', 'b', 'c'):
            self.assertEqual((node.kind, node.value), ('Asignacion', name))
            node = node.children[0]
        self.assertEqual(node.kind, 'Entero')

    def test_declaracion_multiple(self):
        program, errors = parse("float a = 1.5, b;")
        self.assertEqual(errors, [])
        self.assertEqual([v.value for v in program.children[0].children], ['a', 'b'])


class TestErrores(unittest.TestCase):

    def test_falta_punto_y_coma(self):
        _, errors = parse("int a = 5\nint b = 1;")
        self.assertEqual(len(errors), 1)
        self.assertIn("';'", errors[0].message)
        self.assertEqual((errors[0].line, errors[0].column), (1, 10))

    def test_recuperacion_continua(self):
        _, errors = parse("int a = ;\nint b = ;\nint c = 1;")
        self.assertEqual(len(errors), 2)

    def test_asignacion_invalida(self):
        _, errors = parse("void f() { 3 = a; }")
        self.assertEqual(len(errors), 1)

    def test_llave_sin_cerrar(self):
        _, errors = parse("void f() { int a = 1;")
        self.assertEqual(len(errors), 1)
        self.assertIn("'}'", errors[0].message)

    def test_else_sin_if(self):
        _, errors = parse("else x = 1;")
        self.assertEqual(errors[0].message, "'else' sin 'if' correspondiente")

    def test_anidamiento_extremo(self):
        _, errors = parse("x = " + "(" * 5000 + "1" + ")" * 5000 + ";")
        self.assertEqual(len(errors), 1)

    def test_archivo_error_sintactico(self):
        _, errors = parse_file('presentacion/error_sintactico.txt')
        self.assertEqual([e.line for e in errors], [2, 4, 5, 9, 12, 13, 17, 19])


if __name__ == '__main__':
    unittest.main()
