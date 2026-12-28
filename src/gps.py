
"""
gps.py

Matemática Discreta - IMAT
ICAI, Universidad Pontificia Comillas

Grupo: GP04A
Integrantes:
    - Antonio Díaz Ballesteros
    - Jose Antonio Aquerreta Malumbres

Descripción:
Navegador GPS para Madrid. Pide dos direcciones, calcula la ruta más corta,
más rápida o más ecológica con Dijkstra (utilizando grafo_pesado.py), escribe las
instrucciones de navegación y dibuja la ruta sobre el callejero.
"""

import math
import matplotlib.pyplot as plt
import networkx as nx
from callejero import (carga_callejero, busca_direccion, carga_grafo,
                       procesa_grafo, sugerencias_direccion, AdressNotFoundError,
                       ServiceNotAvailableError)
from grafo_pesado import camino_minimo
import sys


INFINITO = float("inf")
COLORES = ["red", "blue", "green"]  # un color por cada ruta dibujada
ANCHO_BANNER = 58

LETRAS_GPS = [
    r"  ____ ____  ____  ",
    r" / ___|  _ \/ ___| ",
    r"| |  _| |_) \___ \ ",
    r"| |_| |  __/ ___) |",
    r" \____|_|   |____/ ",
]
LETRAS_ICAI = [
    r" ___ ____    _    ___ ",
    r"|_ _/ ___|  / \  |_ _|",
    r" | | |     / _ \  | | ",
    r" | | |___ / ___ \ | | ",
    r"|___\____/_/   \_\___|",
]


############## Presentación del proyecto ##############

def muestra_banner():
    """ Imprime el título del programa: GPS ICAI en letras grandes
    entre dos barras, con el nombre de la asignatura y el grupo. """
    barra = "=" * ANCHO_BANNER
    print(barra)
    for gps, icai in zip(LETRAS_GPS, LETRAS_ICAI):
        print((gps + "   " + icai).center(ANCHO_BANNER).rstrip())
    print(barra)
    print("Navegador GPS de Madrid".center(ANCHO_BANNER))
    print("Matemática Discreta - ICAI, Universidad Pontificia Comillas".center(ANCHO_BANNER))
    print("Grupo GP04A".center(ANCHO_BANNER))
    print(barra)
    print()

#FUNCIONES DEL PESO ELEGIDO:
# Cada una recibe el grafo y los dos extremos de una arista (u -> v)
# y devuelve el coste de recorrerla.

def peso_longitud(G, u, v):
    """ Ruta más corta: el peso es la longitud de la arista en metros. """
    return G[u][v]["length"]

def peso_tiempo(G, u, v):
    """ Ruta más rápida: el peso es el tiempo en segundos, yendo a la velocidad máxima de la vía. luego tiempo = distancia / velocidad.
    (la velocidad está en km/h, se divide entre 3.6 para pasarla a m/s) """
    metros = G[u][v]["length"]
    velocidad = G[u][v]["velocidad"]
    return metros / (velocidad / 3.6)


def consumo(d, v):
    """ Consumo en litros de un trayecto de d km a v km/h. Aplicamos el modelo. """
    return d * (0.452 / v + 0.096 - 0.001 * v + 7e-6 * v ** 2)


def peso_consumo(G, u, v):
    """ Ruta más ecológica: el peso es el consumo de carburante en litros, yendo a la velocidad máxima de la vía. """
    km = G[u][v]["length"] / 1000
    velocidad = G[u][v]["velocidad"]
    return consumo(km, velocidad)

#FUNCIONES PARA PEDIR INFORMACION AL USUARIO




def pide_direccion(texto, callejero):
    """ Pide una dirección repetidamente al usuario hasta que exista en el callejero.
    Devuelve (texto, (latitud, longitud)), o None si el usuario no escribe nada (forzará la salida del programa) """
    print()
    sugerencias = []    # sugerencias de la última dirección que falló

    while True:
        entrada = input(texto).strip()
        if entrada == "":   #si no hay entrada, salimos
            return None
        
        # si había sugerencias y el usuario escribe su número, usamos esa dirección
        if entrada.isdigit() and 1 <= int(entrada) <= len(sugerencias):
            entrada = sugerencias[int(entrada) - 1]
            print("   Usando:", entrada)

        try:
            return entrada, busca_direccion(entrada, callejero)
        
        except AdressNotFoundError as error:
            print("  ", error)
            sugerencias = sugerencias_direccion(entrada, callejero)
            if len(sugerencias) > 0:
                print("   ¿Querías decir alguna de estas? (escribe su número o una nueva dirección)")
                for i in range(len(sugerencias)):
                    print(f"     {i + 1}) {sugerencias[i]}")


