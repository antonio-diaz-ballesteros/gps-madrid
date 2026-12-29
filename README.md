# Madrid GPS

**English** · [Español](README.es.md)

A command-line navigator that computes driving routes between two addresses in Madrid, with turn-by-turn directions and a map. The program's interface is in Spanish.

![Route comparison](docs/rutas.png)

📄 [Project report](docs/report.md)

## Features

- Three criteria: **shortest** route, **fastest** (at each road's speed limit) and **most eco-friendly** (lowest fuel consumption).
- **Dijkstra implemented from scratch**, with the weight function passed as a parameter.
- Search over the official street directory, with suggestions for misspelled names.
- Turn instructions derived from the bearing of each segment.

The graph has about 31,000 intersections and 61,000 road segments, and the street directory about 215,000 rows.

## Installation

Requires Python 3.11.

```bash
pip install -r requirements.txt
```

Download the official geocoded postal addresses of Madrid (*Direcciones postales vigentes con coordenadas geográficas*, CSV) from [datos.madrid.es](https://datos.madrid.es) and save the file as `data/direcciones.csv`. The street graph (`data/madrid.graphml`) is downloaded automatically on the first run.

## Usage

```bash
python src/gps.py
```

Type addresses in the form `Calle de Alberto Aguilera, 23`. Leave the field empty to quit.

## Project structure

| File | Contents |
|---|---|
| `src/callejero.py` | Street directory loading, address search and graph preparation |
| `src/grafo_pesado.py` | Dijkstra and shortest path |
| `src/gps.py` | Interface, directions and plotting |
| `tests/test_dijkstra.py` | Comparison against NetworkX (`python tests/test_dijkstra.py`) |

## Fuel consumption model

For `d` km at `v` km/h: `C = d · (0.452/v + 0.096 − 0.001·v + 7·10⁻⁶·v²)` litres.

## Limitations

- Traffic, traffic lights and turn restrictions are not taken into account.
- Origin and destination are snapped to the nearest intersection.

## Authorship

Discrete Mathematics coursework (B.Sc. in Mathematical Engineering and AI, Comillas ICAI), done in pairs by **Antonio Díaz Ballesteros**, author of most of the code, and Roi Aquerreta Malumbres.

## Data

Street directory: Madrid City Council (datos.madrid.es). Road network: © OpenStreetMap contributors (ODbL).
