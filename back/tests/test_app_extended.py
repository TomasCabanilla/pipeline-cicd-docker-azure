import json
import mongomock
from datetime import datetime, timedelta
from bson import ObjectId
import app as app_module

app_module.tareas_collection = mongomock.MongoClient().db.tareas
app = app_module.app
app.testing = True
client = app.test_client()


def _reset_db():
    app_module.tareas_collection.delete_many({})


def _crear_tarea_directo(**overrides):
    doc = {
        "titulo": "Tarea base",
        "descripcion": "desc",
        "prioridad": "media",
        "categoria": "General",
        "completada": False,
        "fecha_creacion": datetime.now(),
        "fecha_completada": None,
    }
    doc.update(overrides)
    result = app_module.tareas_collection.insert_one(doc)
    return str(result.inserted_id)


# ---------- Rutas raíz / info ----------

def test_get_api_info_devuelve_endpoints():
    response = client.get("/api")
    assert response.status_code == 200
    data = response.get_json()
    assert "mensaje" in data
    assert "endpoints" in data
    assert data["database"] == "MongoDB"


def test_get_root_devuelve_algo():
    response = client.get("/")
    assert response.status_code in (200, 404)


# ---------- GET /tareas ----------

def test_obtener_todas_las_tareas_vacio():
    _reset_db()
    response = client.get("/tareas")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 0
    assert data["tareas"] == []


def test_obtener_todas_las_tareas_con_datos():
    _reset_db()
    _crear_tarea_directo(titulo="Uno")
    _crear_tarea_directo(titulo="Dos")
    response = client.get("/tareas")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 2


# ---------- GET /tareas/<id> ----------

def test_obtener_tarea_por_id_ok():
    _reset_db()
    tid = _crear_tarea_directo(titulo="Buscada")
    response = client.get(f"/tareas/{tid}")
    assert response.status_code == 200
    data = response.get_json()
    assert data["tarea"]["titulo"] == "Buscada"


def test_obtener_tarea_por_id_no_encontrada():
    _reset_db()
    fake_id = str(ObjectId())
    response = client.get(f"/tareas/{fake_id}")
    assert response.status_code == 404
    assert "no encontrada" in response.get_json()["error"].lower()


def test_obtener_tarea_por_id_invalido():
    response = client.get("/tareas/no-es-un-id")
    assert response.status_code == 400
    assert "inválido" in response.get_json()["error"].lower()


# ---------- POST /tareas edge cases ----------

def test_crear_tarea_con_fecha_limite_valida():
    _reset_db()
    tarea = {
        "titulo": "Con fecha",
        "prioridad": "media",
        "fecha_limite": "2026-12-31"
    }
    response = client.post("/tareas", data=json.dumps(tarea), content_type="application/json")
    assert response.status_code == 201


def test_crear_tarea_con_fecha_limite_invalida_devuelve_400():
    tarea = {
        "titulo": "Fecha mal",
        "fecha_limite": "31/12/2026"
    }
    response = client.post("/tareas", data=json.dumps(tarea), content_type="application/json")
    assert response.status_code == 400
    assert "fecha" in response.get_json()["error"].lower()


def test_crear_tarea_sin_body_devuelve_400():
    response = client.post("/tareas", data="{}", content_type="application/json")
    assert response.status_code == 400


# ---------- PUT /tareas/<id> (actualizar) ----------

def test_actualizar_tarea_titulo_ok():
    _reset_db()
    tid = _crear_tarea_directo(titulo="Original")
    response = client.put(
        f"/tareas/{tid}",
        data=json.dumps({"titulo": "Modificado"}),
        content_type="application/json"
    )
    assert response.status_code == 200
    assert response.get_json()["tarea"]["titulo"] == "Modificado"


