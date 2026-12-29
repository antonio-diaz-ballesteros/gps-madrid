# GPS de Madrid

[English](README.md) · **Español**

Navegador por consola que calcula rutas en coche entre dos direcciones de Madrid, con instrucciones paso a paso y mapa.

![Comparación de rutas](docs/rutas.png)

📄 [Memoria del proyecto](docs/memoria.md)

## Qué hace

- Tres criterios: ruta **más corta**, **más rápida** (a la velocidad máxima de cada vía) y **más ecológica** (menor consumo de carburante).
- **Dijkstra implementado desde cero**, con la función de peso como parámetro.
- Búsqueda de direcciones reales del callejero oficial, con sugerencias si hay una errata.
- Instrucciones de giro calculadas a partir del rumbo de cada tramo.

El grafo tiene unos 31.000 cruces y 61.000 tramos, y el callejero unas 215.000 filas.

## Instalación

Requiere Python 3.11.

```bash
pip install -r requirements.txt
```

Descarga las *Direcciones postales vigentes con coordenadas geográficas* (CSV) de [datos.madrid.es](https://datos.madrid.es) y guárdalas como `data/direcciones.csv`. El grafo de calles (`data/madrid.graphml`) se descarga solo en la primera ejecución.

## Uso

```bash
python src/gps.py
```

Las direcciones se escriben como `Calle de Alberto Aguilera, 23`. Deja el campo vacío para salir.

## Estructura

| Fichero | Contenido |
|---|---|
| `src/callejero.py` | Carga del callejero, búsqueda de direcciones y preparación del grafo |
| `src/grafo_pesado.py` | Dijkstra y camino mínimo |
| `src/gps.py` | Interfaz, instrucciones y representación |
| `tests/test_dijkstra.py` | Comparación con NetworkX (`python tests/test_dijkstra.py`) |

## Modelo de consumo

Para `d` km a `v` km/h: `C = d · (0,452/v + 0,096 − 0,001·v + 7·10⁻⁶·v²)` litros.

## Limitaciones

- No tiene en cuenta tráfico, semáforos ni restricciones de giro.
- Origen y destino se aproximan al cruce más cercano.

## Autoría

Práctica de Matemática Discreta (iMAT, Comillas ICAI), realizada en pareja por **Antonio Díaz Ballesteros**, autor de la mayor parte del código, y Roi Aquerreta Malumbres.

## Datos

Callejero: Ayuntamiento de Madrid (datos.madrid.es). Red viaria: © colaboradores de OpenStreetMap (licencia ODbL).
