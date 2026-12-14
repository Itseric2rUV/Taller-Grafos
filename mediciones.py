# Integrante1: Andres Rios – 2559770
# Integrante2: Santiago Restrepo – 2559949
# Integrante3: Jhon Velez – 2559887

# Docente: Luis Germán Toro Pareja
# Número de grupo: 51
# Laboratorio 5
#
# Medición de tiempos de Dijkstra (selección lineal y heapq), BFS y DFS sobre grafos de 8, 50, 100 y 500 vértices.
# Uso:  python generar_grafos.py   (una sola vez)
#       python mediciones.py
# Salidas: resultados/mediciones.csv (todas las repeticiones), resultados/resumen.csv (mediana, promedio, etc.),
#          resultados/entorno.txt (hardware, SO, Python) y resultados/grafica_*.png

import csv
import gc
import heapq
import os
import platform
import statistics
import sys
import time

import matplotlib

matplotlib.use("Agg")  # sin ventana: solo guarda las imágenes
import matplotlib.pyplot as plt

from dijkstra_taller5 import GRAFO, bfs, dfs, dijkstra, dijkstra_heap
from generar_grafos import aristas_de, cargar, densidad

REPETICIONES = 30  # el enunciado pide al menos 10
CALENTAMIENTO = 3  # ejecuciones previas que no se registran
GRAFOS = [8, 50, 100, 500]
ALGORITMOS = {
    "Dijkstra lineal": dijkstra,
    "Dijkstra heapq": dijkstra_heap,
    "BFS": bfs,
    "DFS": dfs,
}


# Descripción de la función: encuentra el nodo más lejano al origen (para que Dijkstra tenga que recorrer casi todo el grafo).
# Parámetros: grafo (dict de adyacencia), origen.
# Resultado esperado: nombre del nodo con mayor distancia mínima desde el origen.
#   Usa su propio Dijkstra completo, solo para escoger el destino; no entra en las mediciones.
def nodo_mas_lejano(grafo, origen):
    dist = {n: float("inf") for n in grafo}
    dist[origen] = 0
    cola = [(0, origen)]
    while cola:
        d, u = heapq.heappop(cola)
        if d > dist[u]:
            continue
        for v, w in grafo[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(cola, (dist[v], v))
    return max(dist, key=dist.get)


# Descripción de la función: mide una vez el tiempo de un algoritmo con perf_counter_ns.
# Parámetros: funcion (algoritmo), grafo, origen, destino.
# Resultado esperado: tiempo en nanosegundos. No incluye impresión ni generación del grafo.
def medir_una_vez(funcion, grafo, origen, destino):
    inicio = time.perf_counter_ns()
    funcion(grafo, origen, destino)
    return time.perf_counter_ns() - inicio


# Descripción de la función: escribe el archivo con el hardware, SO, versión de Python y estructura de datos.
# Parámetros: ruta del archivo.
# Resultado esperado: archivo de texto con el entorno de la medición.
def registrar_entorno(ruta):
    cpu = platform.processor() or "desconocido"
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for linea in f:
                if linea.startswith("model name"):
                    cpu = linea.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    lineas = [
        f"Fecha: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Sistema operativo: {platform.system()} {platform.release()}",
        f"Procesador: {cpu}",
        f"Núcleos lógicos: {os.cpu_count()}",
        f"Python: {sys.version.split()[0]}",
        "Estructura de datos: lista de adyacencia (dict nodo -> lista de (vecino, peso))",
        f"Repeticiones por medición: {REPETICIONES} (más {CALENTAMIENTO} de calentamiento sin registrar)",
        "Reloj: time.perf_counter_ns(); recolector de basura desactivado durante la medición",
    ]
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


# Descripción de la función: dibuja las gráficas a partir de las filas del resumen.
# Parámetros: resumen (lista de dicts con vertices, algoritmo, mediana_ms), carpeta de salida.
# Resultado esperado: dos PNG: tiempo vs tamaño (escala log-log) y barras por tamaño.
def graficar(resumen, carpeta):
    tamanos = sorted({fila["vertices"] for fila in resumen})
    plt.figure(figsize=(7, 4.5))
    for alg in ALGORITMOS:
        ys = [next(f["mediana_ms"] for f in resumen if f["vertices"] == n and f["algoritmo"] == alg) for n in tamanos]
        plt.plot(tamanos, ys, marker="o", label=alg)
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Número de vértices")
    plt.ylabel("Tiempo mediano (ms)")
    plt.title("Tiempo de ejecución vs tamaño del grafo")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(carpeta, "grafica_tiempo_vs_tamano.png"), dpi=150)
    plt.close()

    plt.figure(figsize=(8, 4.5))
    ancho = 0.2
    for i, alg in enumerate(ALGORITMOS):
        ys = [next(f["mediana_ms"] for f in resumen if f["vertices"] == n and f["algoritmo"] == alg) for n in tamanos]
        plt.bar([k + i * ancho for k in range(len(tamanos))], ys, ancho, label=alg)
    plt.xticks([k + 1.5 * ancho for k in range(len(tamanos))], [str(n) for n in tamanos])
    plt.yscale("log")
    plt.xlabel("Número de vértices")
    plt.ylabel("Tiempo mediano (ms, escala log)")
    plt.title("Comparación de algoritmos por tamaño")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(carpeta, "grafica_barras.png"), dpi=150)
    plt.close()


