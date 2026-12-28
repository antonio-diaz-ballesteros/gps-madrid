"""
callejero.py

Matemática Discreta - IMAT
ICAI, Universidad Pontificia Comillas

Grupo: GP04A
Integrantes:
    - Antonio Díaz Ballesteros
    - Jose Antonio Aquerreta Malumbres

Descripción:
Librería con herramientas y clases auxiliares necesarias para la representación de un callejero en un grafo.
Carga y limpieza del callejero, búsqueda de direcciones, sugerencias aproximadas con difflib, carga y procesado del grafo
"""

import osmnx as ox
import networkx as nx
import pandas as pd
import re
import matplotlib.pyplot as plt
import unicodedata
import os
import difflib

from typing import Tuple


mapeo_columnas={
    "Clase de la via": "VIA_CLASE",
    "Partícula de la vía": "VIA_PAR",
    "Nombre de la vía": "VIA_NOMBRE",
    "Literal de numeracion": "NUMERO",
    "Latitud en S R  ETRS89 WGS84": "LATITUD",
    "Longitud en S R  ETRS89 WGS84": "LONGITUD"
}
# grados, minutos, segundos (decimales) y orientación
# admitimos carácter como símbolo de grados para no depender de la codificación º
patron_coord = re.compile(r"(\d+)\D(\d+)'([\d\.]+)'' ?(\w)")
# número de calle: "23", "23 B", "23-B" o "km 12,5"
patron_consulta = re.compile(r"^(?P<via>.+?)\s*,?\s*(?P<num>KM\.?\s*\d+(?:[.,]\d+)?|\d+\s*-?\s*[A-Z]?)\s*$")

#particulas que pueden aparecer entre la clase de via y en nombre de la via (las ordenamos de más a menos larga para que DE LA se pruebe antes de DE y DE no se adelante...)
PARTICULAS = ["DE LA", "DE LOS", "DE LAS", "A LA", "DEL", "DE", "AL"]

PLACE_NAME = "Madrid, Spain"

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
STREET_FILE_NAME = os.path.join(BASE_DIR, "direcciones.csv")
MAP_FILE_NAME = os.path.join(BASE_DIR, "madrid.graphml")


MAX_SPEEDS={'living_street': '20',
 'residential': '30',
 'primary_link': '40',
 'unclassified': '40',
 'secondary_link': '40',
 'trunk_link': '40',
 'secondary': '50',
 'tertiary': '50',
 'primary': '50',
 'trunk': '50',
 'tertiary_link':'50',
 'busway': '50',
 'motorway_link': '70',
 'motorway': '100'}


class ServiceNotAvailableError(Exception):
    "Excepción que indica que la navegación no está disponible en este momento"
    pass


class AdressNotFoundError(Exception):
    "Excepción que indica que una dirección buscada no existe en la base de datos"
    pass


############## Parte 2 ##############

def carga_callejero() -> pd.DataFrame:
    """ Función que carga el callejero de Madrid, lo procesa y devuelve un DataFrame con los datos procesados
    
    Args: None
    Returns:
        DataFrame: dataframe con los datos del callejero procesados.
    Raises:
        FileNotFoundError si el fichero csv con las direcciones no existe
    """
    try:
        #importamos los datos con separador ; y que permita un encoding latino para las tildes etc
        df = pd.read_csv(STREET_FILE_NAME, sep=';', encoding='latin-1')

        #nos quedamos con las columnas que nos interesan. El fichero puede venir con los nombres del enunciado
        #(VIA_CLASE...) o con los de la descarga actual de datos.madrid.es: aceptamos ambos
        if "VIA_CLASE" not in df.columns:
            df = df[list(mapeo_columnas)].rename(columns=mapeo_columnas)
        df = df[["VIA_CLASE", "VIA_PAR", "VIA_NOMBRE", "NUMERO", "LATITUD", "LONGITUD"]].drop_duplicates()

        #limpiamos espacios sobrantes en blanco etc
        for columna in ['VIA_CLASE', 'VIA_PAR', 'VIA_NOMBRE', 'NUMERO']:
            df[columna] = df[columna].fillna("").astype(str).str.strip().str.upper()

        #actualizamos las columnas de LATITUD y LONGITUD para que contengan los grados decimales en lugar de la escritura con grados etc
        df["LATITUD"] = crear_grados_decimales(df["LATITUD"])
        df["LONGITUD"] = crear_grados_decimales(df["LONGITUD"])
        df = df.dropna(subset=["LATITUD", "LONGITUD"]).reset_index(drop=True)

        #y finalmente 
        df["CLAVE_NOMBRE"] = df["VIA_NOMBRE"].map(normalizar_texto)
        df["NUM_NORM"] = df["NUMERO"].map(normalizar_literal_numero)
        return df

    except FileNotFoundError:
        print(f'El fichero {STREET_FILE_NAME} no existe.')
        raise

