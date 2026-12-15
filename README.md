# Gestor de Tareas — Ingeniería de Software 3 (TP5 a TP8)

Aplicación web de tareas (Flask + MongoDB Atlas + HTML/JS) con un pipeline CI/CD completo en
Azure DevOps: **Test → Build → Deploy QA → Deploy PROD**.

Esta rama (`tp8`) contiene todo lo pedido en los TP5, TP6, TP7 y TP8.

Trabajo práctico de **Ingeniería de Software III** (Universidad Católica de Córdoba, 2026), hecho en equipo por **Ignacio Aguirre** y **Tomás Cabanilla**. El repositorio original está en Azure DevOps; este es una copia del estado final (rama `tp8`).

| Documento | Contenido |
|---|---|
| [decisiones.md](decisiones.md) | Decisiones técnicas y su justificación (TP5 a TP8) |
| [docs/documento-tecnico.md](docs/documento-tecnico.md) | Documento técnico del TP7 y del TP8 (coverage, Sonar, Cypress, QA vs PROD, costos, escalabilidad) |
| [azure-pipelines.yml](azure-pipelines.yml) | El pipeline, comentado paso por paso |

## Entornos

| Entorno | URL | Salud |
|---|---|---|
| QA | https://webapp-tp8-qa-aguirre-cabanilla.azurewebsites.net | `/health` |
| PROD | https://webapp-tp8-prod-aguirre-cabanilla.azurewebsites.net | `/health` |

`/health` responde, por ejemplo, `{"status":"ok","database":"ok","entorno":"QA","version":"142"}`.
La `version` es el número de build: así se ve qué imagen está corriendo en cada entorno.

## Arquitectura

```
Navegador ──HTTP──> App Service (contenedor Docker) ──> MongoDB Atlas
                    gunicorn + Flask
                    ├─ "/"        -> front/index.html
                    └─ "/tareas"  -> API REST (JSON)
```

- **Backend:** Python 3.11 + Flask, servido con gunicorn (`back/app.py`).
- **Frontend:** `front/index.html` (HTML + JavaScript). Lo sirve el mismo Flask, así que back y
  front viajan en **una sola imagen** y no hay problemas de CORS.
- **Base de datos:** MongoDB Atlas (una base para QA y otra para PROD).
- **Imagen:** `Dockerfile` en la raíz → Docker Hub `2205697/mi-backend-tp8:<número de build>`.

## Estructura

```
back/app.py                     API Flask
back/requirements.txt           dependencias de la app (van a la imagen)
back/requirements-dev.txt       + herramientas de test (pytest, mongomock, ...)
back/tests/                     tests unitarios del backend (pytest)
front/index.html                frontend
front/front_tests/              lógica del front + tests unitarios (Jest)
cypress/e2e/tareas.cy.js        tests de integración E2E (contra QA)
Dockerfile                      la imagen única de la aplicación
azure-pipelines.yml             pipeline CI/CD
sonar-project.properties        configuración de SonarCloud
```

## Correr en local

```bash
# Backend (necesita una MONGO_URI de Atlas o un Mongo local)
cd back
python -m venv venv && venv\Scripts\activate      # Linux/Mac: source venv/bin/activate
pip install -r requirements-dev.txt
set MONGO_URI=mongodb+srv://...                    # Linux/Mac: export MONGO_URI=...
python app.py                                      # http://localhost:8000
```

Con Docker (lo mismo que corre en Azure):

```bash
docker build -t gestor-tareas .
docker run -p 8000:8000 -e MONGO_URI="mongodb+srv://..." -e DB_NAME=tareas_db gestor-tareas
```

## Tests

| Tipo | Herramienta | Comando | Dónde corre en el pipeline |
|---|---|---|---|
| Unitarios backend | pytest + mongomock + unittest.mock | `python -m pytest back/tests --cov=back --cov-config=.coveragerc` | Stage Test |
| Unitarios frontend | Jest | `npm test` | Stage Test |
| Integración / E2E | Cypress | `npx cypress run --config baseUrl=https://<url-qa>` | Stage Deploy QA |

Los tests unitarios **no tocan la base real**: usan `mongomock` (una base falsa en memoria) y
`unittest.mock` para simular fallas (por ejemplo, la base caída → la API responde 500).

## Pipeline y quality gates

| Etapa | Qué hace | Qué la frena |
|---|---|---|
| **Test** | pytest + Jest con coverage, SonarCloud | un test que falla, coverage < 70 % (back o front), Quality Gate de Sonar en rojo |
| **Build** | `docker build` + `push` a Docker Hub con tag = `Build.BuildId` | error de build |
| **Deploy QA** | configura QA, despliega la imagen, health check, Cypress | `/health` sin 200 o con otra versión, un test E2E que falla |
| **Deploy PROD** | espera **aprobación manual**, despliega la misma imagen, health check | rechazo de la aprobación, `/health` que falla |

**Cómo se entera el sistema:** cada `git push` a `tp8` es un evento; el `trigger` del pipeline lo
escucha y un agente (VM Linux de Azure) ejecuta las etapas.

## Rollback

Cada build tiene su imagen con tag propio en Docker Hub (`:140`, `:141`, `:142`...). Para volver
atrás, se re-ejecuta el stage de deploy de un run anterior (Pipelines → run → *Rerun stage*), o
desde el portal se apunta el App Service al tag anterior. No hace falta recompilar nada.

## Secretos

`MONGO_URI` y `DB_NAME` están en los *variable groups* `QA-Variables` y `Production-Variables`
(Pipelines → Library), marcados como secretos. Nunca van en el código ni en la imagen: se inyectan
como variables de entorno del App Service en cada deploy.
