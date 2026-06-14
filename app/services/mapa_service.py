"""
SERVICIO · MapaService
======================
Capa intermedia entre los controladores (Flask) y el modelo (Grafo).
Se encarga de:

    * mantener la instancia del grafo en memoria,
    * cargar los datos de ejemplo (departamentos de Bolivia),
    * serializar / deserializar el grafo,
    * persistir el estado en disco (mapa.json).

Los controladores nunca tocan el archivo ni arman el JSON directamente:
delegan en este servicio para mantener la lógica de negocio en un solo lugar.
"""
import json
import logging
import os

from app.models.grafo import Grafo

logger = logging.getLogger(__name__)


class MapaService:
    def __init__(self, ruta_archivo):
        self.ruta_archivo = ruta_archivo
        self.grafo = Grafo()
        self.inicializar()

    # ------------------------------------------------------------------ #
    # Datos de ejemplo
    # ------------------------------------------------------------------ #
    def seed_default(self):
        """Carga el mapa de ejemplo: departamentos de Bolivia."""
        g = self.grafo
        g.adyacencia.clear()
        g.tipos_ciudad.clear()

        departamentos = {
            "La Paz": "capital", "Cochabamba": "capital",
            "Santa Cruz": "capital", "Chuquisaca": "capital",
            "Oruro": "normal", "Potosí": "normal", "Tarija": "normal",
            "Beni": "turistica", "Pando": "turistica",
        }
        for nombre, tipo in departamentos.items():
            g.agregar_ciudad(nombre, tipo)

        # (origen, destino, distancia km, tiempo min, peaje Bs)
        aristas = [
            ("La Paz", "Oruro", 230, 180, 10),
            ("Oruro", "Cochabamba", 204, 240, 15),
            ("Cochabamba", "Santa Cruz", 473, 420, 20),
            ("La Paz", "Beni", 525, 480, 5),
            ("Beni", "Pando", 598, 720, 0),
            ("Santa Cruz", "Beni", 502, 540, 10),
            ("Oruro", "Potosí", 237, 240, 8),
            ("Potosí", "Chuquisaca", 165, 180, 5),
            ("Chuquisaca", "Tarija", 250, 300, 12),
            ("Cochabamba", "Chuquisaca", 410, 480, 15),
            ("Santa Cruz", "Tarija", 650, 720, 25),
            ("Cochabamba", "Beni", 560, 600, 8),
        ]
        for o, d, dist, t, p in aristas:
            g.agregar_arista(o, d, dist, t, p)

    # ------------------------------------------------------------------ #
    # Serialización / persistencia
    # ------------------------------------------------------------------ #
    def serializar(self):
        """Convierte el grafo a un dict JSON (aristas sin duplicar)."""
        g = self.grafo
        vistas = set()
        aristas = []
        for ciudad, conexiones in g.adyacencia.items():
            for (vecino, dist, t, p) in conexiones:
                clave = tuple(sorted([ciudad, vecino]))
                if clave not in vistas:
                    vistas.add(clave)
                    aristas.append({
                        "origen": ciudad, "destino": vecino,
                        "distancia": int(dist), "tiempo": int(t),
                        "peaje": int(p),
                    })
        ciudades = [
            {"nombre": c, "tipo": g.tipos_ciudad.get(c, "normal")}
            for c in g.obtener_ciudades()
        ]
        return {"ciudades": ciudades, "aristas": aristas}

    def cargar_desde_dict(self, data):
        """Reconstruye el grafo a partir de un dict serializado."""
        g = self.grafo
        g.adyacencia.clear()
        g.tipos_ciudad.clear()
        for c in data.get("ciudades", []):
            g.agregar_ciudad(c["nombre"], c.get("tipo", "normal"))
        for a in data.get("aristas", []):
            g.agregar_arista(
                a["origen"], a["destino"],
                int(a["distancia"]), int(a["tiempo"]), int(a["peaje"]),
            )

    def guardar(self):
        """Persiste el estado actual del grafo en disco."""
        try:
            with open(self.ruta_archivo, "w", encoding="utf-8") as f:
                json.dump(self.serializar(), f, ensure_ascii=False, indent=2)
        except OSError as e:
            logger.warning("No se pudo guardar el mapa: %s", e)

    def inicializar(self):
        """Carga el mapa desde disco si existe; si no, usa el de ejemplo."""
        if os.path.exists(self.ruta_archivo):
            try:
                with open(self.ruta_archivo, encoding="utf-8") as f:
                    self.cargar_desde_dict(json.load(f))
                return
            except (OSError, ValueError, KeyError):
                logger.warning("mapa.json corrupto; se carga el ejemplo.")
        self.seed_default()

    def restaurar_ejemplo(self):
        """Vuelve al mapa de ejemplo y lo persiste."""
        self.seed_default()
        self.guardar()

    # ------------------------------------------------------------------ #
    # Estadísticas
    # ------------------------------------------------------------------ #
    def estadisticas(self):
        """Resumen numérico del grafo para el panel de la interfaz."""
        g = self.grafo
        distancias, tiempos, peajes = [], [], []
        for conexiones in g.adyacencia.values():
            for (_, dist, tiempo, peaje) in conexiones:
                distancias.append(int(dist))
                tiempos.append(int(tiempo))
                peajes.append(int(peaje))

        total_rutas = sum(len(c) for c in g.adyacencia.values()) // 2
        prom_dist = sum(distancias) // len(distancias) if distancias else 0
        prom_tiempo = sum(tiempos) // len(tiempos) if tiempos else 0
        prom_peaje = sum(peajes) // len(peajes) if peajes else 0
        return {
            "total_ciudades": len(g.adyacencia),
            "total_rutas": total_rutas,
            "distancia_promedio": prom_dist,
            "tiempo_promedio": prom_tiempo,
            "peaje_promedio": prom_peaje,
        }