# algunas funciones auxiliares 

def crear_grados_decimales(serie: pd.Series) -> pd.Series:
    """ Convierte cadenas de latitudes y longitudes en grados, minutos segundos en grados decimales con signo
    (S y W/O negativos, N y E positivos). 
    Ejemplo: "3º42’24.69”W" se convierte en -3.7068583 """

    #con el patrón de regex extraemos las diferentes partes de la cadena (grados, minutos, segundos y orientacion)
    partes = serie.str.strip().str.extract(patron_coord)

    #calculamos los grados correspondientes 
    grados_nuevo = pd.to_numeric(partes[0]) + pd.to_numeric(partes[1]) / 60 + pd.to_numeric(partes[2]) / 3600

    #y ponemos en negativo si y solo si la orientacion es sur u oeste: devolvemos el valor o el valor en negativo donde toque
    negativo = partes[3].str.upper().isin(["S", "W", "O"])

    return grados_nuevo.where(~negativo, -grados_nuevo)

def normalizar_texto(texto: str) -> str:
    """pasamos a mayúsculas, quitamos tildes (conservando la Ñ) y quitamos espacios para dejar el texto limpio. """
    texto = str(texto).upper().replace("Ñ", "\x00")     #mayusuclas y normalizar la ñ
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = texto.replace("\x00", "Ñ")
    return re.sub(r"\s+", " ", texto).strip()


def normalizar_literal_numero(literal: str) -> str:
    """ 'NUM000019 F' -> '19F'. Otros literales como 'KM.000500EN' se dejan tal cual. """
    literal = str(literal).strip().upper()
    m = re.match(r"^NUM0*(\d+)\s*([A-Z]*)$", literal)
    if m:       #si el literal sigue la estructurs de numero + 0000+ numero + letras, lo devolvemos simplifaco si no lo dejamos igual
        return m.group(1) + m.group(2)
    return literal

def numero_normalizado_consulta(num: str) -> str:
    """ se convierten numeros de la consulta de tipo '023 b' en '23B'; 'km 12' para que podamos encontrarlos en el df"""
    
    num = normalizar_texto(num)
    m = re.match(r"^KM\.?\s*(\d+)(?:[.,](\d+))?$", num)
    if m:
        metros = int(m.group(1)) * 1000 + int((m.group(2) or "0").ljust(3, "0")[:3])
        return f"KM.{metros:06d}"
    
    num = re.sub(r"[\s\-]", "", num)
    m = re.match(r"^0*(\d+)([A-Z]*)$", num)
    if m:
        return m.group(1) + m.group(2)
    else:
        return num






