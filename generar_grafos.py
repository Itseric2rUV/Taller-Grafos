# Integrante1: Andres Rios – 2559770
# Integrante2: Santiago Restrepo – 2559949
# Integrante3: Jhon Velez – 2559887

# Docente: Luis Germán Toro Pareja
# Número de grupo: 51
# Laboratorio 5
#
# Generador de grafos de prueba (conexos, no dirigidos, pesos enteros positivos).
# Uso:  python generar_grafos.py
# Escribe datos/grafo_<n>.json (lista de aristas) para n = 8 (original), 50, 100 y 500.

import json
import os
import random

from dijkstra_taller5 import GRAFO

SEMILLA = 2026  # misma semilla: los grafos son siempre los mismos
TAMANOS = [50, 100, 500]
PESO_MIN, PESO_MAX = 100, 700  # metros simulados, parecidos a los del grafo original
EXTRA_POR_NODO = 1.5  # aristas extra por nodo además del árbol base (densidad moderada)


# Descripción de la función: convierte una lista de adyacencia en lista de aristas únicas (u, v, peso).
# Parámetros: grafo (dict de adyacencia no dirigido).
# Resultado esperado: lista de tuplas (u, v, peso) sin duplicar la arista inversa.
# Ejemplo: aristas_de(GRAFO)[0] -> ("P", "A", 350)
def aristas_de(grafo):
    vistas = set()
    aristas = []
    for u, vecinos in grafo.items():
        for v, w in vecinos:
            if (v, u) not in vistas:
                vistas.add((u, v))
                aristas.append((u, v, w))
    return aristas


# Descripción de la función: arma la lista de adyacencia a partir de una lista de aristas.
# Parámetros: nodos (lista de nombres), aristas (lista de (u, v, peso)).
# Resultado esperado: dict nodo -> [(vecino, peso), ...] con cada arista en ambos sentidos.
# Ejemplo: a_adyacencia(["X", "Y"], [("X", "Y", 5)]) -> {"X": [("Y", 5)], "Y": [("X", 5)]}
def a_adyacencia(nodos, aristas):
    grafo = {n: [] for n in nodos}
    for u, v, w in aristas:
        grafo[u].append((v, w))
        grafo[v].append((u, w))
    return grafo


# Descripción de la función: genera un grafo aleatorio CONEXO con pesos positivos.
# Parámetros: n (número de vértices), semilla (para reproducibilidad).
# Resultado esperado: dict de adyacencia con nodos "N0".."N{n-1}".
#   Primero se crea un árbol aleatorio (garantiza conexidad) y luego se agregan aristas extra.
# Ejemplo: len(generar_grafo(50, 1)) -> 50
def generar_grafo(n, semilla):
    azar = random.Random(semilla)
    nodos = [f"N{i}" for i in range(n)]
    pares = set()
    aristas = []

    def agregar(i, j):
        clave = (min(i, j), max(i, j))
        if i == j or clave in pares:
            return False
        pares.add(clave)
        aristas.append((nodos[i], nodos[j], azar.randint(PESO_MIN, PESO_MAX)))
        return True

    for i in range(1, n):  # árbol: cada nodo se conecta a uno anterior
        agregar(i, azar.randrange(i))
    extra = int(EXTRA_POR_NODO * n)
    while extra > 0:
        if agregar(azar.randrange(n), azar.randrange(n)):
            extra -= 1
    return a_adyacencia(nodos, aristas)


# Descripción de la función: calcula la densidad de un grafo no dirigido: 2E / (V(V-1)).
# Parámetros: grafo (dict de adyacencia).
# Resultado esperado: número entre 0 y 1.
def densidad(grafo):
    v = len(grafo)
    e = sum(len(vs) for vs in grafo.values()) // 2
    return 2 * e / (v * (v - 1)) if v > 1 else 0.0


# Descripción de la función: guarda un grafo como JSON con sus aristas.
# Parámetros: grafo, ruta del archivo, nota (texto descriptivo).
# Resultado esperado: archivo JSON creado.
def guardar(grafo, ruta, nota):
    datos = {
        "nota": nota,
        "vertices": len(grafo),
        "aristas": len(aristas_de(grafo)),
        "densidad": round(densidad(grafo), 5),
        "lista_aristas": aristas_de(grafo),
    }
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


# Descripción de la función: carga un grafo guardado con guardar().
# Parámetros: ruta del archivo JSON.
# Resultado esperado: dict de adyacencia (mismo formato que GRAFO).
def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    nodos = []
    for u, v, _ in datos["lista_aristas"]:
        for x in (u, v):
            if x not in nodos:
                nodos.append(x)
    return a_adyacencia(nodos, [tuple(a) for a in datos["lista_aristas"]])


if __name__ == "__main__":
    os.makedirs("datos", exist_ok=True)
    guardar(GRAFO, "datos/grafo_8.json", "Grafo académico original (datos sintéticos)")
    for n in TAMANOS:
        g = generar_grafo(n, SEMILLA + n)
        guardar(g, f"datos/grafo_{n}.json", f"Grafo aleatorio conexo, semilla {SEMILLA + n}")
        print(f"grafo_{n}.json: {n} vértices, {len(aristas_de(g))} aristas, densidad {densidad(g):.4f}")
    print("grafo_8.json: grafo original")
