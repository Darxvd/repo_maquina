# ============================
# SIMULADOR DE AIRE ACONDICIONADO
# ============================

# --- Librerías utilizadas ---

import psycopg2        # Para conectarse y ejecutar operaciones en una base de datos PostgreSQL
import random          # Para generar valores aleatorios simulando datos del aire acondicionado
import time            # Para generar una pausa entre iteraciones y simular datos en tiempo real
import csv             # Para escribir los datos en un archivo CSV (historial)
import os              # Para verificar si el archivo ya existe o no en el sistema de archivos
from datetime import datetime  # Para agregar la fecha y hora exacta de cada registro

# -------------------------------------------
# Crear archivo CSV si no existe previamente
# -------------------------------------------
csv_file = "historial_aire.csv"
file_exists = os.path.isfile(csv_file)

# Si el archivo no existe, lo creamos y escribimos la cabecera
if not file_exists:
    with open(csv_file, mode='w', newline='') as f:
        writer = csv.writer(f)
        # Cabecera con los nombres de las columnas
        writer.writerow(["timestamp", "nombre", "temperatura", "fuerza", "velocidad", "recorte", "tiempo"])

# -------------------------------------------
# Conexión a la base de datos PostgreSQL
# -------------------------------------------
# Se establece una conexión con una base de datos local (puedes personalizar los valores)
conn = psycopg2.connect(
    dbname="bd_prueba",      # Nombre de la base de datos
    user="postgres",         # Usuario con acceso a la base
    password="mysql",        # Contraseña del usuario
    host="localhost",        # Dirección del servidor de base de datos
    port="5432"              # Puerto por defecto para PostgreSQL
)
cursor = conn.cursor()

# -------------------------------------------
# Función para generar datos simulados
# -------------------------------------------
def generar_datos():
    """
    Esta función simula los valores del aire acondicionado.
    Devuelve una tupla con:
    - nombre de la máquina
    - temperatura (4-6)
    - fuerza (1-3)
    - velocidad (7-9)
    - recorte (1-2)
    - tiempo (7-9)
    """
    nombre = "LG_47_SP-REFRI"
    temperatura = random.choice([str(i) for i in range(10)])
    fuerza = random.choice([str(i) for i in range(10)])
    velocidad = random.choice([str(i) for i in range(10)])
    recorte = random.choice([str(i) for i in range(10)])
    tiempo = random.choice([str(i) for i in range(10)])
    return (nombre, temperatura, fuerza, velocidad, recorte, tiempo)

# -------------------------------------------
# Bucle principal para simular, guardar en BD y CSV
# -------------------------------------------
try:
    while True:
        datos = generar_datos()

        # -----------------------------
        # Actualizar los datos en la base de datos
        # -----------------------------
        cursor.execute("""
            UPDATE "maquina"."aireAcondicionado"
            SET
                "nameAireAcondicionado" = %s,
                "tempAireAcondicionado" = %s,
                "fuerAireAcondicionado" = %s,
                "veloAireAcondicionado" = %s,
                "recoAireAcondicionado" = %s,
                "tiemAireAcondicionado" = %s
            WHERE "idAireAcondicionado" = 1;
        """, datos)
        conn.commit()  # Confirmamos la transacción para guardar los cambios

        # -----------------------------
        # Guardar los datos con timestamp en el archivo CSV
        # -----------------------------
        with open(csv_file, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now().isoformat()] + list(datos))

        print("Registro actualizado y guardado:", datos)
        time.sleep(1)  # Esperar 1 segundo antes de generar nuevos datos

# -------------------------------------------
# Manejo de interrupción manual del programa
# -------------------------------------------
except KeyboardInterrupt:
    print("Simulación detenida por el usuario.")

# -------------------------------------------
# Cierre seguro de recursos (BD)
# -------------------------------------------
finally:
    cursor.close()
    conn.close()
