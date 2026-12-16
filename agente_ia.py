# Integrante1: Andres Rios – 2559770
# Integrante2: Santiago Restrepo – 2559949
# Integrante3: Jhon Velez – 2559887

# Docente: Luis Germán Toro Pareja
# Número de grupo: 51
# Laboratorio 5
#
# Agente local que utiliza Ollama para explicar los resultados de Dijkstra.
# Los cálculos de las rutas se realizan en Python.
# Se necesita tener Ollama ejecutándose y dijkstra_taller5.py en esta carpeta.
# Uso:  python agente_ia.py                    (consola interactiva, prompt v2 + respaldo de Python = v3)
#       python agente_ia.py --prueba           (consistencia v3 -> consistencia_agente_v3.csv)
#       python agente_ia.py --prueba --sin-guardia (consistencia v2, sin respaldo -> consistencia_agente_v2.csv)
#       python agente_ia.py --prueba --v1      (consistencia con prompt v1 -> consistencia_agente_v1.csv)
#       python agente_ia.py --revalidar archivo.csv   (recalcula la validación de un CSV sin llamar al modelo)

import contextlib
import csv
import io
import json
import math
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

# En la v1 el modelo recibe los datos de Dijkstra y genera la explicación.
# En la v2 Python prepara las frases y el modelo se encarga de redactarlas.
VERSION_PROMPT = "v1" if "--v1" in sys.argv else "v2"
# La v3 agrega una comprobación: si la respuesta del modelo contiene errores,
# se muestra la información preparada directamente por Python.
# La precisión se sigue calculando sobre la respuesta original del modelo.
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

# Envía la consulta a Ollama y devuelve la respuesta del modelo.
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

# Identifica los dos nodos mencionados en la consulta del usuario.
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


# Crea una copia del grafo con el nuevo peso de la arista indicada.
def con_peso(grafo, a, b, nuevo_peso):
    if not any(v == b for v, _ in grafo.get(a, [])):
        raise ValueError(f"La arista {a}-{b} no existe")
    return {
        n: [(v, nuevo_peso if {n, v} == {a, b} else w) for v, w in vecinos]
        for n, vecinos in grafo.items()
    }

# Prepara los resultados de Dijkstra para que el modelo los explique en la v1.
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

# Organiza los resultados de Dijkstra en frases que el modelo puede redactar.
def formatear_resultados_v2(resultado, origen, destino):
    if not resultado["existe_ruta"]:
        return f"No existe ruta entre {origen} y {destino}."
    return (
        f"La ruta de menor costo entre {origen} y {destino} es: {' -> '.join(resultado['ruta'])}.\n"
        f"El costo total es {resultado['costo']} metros simulados.\n"
        f"Los nodos seleccionados por Dijkstra, en orden, fueron: "
        f"{', '.join(resultado['nodos_extraidos'])}."
    )

# Último resultado de Dijkstra, para responder preguntas sin nodos ("¿cuál es el costo total?").
ULTIMO = None

# Descripción: detecta consultas sobre el efecto de cambiar el peso de una arista (ej: "arista D-F").
# Parámetros: consulta (texto del usuario), grafo (dict de adyacencia).
# Resultado esperado: (a, b, nuevo_peso o None, resto_del_texto) o None si no es ese tipo de consulta.
def detectar_cambio_de_arista(consulta, grafo):
    patron = re.search(r"arista\s+([A-Za-z])\s*[-\u2013\u2014]\s*([A-Za-z])", consulta, re.IGNORECASE)
    if not patron:
        return None
    a, b = patron.group(1).upper(), patron.group(2).upper()
    if a not in grafo or not any(v == b for v, _ in grafo[a]):
        return None
    resto = consulta[patron.end():]
    numero = re.search(r"(\d+(?:[.,]\d+)?)", resto)
    nuevo = None
    if numero:
        valor = float(numero.group(1).replace(",", "."))
        nuevo = int(valor) if valor.is_integer() else valor
    return a, b, nuevo, consulta[:patron.start()] + " " + resto

