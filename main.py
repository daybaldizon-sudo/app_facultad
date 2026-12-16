from fastapi import FastAPI
from app_facultad.config.db import inicializar_base_de_datos

# Importaciones explícitas de tus modelos para que queden registrados en el metadata
from app_facultad.models.curso import Curso 
from app_facultad.models.profesor import Profesor
from app_facultad.models.asignatura import Asignatura
# distinguir entre el fichero app_facultad.rutes.nombre_router y el entry-point: nombres_router
from app_facultad.routes.curso_router import cursos_router
from app_facultad.routes.asignatura_router import asignaturas_router
from app_facultad.routes.profesor_router import profesores_router
# Al importar el registro, garantizamos que Todo se cargue en el orden correcto
from app_facultad.routes.impartir_router import imparticiones_router
from app_facultad.utils.data_loader import cargar_imparticiones_masivas  # Importación directa del archivo
from app_facultad.models import registry 

# Se conecta al servidor limpio, recrea la base de datos y monta las tablas
inicializar_base_de_datos()
"""
print("Iniciando carga de datos masiva desde archivos externos...")
cargar_imparticiones_masivas() #--> solo se hace cada vez que se borran las imparticiones
"""
app = FastAPI()

@app.get('/')
def home():
    return "Hi"

app.include_router(cursos_router)
app.include_router(asignaturas_router)
app.include_router(profesores_router)
app.include_router(imparticiones_router)