def busca_direccion(direccion:str, callejero:pd.DataFrame) -> Tuple[float,float]:
    """ Función que busca una dirección, dada en el formato
        calle, numero
    en el DataFrame callejero de Madrid y devuelve el par (latitud, longitud) en grados de la
    ubicación geográfica de dicha dirección
    
    Args:
        direccion (str): Nombre completo de la calle con número, en formato "Calle, num"
        callejero (DataFrame): DataFrame con la información de las calles
    Returns:
        Tuple[float,float]: Par de float (latitud,longitud) de la dirección buscada, expresados en grados
    Raises:
        AdressNotFoundError: Si la dirección no existe en la base de datos
    Example:
        busca_direccion("Calle de Alberto Aguilera, 23", data)=(40.42998055555555,-3.7112583333333333)
        busca_direccion("Calle de Alberto Aguilera, 25", data)=(40.43013055555555,-3.7126916666666667)
    """
    #en primer lugar utilizamos el patron para separar la direccion del numero (a la primera parte la llamaremos via_completa_sin_num y a la segunda, num )
    m = patron_consulta.match(normalizar_texto(direccion))
    if m is None:       #si no hay coincidencia entre la direccion introducida y el patron de direcciones lanzamos Adress not found
        raise AdressNotFoundError(
            f"No se reconoce el formato de '{direccion}'. Usa el formato de 'Calle de Alberto Aguilera, 1'.")
    
    #capturamos la via_completa_sin_num pedida y el numeor pedido en la direccion
    via_completa_sin_num, num = m.group("via"), numero_normalizado_consulta(m.group("num"))

    #una misma via_completa_sin_num puede tener varios 'nombres' según si el usuario escribió clase de la via / partícula de la via o no alguna de ellas
    clases = set(callejero["VIA_CLASE"].unique())
    candidatos = {via_completa_sin_num}
    clase = None
    #tomamos el primer elemento de la via_completa_sin_num (que sería la clase de la vía, en caso de que se haya especificado), y vemos si coincide con alguna clase de via (calle, avenida, autopista etc)
    palabras = via_completa_sin_num.split(" ", 1)
    if palabras[0] in clases:       #si SÍ que coincide, nos guardamos ya la clase de via ... y quedará por ver si hay particula
        clase = palabras[0]

        if len(palabras) > 1:
            resto = palabras[1]  
        else:
            resto = ""

        candidatos.add(resto)   
        for particula in PARTICULAS:        #ahora vamos probando con todas las particulas que hay y vemos si el resto de la via pedida contiene alguno de esas particulas
            if resto.startswith(particula + " "):       #si Sí que contiene alguna de las particulas, hacemos break y nos quedamos con la particula que ha coindido guardada. El resto de la direccion que aun contiene el nombre de la calle en cuestion se guarda
                candidatos.add(resto[len(particula) + 1:])
                break

    #llegados a este punto: hemos identificado si la direccion introducida por el usuario contiene una CLASE de via (con su repesctiva PARTICULA) o no
    #y en candidados hemos dejado tanto la via_completa_sin_num, como dicha via_completa_sin_num a la que le quitamos la clase, como via_completa_sin_num a la que le quitamos la clase y la particula
    #por lo tanto queda identificar el nombre la calle, que es lo ultimo 
    
    #aqui creamos la mascara que utilizamos para filtrar el df y obtener las filas que correspondan con la direccion pedida
    #inicialemnte, creamos una mascara que simplemente verifique si los candidados a nombre de la calle estan en la columna de CLAVE_NOMBRE
    mascara = callejero["CLAVE_NOMBRE"].isin(candidatos)

    if clase is not None:       #pero si el usuario ha especificado una clase de calle, la añadimos a la mascara a no ser que al añadirla a la mascara deje de haber ninguna coincidencia (por ejemplo si el usuario dice Avenida de xxx y era una Calle de xxx nos quitamos este error que viene de que el usuario confunca una clased e classe con otra...)
        con_clase = mascara & (callejero["VIA_CLASE"] == clase)

        if con_clase.any():
            mascara = con_clase 

    #así filtramos el callejero y nos quedamos unoicamente con aquellas filas del df que verifiquen la mascara que le hemos pasado 
    calles = callejero[mascara]

    if calles.empty:        #si no coincide ninguna calle con lo que ha introducido el usuario se lanza excepción
        raise AdressNotFoundError(f"La vía '{via_completa_sin_num}' no existe en el callejero.")

    vias = calles[["VIA_CLASE", "CLAVE_NOMBRE"]].drop_duplicates()      #nos fijamos, de quellas calles que hayan coincidido con lo que introdujo el usuario en las columnas de CLASE y NOMBRE unicamente
    if len(vias) > 1:       #en el caso de que haya más de una calle que coincida con lo que ha introducido el usuario (porque ha puesto mañ la clase), se lo hacemos saber
        opciones = ", ".join(f"{cl} {nom}" for cl, nom in vias.itertuples(index=False))
        raise AdressNotFoundError(
            f"Dirección ambigua ('{via_completa_sin_num}'): especifica la clase de vía ({opciones}).")

    #y como ultimo paso, de entre las calles que se han seleccionado antes por nombre (y clase y particula si toca), cogemos la que corresponda al numero elegido
    fila = calles[calles["NUM_NORM"] == num]
    if fila.empty:  #si no existe el numero en la calle avisamos
        raise AdressNotFoundError(f"El número '{m.group('num')}' no existe en '{via_completa_sin_num}'.")

    #y si sí que existe hemos terminaod de localizar la direccion exacta pedida en el df, podemos devolver la longitud y latitud de dicha direccion
    fila = fila.iloc[0]
    return (float(fila["LATITUD"]), float(fila["LONGITUD"]))