def pide_modo():
    """ Pide el tipo de ruta, en bucle hasta que sea un modo válido. Devuelve (nombre del modo, función de peso a utilizar). """
    opcion = ""
    while opcion not in ["1", "2", "3"]:
        opcion = input("Tipo de ruta: 1) más corta  2) más rápida  3) más ecológica: ").strip()
    if opcion == "1":
        return "más corta", peso_longitud
    elif opcion == "2":
        return "más rápida", peso_tiempo
    else:
        return "más ecológica", peso_consumo

def pide_representacion():
    """ Pregunta si se dibuja solo la ruta elegida o las tres rutas juntas. Devuelve True si se quieren las tres. """
    opcion = ""
    while opcion not in ["1", "2"]:
        opcion = input("Representar: 1) solo la ruta elegida  2) las tres rutas para compararlas: ").strip()
    return opcion == "2"


def nodo_mas_cercano(G, latitud, longitud):
    """ Devuelve el vértice del grafo más cercano a unas coordenadas.
    Esta función es necesaria para ajustar en el origen y en el destino elegidos el nodo existente más cercano a la dirección dada.
    Recorremos todos los vértices y nos quedamos con el de menor distancia. """
    mejor = None
    mejor_distancia = INFINITO
    factor = math.cos(math.radians(latitud))

    for nodo, datos in G.nodes(data=True):      #vamos recorriendolos nodos y actualizamos cual es el más cercano a las coordenadas dadas
        dy = datos["y"] - latitud           #se calcula la distancia vertical entre el nodo y la latitud dada

        #OJO AQUÍ que para la longitud, inicalmente habíamos hecho siplemente la resta, igual que para la latitud, pero nos enteramos que un grado de longitud mide menos que uno de latitud, así que existe un truco para corregirlo con el coseno
        dx = (datos["x"] - longitud) * factor

        distancia = dx * dx + dy * dy  # calculamos la distancia euclidea (al cuadrado) entre la posicion querida y la del nodo. No hacemos la raíz porque es costoso y no hace falta para comparar unos con otros (la raíz es inyectiva)
        if distancia < mejor_distancia:
            mejor_distancia = distancia
            mejor = nodo
    return mejor


#FUNCIONES DE NAVEGACIÓN POR EL MAPA
#aquí definimos una serie de funciones que al final vamos a combinar todas juntas para generar las instrucciones de navegación al usuario

def nombre_calle(datos):
    """ Devuelve el nombre de la calle de una arista (sus datos). """

    nombre = datos.get("name")

    if nombre is None:
        return "una vía sin nombre"
    
    if isinstance(nombre, list):  # si varias calles comparten el tramo: cogemos la primera de ellas (se podría cambiar para coger la más importante etc)
        nombre = nombre[0]

    elif nombre.startswith("["):  # al leer el graphml la lista viene como texto "['A', 'B']"
        nombre = nombre.strip("[]").split(",")[0].strip("' \"")

    return nombre


def rumbo(G, u, v):
    """ Dirección en grados (0 = norte, 90 = este, 180 = sur, 270 = oeste)
    en la que hay que ir para llegar del vértice u al vértice v. """
    
    dy = G.nodes[v]["y"] - G.nodes[u]["y"]          # desplazamiento norte-sur (latitud): positivo hacia el norte, negativo hacia el sur

    # desplazamiento este-oeste (longitud): positivo hacia el este, negativo hacia el oeste.
    dx = (G.nodes[v]["x"] - G.nodes[u]["x"]) * math.cos(math.radians(G.nodes[u]["y"]))      #aquí hacemos la misma resta, si da positivo nos moveremos haciahacia el Este y si no hacia el oeste, PERO aquí hay que volver a aplicar el truco de normalizar con el coseno (porque los meridianos se estrechan conforme nos acercamos a los polos)
    
    return math.degrees(math.atan2(dx, dy)) % 360       #por trigonometría, el rumbo α se mide desde el norte hacia el este, luego tan(α) = dx / dy ; atan2(dx, dy) calcula ese ángulo; math.degrees lo pasa a grados y % 360 lo deja entre 0 y 360.




