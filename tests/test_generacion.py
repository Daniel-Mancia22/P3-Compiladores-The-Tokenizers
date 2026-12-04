"""Pruebas de la Fase 4. Ejecutar: python -m unittest discover -s tests -v"""
import os
import shutil
import subprocess
import tempfile
import unittest

from intermedio import IntermediateCodeGenerator, format_code
from lexer import Lexer
from mips import MipsError, MipsGenerator
from semantico import SemanticAnalyzer
from sintactico import Parser

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
# MARS solo se prueba si hay Java y se encuentra el .jar (o se indica en MARS_JAR).
MARS_JAR = os.environ.get('MARS_JAR') or os.path.join(
    TESTS_DIR, '..', '..', 'herramientas', 'Mars4_5.jar')

# Salida esperada en MARS de cada caso ejecutable.
SALIDAS = {
    'caso_valido.txt': ['Nota 1: 8', 'Nota 2: 9', 'Nota 3: 7', 'Promedio: 8',
                        'Estado: Aprobado'],
    'caso_recursion.txt': ['Serie de Fibonacci:', '0 0', '1 1', '2 1', '3 2', '4 3',
                           '5 5', '6 8', '7 13', '8 21', '9 34'],
    'caso_error_division.txt': ['Antes de dividir',
                                '[ERROR DE EJECUCION] Division entre cero'],
    'presentacion/exito.txt': ['Suma de 1 a 5: 15', '3 es impar, factorial: 6',
                               '4 es par, factorial: 24', '5 es impar, factorial: 120',
                               '6 es par, factorial: 720'],
    'presentacion/error_ejecucion_division.txt': [
        '100 entre 2', '50', '100 entre 1', '100', '100 entre 0',
        '[ERROR DE EJECUCION] Division entre cero'],
    'presentacion/error_ejecucion_recursion.txt': [
        'Antes de la llamada',
        '[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas'],
    'presentacion/error_ejecucion_sin_return.txt': [
        '1', '-1',
        "[ERROR DE EJECUCION] La funcion 'signo' termino sin retornar un valor"],
    'caso_float.txt': ['grande 12.0'],
}

# Extra float: cada operación, el menos unario, las condiciones y la división entre 0.0.
OPERACIONES_FLOAT = """
void main() {
    float a = 7.5, b = 2;
    float c = 0;
    imprimir(a + b, a - b, a * b, a / b);
    imprimir(-a, a < b, a > b, a <= 7.5, a >= 8, a == 7.5, a != 7.5);
    if (b) imprimir("b no es cero");
    if (c) imprimir("no debe salir");
    while (c < 1.5) c = c + 0.5;
    imprimir(c);
    imprimir(a / (c - c));
}
"""
SALIDA_FLOAT = ['9.5 5.5 15.0 3.75', '-7.5 0 1 1 0 1 0', 'b no es cero', '1.5',
                '[ERROR DE EJECUCION] Division entre cero']


def read(name):
    with open(os.path.join(TESTS_DIR, name), encoding='utf-8') as f:
        return f.read()


def compile_code(code):
    """Devuelve (cuádruplos, ensamblador) de un programa sin errores."""
    tokens, lexical = Lexer(code).tokenize()
    program, syntax = Parser(tokens).parse()
    _, semantic = SemanticAnalyzer().analyze(program)
    assert not (lexical or syntax or semantic)
    generator = IntermediateCodeGenerator()
    quads = generator.generate(program)
    return quads, MipsGenerator(quads, generator.types, generator.return_types).generate()


def mars_available():
    if not (shutil.which('java') and os.path.isfile(MARS_JAR)):
        return False
    return subprocess.run(['java', '-version'], capture_output=True).returncode == 0


class TestGeneracion(unittest.TestCase):

    def test_codigo_intermedio(self):
        quads, _ = compile_code(read('caso_valido.txt'))
        self.assertEqual(format_code(quads).split('\n')[:7], [
            '   0: call main, 0',
            '   1: halt',
            '   2: func promedio(n1, n2, n3):',
            '   3:     t1 = n1 + n2',
            '   4:     t2 = t1 + n3',
            '   5:     t3 = t2 / 3',
            '   6:     return t3',
        ])

    def test_ensamblador_entregado_al_dia(self):
        _, assembly = compile_code(read('caso_valido.txt'))
        self.assertEqual(assembly, read('caso_valido.asm'))

    def test_ceros_a_la_izquierda(self):
        _, assembly = compile_code("int a = 010; int b = 000;")
        self.assertIn('li $t0, 10\n', assembly)
        self.assertIn('li $t0, 0\n', assembly)

    def test_float_usa_double(self):
        _, assembly = compile_code("float x = -(1.5 + 1); int y = x > 2.0;")
        for instruction in ('add.d', 'neg.d', 'c.lt.d', 'movf'):
            self.assertIn(instruction, assembly)

    def test_string_no_soportado(self):
        with self.assertRaises(MipsError):
            compile_code('string s = "a" + "b";')


@unittest.skipUnless(mars_available(), "requiere Java y Mars4_5.jar")
class TestEnMars(unittest.TestCase):

    def run_mars(self, assembly):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'programa.asm')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(assembly)
            # El número limita las instrucciones, por si hay un ciclo infinito.
            result = subprocess.run(['java', '-jar', MARS_JAR, 'nc', '1000000', path],
                                    capture_output=True, timeout=60)
        text = result.stdout.decode('utf-8', 'replace')
        return [line.rstrip() for line in text.splitlines() if line.strip()]

    def test_salidas(self):
        for name, expected in SALIDAS.items():
            with self.subTest(name):
                _, assembly = compile_code(read(name))
                self.assertEqual(self.run_mars(assembly), expected)

    def test_operaciones_float(self):
        _, assembly = compile_code(OPERACIONES_FLOAT)
        self.assertEqual(self.run_mars(assembly), SALIDA_FLOAT)


if __name__ == '__main__':
    unittest.main()
