# Integrante1: Andres Rios – 2559770
# Integrante2: Santiago Restrepo – 2559949
# Integrante3: Jhon Velez – 2559887

# Docente: Luis Germán Toro Pareja
# Número de grupo: 51
# Laboratorio 5
#
# Parte de la Persona 2: agente de IA local (Ollama + qwen2.5:0.5b-instruct).
# Python calcula con el Dijkstra propio; el modelo SOLO redacta los resultados.
# Requiere: dijkstra_taller5.py en la misma carpeta y Ollama corriendo en localhost:11434.
# Uso:  python agente_ia.py                    (consola interactiva, prompt v2 + respaldo de Python = v3)
#       python agente_ia.py --prueba           (consistencia v3 -> consistencia_agente_v3.csv)
#       python agente_ia.py --prueba --sin-guardia (consistencia v2, sin respaldo -> consistencia_agente_v2.csv)
#       python agente_ia.py --prueba --v1      (consistencia con prompt v1 -> consistencia_agente_v1.csv)
#       python agente_ia.py --revalidar archivo.csv   (recalcula la validación de un CSV sin llamar al modelo)

import contextlib
import csv
import io
import json
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

from dijkstra_taller5 import GRAFO, INFINITO, dijkstra, pruebas

MODELO = "qwen2.5:0.5b-instruct"
URL_OLLAMA = "http://localhost:11434/api/chat"
ARCHIVO_CODIGO = "dijkstra_taller5.py"

# v1 = primera versión (el modelo recibe los datos y explica libremente).
# v2 = el programa entrega 3 frases ya armadas y el modelo solo las reescribe sin cambiar datos.
VERSION_PROMPT = "v1" if "--v1" in sys.argv else "v2"
# v3 = prompt v2 + respaldo de Python: si el texto del modelo no coincide con el cálculo de Dijkstra
# (validación estricta), se muestra el texto armado por Python. La precisión del modelo se sigue
# midiendo sobre su texto original; el respaldo solo protege lo que ve el usuario.
GUARDIA = "--sin-guardia" not in sys.argv and "--v1" not in sys.argv
ETIQUETA = "v1" if "--v1" in sys.argv else ("v3" if GUARDIA else "v2")

PROMPT_EXPLICAR_V1 = (
    "Eres un asistente que explica resultados de rutas en un grafo. "
    "Usa EXCLUSIVAMENTE los datos que te entrega el programa. "
    "No calcules rutas, no cambies ningún número ni nodo, no inventes datos. "
    "Responde en español, en máximo 5 frases, mencionando la ruta, el costo total "
    "y los nodos seleccionados."
)
PROMPT_EXPLICAR_V2 = (
    "Eres un asistente que redacta resultados de rutas. El programa te entrega las frases "
    "con los datos correctos: reescríbelas en español copiando TODOS los nodos, números y "
    "flechas exactamente como están. No agregues números, unidades, nodos, rutas ni "
    "explicaciones adicionales. Responde solo con esas frases."
)
PROMPT_CONCEPTO = (
    "Eres un asistente de Matemáticas Discretas II. Responde en español, en máximo 5 frases, "
    "preguntas conceptuales sobre algoritmos de grafos (Dijkstra, BFS, DFS, Kruskal, Prim, "
    "Fleury, flujo máximo). No calcules rutas ni costos de ningún grafo."
)
PROMPT_CODIGO = (
    "Eres un revisor de código Python. Analiza el código del estudiante y responde en español "
    "con estas 4 secciones breves: 1) Estructura (qué funciones hay y para qué sirve cada una), "
    "2) Lógica (cómo funciona el algoritmo de Dijkstra en el código), 3) Condiciones de "
    "funcionamiento (qué entradas valida y qué casos maneja), 4) Posibles errores o mejoras. "
    "Cita los nombres reales de las funciones. No copies ni repitas la salida de las pruebas: "
    "solo úsala para decir si respalda o contradice tus observaciones. No inventes errores "
    "que las pruebas no respalden."
)