# Descripción: explica con datos de Python qué pasa si cambia el peso de la arista a-b.
# Parámetros: grafo, a, b (extremos de la arista), nuevo (peso nuevo o None), origen y destino de la ruta.
# Resultado esperado: (texto, resultado de Dijkstra que se muestra). Todo lo calcula Dijkstra, no el modelo.
def explicar_cambio_de_arista(grafo, a, b, nuevo, origen, destino):
    actual = dijkstra(grafo, origen, destino)
    peso = next(w for v, w in grafo[a] if v == b)
    if nuevo is not None:
        cambiado = dijkstra(con_peso(grafo, a, b, nuevo), origen, destino)
        if not cambiado["existe_ruta"]:
            return f"No existe ruta entre {origen} y {destino}.", cambiado
        igual = cambiado["ruta"] == actual["ruta"]
        texto = (f"La arista {a}-{b} pasa de {peso} a {nuevo}. Antes la ruta de menor costo {origen}->{destino} era "
                 f"{' -> '.join(actual['ruta'])} con costo {actual['costo']}. Ahora es "
                 f"{' -> '.join(cambiado['ruta'])} con costo {cambiado['costo']}"
                 f"{' (la ruta no cambia)' if igual else ''}.")
        return texto, cambiado
    pares = list(zip(actual["ruta"], actual["ruta"][1:]))
    usa = (a, b) in pares or (b, a) in pares
    texto = (f"La arista {a}-{b} pesa {peso}. La ruta de menor costo {origen}->{destino} es "
             f"{' -> '.join(actual['ruta'])} con costo {actual['costo']}")
    if not usa:
        return texto + f" y no usa esa arista, así que aumentar su peso no cambia la ruta.", actual
    alterna = dijkstra(con_peso(grafo, a, b, 10 ** 9), origen, destino)
    if not alterna["existe_ruta"] or alterna["costo"] >= 10 ** 9:
        return texto + " y usa esa arista; no hay ruta alterna, así que aumentar su peso solo sube el costo.", actual
    umbral = peso + (alterna["costo"] - actual["costo"])
    texto += (f" y usa esa arista. Si aumenta por encima de {umbral}, la mejor ruta pasa a ser "
              f"{' -> '.join(alterna['ruta'])} con costo {alterna['costo']}. "
              f"Hasta {umbral} se mantiene la ruta actual.")
    return texto, actual

# Descripción: responde preguntas sin nodos (costo, nodos seleccionados, relajaciones, ruta) con el último resultado.
# Parámetros: consulta (texto), grafo. Si no hay resultado previo usa P -> V.
# Resultado esperado: dict de respuesta igual al de atender_consulta, o None si la pregunta no es de ese tipo.
def responder_con_ultimo(consulta, grafo, inicio_total):
    global ULTIMO
    t = consulta.lower()
    # Las preguntas conceptuales ("¿por qué BFS no garantiza el menor costo?") van al modelo
    conceptuales = ("por qué", "por que", "porque", "diferencia", "bfs", "dfs", "kruskal",
                    "prim", "fleury", "flujo", "negativ")
    if any(palabra in t for palabra in conceptuales):
        return None
    if "costo" in t or "cuesta" in t:
        campo = "costo"
    elif "nodos" in t or "seleccion" in t or "extra" in t:
        campo = "nodos"
    elif "relaj" in t:
        campo = "relajaciones"
    elif "ruta" in t or "camino" in t:
        campo = "ruta"
    else:
        return None
    if ULTIMO is None:
        ULTIMO = ("P", "V", dijkstra(grafo, "P", "V"))
    origen, destino, r = ULTIMO
    if not r["existe_ruta"]:
        texto = f"No existe ruta entre {origen} y {destino}."
    elif campo == "costo":
        texto = f"El costo total de la ruta {' -> '.join(r['ruta'])} es {r['costo']} metros simulados."
    elif campo == "nodos":
        texto = (f"Dijkstra ({origen} -> {destino}) seleccionó los nodos en este orden: "
                 f"{', '.join(r['nodos_extraidos'])}.")
    elif campo == "relajaciones":
        texto = f"Dijkstra ({origen} -> {destino}) hizo {r['relajaciones']} relajaciones exitosas."
    else:
        texto = (f"La ruta de menor costo entre {origen} y {destino} es {' -> '.join(r['ruta'])} "
                 f"con costo {r['costo']}.")
    total = (time.perf_counter_ns() - inicio_total) / 1e6
    return {"respuesta": texto, "respuesta_modelo": texto, "respaldo": False, "problemas": [],
            "resultado": r, "origen": origen, "destino": destino, "ms_algoritmo": 0.0, "ms_total": total}

