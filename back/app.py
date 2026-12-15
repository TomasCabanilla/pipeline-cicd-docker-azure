# ============================================================================
# BACKEND — API REST de Tareas (Flask + MongoDB)
# Este archivo es el corazon del backend. gunicorn lo importa como 'app:app'
# (el objeto Flask 'app' de mas abajo) y lo sirve dentro del contenedor Docker.
# ============================================================================

from flask import Flask, request, jsonify, send_from_directory  # Flask + utilidades para JSON y servir archivos
from flask_cors import CORS       # Permite que el frontend (otro origen) llame a la API
from datetime import datetime, timedelta  # Manejo de fechas (creacion, limite, completada)
from pymongo import MongoClient   # Cliente oficial de MongoDB
from pymongo.errors import PyMongoError  # Error base de pymongo (base caida, timeout, etc.)
from bson import ObjectId         # Tipo de los _id de Mongo (hay que convertirlo a string)
from bson.errors import InvalidId # Error que tira ObjectId() cuando el id no es valido
import os                         # Para leer variables de entorno
import re                         # Para escapar el texto que el usuario usa en busquedas (regex)


app = Flask(__name__)  # Crea la aplicacion Flask (este 'app' es el que usa gunicorn -> app:app)
# CORS restringido (antes estaba abierto a TODOS los origenes y Sonar lo marcaba como
# vulnerabilidad). El frontend lo sirve este mismo Flask (mismo origen), asi que no
# necesita CORS; solo se habilitan los origenes listados en CORS_ORIGINS (ej. para desarrollo).
CORS(app, origins=[o.strip() for o in os.getenv('CORS_ORIGINS', 'http://localhost:8000').split(',') if o.strip()])

# --- Datos del entorno (se ven en /health) ---
# APP_ENV y APP_VERSION los pone el pipeline en cada App Service: asi se ve en que
# entorno estoy (QA o PROD) y que imagen (tag = numero de build) esta corriendo.
APP_ENV = os.getenv('APP_ENV', 'local')
APP_VERSION = os.getenv('APP_VERSION', 'dev')

# --- Configuración de MongoDB (se lee de variables de entorno) ---
# En Azure, MONGO_URI y DB_NAME llegan desde los variable groups del pipeline.
# Si no existen, usa los defaults (utiles para correr local).
# .strip() y quitar comillas por si el connection string llega con espacios,
# saltos de línea o comillas accidentales desde las variables de entorno.
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/').strip().strip('"').strip("'").strip()
DB_NAME = os.getenv('DB_NAME', 'tareas_db').strip()

# --- Cliente de MongoDB ---
# Esto se ejecuta al IMPORTAR el modulo. Si MONGO_URI esta mal formado, MongoClient
# tira InvalidURI y, sin este try, el contenedor entero se caia al arrancar (Azure lo
# reintentaba y terminaba apagando la app). Ahora la app ARRANCA igual, lo deja en el
# log y /health responde 503 explicando que la configuracion de la base es invalida.
CONFIG_DB_VALIDA = True
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)  # Atlas via mongodb+srv://; falla en 5s si no hay base
except PyMongoError as error_config:
    CONFIG_DB_VALIDA = False
    print(f"ERROR: MONGO_URI invalida ({type(error_config).__name__}): revisar el variable group del entorno", flush=True)
    client = MongoClient('mongodb://configuracion-invalida:27017/', serverSelectionTimeoutMS=2000, connect=False)
db = client[DB_NAME]              # Selecciona la base de datos
tareas_collection = db['tareas']  # Selecciona la coleccion 'tareas' (equivale a una "tabla")

def init_db():
    """Inicializar colección de MongoDB con índices.
    OJO: solo se llama en el bloque __main__ (local). En Azure, gunicorn NO
    ejecuta __main__, asi que los indices no se crean automaticamente en prod."""
    try:
        # Crear índices para mejorar performance de las consultas
        tareas_collection.create_index('fecha_creacion')
        tareas_collection.create_index('prioridad')
        tareas_collection.create_index('categoria')
        tareas_collection.create_index('completada')
        print("✅ Base de datos MongoDB inicializada")
    except Exception as e:
        print(f"⚠️  Error inicializando DB: {e}")