# Descripción de la función: envía mensajes al modelo local de Ollama y devuelve su respuesta.
# Parámetros: sistema (instrucciones del modelo), usuario (texto de la consulta).
# Resultado esperado: texto de la respuesta; mensaje de error si Ollama no está disponible.
# Ejemplo: consultar_ollama("Eres...", "Hola") -> "¡Hola! ¿En qué puedo ayudarte?"
def consultar_ollama(sistema, usuario):
    cuerpo = {
        "model": MODELO,
        "stream": False,
        "options": {"temperature": 0, "num_ctx": 8192},
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": usuario},
        ],
    }
    peticion = urllib.request.Request(
        URL_OLLAMA,
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=300) as respuesta:
            return json.loads(respuesta.read())["message"]["content"].strip()
    except (urllib.error.URLError, TimeoutError) as error:
        return f"[Error: no se pudo contactar a Ollama en {URL_OLLAMA}: {error}]"


# Descripción de la función: identifica origen y destino en una consulta en lenguaje natural.
# Parámetros: consulta (texto del usuario), grafo (dict de adyacencia).
# Resultado esperado: (origen, destino) si se detectan dos nodos válidos; None en otro caso.
# Ejemplo: extraer_nodos("¿Ruta entre P y V?", GRAFO) -> ("P", "V")
def extraer_nodos(consulta, grafo):
    texto = consulta.replace("Villa Campestre", "V").replace("Villa", "V")
    texto = texto.replace("Príncipe", "P").replace("Principe", "P")
    # Patrones tipo "entre X y Y", "de X a Y", "desde X hasta Y" (sin importar mayúsculas)
    patron = re.search(
        r"(?:entre|de|desde)\s+([A-Za-z])\s+(?:y|a|hasta|hacia)\s+([A-Za-z])\b",
        texto, re.IGNORECASE)
    if patron:
        origen, destino = patron.group(1).upper(), patron.group(2).upper()
        if origen in grafo and destino in grafo:
            return origen, destino
    # Respaldo: letras mayúsculas aisladas que sean nodos del grafo, en orden de aparición
    letras = re.findall(r"(?<![A-Za-z])([A-Z])(?![A-Za-z])", texto)
    nodos = [n for n in letras if n in grafo]
    if len(nodos) >= 2:
        return nodos[0], nodos[1]
    return None


# Descripción de la función: copia el grafo cambiando el peso de una arista en ambos sentidos.
# Parámetros: grafo (dict de adyacencia), a y b (nodos de la arista), nuevo_peso (número).
# Resultado esperado: nuevo grafo; el original no se modifica. ValueError si la arista no existe.
# Ejemplo: con_peso(GRAFO, "D", "F", 400) -> grafo con D-F = 400
def con_peso(grafo, a, b, nuevo_peso):
    if not any(v == b for v, _ in grafo.get(a, [])):
        raise ValueError(f"La arista {a}-{b} no existe")
    return {
        n: [(v, nuevo_peso if {n, v} == {a, b} else w) for v, w in vecinos]
        for n, vecinos in grafo.items()
    }


# Descripción de la función: texto de datos para el prompt v1 (datos sueltos que el modelo explica).
# Parámetros: resultado (dict de dijkstra), origen, destino.
# Resultado esperado: texto con ruta, costo, nodos seleccionados, relajaciones y distancias.
def formatear_resultados_v1(resultado, origen, destino):
    if not resultado["existe_ruta"]:
        return f"Origen: {origen}. Destino: {destino}. NO existe ruta entre ellos."
    distancias = {n: d for n, d in resultado["distancias"].items() if d != INFINITO}
    return (
        f"Origen: {origen}. Destino: {destino}.\n"
        f"Ruta de menor costo: {' -> '.join(resultado['ruta'])}\n"
        f"Costo total: {resultado['costo']} metros simulados\n"
        f"Nodos seleccionados por Dijkstra, en orden: {', '.join(resultado['nodos_extraidos'])}\n"
        f"Relajaciones exitosas: {resultado['relajaciones']}\n"
        f"Distancias conocidas al terminar (algunas provisionales): {distancias}"
    )


# Descripción de la función: texto de datos para el prompt v2 (3 frases ya armadas con los datos).
# Parámetros: resultado (dict de dijkstra), origen, destino.
# Resultado esperado: 3 frases (ruta, costo, nodos seleccionados en orden) o aviso de que no hay ruta.
def formatear_resultados_v2(resultado, origen, destino):
    if not resultado["existe_ruta"]:
        return f"No existe ruta entre {origen} y {destino}."
    return (
        f"La ruta de menor costo entre {origen} y {destino} es: {' -> '.join(resultado['ruta'])}.\n"
        f"El costo total es {resultado['costo']} metros simulados.\n"
        f"Los nodos seleccionados por Dijkstra, en orden, fueron: "
        f"{', '.join(resultado['nodos_extraidos'])}."
    )