def sugerencias_direccion(direccion: str, callejero: pd.DataFrame, maximo: int = 3) -> list:
    """ Esta funcion corresponde al opcional
    Permite una búsqueda aproximada: cuando una dirección no se encuentra, busca vías con un nombre parecido
    (usando la librería difflib) y devuelve hasta 'maximo' direcciones sugeridas con el formato "CLASE NOMBRE, numero".

    Args:
        direccion (str): dirección que el usuario escribió, en formato "Calle, num"
        callejero (DataFrame): DataFrame con la información de las calles
        maximo (int): número máximo de sugerencias
    Returns:
        list: lista de direcciones sugeridas (vacía si no hay ninguna parecida)
    """
    m = patron_consulta.match(normalizar_texto(direccion))
    if m is None:       #si ni siquiera tiene formato de dirección no podemos sugerir nada
        return []
    
    # si sí que tiene formato de direccion:
    via = m.group("via")
    numero = m.group("num")

    #quitamos la clase de la vía y la partícula (igual que en la funcion de busca_direccion), si las hay (igual que en busca_direccion), para comparar solo el nombre
    clases = set(callejero["VIA_CLASE"].unique())
    palabras = via.split(" ", 1)
    if palabras[0] in clases and len(palabras) > 1:     #primero extraemos la clase de via (si hay)
        via = palabras[1]
        for particula in PARTICULAS:                    #y extraemos la particula (si hay)
            if via.startswith(particula + " "):
                via = via[len(particula) + 1:]
                break

    #UTILIZAMOS EL COMANDO get_close_matches : devuelve los nombres más parecidos (cutoff = regula el parecido mínimo 'umbral de similitud minima', entre 0 y 1) : Un valor de 0.6 significa que solo aceptará como "coincidencia" aquellas palabras que tengan al menos un 60% de parecido con el texto que buscas. Las opciones que estén por debajo de ese porcentaje se descartan automáticamente.
    nombres = callejero["CLAVE_NOMBRE"].unique()
    if via in nombres:      # la vía existe: el problema es el número, no el nombre
        return []
    parecidos = difflib.get_close_matches(via, nombres, n=maximo, cutoff=0.6)

    sugerencias = []
    for nombre in parecidos:
        clase = callejero[callejero["CLAVE_NOMBRE"] == nombre]["VIA_CLASE"].iloc[0]
        sugerencias.append(f"{clase} {nombre}, {numero}")
    return sugerencias



############## Parte 3 ##############
#Ver fichero de prácticas en clase 

############## Parte 4 ##############


