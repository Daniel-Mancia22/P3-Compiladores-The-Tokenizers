"""Pruebas automáticas de la Fase 3. Ejecutar: python -m unittest test_semantico -v"""
import unittest

from lexer import Lexer
from semantico import SemanticAnalyzer, format_table
from syntax_parser import Parser


def analyze_code(code: str):
    """Ejecuta Léxico -> Sintáctico -> Semántico y devuelve (table, sem_errors, syn_errors, lex_errors)."""
    tokens, lex_errors = Lexer(code).tokenize()
    program, syn_errors = Parser(tokens).parse()
    table, sem_errors = SemanticAnalyzer().analyze(program)
    return table, sem_errors, syn_errors, lex_errors


class TestSemantico(unittest.TestCase):

    def test_caso_valido_sin_errores(self):
        with open("tests/caso_valido.txt", encoding="utf-8") as f:
            code = f.read()
        table, sem_errors, syn_errors, lex_errors = analyze_code(code)
        self.assertEqual(lex_errors, [])
        self.assertEqual(syn_errors, [])
        self.assertEqual(sem_errors, [])

        names_scopes = {(s.name, s.scope, s.category) for s in table.all_symbols}
        self.assertIn(("limite", "global", "variable"), names_scopes)
        self.assertIn(("factorial", "global", "funcion"), names_scopes)
        self.assertIn(("n", "factorial", "parametro"), names_scopes)
        self.assertIn(("main", "global", "funcion"), names_scopes)
        self.assertIn(("i", "main", "variable"), names_scopes)

        rendered = format_table(table)
        self.assertIn("factorial", rendered)
        self.assertIn("int(int)", rendered)

    def test_identificador_no_declarado(self):
        _, sem_errors, _, _ = analyze_code("void main() { x = 10; }")
        self.assertEqual(len(sem_errors), 1)
        self.assertIn("no declarada", sem_errors[0].message.lower())

    def test_redeclaracion_mismo_ambito(self):
        _, sem_errors, _, _ = analyze_code("int a = 1; int a = 2;")
        self.assertEqual(len(sem_errors), 1)
        self.assertIn("redeclaración", sem_errors[0].message.lower())

    def test_promocion_y_asignacion_incompatible(self):
        _, sem_errors, _, _ = analyze_code("""
            void main() {
                float f = 10;
                int x = "hola";
            }
        """)
        self.assertEqual(len(sem_errors), 1)
        self.assertIn("int", sem_errors[0].message)
        self.assertIn("string", sem_errors[0].message)

    def test_llamada_funcion_argumentos(self):
        _, sem_errors, _, _ = analyze_code("""
            int suma(int a, int b) { return a + b; }
            void main() {
                int ok = suma(2, 3);
                int mal_cant = suma(1);
                int mal_tipo = suma(1, "dos");
            }
        """)
        self.assertEqual(len(sem_errors), 2)

    def test_return_en_void_y_en_funcion_con_tipo(self):
        _, sem_errors, _, _ = analyze_code("""
            void vacia() { return 5; }
            int entera() { return "mal"; }
        """)
        self.assertEqual(len(sem_errors), 2)

    def test_funcion_predefinida_imprimir(self):
        _, sem_errors, _, _ = analyze_code("""
            void main() {
                imprimir("hola", 123, 4.5);
            }
        """)
        self.assertEqual(sem_errors, [])

    def test_archivo_caso_error_semantico(self):
        with open("tests/fase3/caso_error_semantico.txt", encoding="utf-8") as f:
            code = f.read()
        _, sem_errors, _, _ = analyze_code(code)
        self.assertGreaterEqual(len(sem_errors), 6)


if __name__ == "__main__":
    unittest.main()