# Descripción de la función: atiende una consulta: Python ejecuta Dijkstra y el modelo la redacta.
# Parámetros: consulta (texto), grafo (dict de adyacencia).
# Resultado esperado: dict con respuesta (la que ve el usuario), respuesta_modelo (texto original),
#   respaldo (True si se usó el texto de Python), problemas, resultado, origen, destino y tiempos en ms.
#   Si no hay dos nodos en la consulta, el modelo responde de forma conceptual.
def atender_consulta(consulta, grafo):
    inicio_total = time.perf_counter_ns()
    nodos = extraer_nodos(consulta, grafo)
    if nodos is None:
        respuesta = consultar_ollama(PROMPT_CONCEPTO, consulta)
        total = (time.perf_counter_ns() - inicio_total) / 1e6
        return {"respuesta": respuesta, "respuesta_modelo": respuesta, "respaldo": False,
                "problemas": [], "resultado": None, "origen": None,
                "destino": None, "ms_algoritmo": 0.0, "ms_total": total}
    origen, destino = nodos
    inicio = time.perf_counter_ns()
    resultado = dijkstra(grafo, origen, destino)
    ms_algoritmo = (time.perf_counter_ns() - inicio) / 1e6
    if VERSION_PROMPT == "v1":
        datos = formatear_resultados_v1(resultado, origen, destino)
        respuesta = consultar_ollama(PROMPT_EXPLICAR_V1, f"Consulta: {consulta}\n\n{datos}")
    else:
        datos = formatear_resultados_v2(resultado, origen, destino)
        respuesta = consultar_ollama(
            PROMPT_EXPLICAR_V2, f"Reescribe estas frases sin cambiar ningún dato:\n{datos}")
    respuesta_modelo = respuesta
    respaldo, problemas = False, []
    if GUARDIA:
        problemas = validar_estricta(respuesta_modelo, resultado)
        if problemas:  # el texto del modelo no coincide con Python: se muestra el texto de Python
            respaldo = True
            respuesta = ("[Respaldo de Python: el texto del modelo no coincidió con el cálculo]\n"
                         + formatear_resultados_v2(resultado, origen, destino))
    total = (time.perf_counter_ns() - inicio_total) / 1e6
    return {"respuesta": respuesta, "respuesta_modelo": respuesta_modelo, "respaldo": respaldo,
            "problemas": problemas, "resultado": resultado, "origen": origen,
            "destino": destino, "ms_algoritmo": ms_algoritmo, "ms_total": total}


# Descripción de la función: envía al modelo el código fuente de Dijkstra junto con las pruebas.
# Parámetros: ruta_archivo (archivo .py a revisar).
# Resultado esperado: observaciones del modelo sobre estructura, lógica y posibles errores.
def analizar_codigo(ruta_archivo=ARCHIVO_CODIGO):
    with open(ruta_archivo, encoding="utf-8") as archivo:
        codigo = archivo.read()
    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida):
            pruebas()
        estado = "Las pruebas de ejecución PASARON."
    except Exception as error:  # una prueba fallida también es información para el revisor
        estado = f"Una prueba FALLÓ: {type(error).__name__}: {error}"
    informe = f"{estado}\nSalida de las pruebas:\n{salida.getvalue()}"
    return consultar_ollama(PROMPT_CODIGO, f"CÓDIGO:\n{codigo}\n\nPRUEBAS:\n{informe}")


