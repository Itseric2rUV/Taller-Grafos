# Solución manual de Dijkstra: P → V

Grafo no dirigido, ponderado, conexo, pesos positivos. V = {P, A, B, C, D, E, F, V} (8 vértices), 13 aristas.

| Arista | Peso | Arista | Peso |
|---|---|---|---|
| P–A | 350 | P–B | 520 |
| A–C | 400 | A–D | 600 |
| B–D | 220 | B–E | 500 |
| C–D | 250 | C–F | 450 |
| D–F | 180 | D–E | 300 |
| E–F | 250 | E–V | 350 |
| F–V | 390 | | |

## Procedimiento
1. Origen P, destino V. dist(P) = 0, las demás ∞, sin predecesores.
2. Fijar el nodo no fijado con menor distancia provisional.
3. Relajar sus aristas: si dist(actual) + peso < dist(vecino), se actualiza la distancia y el predecesor.
4. Parar cuando V queda fijado; reconstruir la ruta con los predecesores.

## Tabla de iteraciones
✔ = distancia definitiva; entre paréntesis, el predecesor.

| Iter | Fijado | P | A | B | C | D | E | F | V | Qué mejoró |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | inicio | 0 | ∞ | ∞ | ∞ | ∞ | ∞ | ∞ | ∞ | — |
| 1 | P (0) | 0 ✔ | 350 (P) | 520 (P) | ∞ | ∞ | ∞ | ∞ | ∞ | A y B |
| 2 | A (350) | ✔ | ✔ | 520 (P) | 750 (A) | 950 (A) | ∞ | ∞ | ∞ | C y D |
| 3 | B (520) | ✔ | ✔ | ✔ | 750 (A) | **740 (B)** | 1020 (B) | ∞ | ∞ | D baja de 950 a 740; E |
| 4 | D (740) | ✔ | ✔ | ✔ | 750 (A) | ✔ | 1020 (B) | 920 (D) | ∞ | F (C y E no mejoran) |
| 5 | C (750) | ✔ | ✔ | ✔ | ✔ | ✔ | 1020 (B) | 920 (D) | ∞ | nada (C→F = 1200 > 920) |
| 6 | F (920) | ✔ | ✔ | ✔ | ✔ | ✔ | 1020 (B) | ✔ | 1310 (F) | V (E→1170 > 1020 no mejora) |
| 7 | E (1020) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | 1310 (F) | nada (E→V = 1370 > 1310) |
| 8 | V (1310) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | 1310 ✔ | fin |

- Orden de fijación: P, A, B, D, C, F, E, V (8 nodos extraídos).
- Relajaciones exitosas: 2 + 2 + 2 + 1 + 0 + 1 + 0 = **8**.
- Predecesores finales: A←P, B←P, C←A, D←B, E←B, F←D, V←F.
- Ruta (de V hacia atrás: V ← F ← D ← B ← P): **P → B → D → F → V**.
- Costo: 520 + 220 + 180 + 390 = **1310 m**.

## Justificación
- Todos los pesos son positivos, así que Dijkstra es aplicable: una distancia fijada no puede mejorar al seguir caminando.
- En la iteración 3, D llegó primero por A con 950, pero al fijar B se halla 520 + 220 = 740. Dijkstra conserva la mejor distancia, no la primera.
- Con pesos negativos falla: con A–B = 4, A–C = 5 y C–B = −3, fija B con 4, pero A→C→B cuesta 2.