def serializar_tarea(tarea):
    """Convertir ObjectId a string y fechas a ISO format.
    Necesario porque JSON no sabe serializar los tipos ObjectId ni datetime de Mongo."""
    if tarea:
        tarea['_id'] = str(tarea['_id'])
        if 'fecha_creacion' in tarea and isinstance(tarea['fecha_creacion'], datetime):
            tarea['fecha_creacion'] = tarea['fecha_creacion'].isoformat()
        if 'fecha_completada' in tarea and isinstance(tarea['fecha_completada'], datetime):
            tarea['fecha_completada'] = tarea['fecha_completada'].isoformat()
        if 'fecha_limite' in tarea and isinstance(tarea['fecha_limite'], datetime):
            tarea['fecha_limite'] = tarea['fecha_limite'].strftime('%Y-%m-%d')
    return tarea

def escapar_regex(texto):
    """Escapa el texto del usuario antes de usarlo en un $regex de Mongo.
    Sin esto, un usuario podria mandar una expresion regular maliciosa (inyeccion /
    ReDoS). Issue de seguridad detectado por SonarCloud."""
    return re.escape(texto)


def ping_base_de_datos():
    """Verifica que la base responda. Separado en una funcion para poder mockearlo en los tests."""
    client.admin.command('ping')


# ============================================================================
# MANEJO DE ERRORES
# Si la base de datos falla (Atlas caido, timeout, credenciales mal), pymongo tira
# PyMongoError. En vez de devolver un HTML de error 500 generico, devolvemos un JSON
# claro. Esto se prueba en los tests unitarios con un mock que simula la caida.
# ============================================================================
@app.errorhandler(PyMongoError)
def error_base_de_datos(error):
    app.logger.error("Error de base de datos: %s", error)
    return jsonify({"error": "Error interno: la base de datos no esta disponible"}), 500


# ============================================================================
# RUTAS / ENDPOINTS DE LA API
# Cada @app.route asocia una URL + metodo HTTP (GET/POST/PUT/DELETE) a una funcion.
# Es una API REST clasica sobre la coleccion 'tareas'.
# ============================================================================

# Ruta '/' -> sirve el FRONTEND. Por esto el frontend "corre" en el mismo
# App Service que el backend: Flask devuelve el index.html directamente.
@app.route('/')
def servir_frontend():
    """Servir el frontend (intenta carpeta de desarrollo y luego raíz para despliegue)"""
    # Intento 1: carpeta de desarrollo ../front (cuando corres local con back/ y front/ separados)
    try:
        return send_from_directory('../front', 'index.html')
    except Exception:
        pass

    # Intento 2: carpeta actual (en la imagen Docker, index.html se copia junto a app.py en /app)
    try:
        return send_from_directory('.', 'index.html')
    except Exception:
        return jsonify({
            "mensaje": "Frontend no disponible",
            "api": "/api"
        })

# Ruta '/health' -> HEALTH CHECK. La usa el pipeline despues de cada deploy:
# 200 si la app y la base responden; 503 si la base no responde.
# Devuelve el entorno y la version (tag de la imagen) para verificar que se desplego la imagen correcta.
@app.route('/health')
def health():
    if not CONFIG_DB_VALIDA:
        return jsonify({"status": "error", "database": "MONGO_URI invalida",
                        "entorno": APP_ENV, "version": APP_VERSION}), 503
    try:
        ping_base_de_datos()
    except PyMongoError:
        return jsonify({"status": "error", "database": "sin conexion",
                        "entorno": APP_ENV, "version": APP_VERSION}), 503
    return jsonify({"status": "ok", "database": "ok",
                    "entorno": APP_ENV, "version": APP_VERSION}), 200

