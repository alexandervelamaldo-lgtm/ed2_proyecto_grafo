"""Configuración de la aplicación Flask."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "sistema-rutas-ed2-dev")
    # Archivo donde se persiste el grafo entre ejecuciones
    MAPA_FILE = os.environ.get(
        "MAPA_FILE", os.path.join(BASE_DIR, "mapa.json")
    )
    JSON_AS_ASCII = False
