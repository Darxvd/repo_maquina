# --------------------------------------------
# IMPORTACIÓN DE LIBRERÍAS NECESARIAS
# --------------------------------------------

from fastapi import FastAPI, WebSocket               # FastAPI: para crear la API y canal WebSocket
from fastapi.responses import HTMLResponse           # Para servir archivos HTML desde endpoints
import psycopg2                                      # Librería para conectarse a bases de datos PostgreSQL
import asyncio                                       # Para usar tareas asincrónicas (como temporizadores o loops)
import redis                                         # Cliente para conectarse a Redis (buffer en memoria)
import json                                          # Para convertir diccionarios a texto JSON (y viceversa)

# --------------------------------------------
# INICIALIZAR APLICACIÓN FASTAPI
# --------------------------------------------

app = FastAPI()  # Crea la instancia principal de la API

# --------------------------------------------
# CONFIGURACIÓN DE REDIS (Buffer en memoria)
# --------------------------------------------
# Redis se usará como cache central para almacenar los datos actualizados de la base de datos
# Esto evita que múltiples usuarios hagan muchas consultas simultáneas a PostgreSQL
redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
REDIS_KEY = "aire_datos"  # Clave única bajo la cual se almacenarán los datos en Redis

# --------------------------------------------
# CONEXIÓN A LA BASE DE DATOS PostgreSQL
# --------------------------------------------
def get_db_connection():
    """
    Retorna una conexión activa a la base de datos PostgreSQL.
    Esta conexión se reutiliza en la tarea que lee la tabla de datos de aire acondicionado.
    """
    return psycopg2.connect(
        dbname="bd_prueba",
        user="postgres",
        password="mysql",       # Asegúrate de cambiar esta contraseña en producción
        host="localhost",
        port="5432"
    )

# --------------------------------------------
# TAREA DE FONDO: Consulta PostgreSQL y actualiza Redis
# --------------------------------------------
async def actualizar_redis_buffer():
    """
    Esta función se ejecuta en segundo plano.
    Cada 1 segundo:
      - Lee los datos actuales de la tabla 'aireAcondicionado'.
      - Los convierte en JSON.
      - Los guarda en Redis para que otros procesos los lean rápidamente.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    while True:
        cursor.execute("""
            SELECT "tempAireAcondicionado", "fuerAireAcondicionado",
                   "veloAireAcondicionado", "recoAireAcondicionado",
                   "tiemAireAcondicionado"
            FROM "maquina"."aireAcondicionado"
            WHERE "idAireAcondicionado" = 1
        """)
        row = cursor.fetchone()

        if row:
            # Empaqueta los datos como diccionario
            data = {
                "temperatura": row[0],
                "fuerza": row[1],
                "velocidad": row[2],
                "recorte": row[3],
                "tiempo": row[4]
            }
            # Guarda los datos en Redis como JSON (string)
            redis_client.set(REDIS_KEY, json.dumps(data))

        await asyncio.sleep(1)  # Espera 1 segundo antes de consultar nuevamente

# --------------------------------------------
# EVENTO AL INICIAR LA APLICACIÓN FASTAPI
# --------------------------------------------
@app.on_event("startup")
async def startup_event():
    """
    Al iniciar el servidor FastAPI, se lanza automáticamente la tarea de fondo
    que mantiene Redis actualizado con datos frescos cada segundo.
    """
    asyncio.create_task(actualizar_redis_buffer())

# --------------------------------------------
# ENDPOINT HTTP para servir el HTML del cliente
# --------------------------------------------
@app.get("/")
async def get():
    """
    Sirve el archivo HTML que se conecta al WebSocket y muestra los datos en tiempo real.
    """
    with open("index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


# --------------------------------------------
# ENDPOINT DE WEBSOCKET
# --------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket que envía a los clientes los datos almacenados en Redis.
    Esto evita consultar directamente la base de datos.
    """
    await websocket.accept()

    try:
        while True:
            # Obtiene los datos desde Redis
            json_data = redis_client.get(REDIS_KEY)
            if json_data:
                # Envía los datos al cliente conectado (como texto JSON)
                await websocket.send_text(json_data)
            await asyncio.sleep(1)  # Envía datos cada segundo
    except Exception as e:
        print("WebSocket cerrado:", e)
