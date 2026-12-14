# Integrante1: Andres Rios – 2559770
# Integrante2: Santiago Restrepo – 2559949
# Integrante3: Jhon Velez – 2559887

# Docente: Luis Germán Toro Pareja
# Número de grupo: 51
# Laboratorio 5
#
# Demostraciones breves de Kruskal, Prim, Fleury y flujo máximo (Edmonds-Karp).
# Ninguno de estos algoritmos reemplaza a Dijkstra para el camino P-V: ver las notas en cada demo.
# Uso:  python algoritmos_extra.py

import heapq
from collections import deque

from dijkstra_taller5 import GRAFO, costo_de_ruta, dijkstra
from generar_grafos import aristas_de


# ---------------------------------------------------------------- Kruskal

# Descripción de la función: busca el representante del conjunto de un nodo (union-find con compresión de caminos).
# Parámetros: padre (dict nodo -> nodo), x (nodo). Resultado esperado: representante de x.
def _buscar(padre, x):
    while padre[x] != x:
        padre[x] = padre[padre[x]]
        x = padre[x]
    return x


# Descripción de la función: árbol de expansión mínima con Kruskal (ordena aristas y evita ciclos).
# Parámetros: grafo (dict de adyacencia no dirigido).
# Resultado esperado: (lista de aristas (u, v, peso) del árbol, costo total).
#   Conecta TODOS los vértices con costo total mínimo; no busca el camino más corto entre dos nodos.
# Ejemplo: kruskal(GRAFO)[1] -> 2000
def kruskal(grafo):
    padre = {n: n for n in grafo}
    arbol, total = [], 0
    for u, v, w in sorted(aristas_de(grafo), key=lambda a: a[2]):
        ru, rv = _buscar(padre, u), _buscar(padre, v)
        if ru != rv:  # si ya están en el mismo conjunto, la arista cerraría un ciclo
            padre[ru] = rv
            arbol.append((u, v, w))
            total += w
    return arbol, total


# ---------------------------------------------------------------- Prim

# Descripción de la función: árbol de expansión mínima con Prim (crece desde un nodo tomando la arista más barata que sale).
# Parámetros: grafo (dict de adyacencia), inicio (nodo de partida).
# Resultado esperado: (lista de aristas del árbol en el orden en que se agregan, costo total).
# Ejemplo: prim(GRAFO, "P")[1] -> 2000 (igual que Kruskal)
def prim(grafo, inicio):
    visitados = {inicio}
    cola = [(w, inicio, v) for v, w in grafo[inicio]]
    heapq.heapify(cola)
    arbol, total = [], 0
    while cola and len(visitados) < len(grafo):
        w, u, v = heapq.heappop(cola)
        if v in visitados:
            continue
        visitados.add(v)
        arbol.append((u, v, w))
        total += w
        for x, wx in grafo[v]:
            if x not in visitados:
                heapq.heappush(cola, (wx, v, x))
    return arbol, total


# ---------------------------------------------------------------- Fleury

# Descripción de la función: revisa las condiciones de existencia de un recorrido euleriano.
# Parámetros: grafo (dict de adyacencia no dirigido, conexo).
# Resultado esperado: (tipo, impares) con tipo "circuito" (0 vértices impares), "camino" (2) o "ninguno".
# Ejemplo: condicion_euleriana(GRAFO) -> ("ninguno", ["A", "B", "C", "D"])
def condicion_euleriana(grafo):
    impares = [n for n, vs in grafo.items() if len(vs) % 2 == 1]
    if not impares:
        return "circuito", impares
    if len(impares) == 2:
        return "camino", impares
    return "ninguno", impares


# Descripción de la función: dice si, tras quitar una arista, el nodo v aún puede llegar a todas las aristas restantes (no es puente).
# Parámetros: adj (dict nodo -> lista de vecinos, con multiplicidad), u, v (extremos de la arista).
# Resultado esperado: True si la arista u-v NO es un puente (se puede cruzar sin desconectar lo que queda).
def _no_es_puente(adj, u, v):
    if len(adj[u]) == 1:  # única arista que queda: se debe tomar
        return True
    def alcanzables(inicio):
        vistos, pila = {inicio}, [inicio]
        while pila:
            x = pila.pop()
            for y in adj[x]:
                if y not in vistos:
                    vistos.add(y)
                    pila.append(y)
        return len(vistos)
    antes = alcanzables(u)
    adj[u].remove(v)
    adj[v].remove(u)
    despues = alcanzables(u)
    adj[u].append(v)
    adj[v].append(u)
    return despues == antes


# Descripción de la función: recorrido euleriano con Fleury (no cruza un puente si hay otra opción).
# Parámetros: grafo (dict de adyacencia). Los pesos se ignoran: Fleury recorre aristas, no minimiza distancia.
# Resultado esperado: lista de nodos del recorrido, o None si no existe (no cumple la condición de grados).
# Ejemplo: fleury({"X": [("Y", 1), ("Z", 1)], "Y": [("X", 1), ("Z", 1)], "Z": [("X", 1), ("Y", 1)]}) -> ["X", "Y", "Z", "X"]
def fleury(grafo):
    tipo, impares = condicion_euleriana(grafo)
    if tipo == "ninguno":
        return None
    adj = {n: [v for v, _ in vs] for n, vs in grafo.items()}
    actual = impares[0] if tipo == "camino" else next(iter(grafo))
    recorrido = [actual]
    total_aristas = sum(len(v) for v in adj.values()) // 2
    for _ in range(total_aristas):
        for v in list(adj[actual]):
            if _no_es_puente(adj, actual, v):
                adj[actual].remove(v)
                adj[v].remove(actual)
                actual = v
                recorrido.append(v)
                break
    return recorrido


