"""
grafo_pesado.py

Matemática Discreta - IMAT
ICAI, Universidad Pontificia Comillas

Grupo: GP04A
Integrantes:
    - Antonio Díaz Ballesteros
    - Jose Antonio Aquerreta Malumbres

Descripción:
Librería para el análisis de grafos pesados.
"""

from typing import List,Dict,Callable,Union
import networkx as nx



"""
En las siguientes funciones, las funciones de peso son funciones que reciben un grafo o digrafo y dos vértices y devuelven un real (su peso)
Por ejemplo, si las aristas del grafo contienen en sus datos un campo llamado 'valor', una posible función de peso sería:

def mi_peso(G:nx.Graph,u:object, v:object):
    return G[u][v]['valor']

y, en tal caso, para calcular Dijkstra con dicho parámetro haríamos

camino=dijkstra(G,mi_peso,origen, destino)

En nuestro caso, utilizaremos, según el modo que haya elegido el usuario, una de las siguientes peso_longitud, peso_tiempo, peso_consumo.

"""

def dijkstra(G:Union[nx.Graph, nx.DiGraph], peso:Union[Callable[[nx.Graph,object,object],float], Callable[[nx.DiGraph,object,object],float]], origen:object, destino: object = None)-> Dict[object,object]:
    """ Calcula un Árbol de Caminos Mínimos para el grafo pesado partiendo
    del vértice "origen" usando el algoritmo de Dijkstra. Calcula únicamente
    el árbol de la componente conexa que contiene a "origen".
    
    Args:
        origen (object): vértice del grafo de origen
        G (nx.Graph o nx.DiGraph): grafo o grafo dirigido
        peso (función): recibe el grafo y dos vértices y devuelve el peso (>0) de la arista
        destino (object): opcional. Si se indica, el algoritmo se para en cuanto
            el camino hasta él es mínimo (así no se recorre todo el grafo).
    Returns:
        Dict[object,object]: Devuelve un diccionario que indica, para cada vértice alcanzable
            desde "origen", qué vértice es su padre en el árbol de caminos mínimos.
    Raises:
        TypeError: Si origen no es "hashable".
    Example:
        Si G.dijksra(1)={2:1, 3:2, 4:1} entonces 1 es padre de 2 y de 4 y 2 es padre de 3.
        En particular, un camino mínimo desde 1 hasta 3 sería 1->2->3.
    """
    #SE APLICA PASO A PASO EL ALGORITMO DE DJIKSTRTA VISTO EN CLASE

    hash(origen)  #lanza TypeError si el origen no es hashable
    if origen not in G:
        raise ValueError("El origen no es un vértice del grafo.")

    #EMPEZAMOS: PASO 0

    #P son los vertices permanentes, se guardan como diccionario con clave el nombre del vertice y valor su distancia desde el origen
    P = {}
    #Tr son los vértices trasitorios con su respectiva distancia minima provisional
    Tr = {origen: 0}    #al principio solo está el origen con distancia provisional 0

    #padre es el diccionario que para cada nodo guarda que otro nodo es el padre desde el que viene
    padre = {}

    while len(Tr) > 0:      #mientras queden nodos transitorios:
        # 1: buscamos el vértice transitorio vk con distancia dk = dist[vk] minima
        vk = min(Tr, key=Tr.get)    #obtenemos dicho vertice minimo en base a las distancias transitorias
        dk= Tr[vk]
        #ahora que tenemos ese nodo le quitamos de transitorio y le ponemos en permanente (guardamos vk: dk)
        del Tr[vk]
        P[vk] = dk

        #si coinciden vk con el destino al que qiueremos llegar, hemos terminado
        if vk == destino:
            break

        #si no, paso 2:
        for vj in G[vk]:        #miramos aquellos nodos conetados oor una arista al que acabamos de hacer poermanente
            if vj in P:         #pero si uno de ellos ya es permanente lo pasamos
                continue
            
            nueva = peso(G, vk, vj) + dk              #incrementas el peso que tenia llegar hasta vk con el coste de ir de vk a vj
            if vj not in Tr or nueva < Tr[vj]:        #si este nodo vj no está ya entre los transotorios, o si está, si mejoramos el coste en llegar a el, actualizamos el valor en Tr
                Tr[vj] = nueva
                padre[vj] = vk                         #y guardamos bk como padre de vj

    return padre    #acabamos devolviendo el diccionario que indica de cada nodo cual es su padre, asi podemos remontar el camino 




def camino_minimo(G:Union[nx.Graph, nx.DiGraph], peso:Union[Callable[[nx.Graph,object,object],float], Callable[[nx.DiGraph,object,object],float]] ,origen:object,destino:object)->List[object]:
    """ Calcula el camino mínimo desde el vértice origen hasta el vértice
    destino utilizando el algoritmo de Dijkstra.
    
    Args:
        G (nx.Graph o nx.Digraph): grafo a grado dirigido
        peso (función): función que recibe un grafo o grafo dirigido y dos vértices del mismo y devuelve el peso de la arista que los conecta
        origen (object): vértice del grafo de origen
        destino (object): vértice del grafo de destino
    Returns:
        List[object]: Devuelve una lista con los vértices del grafo por los que pasa
            el camino más corto entre el origen y el destino. El primer elemento de
            la lista es origen y el último destino.
    Example:
        Si dijksra(G,peso,1,4)=[1,5,2,4] entonces el camino más corto en G entre 1 y 4 es 1->5->2->4.
    Raises:
        TypeError: Si origen o destino no son "hashable".
    """
    hash(destino)  # lanzamos TypeError si el destino no es hashable
    if destino not in G:
        raise ValueError("El destino no es un vértice del grafo.")

    #empezamos!
    #primero hay que obtener desde el algoritmode djistra el diccionario padres, que para cada vertice indica cual es su padre para llegar realizando el menor camino al orgien

    padre = dijkstra(G, peso, origen, destino)

    #caso particular trivial: si el destino no tienen ningun padre (y no es el origen él mismo), no se puede alcanzar
    if destino != origen and destino not in padre:
        return []   #no hay camino

    #y el caso general que es remontar el camino desde el destino hasta el origen de padre en padre
    camino = [destino]
    while camino[-1] != origen:     #hasta que no lleguemos al origen guardo el padre del nodo anterior
        camino.append(padre[camino[-1]])

    camino.reverse()        #le damos la vuelta al camino para que esté en orden de origen a destino y no l reves
    return camino
