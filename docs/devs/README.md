# Guía para desarrolladores

Documentación interna del equipo. Para la descripción general del proyecto,
ver el [README principal](../../README.md).

## Índice

- [CONTRIBUTING.md](CONTRIBUTING.md): flujo de ramas (GitFlow simplificado),
  cómo clonar y configurar el repo, estructura de commits y pull request
  `develop` → `main`. Incluye diagramas del flujo.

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
python main.py tests/caso_error.txt
```

El caso válido no debe reportar errores; el caso con errores debe reportarlos
todos en una sola ejecución sin detenerse.

## Qué no subir al repositorio

IDEs (`.vscode/`, `.idea/`), `__pycache__/`, entornos virtuales, archivos del
sistema (`.DS_Store`, `Thumbs.db`)