# Descripción de la función: validación del enunciado: ¿la ruta y el costo coinciden con Python?
# Parámetros: respuesta (texto del agente), ruta (lista de nodos), costo (número).
# Resultado esperado: True si el costo aparece y la ruta escrita es exactamente la de Python
#   (si no hay flechas, basta con que los nodos de la ruta aparezcan en orden).
#   Si no hay ruta, True solo si el agente dice que no existe.
def validar_respuesta(respuesta, ruta, costo):
    if not ruta:
        return "no existe" in respuesta.lower() or "no hay" in respuesta.lower()
    numeros = [n.replace(".", "").replace(",", "") for n in re.findall(r"\d[\d.,]*", respuesta)]
    if str(costo) not in numeros:
        return False
    tramos = re.findall(r"[A-Z](?:\s*(?:->|→)\s*[A-Z])+", respuesta)
    if tramos:  # la primera ruta escrita con flechas debe ser exactamente la de Python
        return re.findall(r"[A-Z]", tramos[0]) == ruta
    letras = re.findall(r"(?<![A-Za-z])([A-Z])(?![A-Za-z])", respuesta)
    posicion = 0
    for letra in letras:  # los nodos de la ruta deben aparecer como subsecuencia ordenada
        if posicion < len(ruta) and letra == ruta[posicion]:
            posicion += 1
    return posicion == len(ruta)


# Descripción de la función: validación estricta: busca datos inventados o incorrectos en el texto.
# Parámetros: respuesta (texto del agente), resultado (dict de dijkstra).
# Resultado esperado: lista de problemas encontrados; lista vacía si la respuesta es consistente.
#   Revisa: ruta y costo, rutas escritas distintas a la de Python, costos contradictorios,
#   unidades inexistentes (segundos, km...), números ajenos a los datos y nodos seleccionados.
def validar_estricta(respuesta, resultado):
    problemas = []
    if not resultado["existe_ruta"]:
        if not validar_respuesta(respuesta, [], INFINITO):
            problemas.append("no informa que no existe ruta")
        return problemas
    ruta, costo = resultado["ruta"], resultado["costo"]
    if not validar_respuesta(respuesta, ruta, costo):
        problemas.append("ruta o costo no coinciden con Python")
    for tramo in re.findall(r"[A-Z](?:\s*(?:->|→)\s*[A-Z])+", respuesta):
        nodos = re.findall(r"[A-Z]", tramo)
        if nodos != ruta:
            problemas.append("escribe una ruta distinta: " + " -> ".join(nodos))
    costos = {n.replace(".", "").replace(",", "") for n in
              re.findall(r"costo total[^0-9]{0,40}(\d[\d.,]*)", respuesta, re.IGNORECASE)}
    if costos - {str(costo)}:
        problemas.append("costos contradictorios: " + ", ".join(sorted(costos)))
    if re.search(r"segundos?|minutos?|horas?|kil[oó]metros?|\bkm\b", respuesta, re.IGNORECASE):
        problemas.append("usa una unidad que no existe en los datos (tiempo o km)")
    permitidos = {str(costo), str(resultado["relajaciones"]), str(resultado["num_nodos_extraidos"])}
    permitidos |= {str(d) for d in resultado["distancias"].values() if d != INFINITO}
    numeros = {n.replace(".", "").replace(",", "") for n in re.findall(r"\d[\d.,]*", respuesta)}
    if numeros - permitidos:
        problemas.append("números ajenos a los datos: " + ", ".join(sorted(numeros - permitidos)))
    posicion = respuesta.lower().rfind("seleccionad")
    if posicion == -1:
        problemas.append("no menciona los nodos seleccionados")
    else:
        letras = re.findall(r"(?<![A-Za-z])([A-Z])(?![A-Za-z])", respuesta[posicion:])
        if letras != resultado["nodos_extraidos"]:
            problemas.append(f"nodos seleccionados incorrectos o incompletos: dijo {letras}, "
                             f"Python {resultado['nodos_extraidos']}")
    return problemas


# Consultas de la prueba de consistencia: (consulta, cambios de peso opcionales (a, b, peso)).
CONSULTAS_PRUEBA = [
    ("¿Cuál es la ruta de menor costo entre P y V?", None),
    ("¿Cuál es la ruta de menor costo entre V y P?", None),
    ("¿Cuál es la ruta de menor costo de A a F?", None),
    ("¿Cuál es la ruta de menor costo entre B y C?", None),
    ("¿Cuál es la ruta de menor costo entre C y E?", None),
    ("¿Cuál es la ruta de menor costo entre P y D?", None),
    ("¿Cuál es la ruta de menor costo entre A y V?", None),
    ("¿Cuál es la ruta de menor costo entre P y V?", ("D", "F", 400)),
    ("¿Cuál es la ruta de menor costo entre B y F?", ("D", "F", 400)),
    ("¿Cuál es la ruta de menor costo entre P y V?", ("E", "V", 100)),
    ("¿Cuál es la ruta de menor costo entre A y E?", ("A", "D", 100)),
    ("¿Cuál es la ruta de menor costo entre Príncipe y Villa Campestre?", ("B", "D", 900)),
]