# Ruta '/api' -> "documentacion viva": devuelve un JSON listando todos los endpoints.
@app.route('/api')
def info_api():
    return jsonify({
        "mensaje": "🚀 API de Tareas funcionando!",
        "version": "2.0",
        "database": "MongoDB",
        "endpoints": {
            "GET /tareas": "Ver todas las tareas",
            "GET /tareas/<id>": "Obtener una tarea por ID",
            "POST /tareas": "Crear nueva tarea (soporta: titulo, descripcion, prioridad, categoria, fecha_limite)",
            "PUT /tareas/<id>": "Actualizar título/descripción de una tarea",
            "PUT /tareas/<id>/completar": "Completar una tarea",
            "PUT /tareas/<id>/descompletar": "Marcar tarea como pendiente",
            "DELETE /tareas/<id>": "Eliminar una tarea",
            "DELETE /tareas/completadas": "Eliminar todas las tareas completadas",
            "GET /tareas/buscar?q=<query>": "Buscar tareas por título o descripción",
            "GET /tareas/filtrar?prioridad=&categoria=&completada=": "Filtrar tareas por múltiples criterios",
            "GET /tareas/vencidas": "Obtener tareas vencidas (fecha límite pasada)",
            "GET /tareas/proximas": "Obtener tareas con fecha límite en próximos 7 días",
            "GET /tareas/categorias": "Listar todas las categorías con conteo",
            "GET /tareas/estadisticas": "Obtener estadísticas de tareas",
            "GET /tareas/exportar": "Exportar todas las tareas en JSON"
        }
    })

@app.route('/tareas', methods=['GET'])
def obtener_tareas():
    tareas = list(tareas_collection.find().sort('fecha_creacion', -1))
    tareas = [serializar_tarea(tarea) for tarea in tareas]
    
    return jsonify({
        "tareas": tareas,
        "total": len(tareas)
    })

@app.route('/tareas', methods=['POST'])
def crear_tarea():
    datos = request.get_json()
    
    if not datos or 'titulo' not in datos:
        return jsonify({"error": "El título es obligatorio"}), 400
    
    prioridad = datos.get('prioridad', 'media')
    
    # Validar prioridad
    if prioridad not in ['baja', 'media', 'alta']:
        return jsonify({"error": "Prioridad inválida. Debe ser: baja, media o alta"}), 400
    
    nueva_tarea = {
        "titulo": datos['titulo'],
        "descripcion": datos.get('descripcion', ''),
        "prioridad": prioridad,
        "categoria": datos.get('categoria', ''),
        "completada": False,
        "fecha_creacion": datetime.now(),
        "fecha_completada": None
    }
    
    # Agregar fecha límite si existe
    if datos.get('fecha_limite'):
        try:
            nueva_tarea['fecha_limite'] = datetime.strptime(datos['fecha_limite'], '%Y-%m-%d')
        except ValueError:
            return jsonify({"error": "Formato de fecha inválido. Use YYYY-MM-DD"}), 400
    
    resultado = tareas_collection.insert_one(nueva_tarea)
    nueva_tarea['_id'] = str(resultado.inserted_id)
    
    return jsonify({
        "mensaje": "Tarea creada exitosamente",
        "tarea": serializar_tarea(nueva_tarea)
    }), 201

@app.route('/tareas/<tarea_id>/completar', methods=['PUT'])
def completar_tarea(tarea_id):
    try:
        resultado = tareas_collection.find_one_and_update(
            {"_id": ObjectId(tarea_id)},
            {
                "$set": {
                    "completada": True,
                    "fecha_completada": datetime.now()
                }
            },
            return_document=True
        )
        
        if not resultado:
            return jsonify({"error": "Tarea no encontrada"}), 404
        
        return jsonify({
            "mensaje": "Tarea completada",
            "tarea": serializar_tarea(resultado)
        })
    except (InvalidId, TypeError):
        return jsonify({"error": "ID de tarea inválido"}), 400

@app.route('/tareas/<tarea_id>', methods=['GET'])
def obtener_tarea_por_id(tarea_id):
    """Obtener una tarea específica por ID"""
    try:
        tarea = tareas_collection.find_one({"_id": ObjectId(tarea_id)})
        if not tarea:
            return jsonify({"error": "Tarea no encontrada"}), 404
        
        return jsonify({"tarea": serializar_tarea(tarea)})
    except (InvalidId, TypeError):
        return jsonify({"error": "ID de tarea inválido"}), 400

