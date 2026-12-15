# ============================================================================
# IMAGEN UNICA DE LA APLICACION (backend Flask + frontend index.html)
# Es EL artefacto del pipeline: se construye UNA sola vez en el stage Build,
# se sube a Docker Hub con el tag = numero de build, y QA y PROD corren
# exactamente esta misma imagen (solo cambian las variables de entorno).
# ============================================================================

# Imagen base liviana de Python (Debian slim)
FROM python:3.11-slim

# No generar .pyc y mostrar los logs al instante (utiles en los logs de Azure)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GUNICORN_WORKERS=2

WORKDIR /app

# 1) Primero SOLO las dependencias: si no cambian, Docker reutiliza esta capa (build mas rapido)
#    requirements.lock = TODAS las dependencias (tambien las indirectas) con version fija y hash.
#    --require-hashes: pip rechaza cualquier paquete cuyo contenido no coincida (supply chain).
#    --only-binary :all: solo instala paquetes ya compilados (wheels): no ejecuta setup.py de nadie.
#    Se regenera con: pip-compile --generate-hashes -o back/requirements.lock back/requirements.txt
COPY back/requirements.lock .
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.lock

# 2) Despues el codigo: el backend y el frontend quedan juntos en /app
#    (Flask sirve el index.html en "/", por eso no hace falta una imagen aparte para el front)
COPY back/app.py .
COPY front/index.html .

# 3) No correr como root (buena practica de seguridad)
RUN useradd --create-home appuser
USER appuser

# Puerto donde escucha gunicorn (en Azure se indica con WEBSITES_PORT=8000)
EXPOSE 8000

# Servidor de produccion (gunicorn), NO el servidor de desarrollo de Flask.
# La cantidad de workers se configura por entorno (QA menos, PROD mas).
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS} --timeout 120 --access-logfile - app:app"]
