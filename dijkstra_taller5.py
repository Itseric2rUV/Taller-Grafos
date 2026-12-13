# Integrante1: [PrimerNombre SegundoApellido] – [código1]
# Integrante2: [PrimerNombre SegundoApellido] – [código2]
# Integrante3: [PrimerNombre SegundoApellido] – [código3]

# Docente: Luis Germán Toro Pareja
# Número de grupo: [completar]
# Laboratorio 5
#
# Parte de la Persona 1: Dijkstra (selección lineal y heapq), BFS, DFS y pruebas mínimas.
# Uso:  python dijkstra_taller5.py

import heapq
from collections import deque

INFINITO = float("inf")

# Grafo del taller (lista de adyacencia). No dirigido: cada arista aparece en ambos sentidos.
# Pesos en metros simulados.
GRAFO = {
    "P": [("A", 350), ("B", 520)],
    "A": [("P", 350), ("C", 400), ("D", 600)],
    "B": [("P", 520), ("D", 220), ("E", 500)],
    "C": [("A", 400), ("D", 250), ("F", 450)],
    "D": [("A", 600), ("B", 220), ("C", 250), ("F", 180), ("E", 300)],
    "E": [("B", 500), ("D", 300), ("F", 250), ("V", 350)],
    "F": [("C", 450), ("D", 180), ("E", 250), ("V", 390)],
    "V": [("E", 350), ("F", 390)],
}


# Descripción de la función: verifica que origen y destino existan y que no haya pesos negativos.
# Parámetros: grafo (dict de adyacencia), origen y destino (nombres de nodos).
# Resultado esperado: no devuelve nada; lanza ValueError si algo no es válido.
# Ejemplo: validar_entrada(GRAFO, "P", "V") -> None
def validar_entrada(grafo, origen, destino):
    if origen not in grafo:
        raise ValueError(f"El origen '{origen}' no existe en el grafo")
    if destino not in grafo:
        raise ValueError(f"El destino '{destino}' no existe en el grafo")
    for nodo, vecinos in grafo.items():
        for vecino, peso in vecinos:
            if peso < 0:
                raise ValueError(
                    f"Dijkstra no admite pesos negativos: arista {nodo}-{vecino} = {peso}"
                )


# Descripción de la función: reconstruye la ruta origen->destino siguiendo predecesores hacia atrás.
# Parámetros: predecesores (dict nodo -> nodo anterior o None), origen, destino.
# Resultado esperado: lista de nodos de origen a destino; [] si el destino no es alcanzable.
# Ejemplo: reconstruir_ruta({"P": None, "A": "P"}, "P", "A") -> ["P", "A"]
def reconstruir_ruta(predecesores, origen, destino):
    ruta = []
    nodo = destino
    while nodo is not None:
        ruta.append(nodo)
        nodo = predecesores[nodo]
    ruta.reverse()
    if ruta[0] != origen:  # el destino no tiene cadena de predecesores hasta el origen
        return []
    return ruta


# Descripción de la función: suma los pesos de una ruta dada.
# Parámetros: grafo (dict de adyacencia), ruta (lista de nodos consecutivos).
# Resultado esperado: costo total (int); INFINITO si la ruta está vacía.
# Ejemplo: costo_de_ruta(GRAFO, ["P", "A"]) -> 350
def costo_de_ruta(grafo, ruta):
    if not ruta:
        return INFINITO
    total = 0
    for i in range(len(ruta) - 1):
        for vecino, peso in grafo[ruta[i]]:
            if vecino == ruta[i + 1]:
                total += peso
                break
    return total


# Descripción de la función: arma el diccionario de resultados común a las dos versiones de Dijkstra.
# Parámetros: origen, destino, distancias, predecesores, extraidos (lista en orden), relajaciones, grafo.
# Resultado esperado: dict con existe_ruta, ruta, costo, distancias, predecesores,
#   nodos_extraidos, num_nodos_extraidos y relajaciones.
def _resultado(grafo, origen, destino, distancias, predecesores, extraidos, relajaciones):
    ruta = reconstruir_ruta(predecesores, origen, destino)
    return {
        "existe_ruta": bool(ruta),
        "ruta": ruta,
        "costo": distancias[destino] if ruta else INFINITO,
        "distancias": distancias,
        "predecesores": predecesores,
        "nodos_extraidos": extraidos,
        "num_nodos_extraidos": len(extraidos),
        "relajaciones": relajaciones,
    }


