# Documento técnico — TP7 y TP8

Gestor de tareas · Ingeniería de Software 3 · Aguirre – Cabanilla

> Las marcas **[captura pendiente]** se completan con capturas del run del pipeline
> (Azure DevOps, SonarCloud, Docker Hub y el portal de Azure).

---

# Parte 1 — TP7: Calidad de código

## 1.1 Stack y por qué

| Pieza | Herramienta | Justificación |
|---|---|---|
| Tests unitarios backend | pytest + pytest-cov | Estándar de Python, reporte de coverage en Cobertura (lo leen Azure DevOps y Sonar). |
| Aislamiento de la base | mongomock + unittest.mock | La base falsa hace los tests rápidos y repetibles. El mock permite simular fallas (base caída). |
| Tests unitarios frontend | Jest | Estándar de JavaScript, trae coverage y mocks (`jest.fn()` para `fetch`). |
| Análisis estático | SonarCloud | Bugs, vulnerabilidades, code smells y duplicación, con un Quality Gate integrado al pipeline. |
| Integración / E2E | Cypress | Prueba la app desplegada de verdad, como un usuario, contra QA. |

## 1.2 Coverage

| | Inicial | Final | Gate |
|---|---|---|---|
| Backend (`back/app.py`) | 97 % (medido incluyendo los archivos de test) | **93 %** (solo código de la app, 53 tests) | ≥ 70 %, bloqueante |
| Frontend (`front/front_tests/*.js`) | [dato inicial pendiente] (también medía los `*.test.js`) | **100 % líneas, 88,75 % ramas** (64 tests) | ≥ 70 %, bloqueante |

El número final del backend es **más bajo** que el inicial, y está bien: antes el coverage incluía
los propios archivos de test (que siempre se ejecutan al 100 %) y eso inflaba el resultado. Ahora
`.coveragerc` y `collectCoverageFrom` miden solo el código de la aplicación.

Las líneas del backend sin cubrir son el bloque `if __name__ == '__main__'` (solo corre en local) y
la creación de índices, que no tienen lógica de negocio.

[captura pendiente: pestaña *Code Coverage* del run]

## 1.3 SonarCloud

**Estado inicial:** 9 vulnerabilidades, 1 bug y 34 code smells. El Quality Gate no frenaba el
pipeline (`continueOnError: true`).

**Issues corregidos en `back/app.py`:**

| # | Issue | Riesgo | Corrección |
|---|---|---|---|
| 1 | `except:` genéricos (5 en los endpoints con id y 1 al parsear fechas) | Atrapaban **cualquier** error, incluso la base caída, y lo devolvían como "id inválido" (400). Escondían fallas reales. | Excepciones específicas: `except (InvalidId, TypeError)` y `except ValueError`. Los errores de la base los maneja un `@app.errorhandler(PyMongoError)` que responde 500. |
| 2 | CORS abierto a cualquier origen (`CORS(app)`) | Cualquier sitio podía llamar a la API desde el navegador de un usuario. | Orígenes permitidos por variable de entorno `CORS_ORIGINS` (en cada entorno, solo su propia URL). |
| 3 | Inyección de expresiones regulares en `/tareas/buscar` y `/tareas/filtrar` | El texto del usuario se usaba directo como `$regex`: un `(` rompía la consulta (error 500) y un patrón malicioso podía colgar la base (ReDoS). | `re.escape()` sobre el texto antes de armar la consulta. Test: `test_buscar_con_caracteres_de_regex_no_rompe`. |
| 4 | Conexión a Mongo sin timeout | Si Atlas no respondía, cada request quedaba colgado ~30 s. | `serverSelectionTimeoutMS=5000`. |
| 5 | Servidor de desarrollo escuchando en todas las interfaces (`host='0.0.0.0'`) | Expone el servidor de desarrollo a la red. | `app.run` escucha en `127.0.0.1` por defecto. En el contenedor el servidor es gunicorn. |
| 6 | Dockerfiles corriendo como root y con `COPY . .` | Si atacan la app, tienen root; y se podían copiar archivos sensibles a la imagen. | Imagen nueva con usuario `appuser` y copiando solo `app.py` e `index.html`. |
| 7 | Dependencias sin versiones bloqueadas e instaladas desde código fuente | Un paquete alterado o una dependencia indirecta nueva entraba sin control (ataque de *supply chain*). | `back/requirements.lock` con todas las versiones y su hash; `pip install --require-hashes --only-binary :all:`. |
| 8 | Campo de búsqueda sin `label` (bug de accesibilidad) | Un lector de pantalla no sabe qué es el campo. | `<label>` + `aria-label`. |