def test_actualizar_tarea_descripcion_ok():
    _reset_db()
    tid = _crear_tarea_directo()
    response = client.put(
        f"/tareas/{tid}",
        data=json.dumps({"descripcion": "nueva desc"}),
        content_type="application/json"
    )
    assert response.status_code == 200
    assert response.get_json()["tarea"]["descripcion"] == "nueva desc"


def test_actualizar_tarea_sin_datos_devuelve_400():
    _reset_db()
    tid = _crear_tarea_directo()
    response = client.put(f"/tareas/{tid}", data="{}", content_type="application/json")
    assert response.status_code == 400


def test_actualizar_tarea_sin_campos_validos_devuelve_400():
    _reset_db()
    tid = _crear_tarea_directo()
    response = client.put(
        f"/tareas/{tid}",
        data=json.dumps({"basura": "no vale"}),
        content_type="application/json"
    )
    assert response.status_code == 400


def test_actualizar_tarea_no_encontrada():
    fake_id = str(ObjectId())
    response = client.put(
        f"/tareas/{fake_id}",
        data=json.dumps({"titulo": "algo"}),
        content_type="application/json"
    )
    assert response.status_code == 404


def test_actualizar_tarea_id_invalido():
    response = client.put(
        "/tareas/xxx",
        data=json.dumps({"titulo": "x"}),
        content_type="application/json"
    )
    assert response.status_code == 400


# ---------- PUT /tareas/<id>/descompletar ----------

def test_marcar_pendiente_ok():
    _reset_db()
    tid = _crear_tarea_directo(completada=True, fecha_completada=datetime.now())
    response = client.put(f"/tareas/{tid}/descompletar")
    assert response.status_code == 200
    tarea = response.get_json()["tarea"]
    assert tarea["completada"] is False
    assert tarea["fecha_completada"] is None


def test_marcar_pendiente_no_encontrada():
    fake_id = str(ObjectId())
    response = client.put(f"/tareas/{fake_id}/descompletar")
    assert response.status_code == 404


def test_marcar_pendiente_id_invalido():
    response = client.put("/tareas/abc/descompletar")
    assert response.status_code == 400


# ---------- PUT /tareas/<id>/completar (not found) ----------

def test_completar_tarea_no_encontrada():
    fake_id = str(ObjectId())
    response = client.put(f"/tareas/{fake_id}/completar")
    assert response.status_code == 404


# ---------- GET /tareas/estadisticas ----------

def test_estadisticas_sin_tareas():
    _reset_db()
    response = client.get("/tareas/estadisticas")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 0
    assert data["porcentaje_completado"] == 0


def test_estadisticas_con_mix_de_tareas():
    _reset_db()
    _crear_tarea_directo(completada=True)
    _crear_tarea_directo(completada=True)
    _crear_tarea_directo(completada=False)
    response = client.get("/tareas/estadisticas")
    data = response.get_json()
    assert data["total"] == 3
    assert data["completadas"] == 2
    assert data["pendientes"] == 1
    assert data["porcentaje_completado"] > 0


# ---------- GET /tareas/filtrar ----------

def test_filtrar_por_prioridad():
    _reset_db()
    _crear_tarea_directo(prioridad="alta")
    _crear_tarea_directo(prioridad="baja")
    response = client.get("/tareas/filtrar?prioridad=alta")
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


def test_filtrar_por_categoria():
    _reset_db()
    _crear_tarea_directo(categoria="Trabajo")
    _crear_tarea_directo(categoria="Personal")
    response = client.get("/tareas/filtrar?categoria=Trabajo")
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


def test_filtrar_por_estado_completada_true():
    _reset_db()
    _crear_tarea_directo(completada=True)
    _crear_tarea_directo(completada=False)
    response = client.get("/tareas/filtrar?completada=true")
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


def test_filtrar_por_estado_completada_false():
    _reset_db()
    _crear_tarea_directo(completada=True)
    _crear_tarea_directo(completada=False)
    response = client.get("/tareas/filtrar?completada=false")
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


