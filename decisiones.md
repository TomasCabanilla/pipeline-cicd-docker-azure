# Decisiones técnicas (TP5 a TP8)

Cada decisión con su porqué. Las de un TP se mantienen en los siguientes, salvo que se diga lo contrario.

## TP5 — Pipeline y entornos

| Decisión | Por qué |
|---|---|
| **Azure DevOps Pipelines en YAML** (`azure-pipelines.yml`) | El pipeline queda versionado junto al código: un cambio en el pipeline se revisa como cualquier otro cambio. |
| **4 stages: Test → Build → Deploy QA → Deploy PROD** con `dependsOn` + `condition: succeeded()` | Cada caja solo corre si la anterior pasó. Lo más barato y rápido de detectar (tests) va primero; lo que afecta a usuarios reales (PROD) va último. |
| **Trigger en la rama** | Cada push es un evento que dispara el pipeline solo: nadie tiene que acordarse de correr las pruebas. |
| **Dos App Services (QA y PROD)** separados | QA es una copia de producción sin usuarios: se puede romper sin que nadie lo sufra. |
| **Environments `QA` y `PROD` con jobs `deployment`** | Dan historial de qué versión se desplegó, cuándo y por quién. |
| **Aprobación manual en el environment PROD** | Es *entrega continua*: el software siempre queda listo para salir, pero cuándo sale es una decisión de negocio de una persona. Sin aprobación sería *despliegue continuo*. |
| **Variable groups `QA-Variables` y `Production-Variables`** | Los secretos (`MONGO_URI`) no van en el código. Cada entorno tiene su propia base. |
| **Health check después de cada deploy** | El deploy puede "terminar bien" y la app no arrancar. El health check lo confirma desde afuera. |

## TP6 — Tests unitarios

| Decisión | Por qué |
|---|---|
| **pytest** para el backend y **Jest** para el frontend | Son los estándar de cada lenguaje, corren en el agente sin configuración extra y generan reportes JUnit y de coverage. |
| **Patrón AAA** (Arrange, Act, Assert) | Cada test se lee igual: preparo, ejecuto, verifico. |
| **mongomock** como base falsa | Aísla la lógica: los unitarios no dependen de Atlas, de la red ni de datos previos. Corren en segundos y siempre dan lo mismo. |
| **`unittest.mock.patch` para simular fallas** (`test_errores_y_health.py`) | La base caída no se puede provocar a mano en cada corrida. Con un mock que tira `PyMongoError` se prueba que la API responde 500 en JSON en vez de romperse, y que `/health` devuelve 503. |
| **Casos borde**: título vacío, id inválido, fechas mal formadas, texto con caracteres de regex | Ahí es donde aparecen los bugs reales. |
| **Lógica del front extraída a módulos** (`front/front_tests/*.js`) | Para poder testearla con Jest sin navegador. |

## TP7 — Calidad: coverage, SonarCloud, Cypress

| Decisión | Por qué |
|---|---|
| **Gate de coverage ≥ 70 % en back y front** (`--cov-fail-under=70` y `coverageThreshold`) | Si alguien agrega código sin tests, el pipeline se frena en vez de solo avisar. |
| **Coverage medido sobre el código de la app, no sobre los tests** (`.coveragerc`, `collectCoverageFrom` sin `*.test.js`) | Medir los propios tests infla el número y no dice nada. |
| **SonarCloud con Quality Gate bloqueante** (`sonar.qualitygate.wait=true`, sin `continueOnError`) | Antes el gate solo informaba. Ahora un gate en rojo frena el pipeline. El parámetro `sonarBloqueante` permite apagarlo a mano en una emergencia, dejando registro. |
| **Arreglo de issues de Sonar** | Ver la tabla en el documento técnico: `except:` genéricos, CORS abierto a cualquier origen e inyección de regex en las búsquedas. |
| **Cypress para integración (E2E) contra QA** | Prueba todo junto y de verdad (front + back + Atlas). Corre después del deploy a QA porque necesita la app viva. Si falla, PROD no se despliega. |
| **Publicar resultados y coverage en Azure DevOps** | Las pestañas *Tests* y *Code Coverage* del run muestran qué falló sin leer logs. |

## TP8 — Contenedores

| Decisión | Por qué |
|---|---|
| **Docker Hub** como registry (en lugar de ACR) | Gratis para imágenes públicas y ya teníamos la cuenta y la service connection. ACR conviene cuando la imagen tiene que ser privada y dentro de Azure. |
| **Una sola imagen** (back + `index.html`) con `Dockerfile` en la raíz | Flask ya sirve el front en `/`. Una imagen = un artefacto: lo que se probó en QA es exactamente lo que se instala en PROD. Se eliminaron `back/Dockerfile`, `front/Dockerfile` y la imagen `mi-front-tp6`, que no se usaban. |
| **Se eliminó el deploy por ZIP** | Antes se construían imágenes pero se desplegaba un ZIP y Azure instalaba dependencias al arrancar (`pip install` en el startup). Ahora se despliega la imagen ya armada: arranca igual en todos lados. |
| **Tag = `Build.BuildId`, nunca `latest`** | `latest` cambia de contenido y no se sabe qué versión corre. Con el número de build cada imagen es inmutable y trazable, y el rollback es desplegar el tag anterior. |
| **gunicorn** como servidor dentro del contenedor | El servidor de Flask (`app.run`) es solo para desarrollo. gunicorn maneja varios procesos (workers) en paralelo. |
| **Usuario no root** en la imagen | Si alguien explota la app, no tiene permisos de root dentro del contenedor. |
| **`requirements.lock` con hashes** (generado con `pip-compile --generate-hashes`) | La imagen instala exactamente las mismas versiones siempre, y pip rechaza un paquete si su contenido cambió. |
| **`requirements.txt` (app) separado de `requirements-dev.txt` (tests)** | La imagen solo lleva lo necesario para correr: más chica y con menos superficie de ataque. |
| **Configuración distinta en PROD** | La imagen es la misma; cambia la configuración. Ver la tabla QA vs PROD en el documento técnico. |
| **`/health` devuelve entorno y versión** | El health check del pipeline exige que responda la versión del build actual: si el App Service sigue corriendo la imagen vieja, falla. |
| **App Service (Web App for Containers)** en lugar de AKS o Container Apps | Es el servicio más simple para un solo contenedor web y ya teníamos los dos App Services. AKS sería sobredimensionado para esta app. |
