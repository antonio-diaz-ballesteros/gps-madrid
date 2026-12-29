# GPS de Madrid: memoria del proyecto

[English](report.md) · **Español**

**Matemática Discreta · iMAT, Universidad Pontificia Comillas (ICAI) · Grupo GP04A**
Antonio Díaz Ballesteros y Roi Aquerreta Malumbres

## 1. Objetivo

Desarrollar un GPS que calcule rutas entre dos direcciones de Madrid. Representamos el callejero como un grafo dirigido y usamos Dijkstra para encontrar el camino de coste mínimo. El usuario elige qué quiere minimizar: **distancia, tiempo o consumo de carburante**.

![Tres rutas entre Alberto Aguilera y Serrano](rutas.png)

## 2. Estructura

El código separa los datos, el algoritmo y la interacción con el usuario. Así podemos cambiar la función de coste sin modificar el algoritmo.

| Archivo | Función |
|---|---|
| `callejero.py` | Carga y normalización de direcciones, búsqueda, preparación del grafo y velocidades |
| `grafo_pesado.py` | `dijkstra()` y `camino_minimo()` |
| `gps.py` | Entrada de datos, criterio, instrucciones, resumen y representación |

![Arranque del programa](arranque.png)

## 3. Datos y grafo

### Callejero

Partimos de las direcciones oficiales del Ayuntamiento de Madrid. Limpiamos los textos, normalizamos tildes y números, y pasamos las coordenadas de grados, minutos y segundos a grados decimales:

$$\text{decimal} = \pm\left(g + \frac{m}{60} + \frac{s}{3600}\right)$$

con signo negativo para sur y oeste.

### Búsqueda de direcciones

La vía y el número se separan con expresiones regulares, admitiendo que se omitan la clase de vía o la partícula. Si la calle no existe, `difflib` propone nombres parecidos:

![Sugerencias ante una calle mal escrita](sugerencias.png)

### Grafo de calles

Obtenemos la red de circulación de OpenStreetMap con OSMnx. Los vértices son cruces y las aristas, tramos de calle con su sentido.

- Convertimos el multidigrafo en digrafo, conservando la arista más corta entre cada par de nodos, y eliminamos los bucles.
- Asignamos la velocidad de `maxspeed` y, si falta, una según el tipo de vía (50 km/h por defecto).
- Trabajamos con la mayor componente fuertemente conexa, de modo que siempre existe camino entre dos nodos.

![Grafo de calles de Madrid](grafo_madrid.png)

## 4. Algoritmo y funciones de coste

Implementamos Dijkstra siguiendo el pseudocódigo visto en clase, sin usar las funciones de caminos de NetworkX. Mantiene vértices permanentes y transitorios, guarda el padre de cada uno y se detiene al alcanzar el destino. El camino se reconstruye de padre en padre.

Los tres costes son positivos y aditivos por arista, así que Dijkstra es válido para todos. Con `d` en km y `v` en km/h:

| Criterio | Coste de cada arista |
|---|---|
| Más corta | Longitud |
| Más rápida | Longitud / velocidad máxima |
| Más ecológica | d · (0,452/v + 0,096 − 0,001·v + 7·10⁻⁶·v²) litros |

El modelo de consumo penaliza tanto ir muy despacio como muy deprisa:

| Velocidad (km/h) | 30 | 50 | 77 | 100 | 120 |
|---|---|---|---|---|---|
| Litros cada 100 km | 8,7 | 7,3 | 6,6 (mínimo) | 7,1 | 8,1 |

## 5. Instrucciones de navegación

Los tramos consecutivos de una misma calle se agrupan, para no repetir indicaciones. En cada cambio se compara el rumbo de entrada con el de salida, corrigiendo la longitud con el coseno de la latitud.

| Ángulo de giro | Instrucción |
|---|---|
| Menor de 30° | Continúa recto |
| Mayor de 150° | Cambio de sentido |
| Resto, positivo | Gira a la derecha |
| Resto, negativo | Gira a la izquierda |

El origen y el destino se ajustan al cruce más cercano. Las instrucciones tienen esta forma:

```text
Sal por Calle de Alberto Aguilera y continúa 143 m.
...
Continúa recto hacia Calle de Eloy Gonzalo y continúa 487 m.
Continúa recto hacia Paseo del General Martínez Campos y continúa 787 m.
...
Has llegado a tu destino.
```

Se puede dibujar solo la ruta elegida o las tres para compararlas. Para que sea rápido y se vea bien, se representa únicamente la zona cercana al recorrido.

## 6. Resultados

De Alberto Aguilera, 23 a Serrano, 100 (imagen de portada):

| Ruta | Distancia | Tiempo | Consumo |
|---|---|---|---|
| Más corta | 2,95 km | 4,4 min | 0,23 L |
| Más rápida | 3,08 km | 3,8 min | 0,23 L |
| Más ecológica | 2,95 km | 3,8 min | 0,22 L |

Otro ejemplo, de la Plaza Conde del Valle de Súchil a Ortega y Gasset:

![Rutas desde la Plaza Conde del Valle de Súchil](rutas_suchil.png)

De Alberto Aguilera, 23 a Alcalá, 50 los caminos se separan casi por completo: la ruta rápida recorre 210 m más que la corta, pero tarda unos 0,9 min menos.

![Rutas de Alberto Aguilera, 23 a Alcalá, 50](rutas_otro_ejemplo.png)

### Casos especiales

El programa avisa si el formato no es válido, la calle o el número no existen, la dirección es ambigua o faltan los datos. Si origen y destino caen en el mismo cruce, indica que ya has llegado. Con la entrada vacía, termina.

## 7. Pruebas

Comprobamos la librería con el script de la asignatura. En este repositorio, `tests/test_dijkstra.py` compara además nuestro resultado con NetworkX en 100 grafos aleatorios.

## 8. Conclusiones

Creamos desde cero un producto funcional, algo que se usa a diario, y vimos que conceptos de matemática discreta que parecen abstractos tienen aplicación directa. Aprovechamos además lo aprendido en Programación y en Adquisición y Visualización de Datos, y aprendimos a usar NetworkX.

## 9. Limitaciones y mejoras

- **Tráfico en tiempo real** para recalcular la ruta según los atascos.
- **Tiempos más realistas**, considerando semáforos, afluencia, clima y pendiente.
- **Consumo según el tipo de vehículo.**
- **Instrucciones en calles sinuosas**, donde el rumbo entre nodos puede no reflejar el giro real.
- **Más escala**, con una cola de prioridad en Dijkstra y heurísticas como A*.
- **Interfaz gráfica** o mapa interactivo que siga la posición del conductor.

## 10. Referencias y uso de IA

Datos: [datos.madrid.es](https://datos.madrid.es) y © colaboradores de OpenStreetMap. Librerías: [OSMnx](https://osmnx.readthedocs.io/), [NetworkX](https://networkx.org/), [Matplotlib](https://matplotlib.org/) y [pandas](https://pandas.pydata.org/).

Durante la práctica usamos IA de forma puntual para interpretar errores, revisar y probar código, resolver cuestiones como la normalización de texto, los márgenes de la figura o la corrección de la longitud, y proponer soluciones. Las decisiones de planteamiento y organización y la redacción de la memoria original fueron nuestras. Para publicar este repositorio se usó Claude en la revisión, la reorganización, el test y la redacción de esta versión resumida.