def angulo_giro(rumbo_entrada, rumbo_salida):
    """ Ángulo que hay que girar, entre -180 y 180 grados.
    si da positivo => a la derecha, si da negativo => a la izquierda. """
    #utiliza el truco para dar el ángulo menor entre dos rumbos, que esté entre -180 y 180 
    #sin el truco, si vienes del rumbo 350° y sales hacia el rumbo 10°, la diferencia pura sería 10 - 350 = -340°. Sin embargo, físicamente solo has tenido que girar 20° a la derecha
    return (rumbo_salida - rumbo_entrada + 540) % 360 - 180



def describe_giro(angulo):
    """ Convierte un ángulo de giro en texto mas natural para nosotros. """
    if abs(angulo) < 30:
        return "Continúa recto"
    if abs(angulo) > 150:
        return "Haz un cambio de sentido"
    if angulo > 0:
        return "Gira a la derecha"
    return "Gira a la izquierda"


def genera_instrucciones(G, ruta):
    """ Convierte una ruta (lista de vértices) en una lista de instrucciones.
    Y llama a todas las funciones de navegaciñon que acabamos de programar más arriba
    Las aristas seguidas que tienen el mismo nombre de calle se juntan en un solo tramo y así sólo hay instrucción cuando cambia la calle.
      """
    if len(ruta) < 2:
        return ["Origen y destino están en el mismo punto del mapa: ya has llegado."]

    #Lo primero es dividir la ruta en varios tramos que contienen la informacion : [nombre de la calle, metros, posición en la ruta donde empieza]
    tramos = []
    for i in range(len(ruta) - 1):      #vamos a recorrer cada vértice de la ruta
        u = ruta[i]     #vertice 'en el que estamos'
        v = ruta[i + 1]     #siguiente vertice

        nombre = nombre_calle(G[u][v])      #obtenemos el nombre de la calle entre los dos vértices
        metros = G[u][v]["length"]          #y la distancia entre los dos vertices

        if len(tramos) > 0 and tramos[-1][0] == nombre:     #y 'juntamos' el tramo con el anterior si el anterior también era en la misma calle, si no simplemente lo añadimos a la ruta
            tramos[-1][1] = tramos[-1][1] + metros  # como estamos en la misma calle sumamos los metros de los dos tramos
        else:
            tramos.append([nombre, metros, i])      # i nos sirve como indice de la posicion en la ruta completa donde empieza este tramo

    #Y una vez tenemos la ruta dividida en tramos que van por la misma calle, generamos las instrucciones de cada tramo.
    instrucciones = []
    for k in range(len(tramos)):    #vamos recorriendo cada tramo
        nombre = tramos[k][0]       #nombre de la calle por al que trascurre el tramo
        metros = tramos[k][1]       #metros totales del tramo
        i = tramos[k][2]            #indice del tramo

        if k == 0:      #primera instruccio
            instrucciones.append(f"Sal por {nombre} y continúa {metros:.0f} m.")
        else:
            #llegamos a un nodo que es la interseccion entre dos tramos i-1:i y el i:i+1
            #obtenemos el rumbo del tramo que llega y el que sale, calculamos el angulo de giro asociado y nos lo guardamos en las instrucciones
            rumbo_entrada = rumbo(G, ruta[i - 1], ruta[i])
            rumbo_salida = rumbo(G, ruta[i], ruta[i + 1])
            giro = describe_giro(angulo_giro(rumbo_entrada, rumbo_salida))
            instrucciones.append(f"{giro} hacia {nombre} y continúa {metros:.0f} m.")

    #una vez se han terminado los tramos, has acabado
    instrucciones.append("Has llegado a tu destino.")
    return instrucciones


#FUNCIONES DE REPRESENTACIÓN GRÁFICA DE LAS RUTAS Y RESUMEN ESTADISTICO


