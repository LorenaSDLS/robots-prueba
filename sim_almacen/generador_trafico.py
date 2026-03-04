import numpy as np
import sys
import json 
import os
sys.setrecursionlimit(100000)




# bits de dirección --> definir movimiento

N=1
S=2
E=4
O=8
DOBLE=15 

#valor del layout físico
LIBRE = 0
ANAQUEL = 1
ESTACION = 2
BLOQUEADO = 3

# cargar_datos () --> recibe el layout donde especifican todos los componentes
def cargar_datos(ruta_layout):
    return np.load(ruta_layout)

# clasificar_asignar_sentidos() --> recorre el mapa y decide los bits 
"""
Si una celda LIBRE tiene un vecino LIBRE a ambos lados (es decir, es parte de un pasillo ancho), le pone Bit 15 (Doble sentido).
Si es un pasillo de una sola celda, aplica la Lógica Manhattan:Pasillo en columna par -> Norte.Pasillo en columna impar -> Sur.
"""
def clasificar_asignar_sentidos(mapa):
    alto,ancho= mapa.shape
    direcciones=np.zeros((alto,ancho), dtype=np.int8)
    for y in range(alto):
        for x in range(ancho):
            valor=mapa[y,x]
            #checar valores donde el robot puede estar
            if valor == LIBRE or valor == ESTACION: 
                # 1. saber el tipo de pasillo que es
                ancho_h = False
                if 0 < x < ancho-1:
                    if mapa[y, x-1] in (LIBRE, ESTACION) and mapa[y, x+1] in (LIBRE, ESTACION):
                        ancho_h = True
                ancho_v= False
                if 0 < y < alto-1:
                    if mapa[y-1, x] in (LIBRE, ESTACION) and mapa[y+1, x] in (LIBRE, ESTACION):
                        ancho_v = True

                if ancho_h or ancho_v:
                    direcciones[y, x] = DOBLE
                else:
                    # asignar sentido a pasillos de una sola celda
                    if x % 2 == 0:
                        direcciones[y, x] = N
                    else:
                        direcciones[y, x] = S
    return direcciones

                
# verificar_conexión_tarjan --> utilizar el algoritmo tarjan para verificar que el mapa es conexo, es decir, que no hay áreas aisladas.

"""
Convierte la matriz de bits en un grafo (lista de adyacencia).

Tarjan buscará las SCC (Componentes Fuertemente Conexas).

Si el resultado es 1, ¡perfecto! Si es >1, imprimimos dónde están las islas.
"""

def verificar_conexion_tarjan(direcciones):
    alto, ancho = direcciones.shape
    
    # 1. Crear grafo de adyacencia
    grafo = {}
    for y in range(alto):
        for x in range(ancho):
            bits = direcciones[y, x]
            if bits == 0: continue # Pared o celda no transitable
            
            vecinos = []
            # Bit 1: Norte (y-1)
            if (bits & 1) and y > 0: vecinos.append((x, y-1))
            # Bit 2: Sur (y+1)
            if (bits & 2) and y < alto - 1: vecinos.append((x, y+1))
            # Bit 4: Este (x+1)
            if (bits & 4) and x < ancho - 1: vecinos.append((x+1, y))
            # Bit 8: Oeste (x-1)
            if (bits & 8) and x > 0: vecinos.append((x-1, y))
            
            grafo[(x, y)] = vecinos

    # 2. Algoritmo de Tarjan
    indice_actual = 0
    indices = {}
    lowlink = {}
    pila = []
    en_pila = set()
    sccs = []

    def fuerte_conexion(v):
        nonlocal indice_actual
        indices[v] = indice_actual
        lowlink[v] = indice_actual
        indice_actual += 1
        pila.append(v)
        en_pila.add(v)

        for w in grafo.get(v, []):
            if w not in indices:
                fuerte_conexion(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in en_pila:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            nueva_scc = []
            while True:
                w = pila.pop()
                en_pila.remove(w)
                nueva_scc.append(w)
                if w == v: break
            sccs.append(nueva_scc)

    # Ejecutar para todos los nodos transitables
    for nodo in grafo:
        if nodo not in indices:
            fuerte_conexion(nodo)

    return sccs
# Modificación en validar_puntos para incluir anaqueles
def validar_puntos(sccs, spawns, estaciones, anaqueles):
    scc_principal = max(sccs, key=len)
    set_principal = set(scc_principal)
    
    errores = 0
    
    # Validar Spawns
    for s in spawns:
        if tuple(s) not in set_principal:
            print(f"[!] Spawn {s} fuera de la red principal.")
            errores += 1
            
    # Validar Estaciones
    for est in estaciones:
        if tuple(est['dock']) not in set_principal:
            print(f"[!] Estación {est['estacion_id']} inalcanzable.")
            errores += 1

    # Validar Anaqueles
    # (Ojo: el robot se detiene junto al anaquel, validamos que el punto sea accesible)
    for ana in anaqueles:
        ax, ay = ana['home']
        # Buscamos si alguno de los vecinos del anaquel está en la red principal
        conectado = False
        for dx, dy in [(0,1), (0,-1), (1,0), (-1,0)]:
            if (ax + dx, ay + dy) in set_principal:
                conectado = True
                break
        if not conectado:
            # print(f"[!] Anaquel {ana['anaquel_id']} en {(ax, ay)} está bloqueado.")
            errores += 1

    if errores == 0:
        print(f"[OK] Todo conectado. Red principal de {len(scc_principal)} celdas.")
    else:
        print(f"[ADVERTENCIA] Se detectaron {errores} puntos con problemas de acceso.")


def main():
    # Definir la ruta del escenario (puedes cambiar 'seed42' por una variable)
    escenario = "seed42"
    base_path = f"outputs/{escenario}"
    
    # 1. Verificar que los archivos existan antes de empezar
    archivos_necesarios = ["layout.npy", "spawn.json", "estaciones.json", "anaqueles.json"]
    for f in archivos_necesarios:
        if not os.path.exists(os.path.join(base_path, f)):
            print(f"[ERROR] No se encuentra el archivo: {f} en {base_path}")
            print("Asegúrate de ejecutar primero generador_layout.py")
            return

    # 2. Carga de datos
    layout = np.load(os.path.join(base_path, "layout.npy"))
    
    with open(os.path.join(base_path, "spawn.json"), "r") as f:
        spawns = json.load(f)
    with open(os.path.join(base_path, "estaciones.json"), "r") as f:
        estaciones = json.load(f)
    with open(os.path.join(base_path, "anaqueles.json"), "r") as f:
        anaqueles = json.load(f)

    # 3. Generar sentidos (Aquí ya aplicas la "excepción" de bidireccionales)
    print(f"Procesando tráfico para el escenario: {escenario}...")
    mapa_direcciones = clasificar_asignar_sentidos(layout)
    
    # 4. Validar con Tarjan
    print("Ejecutando algoritmo de Tarjan para verificar conectividad...")
    todas_sccs = verificar_conexion_tarjan(mapa_direcciones)
    
    # Ahora pasamos la lista de anaqueles cargada
    validar_puntos(todas_sccs, spawns, estaciones, anaqueles)
    
    # 5. Guardar el resultado final
    ruta_salida = os.path.join(base_path, "direcciones.npy")
    np.save(ruta_salida, mapa_direcciones)
    print(f"[OK] Mapa de tráfico guardado en: {ruta_salida}")
    
if __name__ == "__main__":
    main()