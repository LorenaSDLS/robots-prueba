#!/usr/bin/env python3
import argparse
import json
import os
from typing import List
import numpy as np # Importante para cargar el npy si fuera necesario aquí
from out_paths import asegurar_dirs_de_salidas
from sim_core import Pedido, SimAlmacen, cargar_layout

def _ruta_por_escenario(escenario: str, nombre_archivo: str) -> str:
    return os.path.join("outputs", escenario, nombre_archivo)

def cargar_pedidos(ruta: str) -> List[Pedido]:
    with open(ruta, "r", encoding="utf-8") as f:
        data = json.load(f)

    pedidos: List[Pedido] = []
    for p in data.get("pedidos", []):
        pedidos.append(
            Pedido(
                pedido_id=int(p["pedido_id"]),
                anaquel_id=int(p["anaquel_id"]),
                estacion_id=int(p["estacion_id"]),
                tick_creacion=int(p.get("tick_creacion", 0)),
            )
        )
    return pedidos

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--robots", type=int, default=200)
    parser.add_argument("--ticks", type=int, default=10000)
    parser.add_argument("--escenario", type=str, default="seed42")

    # Overrides
    parser.add_argument("--layout", type=str, default=None)
    parser.add_argument("--direcciones", type=str, default=None, help="Ruta a direcciones.npy")
    parser.add_argument("--estaciones", type=str, default=None)
    parser.add_argument("--anaqueles", type=str, default=None)
    parser.add_argument("--spawn", type=str, default=None)
    parser.add_argument("--pedidos", type=str, default=None)
    parser.add_argument("--salida_metricas", type=str, default=None)

    args = parser.parse_args()

    # 1. Resolver rutas (Añadimos la de direcciones)
    ruta_layout = args.layout or _ruta_por_escenario(args.escenario, "layout.npy")
    ruta_direcciones = args.direcciones or _ruta_por_escenario(args.escenario, "direcciones.npy")
    ruta_estaciones = args.estaciones or _ruta_por_escenario(args.escenario, "estaciones.json")
    ruta_anaqueles = args.anaqueles or _ruta_por_escenario(args.escenario, "anaqueles.json")
    ruta_spawn = args.spawn or _ruta_por_escenario(args.escenario, "spawn.json")
    ruta_pedidos = args.pedidos or _ruta_por_escenario(args.escenario, "pedidos.json")
    ruta_metricas = args.salida_metricas or _ruta_por_escenario(args.escenario, "metricas.json")

    asegurar_dirs_de_salidas([ruta_metricas])

    # 2. Cargar Layout (Ahora con 5 argumentos de entrada y 5 de salida)
    grid, direcciones, estacion_dock, anaquel_home, spawns = cargar_layout(
        ruta_layout, ruta_direcciones, ruta_estaciones, ruta_anaqueles, ruta_spawn
    )

    pedidos = cargar_pedidos(ruta_pedidos)

    # 3. Inicializar SimAlmacen (Pasamos 'direcciones')
    sim = SimAlmacen(
        grid=grid,
        direcciones=direcciones, # <--- ¡Clave para que A* sepa por dónde ir!
        estacion_dock=estacion_dock,
        anaquel_home=anaquel_home,
        robots=args.robots,
        puntos_spawn=spawns,
        pedidos=pedidos,
        seed=args.seed,
    )

    print(f"Iniciando simulación para {args.robots} robots...")
    sim.run(args.ticks)
    m = sim.metricas()

    with open(ruta_metricas, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2, ensure_ascii=False)

    print(f"[OK] Escenario: {args.escenario}")
    print(f"[OK] Métricas : {ruta_metricas}")
    print("Benchmark finalizado.")
    # Imprimir un resumen rápido de métricas
    print(f"  Pedidos Completados: {m['pedidos_completados']}/{m['pedidos_totales']}")
    print(f"  Eventos de Alto (Tráfico): {m['eventos_alto']}")

if __name__ == "__main__":
    main()