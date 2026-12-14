# Taller 5: optimización de rutas con grafos e IA local

Matemáticas Discretas II · Universidad del Valle, sede Tuluá · Grupo 51 · Docente: Luis Germán Toro Pareja

Integrantes: Andres Rios (2559770), Santiago Restrepo (2559949), Jhon Velez (2559887)

Ruta de menor costo entre Príncipe (P) y Villa Campestre (V) en un grafo ponderado (datos sintéticos): **P → B → D → F → V, 1310 m**.

## Contenido

| Archivo / carpeta | Qué contiene |
|---|---|
| `dijkstra_taller5.py` | Dijkstra (selección lineal y `heapq`), BFS, DFS y pruebas mínimas |
| `solucion_manual_dijkstra.md` | Solución manual de Dijkstra con tabla de iteraciones |
| `algoritmos_extra.py` | Demostraciones de Kruskal, Prim, Fleury y flujo máximo |
| `generar_grafos.py` | Genera los grafos de 50, 100 y 500 vértices (semilla fija) en `datos/` |
| `mediciones.py` | Mide tiempos y escribe CSV y gráficas en `resultados/` |
| `agente_ia.py` | Agente de IA local (Ollama + `qwen2.5:0.5b-instruct`) |
| `datos/` | Grafo original y grafos experimentales en JSON (lista de aristas) |
| `resultados/` | `mediciones.csv`, `resumen.csv`, `entorno.txt` y gráficas PNG |
| `evidencia/` | Capturas y CSV de la prueba de consistencia del agente |
| `docs/` | Informe del agente e instrucciones de instalación en Windows |

## Instalación

1. Instalar Python 3 desde https://www.python.org/downloads/.
2. Para las gráficas: `pip install matplotlib`. Los algoritmos y las pruebas no necesitan librerías externas.
3. Solo para el agente: instalar Ollama (https://ollama.com/download) y ejecutar `ollama pull qwen2.5:0.5b-instruct`. Verificar que el servicio responda en http://localhost:11434. Los pasos para Windows están en `docs/`.

## Ejecución

```bash
python dijkstra_taller5.py     # Dijkstra, BFS, DFS y pruebas (debe terminar en "Todas las pruebas pasaron.")
python algoritmos_extra.py     # Kruskal, Prim, Fleury y flujo máximo
python generar_grafos.py       # crea datos/grafo_50.json, grafo_100.json y grafo_500.json
python mediciones.py           # tiempos, CSV y gráficas en resultados/
python agente_ia.py            # agente local (requiere Ollama en ejecución)
```

Las mediciones registran el hardware, el sistema operativo y la versión de Python en `resultados/entorno.txt`; al ejecutarlas en otro equipo, esos archivos se regeneran con los datos de ese equipo.

## Qué resuelve cada algoritmo

- **Dijkstra**: camino de costo mínimo con pesos no negativos (rechaza pesos negativos).
- **BFS**: camino con menos aristas; no garantiza el menor costo.
- **DFS**: orden de exploración; no garantiza menos aristas ni menor costo.
- **Kruskal y Prim**: árbol de expansión mínima (conecta todo el grafo con costo total mínimo), no el camino P–V.
- **Fleury**: recorrido euleriano (cada arista una vez); el grafo del taller no lo admite porque A, B, C y D tienen grado impar.
- **Flujo máximo (Edmonds-Karp)**: cuánto se puede enviar de un origen a un destino; la capacidad no es una distancia.