def test_filtrar_sin_parametros_devuelve_todas():
    _reset_db()
    _crear_tarea_directo()
    _crear_tarea_directo()
    response = client.get("/tareas/filtrar")
    assert response.status_code == 200
    assert response.get_json()["total"] == 2


# ---------- GET /tareas/vencidas ----------

def test_tareas_vencidas():
    _reset_db()
    ayer = datetime.now() - timedelta(days=1)
    manana = datetime.now() + timedelta(days=1)
    _crear_tarea_directo(fecha_limite=ayer, completada=False)
    _crear_tarea_directo(fecha_limite=manana, completada=False)
    response = client.get("/tareas/vencidas")
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


# ---------- GET /tareas/proximas ----------

def test_tareas_proximas_7_dias():
    _reset_db()
    dentro_de_3 = datetime.now() + timedelta(days=3)
    dentro_de_30 = datetime.now() + timedelta(days=30)
    _crear_tarea_directo(fecha_limite=dentro_de_3, completada=False)
    _crear_tarea_directo(fecha_limite=dentro_de_30, completada=False)
    response = client.get("/tareas/proximas")
    assert response.status_code == 200
    assert response.get_json()["total"] == 1


# ---------- GET /tareas/categorias ----------

def test_categorias_agrupa_y_cuenta():
    _reset_db()
    _crear_tarea_directo(categoria="Trabajo")
    _crear_tarea_directo(categoria="Trabajo")
    _crear_tarea_directo(categoria="Personal")
    response = client.get("/tareas/categorias")
    assert response.status_code == 200
    categorias = response.get_json()["categorias"]
    assert len(categorias) == 2
    trabajo = next(c for c in categorias if c["categoria"] == "Trabajo")
    assert trabajo["total"] == 2


# ---------- GET /tareas/exportar ----------

def test_exportar_tareas_incluye_todas():
    _reset_db()
    _crear_tarea_directo(titulo="Export1")
    _crear_tarea_directo(titulo="Export2")
    response = client.get("/tareas/exportar")
    assert response.status_code == 200
    data = response.get_json()
    assert data["total"] == 2
    assert "exportado_en" in data


# ---------- DELETE /tareas/completadas ----------

def test_eliminar_completadas_borra_solo_las_completadas():
    _reset_db()
    _crear_tarea_directo(completada=True)
    _crear_tarea_directo(completada=True)
    _crear_tarea_directo(completada=False)
    response = client.delete("/tareas/completadas")
    assert response.status_code == 200
    assert response.get_json()["cantidad"] == 2
    # queda 1 pendiente
    restantes = client.get("/tareas").get_json()["total"]
    assert restantes == 1


# ---------- DELETE /tareas/<id> ----------

def test_eliminar_tarea_ok():
    _reset_db()
    tid = _crear_tarea_directo()
    response = client.delete(f"/tareas/{tid}")
    assert response.status_code == 200
    assert "eliminada" in response.get_json()["mensaje"].lower()


def test_eliminar_tarea_no_encontrada():
    _reset_db()
    fake_id = str(ObjectId())
    response = client.delete(f"/tareas/{fake_id}")
    assert response.status_code == 404


def test_eliminar_tarea_id_invalido():
    response = client.delete("/tareas/no-id")
    assert response.status_code == 400


# ---------- serializar_tarea (llamada indirecta a fecha_limite) ----------

def test_get_tarea_serializa_fecha_limite():
    _reset_db()
    tid = _crear_tarea_directo(fecha_limite=datetime(2027, 5, 20))
    response = client.get(f"/tareas/{tid}")
    tarea = response.get_json()["tarea"]
    assert tarea["fecha_limite"] == "2027-05-20"


def test_serializar_tarea_none_devuelve_none():
    assert app_module.serializar_tarea(None) is None


# ---------- init_db ----------

def test_init_db_no_falla():
    # Solo verificamos que no explota con la colección mock
    app_module.init_db()