# Descripción de la función: Dijkstra con selección lineal del menor (O(V^2)).
# Parámetros: grafo (dict de adyacencia), origen, destino.
# Resultado esperado: dict de resultados (ver _resultado). Se detiene al fijar el destino,
#   así que las distancias de nodos no fijados son provisionales.
# Ejemplo: dijkstra(GRAFO, "P", "V")["costo"] -> 1310
def dijkstra(grafo, origen, destino):
    validar_entrada(grafo, origen, destino)
    distancias = {nodo: INFINITO for nodo in grafo}
    predecesores = {nodo: None for nodo in grafo}
    distancias[origen] = 0
    fijados = set()
    extraidos = []
    relajaciones = 0

    while len(fijados) < len(grafo):
        # Selección lineal: nodo no fijado con menor distancia provisional
        actual = None
        for nodo in grafo:
            if nodo not in fijados and (actual is None or distancias[nodo] < distancias[actual]):
                actual = nodo
        if distancias[actual] == INFINITO:  # lo que queda es inalcanzable
            break
        fijados.add(actual)
        extraidos.append(actual)
        if actual == destino:  # la distancia fijada ya es mínima
            break
        for vecino, peso in grafo[actual]:  # relajación de aristas
            if vecino not in fijados and distancias[actual] + peso < distancias[vecino]:
                distancias[vecino] = distancias[actual] + peso
                predecesores[vecino] = actual
                relajaciones += 1

    return _resultado(grafo, origen, destino, distancias, predecesores, extraidos, relajaciones)


# Descripción de la función: Dijkstra con cola de prioridad heapq (O((V+E) log V)).
# Parámetros: grafo (dict de adyacencia), origen, destino.
# Resultado esperado: mismo formato que dijkstra().
# Ejemplo: dijkstra_heap(GRAFO, "P", "V")["costo"] -> 1310
def dijkstra_heap(grafo, origen, destino):
    validar_entrada(grafo, origen, destino)
    distancias = {nodo: INFINITO for nodo in grafo}
    predecesores = {nodo: None for nodo in grafo}
    distancias[origen] = 0
    fijados = set()
    extraidos = []
    relajaciones = 0
    cola = [(0, origen)]

    while cola:
        dist, actual = heapq.heappop(cola)
        if actual in fijados:  # entrada vieja: el nodo ya se fijó con mejor distancia
            continue
        fijados.add(actual)
        extraidos.append(actual)
        if actual == destino:
            break
        for vecino, peso in grafo[actual]:
            if vecino not in fijados and dist + peso < distancias[vecino]:
                distancias[vecino] = dist + peso
                predecesores[vecino] = actual
                relajaciones += 1
                heapq.heappush(cola, (distancias[vecino], vecino))

    return _resultado(grafo, origen, destino, distancias, predecesores, extraidos, relajaciones)


# Descripción de la función: recorrido en anchura (BFS) con cola; ruta con menos aristas.
# Parámetros: grafo (dict de adyacencia), origen, destino.
# Resultado esperado: dict con orden_visita, ruta, num_aristas, costo (de esa ruta), existe_ruta.
#   NO garantiza el menor costo en un grafo ponderado.
# Ejemplo: bfs(GRAFO, "P", "V")["ruta"] -> ["P", "B", "E", "V"]
def bfs(grafo, origen, destino):
    if origen not in grafo or destino not in grafo:
        raise ValueError("Origen o destino no existen en el grafo")
    padres = {origen: None}
    orden = []
    cola = deque([origen])
    while cola:
        actual = cola.popleft()
        orden.append(actual)
        if actual == destino:
            break
        for vecino, _ in grafo[actual]:
            if vecino not in padres:
                padres[vecino] = actual
                cola.append(vecino)
    ruta = reconstruir_ruta({n: padres.get(n) for n in grafo}, origen, destino)
    return {
        "existe_ruta": bool(ruta),
        "orden_visita": orden,
        "ruta": ruta,
        "num_aristas": len(ruta) - 1 if ruta else None,
        "costo": costo_de_ruta(grafo, ruta),
    }


# Descripción de la función: recorrido en profundidad (DFS) iterativo con pila.
# Parámetros: grafo (dict de adyacencia), origen, destino.
# Resultado esperado: dict con orden_visita, ruta, num_aristas, costo, existe_ruta.
#   No garantiza ni menos aristas ni menor costo.
# Ejemplo: dfs(GRAFO, "P", "V")["costo"] -> 2360
def dfs(grafo, origen, destino):
    if origen not in grafo or destino not in grafo:
        raise ValueError("Origen o destino no existen en el grafo")
    padres = {}
    orden = []
    pila = [(origen, None)]  # (nodo, padre que lo descubrió)
    while pila:
        actual, padre = pila.pop()
        if actual in padres:  # ya visitado
            continue
        padres[actual] = padre
        orden.append(actual)
        if actual == destino:
            break
        # se apila en reverso para explorar primero el primer vecino de la lista
        for vecino, _ in reversed(grafo[actual]):
            if vecino not in padres:
                pila.append((vecino, actual))
    ruta = reconstruir_ruta({n: padres.get(n) for n in grafo}, origen, destino)
    return {
        "existe_ruta": bool(ruta),
        "orden_visita": orden,
        "ruta": ruta,
        "num_aristas": len(ruta) - 1 if ruta else None,
        "costo": costo_de_ruta(grafo, ruta),
    }