def carga_grafo() -> nx.MultiDiGraph:
    """ Función que recupera el quiver de calles de Madrid de OpenStreetMap.
    Si existe el fichero MAP_FILE_NAME lo lee; si no, descarga el grafo y lo guarda.
    Args: None
    Returns:
        nx.MultiDiGraph: Quiver de las calles de Madrid.
    Raises:
        ServiceNotAvailableError: Si no es posible recuperar el grafo de OpenStreetMap.
    """
    try:
        if os.path.exists(MAP_FILE_NAME):       #si ya tengo guardado el grapo, no lo vuelvo a descargar de internet sino que lo cargo desde el disco duro
            return ox.load_graphml(MAP_FILE_NAME)

        #pero si no existe el grafo en el ordenador, nos lo descargamos
        grafo = ox.graph_from_place(PLACE_NAME, network_type="drive")
        ox.save_graphml(grafo, MAP_FILE_NAME)
        return grafo
    except Exception as error:
        raise ServiceNotAvailableError(
            f"No se pudo obtener el grafo de calles: {error}") from error




def procesa_grafo(multidigrafo:nx.MultiDiGraph) -> nx.DiGraph:
    """ Función que convierte el multidigrafo en digrafo, elimina bucles y añade la velocidad máxima a cada arista
    Args:
        multidigrafo: multidigrafo de las calles de Madrid obtenido de OpenStreetMap.
    Returns:
        nx.DiGraph: Grafo dirigido y sin bucles asociado al multidigrafo dado.
    Raises: None
    """
    #convertimos el multigrafo en digrafo (quitando aristas que van de un mismo nodo a otro todas)
    grafo = ox.convert.to_digraph(multidigrafo, weight="length")

    #y quitamos los bucles
    grafo.remove_edges_from(list(nx.selfloop_edges(grafo)))

    #añado el dato de velocidad a cada arista del grafo
    for u, v, datos in grafo.edges(data=True):
        datos["velocidad"] = velocidad_maxima(datos)
    return grafo


def velocidad_maxima(datos: dict):
    """Devuelve la velocidad máxima (km/h) de una arista."""
    velocidad = datos.get("maxspeed")
    if velocidad is not None:       #si sí se indica una velocidad máxima en la via,
        numero = ""
        for c in str(velocidad):      # nos quedamos con el primer número que aparezca
            if c.isdigit():
                numero += c
            elif numero != "":
                break
        if numero != "" and int(numero) > 0:
            return int(numero)

    #pero si la velocidad no está indicada en esa arista, nos fijamos en el tipo de via para tomar la velocidad maxima asociada a ese tipo de via
    tipo = datos.get("highway")
    if tipo is None:    #si no se indica el tipo de via, ponemos de manera genérica 50 km/h
        return 50
    #y si sí se indica el tipo de via, la devolvemos (bien formateada)
    tipo = str(tipo).strip("[]").split(",")[0].strip("' \"")   # si viene en forma de 'lista', se devuelve el primero
    return int(MAX_SPEEDS.get(tipo, 50))

def mostrar_datos_nodes_edges(grafo):
    # mostramos los primeros y ultimos 5 nodos y sus atributos ('x', 'y', etc.)
    print("--- DATOS CONTENIDOS POR LOS NODOS ---")
    for node_id, data in list(grafo.nodes(data=True))[:5]:
        print(f"Nodo {node_id}: {data}")

    for node_id, data in list(grafo.nodes(data=True))[-5:]:
            print(f"Nodo {node_id}: {data}")

    # mostramos las primeras y 5 aristas y sus atributos (longitud, nombre de calle, velocidad, etc.)
    print("\n--- DATOS CONTENIDOS POR LAS ARISTAS ---")
    for u, v, data in list(grafo.edges(data=True))[:5]:
        print(f"Desde {u} hasta {v}: {data}")

    for u, v, data in list(grafo.edges(data=True))[-5:]:
            print(f"Desde {u} hasta {v}: {data}")

def representar_grafo_nx(grafo):
    #representa graficamente el grafo
    posiciones = {}
    for nodo, datos in grafo.nodes(data=True):
        posiciones[nodo] = (datos["x"], datos["y"])
    nx.draw_networkx_edges(grafo, posiciones, arrows=False, width=0.15, node_size=0)
    plt.axis("equal")
    plt.show()