# ---------------------------------------------------------------- Flujo máximo

# Descripción de la función: flujo máximo entre fuente y sumidero (Edmonds-Karp: caminos de aumento con BFS).
# Parámetros: capacidades (dict {(u, v): capacidad} de una red DIRIGIDA), fuente, sumidero.
# Resultado esperado: (flujo máximo, dict {(u, v): flujo usado}). La capacidad NO es una distancia.
# Ejemplo: ver red_ejemplo() -> flujo máximo 19
def flujo_maximo(capacidades, fuente, sumidero):
    residual = {}
    vecinos = {}
    for (u, v), c in capacidades.items():
        residual[(u, v)] = residual.get((u, v), 0) + c
        residual.setdefault((v, u), 0)
        vecinos.setdefault(u, set()).add(v)
        vecinos.setdefault(v, set()).add(u)
    total = 0
    while True:
        padres = {fuente: None}
        cola = deque([fuente])
        while cola and sumidero not in padres:
            u = cola.popleft()
            for v in vecinos[u]:
                if v not in padres and residual[(u, v)] > 0:
                    padres[v] = u
                    cola.append(v)
        if sumidero not in padres:
            break
        cuello, v = float("inf"), sumidero  # capacidad mínima del camino de aumento
        while padres[v] is not None:
            cuello = min(cuello, residual[(padres[v], v)])
            v = padres[v]
        v = sumidero
        while padres[v] is not None:
            residual[(padres[v], v)] -= cuello
            residual[(v, padres[v])] += cuello
            v = padres[v]
        total += cuello
    flujo = {(u, v): capacidades[(u, v)] - residual[(u, v)] for (u, v) in capacidades}
    return total, flujo


# Descripción de la función: red pequeña de ejemplo con capacidades (dirigida).
# Parámetros: ninguno. Resultado esperado: dict {(u, v): capacidad}; flujo máximo S->T = 19.
def red_ejemplo():
    return {("S", "A"): 10, ("S", "B"): 10, ("A", "B"): 2, ("A", "C"): 4, ("A", "D"): 8,
            ("B", "D"): 9, ("C", "T"): 10, ("D", "C"): 6, ("D", "T"): 10}


# ---------------------------------------------------------------- Demostraciones y pruebas

# Descripción de la función: muestra cada algoritmo sobre el grafo del taller y comprueba los resultados con assert.
# Parámetros: ninguno. Resultado esperado: imprime las demostraciones y "Todas las pruebas pasaron."
def demos():
    print("KRUSKAL y PRIM sobre el grafo del taller")
    ak, ck = kruskal(GRAFO)
    ap, cp = prim(GRAFO, "P")
    print("   Kruskal:", ak, "costo total", ck)
    print("   Prim   :", ap, "costo total", cp)
    assert ck == cp == 2000 and len(ak) == len(ap) == len(GRAFO) - 1
    r = dijkstra(GRAFO, "P", "V")
    ruta_mst = None
    # camino P-V dentro del árbol de expansión mínima: no coincide con el camino mínimo
    arbol = {n: [] for n in GRAFO}
    for u, v, w in ak:
        arbol[u].append((v, w))
        arbol[v].append((u, w))
    from dijkstra_taller5 import bfs
    ruta_mst = bfs(arbol, "P", "V")["ruta"]
    costo_mst = costo_de_ruta(GRAFO, ruta_mst)
    print(f"   Camino P-V dentro del árbol: {ruta_mst} costo {costo_mst}  vs  Dijkstra: {r['ruta']} costo {r['costo']}")
    assert costo_mst >= r["costo"]
    print("   -> el árbol de costo mínimo NO da el camino mínimo P-V: conecta todo, no minimiza un trayecto.")

    print("FLEURY")
    tipo, impares = condicion_euleriana(GRAFO)
    print(f"   Grafo del taller: {tipo}, vértices de grado impar: {impares} -> no hay recorrido euleriano")
    assert tipo == "ninguno" and fleury(GRAFO) is None
    casa = {  # 'casita': dos vértices impares (A y B), existe camino euleriano
        "A": [("B", 1), ("C", 1), ("D", 1)], "B": [("A", 1), ("C", 1), ("D", 1)],
        "C": [("A", 1), ("B", 1), ("D", 1), ("E", 1)], "D": [("A", 1), ("B", 1), ("C", 1), ("E", 1)],
        "E": [("C", 1), ("D", 1)],
    }
    camino = fleury(casa)
    print("   Ejemplo con 2 vértices impares:", condicion_euleriana(casa), "recorrido:", camino)
    assert camino is not None and len(camino) == sum(len(v) for v in casa.values()) // 2 + 1
    triangulo = {"X": [("Y", 1), ("Z", 1)], "Y": [("X", 1), ("Z", 1)], "Z": [("X", 1), ("Y", 1)]}
    print("   Triángulo (circuito):", fleury(triangulo))
    assert fleury(triangulo)[0] == fleury(triangulo)[-1]
    print("   -> Fleury recorre todas las aristas una vez; no minimiza distancia ni sirve para P-V.")

    print("FLUJO MÁXIMO (Edmonds-Karp)")
    red = red_ejemplo()
    f, uso = flujo_maximo(red, "S", "T")
    print("   Flujo máximo S->T:", f)
    for arista, valor in uso.items():
        print(f"      {arista[0]}->{arista[1]}: {valor}/{red[arista]}")
    assert f == 19
    assert sum(v for (u, w), v in uso.items() if u == "S") == f
    print("   -> los números son capacidades (cuánto cabe por arista), no distancias.")
    print("Todas las pruebas pasaron.")


if __name__ == "__main__":
    demos()