def muestra_rutas(G, rutas, nombres, texto_origen, texto_destino):
    """ 
    Dibuja el callejero en gris y las rutas elegidas, representando solo la zona cercana a las calles recorridas, para no representar todo madrid. """

    # Calculamos la zona que ocupan las rutas
    xs = []
    ys = []
    for ruta in rutas:       #nos guardamos las coordenadas en x y en y de cada nodo recorrido
        for nodo in ruta:
            xs.append(G.nodes[nodo]["x"])
            ys.append(G.nodes[nodo]["y"])

    margen = 0.1 * max(max(xs) - min(xs), max(ys) - min(ys)) + 0.001            #y calculamos un  margen prudencial para la representacion, alrededor de la ruta que hacemos   
    x_min, x_max = min(xs) - margen, max(xs) + margen
    y_min, y_max = min(ys) - margen, max(ys) + margen

    #seleccionamos los nodos cercanos a la ruta que vamos a hacer, para solo representar esa zona de madrid (así se dibuja mucho más rápido y se ve mejor)
    visibles = []
    posiciones = {}
    for nodo, datos in G.nodes(data=True):      #nos guardamos los nodos que estén en el rango de coordenadas que hemos creado antes, y sus coordenadas en un diccionario para representar mas abajo
        if x_min <= datos["x"] <= x_max and y_min <= datos["y"] <= y_max:
            visibles.append(nodo)
            posiciones[nodo] = (datos["x"], datos["y"])

    H = G.subgraph(visibles)        #y creamos un subgrafo solo con los nodos que queremos representar

    # La zona no es cuadrada: adaptamos la figura a su proporción real
    # (en metros: la longitud se corrige con el coseno de la latitud)
    factor = math.cos(math.radians((y_min + y_max) / 2))
    ancho = (x_max - x_min) * factor
    alto = y_max - y_min
    alto_mapa = min(max(9.6 * alto / ancho, 3), 9)    # pulgadas
    alto_leyenda = 0.25 * (len(rutas) + 2) + 0.3     # una línea por ruta + origen + destino
    alto_fig = alto_mapa + alto_leyenda + 0.6         # 0.6 para el título

    fig, ax = plt.subplots(figsize=(10, alto_fig))
    fig.subplots_adjust(left=0.02, right=0.98, top=1 - 0.6 / alto_fig, bottom=alto_leyenda / alto_fig)

    nx.draw_networkx_edges(H, posiciones, ax=ax, arrows=False, width=0.5, edge_color="lightgray")

    #para cada una de las rutas que nos hayan pedido pintar (puede ser una elegida, o todas
    for k in range(len(rutas)):
        ruta = rutas[k]
        aristas = []
        for i in range(len(ruta) - 1):      #guardo las aristas de cada ruta
            aristas.append((ruta[i], ruta[i + 1]))

        # la primera ruta se pinta más gruesa que las siguientes: si dos rutas coinciden en un tramo se siguen viendo los dos colores
        grosor = 3 + 2 * (len(rutas) - 1 - k)

        #dibujamos la ruta
        nx.draw_networkx_edges(H, posiciones, ax=ax, edgelist=aristas, arrows=False, width=grosor, edge_color=COLORES[k])
        km, minutos, litros = estadisticas_ruta(G, ruta)
        ax.plot([], [], color=COLORES[k], linewidth=3, label=f"Ruta {nombres[k]}: {km:.2f} km, {minutos:.1f} min, {litros:.2f} L")

    #representar origen y destino (son los mismos en todas las rutas)
    origen = rutas[0][0]
    destino = rutas[0][-1]
    ax.scatter(G.nodes[origen]["x"], G.nodes[origen]["y"], c="black", s=120, marker="o", zorder=5, label=f"Origen: {texto_origen}")
    ax.scatter(G.nodes[destino]["x"], G.nodes[destino]["y"], c="black", s=250, marker="*", zorder=5, label=f"Destino: {texto_destino}")

    #representamos poniendo la leyenda bien y sin dejar huecos en blanco
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.0))
    if len(rutas) == 1:
        ax.set_title(f"Ruta {nombres[0]}")
    else:
        ax.set_title("Comparación de rutas")
    
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_aspect(1 / factor, anchor="N")   # proporción real, pegado arriba
    ax.axis("off")
    plt.show()


