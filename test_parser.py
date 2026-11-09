"""Pruebas automáticas de la Fase 2. Ejecutar: python -m unittest test_parser -v"""
import unittest

from ast_nodes import Assign
from lexer import Lexer
from syntax_parser import Parser


def parse(code):
    """Atajo: del texto al (Program, errores)."""
    tokens, _ = Lexer(code).tokenize()
    return Parser(tokens).parse()


class TestParser(unittest.TestCase):

    def test_programa_valido(self):
        with open('tests/caso_valido.txt', encoding='utf-8') as f:
            program, errors = parse(f.read())
        self.assertEqual(errors, [])
        self.assertEqual(len(program.body), 6)      # 4 variables + 2 funciones

    def test_precedencia(self):
        program, errors = parse("void m() { x = a + b * c; }")
        self.assertEqual(errors, [])
        asign = program.body[0].body.stmts[0].expr
        self.assertIsInstance(asign, Assign)
        self.assertEqual(asign.value.op, '+')           # la suma es la raíz
        self.assertEqual(asign.value.right.op, '*')     # el producto va más abajo

    def test_declaracion_multiple(self):
        program, errors = parse("float a = 1.5, b;")
        self.assertEqual(errors, [])
        self.assertEqual([d.name for d in program.body], ['a', 'b'])

    def test_falta_punto_y_coma(self):
        _, errors = parse("int a = 5\nint b = 1;")
        self.assertEqual(len(errors), 1)
        self.assertIn("';'", errors[0].message)
        self.assertEqual((errors[0].line, errors[0].column), (2, 1))

    def test_recuperacion_continua(self):
        _, errors = parse("int a = ;\nint b = ;\nint c = 1;")
        self.assertEqual(len(errors), 2)                # reporta ambos, no se detiene

    def test_asignacion_invalida(self):
        _, errors = parse("void f() { 3 = a; }")
        self.assertEqual(len(errors), 1)

    def test_llave_sin_cerrar(self):
        _, errors = parse("void f() { int a = 1;")
        self.assertEqual(len(errors), 1)
        self.assertIn("'}'", errors[0].message)


if __name__ == '__main__':
    unittest.main()