# Descripción de la función: ejecuta la prueba de consistencia, imprime resumen y guarda el CSV.
# Parámetros: ninguno (la versión del prompt sale de VERSION_PROMPT).
# Resultado esperado: imprime precisión del enunciado y precisión estricta, y guarda
#   consistencia_agente_<versión>.csv con una fila por consulta.
# Ejemplo: prueba_consistencia() -> Precisión (ruta y costo): 12/12 = 100.0 %
def prueba_consistencia():
    archivo_csv = f"consistencia_agente_{ETIQUETA}.csv"
    filas = []
    for numero, (consulta, cambio) in enumerate(CONSULTAS_PRUEBA, start=1):
        grafo = con_peso(GRAFO, *cambio) if cambio else GRAFO
        salida = atender_consulta(consulta, grafo)
        r = salida["resultado"]
        # La precisión se mide sobre el texto ORIGINAL del modelo, no sobre el respaldo de Python
        ok_enunciado = validar_respuesta(salida["respuesta_modelo"], r["ruta"], r["costo"])
        problemas = validar_estricta(salida["respuesta_modelo"], r)
        filas.append({
            "consulta": numero,
            "origen": salida["origen"],
            "destino": salida["destino"],
            "cambio_de_peso": f"{cambio[0]}-{cambio[1]}={cambio[2]}" if cambio else "ninguno",
            "ruta_python": " -> ".join(r["ruta"]),
            "costo_python": r["costo"],
            "nodos_seleccionados_python": ", ".join(r["nodos_extraidos"]),
            "respuesta_agente": salida["respuesta_modelo"].replace("\n", " "),
            "validacion": "correcto" if ok_enunciado else "incorrecto",
            "validacion_estricta": "correcto" if not problemas else "incorrecto",
            "observaciones_estricta": " | ".join(problemas),
            "respaldo_activado": "si" if salida["respaldo"] else "no",
            "respuesta_final": salida["respuesta"].replace("\n", " "),
            "ms_algoritmo": round(salida["ms_algoritmo"], 4),
            "ms_total_agente": round(salida["ms_total"], 1),
        })
        f = filas[-1]
        print(f"{numero:>2}. {f['origen']}->{f['destino']} {f['cambio_de_peso']:<10} "
              f"{f['ruta_python']:<22} {f['costo_python']:>5}  enunciado: {f['validacion']:<10} "
              f"estricta: {f['validacion_estricta']}")
        for problema in problemas:
            print("      -", problema)
    with open(archivo_csv, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)
    imprimir_resumen(filas, ETIQUETA)
    if GUARDIA:
        usados = sum(f["respaldo_activado"] == "si" for f in filas)
        print(f"Respaldo de Python activado en {usados}/{len(filas)} consultas "
              "(con el respaldo, el texto final coincide con Python por construcción)")
    print(f"Tabla guardada en {archivo_csv}")


# Descripción de la función: imprime las precisiones y los tiempos de una lista de filas de resultados.
# Parámetros: filas (lista de dicts con validacion, validacion_estricta y ms_total_agente), etiqueta (texto).
# Resultado esperado: imprime precisión del enunciado, precisión estricta y mediana/promedio de tiempos.
def imprimir_resumen(filas, etiqueta):
    total = len(filas)
    b = sum(f["validacion"] == "correcto" for f in filas)
    e = sum(f["validacion_estricta"] == "correcto" for f in filas)
    tiempos = [float(f["ms_total_agente"]) for f in filas]
    print(f"\nPrompt {etiqueta}")
    print(f"Precisión (ruta y costo, criterio del enunciado): {b}/{total} = {b / total * 100:.1f} %")
    print(f"Precisión estricta (sin datos inventados): {e}/{total} = {e / total * 100:.1f} %")
    print(f"Tiempo total del agente: mediana {statistics.median(tiempos):.1f} ms, "
          f"promedio {statistics.mean(tiempos):.1f} ms")


