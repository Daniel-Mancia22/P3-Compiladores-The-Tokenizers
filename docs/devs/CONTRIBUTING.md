# Guía de contribución

## 1. Modelo de ramas

| Rama | Propósito | Reglas |
|------|-----------|--------|
| `main` | Código **estable** y entregable. Rama por defecto. | Sin push directo. Solo recibe cambios por **Pull Request** desde `develop`, aprobado por otro integrante. |
| `develop` | Integración del trabajo de todo el equipo. | Recibe merges desde las ramas personales, siempre después de actualizar y resolver conflictos en tu rama. |
| `<usuario>` (ej. `jmancia`) | Rama personal de cada integrante. | Es donde se trabaja a diario y se resuelven los conflictos. Siempre se crea desde `develop`. |

### Mapa de ramas

```mermaid
flowchart LR
    M[main:<br/>estable / entregable] -->|1 - merge main<br/>antes de empezar| P[Rama personal:<br/>jmancia / dev2 / dev3]
    P -->|2 - commits + push<br/>trabajo del ticket| P
    D[develop:<br/>integracion] -->|3 - merge develop<br/>resolver conflictos aqui| P
    P -->|4 - merge local<br/>ya sin conflictos| D
    D -->|5 - Pull Request<br/>aprobado por compañero| M
```

- `main` → rama personal: se trae lo estable **antes de empezar** un ticket.
- `develop` ↔ rama personal: se trae a tu rama, se resuelven conflictos ahí y luego se hace el merge local a `develop`.
- `develop` → `main`: solo por Pull Request en GitHub.

## 2. Clonar y configurar (primera vez)

```bash
git clone https://github.com/Daniel-Mancia22/P3-Compiladores-The-Tokenizers.git
```
```bash
cd P3-Compiladores-The-Tokenizers
```
Identidad (la misma cuenta de GitHub):
```bash
git config user.name "tu-usuario-github"
```
```bash
git config user.email "tu-correo@ejemplo.com"
```
Crear tu rama personal desde `develop` y publicarla:
```bash
git checkout develop
```
```bash
git checkout -b <tu-usuario>
```
```bash
git push -u origin <tu-usuario>
```

Comprobar el remoto: `git remote -v` debe mostrar `origin` apuntando al repo.

## 3. Flujo de trabajo

### Vista general

```mermaid
flowchart TD
    T([Llega un ticket]) --> A["A. Traer lo estable<br/>fetch + pull main + merge main en tu rama"]
    A --> W["Trabajar<br/>commits pequeños + push a tu rama"]
    W --> D{"¿Terminaste<br/>la funcionalidad?"}
    D -- No --> W
    D -- Sí --> B1["B. Actualizar develop local<br/>checkout develop + pull"]
    B1 --> B2["Traer develop a tu rama<br/>merge develop"]
    B2 --> C{"¿Hay<br/>conflictos?"}
    C -- Sí --> R["Resolver EN TU RAMA<br/>y hacer commit"]
    R --> P1["Push a tu rama"]
    C -- No --> P1
    P1 --> V["Volver a develop<br/>pull origin develop"]
    V --> N{"¿Compañeros subieron<br/>cambios nuevos?"}
    N -- Sí --> B2
    N -- No --> M["merge de tu rama en develop<br/>push origin develop"]
    M --> PR["C. Pull Request develop → main<br/>en GitHub"]
    PR --> AP{"¿Otro integrante<br/>lo aprueba?"}
    AP -- Sí --> TG(["Merge aprobado: los cambios quedan en main"])
    AP -- No --> W
```

### A. Antes de empezar un ticket: traer lo estable

Hazlo siempre antes de empezar a trabajar (con `git status` limpio):

```bash
git fetch origin
```
```bash
git checkout main
```
```bash
git pull origin main
```
```bash
git checkout <tu-usuario>
```
```bash
git merge main
```

Si hay conflictos con `main`: **prioriza lo de `main`** (es lo más estable) y
después integra tus cambios nuevos encima.

Luego trabaja y sube con frecuencia:

```bash
git add <archivos>
```
```bash
git commit -m "feat(lexer): descripción corta"
```
```bash
git push origin <tu-usuario>
```