# Descripción de la función: ejecuta todas las pruebas mínimas del taller con assert.
# Parámetros: ninguno. Resultado esperado: imprime los resultados y "Todas las pruebas pasaron."
def pruebas():
    print("1. Dijkstra P -> V")
    r = dijkstra(GRAFO, "P", "V")
    print("   ruta:", r["ruta"], "costo:", r["costo"])
    print("   extraídos:", r["nodos_extraidos"], "relajaciones:", r["relajaciones"])
    print("   predecesores:", r["predecesores"])
    assert r["ruta"] == ["P", "B", "D", "F", "V"] and r["costo"] == 1310
    assert r["nodos_extraidos"] == ["P", "A", "B", "D", "C", "F", "E", "V"]
    assert r["num_nodos_extraidos"] == 8 and r["relajaciones"] == 8

    print("2. Destino inalcanzable")
    aislado = {"X": [("Y", 1)], "Y": [("X", 1)], "Z": []}
    r = dijkstra(aislado, "X", "Z")
    print("   existe_ruta:", r["existe_ruta"], "ruta:", r["ruta"], "costo:", r["costo"])
    assert not r["existe_ruta"] and r["ruta"] == [] and r["costo"] == INFINITO

    print("3. Peso negativo")
    negativo = {"A": [("B", 4), ("C", 5)], "B": [("A", 4)], "C": [("A", 5), ("B", -3)]}
    try:
        dijkstra(negativo, "A", "B")
        raise AssertionError("debió rechazar el peso negativo")
    except ValueError as e:
        print("   rechazado:", e)

    print("4. Otros pares origen-destino")
    esperados = {
        ("P", "A"): (["P", "A"], 350),
        ("A", "V"): (["A", "D", "F", "V"], 1170),
        ("B", "F"): (["B", "D", "F"], 400),
        ("C", "E"): (["C", "D", "E"], 550),
        ("V", "P"): (["V", "F", "D", "B", "P"], 1310),
        ("D", "D"): (["D"], 0),
    }
    for (o, d), (ruta, costo) in esperados.items():
        r = dijkstra(GRAFO, o, d)
        print(f"   {o} -> {d}: {r['ruta']} costo {r['costo']}")
        assert r["costo"] == costo  # si hay empate de rutas se acepta cualquiera
        assert costo_de_ruta(GRAFO, r["ruta"]) == costo

    print("5. dijkstra vs dijkstra_heap en todos los pares")
    for o in GRAFO:
        for d in GRAFO:
            assert dijkstra(GRAFO, o, d)["costo"] == dijkstra_heap(GRAFO, o, d)["costo"]
    print("   coinciden en", len(GRAFO) ** 2, "pares")

    print("6. BFS y DFS P -> V")
    b = bfs(GRAFO, "P", "V")
    print("   BFS:", b["orden_visita"], b["ruta"], "aristas", b["num_aristas"], "costo", b["costo"])
    assert b["ruta"] == ["P", "B", "E", "V"] and b["costo"] == 1370
    d = dfs(GRAFO, "P", "V")
    print("   DFS:", d["orden_visita"], d["ruta"], "aristas", d["num_aristas"], "costo", d["costo"])
    assert d["orden_visita"] == ["P", "A", "C", "D", "B", "E", "F", "V"] and d["costo"] == 2360
    assert bfs(aislado, "X", "Z")["ruta"] == [] and dfs(aislado, "X", "Z")["ruta"] == []

    print("7. Qué pasa si aumenta D-F a 400")
    g2 = {n: [(v, 400 if {n, v} == {"D", "F"} else w) for v, w in vs] for n, vs in GRAFO.items()}
    r = dijkstra(g2, "P", "V")
    print("   ruta:", r["ruta"], "costo:", r["costo"])
    assert r["ruta"] == ["P", "B", "E", "V"] and r["costo"] == 1370

    print("Todas las pruebas pasaron.")


if __name__ == "__main__":
    pruebas()