**Issue aceptado con justificación (no se cambia el código):** *S4502 – protección CSRF*. CSRF afecta
a apps que autentican con cookies de sesión: el navegador las manda solo y un sitio malicioso puede
aprovecharlas. Esta API es JSON, no usa sesiones ni cookies, y CORS solo admite el propio origen, así
que no hay vector de CSRF. Se marcó como *Accepted* en SonarCloud con esta explicación.

**Quality Gate bloqueante:** `SonarCloudPrepare` usa `sonar.qualitygate.wait=true`, así el paso
*Analyze* espera el resultado y **falla** si el gate está en rojo. Se quitó `continueOnError`.

[captura pendiente: SonarCloud antes / después]

## 1.4 Cypress (integración E2E)

Corre en el stage **Deploy QA**, contra la URL real de QA (front + back + Atlas). Si falla un test,
el stage queda en rojo y **PROD no se despliega**.

| Test | Qué valida |
|---|---|
| Carga la página principal | El front se sirve y se renderiza. |
| Se conecta a la API | El backend responde en el mismo origen. |
| Obtiene la lista de tareas | `GET /tareas` contra la base real. |
| Crea una tarea | `POST /tareas` → 201 y la tarea queda guardada. |
| Rechaza una tarea sin título | Caso de error: `POST /tareas` sin título → 400. |
| Actualiza una tarea | `PUT /tareas/:id` modifica de verdad. |

**Unitario vs integración:** el unitario prueba una pieza sola con la base falsa, antes del build, y
encuentra errores de lógica. El de integración prueba todo junto y real, después del deploy, y
encuentra lo que el unitario no ve: configuración mal puesta, base que no conecta, front y back que no
se entienden.

[captura pendiente: pestaña *Tests* con los resultados de Cypress]

## 1.5 Configuración del pipeline (quality gates)

| Gate | Dónde | Cómo se configura |
|---|---|---|
| Tests unitarios | Test | pytest / Jest devuelven error si un test falla |
| Coverage back ≥ 70 % | Test | `--cov-fail-under=70` |
| Coverage front ≥ 70 % | Test | `coverageThreshold.global` en `package.json` |
| Quality Gate Sonar | Test | `sonar.qualitygate.wait=true` |
| Health check | Deploy QA y PROD | `/health` debe dar 200 **y** la versión del build actual; si no, `exit 1` |
| Tests E2E | Deploy QA | `npx cypress run`, sin `continueOnError` |
| Aprobación manual | Deploy PROD | *Approval check* en el environment `PROD` |

## 1.6 Reflexión TP7

Lo más importante fue convertir los controles de "informativos" en "bloqueantes". Al principio el
pipeline tenía Sonar, coverage y Cypress, pero varios estaban con `continueOnError` o `|| true`, así
que el pipeline quedaba en verde aunque algo fallara. Un control que no frena es solo un reporte.
También aprendimos que un número alto de coverage puede ser engañoso (medíamos los propios tests) y que
Sonar encuentra problemas reales que los tests no ven, como el `except:` que disfrazaba la base caída
de "id inválido".

---

# Parte 2 — TP8: Contenedores

## 2.1 Registry y artefacto

- **Registry:** Docker Hub, `2205697/mi-backend-tp8`.
- **Artefacto único:** una imagen con el backend Flask y el `index.html`, servida por gunicorn
  (`Dockerfile` en la raíz). Se construye **una vez** en el stage Build.
