# Guía para desarrolladores

Documentación interna del equipo. Para la descripción general del proyecto,
ver el [README principal](../../README.md).

## Índice

- [CONTRIBUTING.md](CONTRIBUTING.md): flujo de ramas (GitFlow simplificado),
  cómo clonar y configurar el repo, estructura de commits y pull request
  `develop` → `main`. Incluye diagramas del flujo.
- [Fase 1 – Enunciado](../phase-1/ASSIGNMENT.md): indicaciones del entregable.
- [Fase 1 – Documentación técnica](../phase-1/TECHNICAL-DOCS.md): lo
  implementado en el análisis léxico.
- [Fase 2 – Enunciado](../phase-2/ASSIGNMENT.md) y
  [documentación técnica](../phase-2/TECHNICAL-DOCS.md): análisis sintáctico.
- [Fase 3 – Enunciado](../phase-3/ASSIGNMENT.md) y
  [documentación técnica](../phase-3/TECHNICAL-DOCS.md): análisis semántico.
- [Fase 4 – Enunciado](../phase-4/ASSIGNMENT.md) y
  [documentación técnica](../phase-4/TECHNICAL-DOCS.md): código intermedio y MIPS.

## Stack

- Python 3.8+ (solo biblioteca estándar).
- Prohibido usar generadores o librerías de terceros para léxico/sintaxis.

## Convenciones de código

- Seguir PEP 8 (4 espacios, líneas de hasta ~100 caracteres).
- Nombres: `snake_case` para funciones y variables, `PascalCase` para clases,
  `MAYUSCULAS` para constantes.
- Cada módulo y función pública lleva docstring breve.
- Comentarios y mensajes de salida en español, según los enunciados.

## Cómo probar

```bash
python main.py tests/caso_valido.txt
python main.py tests/presentacion/error_sintactico.txt
python main.py tests/presentacion/error_semantico.txt
python -m unittest discover -s tests -v
```

El caso válido no debe reportar errores y genera su `.asm`; el caso con errores
debe reportarlos todos en una sola ejecución sin detenerse.

## Qué no subir al repositorio

IDEs (`.vscode/`, `.idea/`), `__pycache__/`, entornos virtuales, archivos del
sistema (`.DS_Store`, `Thumbs.db`) ni los `.docx` de los enunciados. Ya están
cubiertos por `.gitignore`.
