#!/usr/bin/env python3
import heapq
from typing import Dict, List, Optional, Tuple
import numpy as np

LIBRE = 0
ANAQUEL = 1
ESTACION = 2

# Bits de dirección (coincidentes con tu generador_trafico.py)
N, S, E, O = 1, 2, 4, 8

Celda = Tuple[int, int]

def a_estrella(grid_fisico: np.ndarray, 
               grid_trafico: np.ndarray, 
               inicio: Celda, 
               meta: Celda) -> Optional[List[Celda]]:
    
    alto, ancho = grid_fisico.shape

    def en_rango(x: int, y: int) -> bool:
        return 0 <= x < ancho and 0 <= y < alto

    def transitable(x: int, y: int, x_meta: int, y_meta: int) -> bool:
        # Una celda es transitable si es LIBRE o ESTACION.
        # EXCEPCIÓN: Si la celda es la META, permitimos entrar aunque sea ANAQUEL.
        if (x, y) == (x_meta, y_meta):
            return grid_fisico[y, x] in (LIBRE, ESTACION, ANAQUEL)
        return grid_fisico[y, x] in (LIBRE, ESTACION)

    ix, iy = inicio
    mx, my = meta

    if not en_rango(ix, iy) or not en_rango(mx, my):
        return None

    # Heurística Manhattan
    def heuristica(x: int, y: int) -> int:
        return abs(x - mx) + abs(y - my)

    abiertos: List[Tuple[int, int, Celda]] = []
    heapq.heappush(abiertos, (heuristica(ix, iy), 0, (ix, iy)))

    vino_de: Dict[Celda, Celda] = {}
    costo_g: Dict[Celda, int] = {(ix, iy): 0}
    cerrados = set()

    while abiertos:
        _, g_actual, actual = heapq.heappop(abiertos)

        if actual in cerrados: continue
        cerrados.add(actual)

        if actual == (mx, my):
            ruta = [actual]
            while actual in vino_de:
                actual = vino_de[actual]
                ruta.append(actual)
            ruta.reverse()
            return ruta

        x, y = actual
        bits_actual = grid_trafico[y, x]

        # Explorar vecinos (Derecha, Izquierda, Abajo, Arriba)
        for dx, dy, bit_necesario in [(1, 0, E), (-1, 0, O), (0, 1, S), (0, -1, N)]:
            nx, ny = x + dx, y + dy

            if not en_rango(nx, ny): continue
            
            # 1. ¿Es físicamente posible entrar?
            if not transitable(nx, ny, mx, my): continue

            # 2. ¿Tengo permiso legal (bit) para moverme en esa dirección?
            # EXCEPCIÓN: Si el vecino es la META final, ignoramos el sentido 
            # para permitir el "acoplamiento" al anaquel o estación.
            es_meta = (nx, ny) == (mx, my)
            if not es_meta and not (bits_actual & bit_necesario):
                continue

            nuevo_g = g_actual + 1
            if nuevo_g < costo_g.get((nx, ny), 10**9):
                costo_g[(nx, ny)] = nuevo_g
                vino_de[(nx, ny)] = (x, y)
                heapq.heappush(abiertos, (nuevo_g + heuristica(nx, ny), nuevo_g, (nx, ny)))

    return None