# Procesa la consulta, calcula la ruta con Dijkstra y prepara la respuesta del agente.
# Si se detectan errores en el texto del modelo, puede utilizar el respaldo de Python.
def atender_consulta(consulta, grafo):
    global ULTIMO
    inicio_total = time.perf_counter_ns()
    cambio = detectar_cambio_de_arista(consulta, grafo)
    if cambio:  # "¿Qué pasa si aumento el peso de la arista D-F?": no es una consulta de ruta D->F
        a, b, nuevo, resto = cambio
        origen, destino = extraer_nodos(resto, grafo) or ("P", "V")
        inicio = time.perf_counter_ns()
        texto, resultado = explicar_cambio_de_arista(grafo, a, b, nuevo, origen, destino)
        ms_algoritmo = (time.perf_counter_ns() - inicio) / 1e6
        ULTIMO = (origen, destino, resultado)
        return {"respuesta": texto, "respuesta_modelo": texto, "respaldo": False, "problemas": [],
                "resultado": resultado, "origen": origen, "destino": destino, "ms_algoritmo": ms_algoritmo,
                "ms_total": (time.perf_counter_ns() - inicio_total) / 1e6}
    nodos = extraer_nodos(consulta, grafo)
    if nodos is None:
        respuesta_ultimo = responder_con_ultimo(consulta, grafo, inicio_total)
        if respuesta_ultimo:
            return respuesta_ultimo
        respuesta = consultar_ollama(PROMPT_CONCEPTO, consulta)
        total = (time.perf_counter_ns() - inicio_total) / 1e6
        return {"respuesta": respuesta, "respuesta_modelo": respuesta, "respaldo": False,
                "problemas": [], "resultado": None, "origen": None,
                "destino": None, "ms_algoritmo": 0.0, "ms_total": total}
    origen, destino = nodos
    inicio = time.perf_counter_ns()
    resultado = dijkstra(grafo, origen, destino)
    ms_algoritmo = (time.perf_counter_ns() - inicio) / 1e6
    ULTIMO = (origen, destino, resultado)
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

# Envía el código de Dijkstra y los resultados de sus pruebas al modelo para que los revise.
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

# Comprueba que la ruta y el costo mencionados por el agente coincidan con Python.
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

# Revisa si la respuesta contiene información que no coincide con los resultados de Python.
# También comprueba que no incluya rutas, costos o datos que no correspondan.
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

# Ejecuta las consultas de prueba, compara las respuestas con Python y guarda los resultados.
def prueba_consistencia():
    archivo_csv = f"consistencia_agente_{ETIQUETA}.csv"
    filas = []
    for numero, (consulta, cambio) in enumerate(CONSULTAS_PRUEBA, start=1):
        grafo = con_peso(GRAFO, *cambio) if cambio else GRAFO
        salida = atender_consulta(consulta, grafo)
        r = salida["resultado"]
        # Se evalúa la respuesta original del modelo, antes de aplicar el respaldo.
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

# Muestra los porcentajes de acierto y los tiempos obtenidos en las consultas.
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

# Revisa nuevamente las respuestas guardadas en un CSV sin ejecutar el modelo.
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

# Inicia el agente y permite interactuar con él desde la consola.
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
                if not math.isfinite(nuevo):
                    raise ValueError("El peso debe ser un número finito")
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