# Descripción de la función: vuelve a validar un CSV ya generado SIN volver a llamar al modelo.
# Parámetros: archivo_csv (CSV de una prueba de consistencia anterior).
# Resultado esperado: guarda <archivo>_revalidado.csv con las columnas de validación recalculadas
#   (conserva respuestas y tiempos originales) e imprime el resumen.
# Ejemplo: revalidar("consistencia_agente_v2.csv")
def revalidar(archivo_csv):
    with open(archivo_csv, encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    for fila in filas:
        grafo = GRAFO
        cambio = re.fullmatch(r"([A-Z])-([A-Z])=(\d+)", fila["cambio_de_peso"])
        if cambio:
            grafo = con_peso(GRAFO, cambio.group(1), cambio.group(2), int(cambio.group(3)))
        r = dijkstra(grafo, fila["origen"], fila["destino"])
        problemas = validar_estricta(fila["respuesta_agente"], r)
        ok = validar_respuesta(fila["respuesta_agente"], r["ruta"], r["costo"])
        fila["validacion"] = "correcto" if ok else "incorrecto"
        fila["validacion_estricta"] = "correcto" if not problemas else "incorrecto"
        fila["observaciones_estricta"] = " | ".join(problemas)
    salida = archivo_csv.replace(".csv", "_revalidado.csv")
    with open(salida, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)
    for fila in filas:
        print(f"{fila['consulta']:>2}. {fila['origen']}->{fila['destino']} {fila['cambio_de_peso']:<10} "
              f"enunciado: {fila['validacion']:<10} estricta: {fila['validacion_estricta']}")
    imprimir_resumen(filas, archivo_csv)
    print(f"Tabla guardada en {salida}")


AYUDA = """Comandos:
  <pregunta>          ej: ¿Cuál es la ruta de menor costo entre P y V?
  peso X Y N          cambia el peso de la arista X-Y a N (ej: peso D F 400)
  restaurar           vuelve al grafo original
  codigo              el agente analiza dijkstra_taller5.py
  prueba              prueba de consistencia (12 consultas) y guarda el CSV
  ayuda / salir"""


# Descripción de la función: bucle de consola del agente.
# Parámetros: ninguno. Resultado esperado: atiende consultas hasta que el usuario escriba "salir".
def main():
    if "--revalidar" in sys.argv:
        revalidar(sys.argv[sys.argv.index("--revalidar") + 1])
        return
    if "--prueba" in sys.argv:
        prueba_consistencia()
        return
    grafo = GRAFO
    print(f"Agente local de rutas (Dijkstra + Ollama), prompt {VERSION_PROMPT}, "
          f"respaldo de Python {'activo' if GUARDIA else 'desactivado'}. "
          "Escribe 'ayuda' para ver los comandos.")
    while True:
        entrada = input("\n> ").strip()
        if not entrada:
            continue
        orden = entrada.lower().split()
        if orden[0] == "salir":
            break
        elif orden[0] == "ayuda":
            print(AYUDA)
        elif orden[0] == "restaurar":
            grafo = GRAFO
            print("Grafo original restaurado.")
        elif orden[0] == "peso" and len(orden) == 4:
            try:
                nuevo = float(orden[3])
                if nuevo < 0:
                    raise ValueError("Dijkstra no admite pesos negativos")
                nuevo = int(nuevo) if nuevo.is_integer() else nuevo  # 400.0 -> 400 (el costo sigue entero)
                grafo = con_peso(grafo, orden[1].upper(), orden[2].upper(), nuevo)
                print(f"Arista {orden[1].upper()}-{orden[2].upper()} = {orden[3]}")
            except ValueError as error:
                print("Error:", error)
        elif orden[0] == "codigo":
            print(analizar_codigo())
        elif orden[0] == "prueba":
            prueba_consistencia()
        else:
            salida = atender_consulta(entrada, grafo)
            print(salida["respuesta"])
            if salida["respaldo"]:
                print("[Problemas detectados en el texto del modelo: " + "; ".join(salida["problemas"]) + "]")
            if salida["resultado"]:
                print(f"\n[Python: {' -> '.join(salida['resultado']['ruta'])}, "
                      f"costo {salida['resultado']['costo']}]")
                print(f"[Tiempo Dijkstra: {salida['ms_algoritmo']:.4f} ms | "
                      f"Tiempo total del agente: {salida['ms_total']:.0f} ms]")


if __name__ == "__main__":
    main()
