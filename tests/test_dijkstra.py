"""Compara nuestro Dijkstra con el de NetworkX en grafos dirigidos aleatorios."""
import os
import random
import sys

import networkx as nx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from grafo_pesado import camino_minimo  # noqa: E402


def peso(G, u, v):
    return G[u][v]["peso"]


def coste(G, ruta):
    return sum(peso(G, u, v) for u, v in zip(ruta, ruta[1:]))


def test_dijkstra():
    random.seed(0)
    for semilla in range(100):
        G = nx.gnp_random_graph(30, 0.1, seed=semilla, directed=True)
        for u, v in G.edges:
            G[u][v]["peso"] = random.randint(1, 20)
        ruta = camino_minimo(G, peso, 0, 29)
        if nx.has_path(G, 0, 29):
            esperado = nx.dijkstra_path_length(G, 0, 29, weight="peso")
            assert ruta[0] == 0 and ruta[-1] == 29
            assert coste(G, ruta) == esperado
        else:
            assert ruta == []


if __name__ == "__main__":
    test_dijkstra()
    print("OK: 100 grafos comprobados")