- **Tags:** cada imagen se etiqueta con `$(Build.BuildId)`. No se usa `latest`: la imagen desplegada
  siempre es identificable y el rollback es desplegar el tag anterior.
- **Deploy:** `AzureWebAppContainer@1` le indica al App Service qué imagen usar; el App Service la
  **descarga** de Docker Hub y la **enciende** (contenedor).

[captura pendiente: Docker Hub con los tags por número de build]

## 2.2 QA vs PROD (misma imagen, distinta configuración)

| Aspecto | QA | PROD |
|---|---|---|
| Imagen | `mi-backend-tp8:<build>` | **la misma** `mi-backend-tp8:<build>` |
| Base de datos | Atlas, base de QA (`QA-Variables`) | Atlas, base de PROD (`Production-Variables`) |
| `APP_ENV` | `QA` | `PROD` |
| Workers de gunicorn | 1 (poco tráfico, solo pruebas) | 3 (usuarios reales en paralelo) |
| CORS | solo la URL de QA | solo la URL de PROD |
| HTTPS obligatorio | no forzado | `--https-only true` |
| Always On | no (puede dormirse, no importa) | sí (requiere plan B1 o superior; en F1 se informa y sigue) |
| Aprobación para desplegar | automática | manual (*Approval check*) |
| Validaciones post-deploy | health check + Cypress | health check |
| Datos | de prueba (Cypress crea tareas) | reales |

[captura pendiente: *Configuration* de cada App Service]

## 2.3 Alternativas evaluadas

| Opción | Ventaja | Por qué no (por ahora) |
|---|---|---|
| **Azure Container Registry** | Privado e integrado con Azure (identidad administrada). | Tiene costo mensual; Docker Hub alcanza para una imagen pública. Sería la opción en una empresa. |
| **Azure Container Apps** | Escala a cero y por demanda; paga por uso. | Requiere migrar los App Services ya creados; para la materia App Service es más simple. |
| **AKS (Kubernetes)** | Control total, muchos servicios. | Sobredimensionado y caro para un solo contenedor. |
| **Dos imágenes (front en nginx + back)** | Escalan por separado. | Más piezas, CORS entre dominios y dos deploys. Flask ya sirve el front. |

## 2.4 Costos (aprox., sin descuentos)

| Recurso | Plan | Costo |
|---|---|---|
| App Service QA | F1 (gratis) | USD 0 |
| App Service PROD | F1 hoy; B1 recomendado (Always On) | USD 0 / ~USD 13 al mes |
| Docker Hub | Free, imágenes públicas | USD 0 |
| MongoDB Atlas | M0 (gratis) | USD 0 |
| Azure DevOps | 1 agente hosteado gratis | USD 0 |
| SonarCloud | gratis para proyectos públicos | USD 0 |

Ahorro aplicado: QA en el plan gratis, y el pipeline enciende los App Services solo cuando despliega.

## 2.5 Escalabilidad

- **Vertical:** pasar el plan (B1 → S1 → P1v3) da más CPU y RAM; los workers de gunicorn se suben con
  la variable `gunicornWorkers` del pipeline (1 en QA, 3 en PROD) sin reconstruir la imagen.
- **Horizontal:** desde el plan S1 se agregan instancias del mismo contenedor (*scale out*), incluso
  automáticamente por CPU. Funciona porque la app no guarda estado en el contenedor: todo está en Atlas.
- **Base:** Atlas escala aparte (M0 → M10 o más, réplicas).

## 2.6 Reflexión TP8

El cambio de fondo fue pasar de desplegar un ZIP, donde Azure instalaba dependencias al arrancar, a
desplegar **una imagen ya armada**. Ahora lo que pasó los tests y Cypress en QA es exactamente lo que
corre en PROD; solo cambian las variables de entorno. El tag por número de build hace que siempre sepamos
qué versión está corriendo (lo muestra `/health`) y que volver atrás sea desplegar el tag anterior.

[captura pendiente: run completo con las 4 etapas en verde y la aprobación de PROD]