# Descripción de la función: ejecuta todo el protocolo de medición y escribe CSV, entorno y gráficas.
# Parámetros: ninguno. Resultado esperado: archivos en la carpeta resultados/.
def main():
    carpeta = "resultados"
    os.makedirs(carpeta, exist_ok=True)
    registrar_entorno(os.path.join(carpeta, "entorno.txt"))
    filas, resumen = [], []

    for n in GRAFOS:
        grafo = GRAFO if n == 8 else cargar(f"datos/grafo_{n}.json")  # el grafo se carga ANTES de medir
        origen = "P" if n == 8 else "N0"
        destino = "V" if n == 8 else nodo_mas_lejano(grafo, origen)
        e = len(aristas_de(grafo))
        dens = densidad(grafo)
        # comprobación previa: las dos versiones de Dijkstra deben dar el mismo costo
        assert dijkstra(grafo, origen, destino)["costo"] == dijkstra_heap(grafo, origen, destino)["costo"]
        print(f"Grafo {n}: V={n} E={e} densidad={dens:.4f} origen={origen} destino={destino}")

        for nombre, funcion in ALGORITMOS.items():
            for _ in range(CALENTAMIENTO):
                funcion(grafo, origen, destino)
            gc.collect()
            gc.disable()
            tiempos = [medir_una_vez(funcion, grafo, origen, destino) for _ in range(REPETICIONES)]
            gc.enable()
            for k, t in enumerate(tiempos, 1):
                filas.append([n, e, round(dens, 5), nombre, k, t])
            med = statistics.median(tiempos)
            prom = statistics.mean(tiempos)
            resumen.append({
                "vertices": n, "aristas": e, "densidad": round(dens, 5), "algoritmo": nombre,
                "mediana_ms": med / 1e6, "promedio_ms": prom / 1e6,
                "minimo_ms": min(tiempos) / 1e6, "maximo_ms": max(tiempos) / 1e6,
                "desviacion_ms": statistics.pstdev(tiempos) / 1e6,
                "variacion_importante": "sí" if max(tiempos) > 3 * med else "no",
            })

    with open(os.path.join(carpeta, "mediciones.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["vertices", "aristas", "densidad", "algoritmo", "repeticion", "tiempo_ns"])
        w.writerows(filas)
    with open(os.path.join(carpeta, "resumen.csv"), "w", newline="", encoding="utf-8") as f:
        campos = list(resumen[0].keys())
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for fila in resumen:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in fila.items()})
    graficar(resumen, carpeta)

    print(f"\n{'V':>4} {'algoritmo':<16} {'mediana ms':>11} {'promedio ms':>12} {'var. importante':>16}")
    for fila in resumen:
        print(f"{fila['vertices']:>4} {fila['algoritmo']:<16} {fila['mediana_ms']:>11.4f} "
              f"{fila['promedio_ms']:>12.4f} {fila['variacion_importante']:>16}")


if __name__ == "__main__":
    main()