### B. Al terminar: integrar en `develop`

Los conflictos se resuelven **en tu rama**, no en `develop`. Así, si algo sale
mal, `develop` no se arruina y tu rama remota queda de respaldo.

1. Actualiza `develop` en local:
   ```bash
   git checkout develop
   ```
   ```bash
   git pull origin develop
   ```
2. Trae `develop` a tu rama y resuelve los conflictos si los hay:
   ```bash
   git checkout <tu-usuario>
   ```
   ```bash
   git merge develop
   ```
3. Sube tu rama con todo ya integrado:
   ```bash
   git push origin <tu-usuario>
   ```
4. Vuelve a `develop` y verifica que nadie haya subido cambios mientras tanto:
   ```bash
   git checkout develop
   ```
   ```bash
   git pull origin develop
   ```
5. Si **no** hubo cambios nuevos, integra y sube:
   ```bash
   git merge <tu-usuario>
   ```
   ```bash
   git push origin develop
   ```
6. Si **sí** llegaron cambios de un compañero, repite desde el paso 2
   (`git checkout <tu-usuario>` → `git merge develop` → resolver → `git push origin <tu-usuario>`)
   y luego `git checkout develop` → `git merge <tu-usuario>` → `git push origin develop`.

### Dónde se resuelve cada conflicto

```mermaid
flowchart LR
    subgraph local["Tu rama personal"]
        X1["Conflicto con main<br/>(paso A)"] --> Y1["Gana main:<br/>es lo estable"]
        X2["Conflicto con develop<br/>(paso B)"] --> Y2["Se combinan tus cambios<br/>con los de develop"]
    end
    Y1 --> Z["Commit + push a tu rama"]
    Y2 --> Z
    Z --> OK["develop nunca recibe conflictos"]
```

## 4. Entregas: `develop` → `main` (Pull Request)

Cuando una fase está completa y probada:

1. Verifica que `develop` esté subido y actualizado (`git push origin develop`).
2. En GitHub: **Pull requests → New pull request**.
   - **base:** `main`
   - **compare:** `develop`
3. Revisa que aparezcan los cambios nuevos que quieres integrar.
4. Escribe título y descripción (ver sección 6) y crea el PR.
5. Envía el link del PR a un compañero o al líder para que lo revise y apruebe.
   **Nadie acepta su propio PR**; debe aprobarlo otra persona del equipo.
6. Para el siguiente ticket, vuelve al paso A.

## 5. Estructura de los commits (Conventional Commits)

```
tipo(alcance): descripción corta en imperativo

Cuerpo opcional: qué y por qué (no cómo).
```

| Tipo | Uso |
|------|-----|
| `feat` | Nueva funcionalidad |
| `fix` | Corrección de un error |
| `docs` | Documentación |
| `test` | Casos de prueba |
| `refactor` | Cambio interno sin alterar comportamiento |
| `chore` | Configuración, mantenimiento |

Ejemplos:

```
feat(lexer): reconocer literales flotantes
fix(lexer): corregir columna tras comentario multilínea
docs(readme): agregar instrucciones de ejecución
test: agregar caso_error con 3 errores léxicos
chore: configuración inicial del repositorio
```

Reglas: primera línea ≤ 72 caracteres, sin punto final, un cambio lógico por commit.

## 6. Pull Requests (`develop` → `main`)

- Título con el mismo formato que un commit.
- Descripción: qué cambia, cómo probarlo y salida de ejemplo si aplica.
- Debe ejecutar `python main.py tests/caso_valido_completo.txt` sin romperse.
- Mínimo 1 aprobación de otro integrante antes de hacer merge.

## 7. Buenas prácticas

- No hacer push directo a `main`. Cambios en `main` solo por Pull Request.
- A `develop` solo se hace merge desde tu rama, después de actualizar
  (`git pull origin develop`) y resolver conflictos en tu rama.
- Antes de cambiar de rama, revisa que `git status` esté limpio.
- No subir archivos de IDE, `__pycache__`, entornos virtuales ni los `.docx`.
- No subir contraseñas, tokens ni datos personales.
- Dividir el trabajo por archivos o módulos para reducir conflictos.
- Revisa `git status` y `git diff --staged` antes de cada commit.