@app.route('/tareas/<tarea_id>', methods=['PUT'])
def actualizar_tarea(tarea_id):
    """Actualizar título y descripción de una tarea"""
    datos = request.get_json()
    
    if not datos:
        return jsonify({"error": "No se enviaron datos"}), 400
    
    campos_actualizar = {}
    
    if 'titulo' in datos:
        campos_actualizar['titulo'] = datos['titulo']
    
    if 'descripcion' in datos:
        campos_actualizar['descripcion'] = datos['descripcion']
    
    if not campos_actualizar:
        return jsonify({"error": "No hay campos para actualizar"}), 400
    
    try:
        resultado = tareas_collection.find_one_and_update(
            {"_id": ObjectId(tarea_id)},
            {"$set": campos_actualizar},
            return_document=True
        )
        
        if not resultado:
            return jsonify({"error": "Tarea no encontrada"}), 404
        
        return jsonify({
            "mensaje": "Tarea actualizada exitosamente",
            "tarea": serializar_tarea(resultado)
        })
    except (InvalidId, TypeError):
        return jsonify({"error": "ID de tarea inválido"}), 400

@app.route('/tareas/<tarea_id>/descompletar', methods=['PUT'])
def marcar_pendiente(tarea_id):
    """Marcar una tarea como pendiente"""
    try:
        resultado = tareas_collection.find_one_and_update(
            {"_id": ObjectId(tarea_id)},
            {
                "$set": {
                    "completada": False,
                    "fecha_completada": None
                }
            },
            return_document=True
        )
        
        if not resultado:
            return jsonify({"error": "Tarea no encontrada"}), 404
        
        return jsonify({
            "mensaje": "Tarea marcada como pendiente",
            "tarea": serializar_tarea(resultado)
        })
    except (InvalidId, TypeError):
        return jsonify({"error": "ID de tarea inválido"}), 400

@app.route('/tareas/buscar', methods=['GET'])
def buscar_tareas():
    """Buscar tareas por título o descripción"""
    query = request.args.get('q', '')
    
    if not query:
        return jsonify({"error": "Parámetro 'q' es requerido"}), 400
    
    # Búsqueda con regex (case insensitive)
    filtro = {
        "$or": [
            {"titulo": {"$regex": escapar_regex(query), "$options": "i"}},
            {"descripcion": {"$regex": escapar_regex(query), "$options": "i"}}
        ]
    }
    
    tareas = list(tareas_collection.find(filtro).sort('fecha_creacion', -1))
    tareas = [serializar_tarea(tarea) for tarea in tareas]
    
    return jsonify({
        "tareas": tareas,
        "total": len(tareas),
        "query": query
    })

@app.route('/tareas/estadisticas', methods=['GET'])
def obtener_estadisticas():
    """Obtener estadísticas de tareas"""
    total = tareas_collection.count_documents({})
    completadas = tareas_collection.count_documents({"completada": True})
    pendientes = tareas_collection.count_documents({"completada": False})
    
    porcentaje_completado = (completadas / total * 100) if total > 0 else 0
    
    return jsonify({
        "total": total,
        "completadas": completadas,
        "pendientes": pendientes,
        "porcentaje_completado": round(porcentaje_completado, 2)
    })

@app.route('/tareas/filtrar', methods=['GET'])
def filtrar_tareas():
    """Filtrar tareas por prioridad, categoría, estado"""
    prioridad = request.args.get('prioridad', None)
    categoria = request.args.get('categoria', None)
    completada = request.args.get('completada', None)
    
    filtro = {}
    
    if prioridad:
        filtro['prioridad'] = prioridad
    
    if categoria:
        filtro['categoria'] = {"$regex": escapar_regex(categoria), "$options": "i"}
    
    if completada is not None:
        filtro['completada'] = completada.lower() == 'true'
    
    tareas = list(tareas_collection.find(filtro).sort('fecha_creacion', -1))
    tareas = [serializar_tarea(tarea) for tarea in tareas]
    
    return jsonify({
        "tareas": tareas,
        "total": len(tareas),
        "filtros": {
            "prioridad": prioridad,
            "categoria": categoria,
            "completada": completada
        }
    })

