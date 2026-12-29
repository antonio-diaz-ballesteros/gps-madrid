# Madrid GPS: project report

**English** · [Español](memoria.md)

**Discrete Mathematics · Mathematical Engineering and AI, Comillas Pontifical University (ICAI) · Group GP04A**
Antonio Díaz Ballesteros and Roi Aquerreta Malumbres

## 1. Goal

To build a GPS that computes routes between two addresses in Madrid. We model the street network as a directed graph and use Dijkstra's algorithm to find the minimum-cost path. The user chooses what to minimise: **distance, time or fuel consumption**.

![Three routes from Alberto Aguilera to Serrano](rutas.png)

## 2. Structure

The code keeps data, algorithm and user interaction apart, so the cost function can change without touching the algorithm.

| File | Role |
|---|---|
| `callejero.py` | Address loading and normalisation, search, graph preparation and speeds |
| `grafo_pesado.py` | `dijkstra()` and `camino_minimo()` (shortest path) |
| `gps.py` | User input, criterion, directions, summary and plotting |

![Program start-up](arranque.png)

## 3. Data and graph

### Street directory

We start from the official addresses published by Madrid City Council. We clean the text, normalise accents and numbers, and convert coordinates from degrees, minutes and seconds to decimal degrees:

$$\text{decimal} = \pm\left(d + \frac{m}{60} + \frac{s}{3600}\right)$$

with a negative sign for south and west.

### Address search

Regular expressions separate the street from the number, allowing the street type or particle to be omitted. If the street does not exist, `difflib` suggests similar names:

![Suggestions for a misspelled street](sugerencias.png)

### Street graph

We obtain the drivable network from OpenStreetMap with OSMnx. Vertices are intersections and edges are directed street segments.

- We turn the multidigraph into a digraph, keeping the shortest edge between each pair of nodes, and remove self-loops.
- Speed comes from `maxspeed`; if missing, it depends on the road type (50 km/h by default).
- We work on the largest strongly connected component, so a path always exists between any two nodes.

![Madrid street graph](grafo_madrid.png)

## 4. Algorithm and cost functions

We implemented Dijkstra following the pseudocode seen in class, without NetworkX's path functions. It keeps permanent and temporary vertices, stores each one's parent and stops on reaching the destination. The path is rebuilt from parent to parent.

All three costs are positive and additive over edges, so Dijkstra applies to each. With `d` in km and `v` in km/h:

| Criterion | Cost of each edge |
|---|---|
| Shortest | Length |
| Fastest | Length / speed limit |
| Most eco-friendly | d · (0.452/v + 0.096 − 0.001·v + 7·10⁻⁶·v²) litres |

The consumption model penalises driving both very slowly and very fast:

| Speed (km/h) | 30 | 50 | 77 | 100 | 120 |
|---|---|---|---|---|---|
| Litres per 100 km | 8.7 | 7.3 | 6.6 (minimum) | 7.1 | 8.1 |

## 5. Turn-by-turn directions

Consecutive segments of the same street are grouped to avoid repeated instructions. At each change we compare the incoming and outgoing bearings, correcting longitude by the cosine of the latitude.

| Turn angle | Instruction |
|---|---|
| Under 30° | Continue straight |
| Over 150° | U-turn |
| Otherwise, positive | Turn right |
| Otherwise, negative | Turn left |

Origin and destination are snapped to the nearest intersection. The program writes its instructions in Spanish:

```text
Sal por Calle de Alberto Aguilera y continúa 143 m.
...
Continúa recto hacia Calle de Eloy Gonzalo y continúa 487 m.
Continúa recto hacia Paseo del General Martínez Campos y continúa 787 m.
...
Has llegado a tu destino.
```

The user can plot only the chosen route or all three. Only the area around the route is drawn, which keeps it fast and readable.

## 6. Results

From Alberto Aguilera, 23 to Serrano, 100 (cover image):

| Route | Distance | Time | Fuel |
|---|---|---|---|
| Shortest | 2.95 km | 4.4 min | 0.23 L |
| Fastest | 3.08 km | 3.8 min | 0.23 L |
| Most eco-friendly | 2.95 km | 3.8 min | 0.22 L |

From Plaza Conde del Valle de Súchil to Ortega y Gasset:

![Routes from Plaza Conde del Valle de Súchil](rutas_suchil.png)

From Alberto Aguilera, 23 to Alcalá, 50 the paths diverge almost completely: the fastest route is 210 m longer than the shortest but about 0.9 min quicker.

![Routes from Alberto Aguilera, 23 to Alcalá, 50](rutas_otro_ejemplo.png)

### Special cases

The program warns about an invalid format, a street or number that does not exist, an ambiguous address or missing data. If origin and destination fall on the same intersection, it says you have already arrived. An empty input ends the program.

## 7. Testing

We checked the library with the course test script. In this repository, `tests/test_dijkstra.py` also compares our result with NetworkX on 100 random graphs.

## 8. Conclusions

We built a working product from scratch, something people use daily, and saw that discrete mathematics concepts that look abstract apply directly. We also drew on what we had learned in Programming and in Data Acquisition and Visualisation, and learned to use NetworkX.

## 9. Limitations and future work

- **Live traffic**, to recalculate the route around congestion.
- **More realistic times**, considering traffic lights, demand, weather and slope.
- **Consumption by vehicle type.**
- **Directions on winding streets**, where the bearing between nodes may not reflect the real turn.
- **Scale**, with a priority queue in Dijkstra and heuristics such as A*.
- **Graphical interface** or interactive map following the driver's position.

## 10. References and use of AI

Data: [datos.madrid.es](https://datos.madrid.es) and © OpenStreetMap contributors. Libraries: [OSMnx](https://osmnx.readthedocs.io/), [NetworkX](https://networkx.org/), [Matplotlib](https://matplotlib.org/) and [pandas](https://pandas.pydata.org/).

During the coursework we used AI occasionally to interpret errors, review and test code, solve issues such as text normalisation, figure margins or the longitude correction, and suggest solutions. The decisions on approach and organisation, and the writing of the original report, were ours. To publish this repository, Claude was used for review, reorganisation, the test, this summarised version and its English translation.