def estadisticas_ruta(G, ruta):
    """ Devuelve (kilómetros, minutos, litros) de una ruta. """
    metros = 0
    segundos = 0
    litros = 0
    for i in range(len(ruta) - 1):
        metros += peso_longitud(G, ruta[i], ruta[i + 1])
        segundos += peso_tiempo(G, ruta[i], ruta[i + 1])
        litros += peso_consumo(G, ruta[i], ruta[i + 1])
    return metros / 1000, segundos / 60, litros

####

if __name__ == "__main__":
    # PRESENTACION:
    muestra_banner()

    #PREPARACIÓN DEL GRAFO PARA EL GPS
    print(f'Bienvenido a GPS_ICAI:\n')
    
    print("Cargando callejero y grafo, puede tardar un poco...")
    try:
        callejero = carga_callejero()
    except FileNotFoundError:
        print("Navegación no disponible: falta el fichero de direcciones.")
        sys.exit(1)

    try:
        G = procesa_grafo(carga_grafo())    #cargar el grafo y hacer las modificaciones pertientes
        
    except ServiceNotAvailableError as error:
        print(f"Navegación no disponible: {error}")
        sys.exit(1)

    #solo vamos a trabajar con la mayor componente fuertemente conexa, para que siempre exista una ruta posible entre dos vértices dados cuales quiera (en Madrid, va a ser prácticamente toda la ciudad...)
    mayor = max(nx.strongly_connected_components(G), key=len)
    G = G.subgraph(mayor).copy()

    print(f'Callejero de Madrid cargado con éxito')

    #EMPIEZA LA EJECUCIÓN DEL PROGRAMA

    while True:
        #primero pedimos el origen y el destino del trayecto
        origen = pide_direccion("Origen (vacío para salir): ", callejero)
        if origen is None:
            break
        destino = pide_direccion("Destino (vacío para salir): ", callejero)
        if destino is None:
            break

        texto_origen, coordenadas_origen = origen
        texto_destino, coordenadas_destino = destino

        #y que modo de optimización de ruta quieren
        nombre_modo, peso = pide_modo()

        #eligen si se dibuja solo esa o las tres rutas
        todas = pide_representacion()

        #partimos desde el nodo más cercano a la direccion indicada por el usuario de origen (idem en el destino, llegamos al nodo más cercano al destino)
        nodo_origen = nodo_mas_cercano(G, coordenadas_origen[0], coordenadas_origen[1])
        nodo_destino = nodo_mas_cercano(G, coordenadas_destino[0], coordenadas_destino[1])

        #rutas a calcular y dibujar: solo la elegida, o las tres
        if todas:
            nombres = ["más corta", "más rápida", "más ecológica"]
            pesos = [peso_longitud, peso_tiempo, peso_consumo]
        else:
            nombres = [nombre_modo]
            pesos = [peso]

        #encontramos la ruta optima según el modo de optimizacion de ruta elegido
        rutas = []
        for funcion_peso in pesos:      #para cada tipo de ruta elegido, obtenemos su camino minimo
            rutas.append(camino_minimo(G, funcion_peso, nodo_origen, nodo_destino))

        if len(rutas[0]) == 0:      # no hay ruta posible, volvemos a pedir direcciones
            print("No hay ruta entre esas direcciones.")
            continue

        # las instrucciones detalladas son siempre de la ruta que el usuario eligió
        ruta_elegida = rutas[nombres.index(nombre_modo)]

        print(f"\nMejor ruta para ir de {texto_origen} a {texto_destino} en modo {nombre_modo}:")
        numero = 1
        for texto in genera_instrucciones(G, ruta_elegida):     #generamos las instrucciones de trayecto y las vamos mostrando
            print(f" {numero}. {texto}")
            numero += 1

        #finalmente, se calcula un resumen del trayecto en metros recorridos, tiempo tardado y consumo
        print("\nRESUMEN DEL TRAYECTO:")
        for k in range(len(rutas)):
            km, minutos, litros = estadisticas_ruta(G, rutas[k])
            print(f"Ruta {nombres[k]}: {km:.2f} km | {minutos:.1f} min | {litros:.2f} L")
        print()

        #y mostramos visualmente las rutas diseñadas
        muestra_rutas(G, rutas, nombres, texto_origen, texto_destino)
