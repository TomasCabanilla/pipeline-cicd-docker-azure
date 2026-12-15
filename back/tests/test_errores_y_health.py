"""
Tests de MANEJO DE ERRORES y HEALTH CHECK.

Aca el mock no solo reemplaza la base: la hace FALLAR a proposito.
Con unittest.mock.patch reemplazo la coleccion por un MagicMock cuyo metodo
tira PyMongoError (como si Atlas estuviera caido) y verifico que la API
responda un 500 en JSON en vez de romperse. Asi pruebo el camino de error
de forma aislada, sin necesitar una base real caida.
"""
from unittest.mock import MagicMock, patch

import mongomock
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError

import app as app_module

app_module.tareas_collection = mongomock.MongoClient().db.tareas
app = app_module.app
app.testing = True
client = app.test_client()


def _coleccion_caida():
    """Arrange comun: una coleccion falsa en la que TODO falla como si la base estuviera caida."""
    coleccion = MagicMock()
    error = PyMongoError("base de datos caida (simulada)")
    coleccion.find.side_effect = error
    coleccion.insert_one.side_effect = error
    coleccion.count_documents.side_effect = error
    coleccion.delete_one.side_effect = error
    return coleccion


# ---------- Base de datos caida -> 500 en JSON ----------

def test_listar_tareas_con_base_caida_devuelve_500():
    # Arrange
    with patch.object(app_module, "tareas_collection", _coleccion_caida()):
        # Act
        response = client.get("/tareas")
    # Assert
    assert response.status_code == 500
    assert "error" in response.get_json()


def test_crear_tarea_con_base_caida_devuelve_500():
    # Arrange
    with patch.object(app_module, "tareas_collection", _coleccion_caida()):
        # Act
        response = client.post("/tareas", json={"titulo": "No se va a guardar"})
    # Assert
    assert response.status_code == 500
    assert "base de datos" in response.get_json()["error"]


def test_estadisticas_con_base_caida_devuelve_500():
    with patch.object(app_module, "tareas_collection", _coleccion_caida()):
        response = client.get("/tareas/estadisticas")
    assert response.status_code == 500


def test_eliminar_con_base_caida_devuelve_500_y_no_400():
    # Un id valido + base caida NO es un "id invalido": tiene que ser 500, no 400
    with patch.object(app_module, "tareas_collection", _coleccion_caida()):
        response = client.delete("/tareas/507f1f77bcf86cd799439011")
    assert response.status_code == 500


# ---------- Health check ----------

def test_health_ok_cuando_la_base_responde():
    # Arrange: el ping a la base "funciona" (mock que no tira error)
    with patch.object(app_module, "ping_base_de_datos", return_value=None):
        # Act
        response = client.get("/health")
    # Assert
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert "version" in data and "entorno" in data


def test_health_503_cuando_la_base_no_responde():
    # Arrange: el ping tira timeout, como cuando Atlas esta pausado
    with patch.object(app_module, "ping_base_de_datos",
                      side_effect=ServerSelectionTimeoutError("timeout")):
        response = client.get("/health")
    assert response.status_code == 503
    assert response.get_json()["database"] == "sin conexion"


# ---------- Seguridad: texto del usuario en busquedas ----------

def test_buscar_con_caracteres_de_regex_no_rompe():
    # Arrange: un texto que como regex seria invalido
    app_module.tareas_collection.delete_many({})
    client.post("/tareas", json={"titulo": "Repasar (TP8) Docker"})
    # Act: busco con parentesis sin cerrar
    response = client.get("/tareas/buscar?q=(TP8")
    # Assert: se escapa y busca el texto literal
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


def test_escapar_regex_escapa_caracteres_especiales():
    assert app_module.escapar_regex("a.b*") == r"a\.b\*"


# ---------- Configuracion invalida: la app tiene que ARRANCAR igual ----------

def test_app_arranca_con_mongo_uri_invalida_y_health_avisa():
    """Antes, una MONGO_URI mal escrita tiraba InvalidURI al importar app.py y el
    contenedor se caia en bucle en Azure. Lo pruebo en un proceso aparte (para no
    pisar el modulo que usan los otros tests) con una URI invalida."""
    import os, subprocess, sys
    codigo = (
        "import app; c = app.app.test_client(); r = c.get('/health'); "
        "print(r.status_code, r.get_json()['database'])"
    )
    entorno = dict(os.environ, MONGO_URI="https://esto-no-es-una-uri-de-mongo/")
    carpeta_back = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    resultado = subprocess.run([sys.executable, "-c", codigo], cwd=carpeta_back,
                               env=entorno, capture_output=True, text=True, timeout=60)
    assert resultado.returncode == 0, resultado.stderr
    assert "503 MONGO_URI invalida" in resultado.stdout