@app.route('/tareas/vencidas', methods=['GET'])
def obtener_tareas_vencidas():
    """Obtener tareas vencidas (fecha límite pasada y no completadas)"""
    filtro = {
        "fecha_limite": {"$lt": datetime.now()},
        "completada": False
    }
    
    tareas = list(tareas_collection.find(filtro).sort('fecha_limite', 1))
    tareas = [serializar_tarea(tarea) for tarea in tareas]
    
    return jsonify({
        "tareas": tareas,
        "total": len(tareas)
    })

@app.route('/tareas/proximas', methods=['GET'])
def obtener_tareas_proximas():
    """Obtener tareas con fecha límite en los próximos 7 días"""
    hoy = datetime.now()
    siete_dias = hoy + timedelta(days=7)
    
    filtro = {
        "fecha_limite": {
            "$gte": hoy,
            "$lte": siete_dias
        },
        "completada": False
    }
    
    tareas = list(tareas_collection.find(filtro).sort('fecha_limite', 1))
    tareas = [serializar_tarea(tarea) for tarea in tareas]
    
    return jsonify({
        "tareas": tareas,
        "total": len(tareas)
    })

@app.route('/tareas/categorias', methods=['GET'])
def obtener_categorias():
    """Listar todas las categorías únicas con conteo de tareas"""
    pipeline = [
        {"$match": {"categoria": {"$ne": ""}}},
        {"$group": {
            "_id": "$categoria",
            "total": {"$sum": 1}
        }},
        {"$project": {
            "_id": 0,
            "categoria": "$_id",
            "total": 1
        }},
        {"$sort": {"total": -1}}
    ]
    
    categorias = list(tareas_collection.aggregate(pipeline))
    
    return jsonify({"categorias": categorias})

@app.route('/tareas/exportar', methods=['GET'])
def exportar_tareas():
    """Exportar todas las tareas en formato JSON completo"""
    tareas = list(tareas_collection.find().sort('fecha_creacion', -1))
    tareas = [serializar_tarea(tarea) for tarea in tareas]
    
    return jsonify({
        "tareas": tareas,
        "total": len(tareas),
        "exportado_en": datetime.now().isoformat()
    })

@app.route('/tareas/completadas', methods=['DELETE'])
def eliminar_completadas():
    """Eliminar todas las tareas completadas"""
    resultado = tareas_collection.delete_many({"completada": True})
    
    return jsonify({
        "mensaje": f"{resultado.deleted_count} tarea(s) completada(s) eliminada(s)",
        "cantidad": resultado.deleted_count
    })

@app.route('/tareas/<tarea_id>', methods=['DELETE'])
def eliminar_tarea(tarea_id):
    try:
        resultado = tareas_collection.delete_one({"_id": ObjectId(tarea_id)})
        
        if resultado.deleted_count > 0:
            return jsonify({"mensaje": "Tarea eliminada exitosamente"})
        else:
            return jsonify({"error": "Tarea no encontrada"}), 404
    except (InvalidId, TypeError):
        return jsonify({"error": "ID de tarea inválido"}), 400

# ============================================================================
# PUNTO DE ENTRADA
# Este bloque SOLO corre si ejecutas "python app.py" directamente (desarrollo local).
# En el contenedor NO se ejecuta: alli gunicorn importa 'app:app' y no pasa por __main__,
# por eso el servidor de desarrollo (app.run) y el init_db() de aca no aplican en prod.
# ============================================================================
if __name__ == '__main__':
    print("🚀 Iniciando Gestor de Tareas...")
    print("💾 Base de datos: MongoDB")

    init_db()  # Crea los indices (solo en ejecucion local)

    # Usa el puerto de la variable de entorno PORT (o 8000 por default)
    port = int(os.environ.get("PORT", 8000))

    # Solo para desarrollo local: escucha en localhost (no expuesta a la red).
    # En el contenedor el servidor es gunicorn (ver Dockerfile), no esta linea.
    host = os.environ.get("HOST", "127.0.0.1")

    app.run(
        debug=False,                  # Desactivar debug en producción (seguridad)
        host=host,                    # localhost por defecto (Sonar S8392)
        port=port                     # Puerto asignado por el entorno
    )
