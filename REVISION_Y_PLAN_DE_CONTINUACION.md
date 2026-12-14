# Revisión del proyecto Fly-in y plan de continuación

> Alcance de esta revisión: he contrastado el repositorio con el subject `Fly-in v1.6`, he ejecutado comprobaciones mínimas sobre el código actual y he revisado los mapas. Esta revisión no valora `flake8`, `mypy` ni docstrings.

## Veredicto rápido

Vas por una **buena dirección conceptual**, sobre todo por haber empezado por el modelo de dominio y por disponer ya de un conjunto de mapas variado. Los mapas cubren justo los problemas que deben condicionar el diseño: cuellos de botella, capacidad de zonas y enlaces, zonas bloqueadas, movimientos restringidos, bifurcaciones, ciclos y callejones sin salida.

Pero el proyecto está aún en su fase de cimentación, no en una fase funcional: no hay programa ejecutable, parser operativo, motor de simulación, algoritmo de rutas ni visualización. Eso no es malo si es el principio del proyecto; lo importante es **no seguir añadiendo mapas ni optimizaciones antes de tener un recorrido vertical completo**: leer un mapa pequeño -> hallar una ruta -> simularla legalmente -> imprimir los turnos.

La recomendación principal es mantener los mapas y rehacer con calma la capa de datos/parser. Intentar reparar el lector actual línea a línea será más difícil de entender y de probar que sustituirlo por una versión pequeña y clara.

## Lo que está bien encaminado

- Los mapas están clasificados progresivamente y utilizan elementos relevantes del subject. `01_linear_path.txt` es un buen primer caso para construir el primer recorrido completo.
- `Zone` ya identifica propiedades importantes: nombre, coordenadas, tipo de hub, tipo de zona, color y capacidad.
- La validación del nombre de una zona sin guiones y la capacidad positiva atacan dos restricciones reales del formato.
- Elegir Pydantic muestra buena intuición sobre validar datos. Aun así, para este proyecto recomendaría valorar `dataclass` de la librería estándar: reduce dependencias y separa mejor el parseo de la representación del mapa. Las dos opciones son válidas si entiendes bien la que elijas.
- Haber creado mapas propios antes de que exista el algoritmo será útil para convertirlos en pruebas de regresión más adelante.

## Problemas actuales, ordenados por impacto

### Bloqueantes

1. `creation/map_parser.py` no puede importarse: la definición de `Fly_in.__init__` no tiene cuerpo. `python3 -m py_compile creation/*.py` termina con `IndentationError`. Hasta resolverlo no puede haber una aplicación ejecutable.

2. El lector falla con un mapa válido. Al construir `ReadMap("maps/easy/01_linear_path.txt")`, el bucle `for key, value in env` de `creation/conf_validator.py` intenta desempaquetar directamente las claves de un diccionario, por lo que lanza `ValueError: too many values to unpack`. Para recorrer pares de un diccionario sería `for key, value in env.items()`, pero aplicar solo ese cambio no arreglaría los siguientes problemas.

3. `convert_env()` guarda cada tipo de línea como una única entrada de diccionario. Como hay muchas líneas `hub:` y `connection:`, cada una sobreescribe a la anterior. Un formato donde las claves se repiten no se puede representar así; hay que procesar cada línea en orden o almacenar listas.

4. Las variables `zone`, `zone_list`, `flight_path` y `flight_path_list` solo están anotadas, no creadas. Una anotación como `zone_list: list[Zone]` no instancia una lista; haría falta `zone_list = []`. Además, no se puede rellenar un `Zone` inexistente campo a campo.

5. `MapConfig` no declara campos de Pydantic y redefine su constructor sin inicializar `BaseModel`. `MapConfig(1, [zona], [])` produce `ValueError: "MapConfig" object has no field "nb_drones"`. Por tanto el resultado del parser tampoco podría construirse aunque se alcanzase esa línea.

6. No existe punto de entrada ni simulación: las reglas `run`, `debug` e `install` del `Makefile` están vacías; `make run` termina correctamente sin hacer nada. Aún faltan la búsqueda de caminos, el estado de drones, los turnos, el formato `D<ID>-...` y la visualización exigidos por el subject.

### Parser y modelo de datos

1. El parser no lee `zone=restricted` ni `zone=priority`, pese a que los mapas los contienen. Tampoco procesa correctamente bloques con varias etiquetas: `[color=orange max_drones=2]` se divide en varios tokens y el código solo contempla `len(values) == 4`.

2. Los corchetes permanecen en los valores extraídos. Por ejemplo, al separar `color=green]`, el color acabaría incluyendo `]`.

3. Los errores se imprimen y el programa continúa con variables que pueden no existir. El subject exige detenerse con una causa y línea claras. La solución debe ser lanzar una excepción de parseo con número de línea y capturarla una única vez en el CLI, que imprime el error y sale con código distinto de cero.

4. La condición `if key in "connection"` no comprueba igualdad: acepta cualquier texto que sea subcadena de `connection`. Debe ser una comparación exacta.

5. Una conexión necesita dos extremos, pero el código asigna ambos a `flight_path.home`; `destiny` no recibe valor. Tampoco se comprueba que los extremos existan previamente, que no se conecte una zona consigo misma ni que `a-b` y `b-a` sean duplicados.

6. `if len(value) == 2` mide caracteres de una cadena, no el número de datos de una conexión. Por ello la capacidad del enlace no puede interpretarse bien.

7. Faltan validaciones obligatorias: primera línea significativa `nb_drones`, exactamente un inicio y un final, nombres únicos, tipo de zona válido, metadatos desconocidos o repetidos, enteros válidos, capacidades positivas, y al menos una ruta útil entre inicio y final.

8. La capacidad de inicio y final debe ser ilimitada aunque aparezca `max_drones`; el parser/modelo debe reflejarlo explícitamente, no tratar esas zonas como una capacidad normal de uno.

### Organización y entrega

- Falta el `README.md` en la raíz; el README dentro de `maps/` no satisface el requisito. El subject exige que el README raíz esté en inglés, tenga la primera línea indicada por 42, instrucciones, recursos/uso de IA, elección de algoritmo, representación visual y ejemplo de entrada/salida.
- `.gitignore` existe pero está vacío. Al menos debería excluir cachés de Python, entornos virtuales locales y ficheros de cobertura/prueba generados.
- No hay una declaración de dependencias. Si se conserva Pydantic, debe existir una forma reproducible de instalarlo. Con `dataclass`, la capa esencial puede funcionar solo con Python 3.10+.
- `test.py` es una prueba temporal de `split`; no verifica el proyecto. Es normal al empezar, pero conviene sustituirlo por pruebas con propósito o retirarlo cuando ya no aporte nada.
- La explicación de rendimiento del README de `maps/` no coincide del todo con las metas exactas del subject para los mapas hard. Usa los objetivos oficiales como referencia cuando midas turnos.

## Arquitectura sencilla que recomiendo

No mezcles mapa estático, estado de simulación y texto de salida. Separarlos reduce mucho los errores de capacidad y facilita explicar tu diseño durante la evaluación.

```text
                 lee texto y valida
archivo .txt  ---------------------->  MapParser
                                        |
                                        v
                         MapConfig (mapa estático e inmutable)
                           |             |              |
                           v             v              v
                       Zone/Hub      Connection      adyacencias
                                        |
                                        v
          PathFinder <---------- Simulation <---------- Renderer/CLI
               rutas              estado por turno         salida/colores
```

Una estructura posible, sin necesidad de usar demasiados ficheros al principio:

```text
flyin/
  models.py       # Zone, Connection, MapConfig, Drone, Transit
  parser.py       # MapParser y ParseError
  pathfinder.py   # Dijkstra y selección de rutas
  simulation.py   # reglas de turnos, reservas y salida de movimientos
  cli.py          # argumentos, errores y renderer terminal
main.py           # llama a cli.main()
tests/            # no se entrega si no quieres, pero sí se ejecuta en local
```

Puedes conservar el directorio `creation/` de momento, pero escoger nombres ligados al papel de cada módulo (`parser`, `models`, `simulation`) hará que sea mucho más claro.

### Modelo estático frente a estado mutable

El mapa no cambia mientras se simula; los drones sí. Por eso no guardaría contadores de ocupación dentro de `Zone`.

- `Zone`: nombre, coordenadas, tipo, color y capacidad configurada. Inicio/final pueden exponerse con capacidad `None` para significar ilimitada.
- `Connection`: dos nombres de zona y `max_link_capacity`. Debe proporcionar una manera inequívoca de obtener el otro extremo.
- `MapConfig`: número de drones, diccionario `zones_by_name`, conexiones y una lista de adyacencia. Es el único resultado del parser.
- `Drone`: id, zona actual **o** tránsito actual y entregado/no entregado.
- `Transit`: conexión, destino y turno previsto de llegada. Esto modela de forma natural una entrada en una zona restringida.
- `SimulationState`: drones, ocupación por zona, ocupación/reservas por conexión y turno actual.

Con `dataclass`, una versión mínima de las dos entidades fijas se parece a esto (es un ejemplo de diseño, no hace falta copiarlo sin entenderlo):

```python
@dataclass(frozen=True, slots=True)
class Zone:
    name: str
    x: int
    y: int
    hub_type: HubType
    kind: ZoneKind = ZoneKind.NORMAL
    color: str | None = None
    max_drones: int | None = 1  # None solo para inicio/final


@dataclass(frozen=True, slots=True)
class Connection:
    first: str
    second: str
    max_link_capacity: int = 1

    def other_end(self, zone_name: str) -> str:
        if zone_name == self.first:
            return self.second
        if zone_name == self.second:
            return self.first
        raise ValueError("La zona no pertenece a esta conexión")
```

`frozen=True` protege el mapa de cambios accidentales. La ocupación cambia en `SimulationState`, no en esos objetos.

## Cómo construir el parser correctamente

Hazlo lineal, por fases y conservando `line_number`. No intentes convertir el fichero entero en un diccionario.

1. Lee el fichero con `with open(..., encoding="utf-8")`.
2. Para cada línea, elimina el comentario con `line.split("#", 1)[0].strip()`. Si queda vacía, ignórala.
3. Exige que la primera línea significativa sea `nb_drones: <entero positivo>` y no permitas que vuelva a aparecer.
4. Separa solo el prefijo con `prefix, payload = line.split(":", 1)`. Rechaza líneas sin `:` o con prefijos ajenos a `start_hub`, `end_hub`, `hub` y `connection`.
5. Para una zona, separa primero un posible bloque final `[ ... ]`; después el cuerpo debe contener exactamente `name x y`. Valida nombre, coordenadas, repetición y unicidad de inicio/final antes de crear el objeto.
6. Convierte los metadatos en pares `clave=valor`: divide el contenido de los corchetes por espacios, exige exactamente un `=`, rechaza claves desconocidas/repetidas y aplica valores por defecto. Para las zonas solo admite `zone`, `color`, `max_drones`; para conexiones solo `max_link_capacity`.
7. Para una conexión, el cuerpo debe ser exactamente `name1-name2`; rechaza guiones dentro de nombres, extremos inexistentes, mismo extremo dos veces y la clave canónica duplicada `tuple(sorted((name1, name2)))`.
8. Al terminar, verifica que existe exactamente un inicio y un final. Convierte su capacidad a ilimitada/`None` aunque declarasen `max_drones`.
9. Si algo falla, usa una excepción propia, por ejemplo `ParseError(line_number, message)`. El programa principal la transforma en `Error: línea 12: max_drones debe ser un entero positivo` y devuelve código 1.

Una separación importante: el parser transforma texto válido en datos; el motor decide después si esos datos permiten entregar drones. Así los mensajes del parser son precisos y el algoritmo no tiene que defenderse de estructuras imposibles.

## Plan para el motor: primero correcto, después rápido

El objetivo no es solo calcular un camino: es producir un calendario legal de movimientos simultáneos. Construye estas capas en este orden.

### 1. Camino más corto sin congestión

Empieza ignorando otros drones, pero nunca ignores `blocked`. Implementa Dijkstra manualmente con `heapq` sobre tu lista de adyacencia:

- coste de `origen -> destino` = coste de la **zona de destino**;
- `normal` y `priority` cuestan 1;
- `restricted` cuesta 2;
- `blocked` no se expande;
- si dos rutas tienen el mismo coste, usa las zonas `priority` como criterio de desempate, no como una reducción artificial de coste.

Al ser enlaces bidireccionales pero costes dirigidos por destino, calcula cuidadosamente el coste en la dirección real de movimiento. Descarta también de forma previa zonas desde las que no hay manera de alcanzar el final: evita que un planificador envíe drones a un callejón sin salida solo porque es una arista válida.

Antes de pasar al siguiente paso, imprime el camino de `01_linear_path.txt` y el coste esperado. Repite con `02_simple_fork.txt`: el resultado nunca debe pasar por `path_b`, que es `blocked`.

### 2. Un motor de un turno, atómico

No actualices drones uno a uno y compruebes capacidad después: el orden de la lista cambiaría el resultado. Un turno debe planearse con una instantánea y aplicarse de una vez.

El patrón es:

1. Parte del estado al inicio del turno.
2. Registra salidas y llegadas ya comprometidas (las salidas liberan capacidad durante ese mismo turno).
3. Genera propuestas de movimiento o espera para todos los drones que no estén en tránsito.
4. Acepta propuestas respetando, para ese turno, capacidad de destino, capacidad de enlace y reservas de llegadas futuras; usa un desempate estable (por ejemplo distancia restante, prioridad, id de dron).
5. Aplica todas las propuestas aceptadas simultáneamente y emite solo esos movimientos. Las esperas no se imprimen.
6. Comprueba invariantes: ninguna zona normal supera capacidad, inicio/final son ilimitados, ningún enlace supera capacidad y ningún dron está dos veces ni desaparece.

Esta fase ya resuelve la mayor fuente de fallos de simuladores: comprobar la ocupación *antes* de descontar drones que salen.

### 3. Movimiento a zona restringida

Una zona restringida no es simplemente un peso 2 dentro de Dijkstra. En la simulación implica estado de tránsito:

```text
turno t:     D3 sale de A hacia B(restricted) -> imprimir D3-A-B
turno t + 1: D3 llega obligatoriamente a B     -> imprimir D3-B
```

Al aceptar la salida debes reservar la plaza de `B` para el turno de llegada. Si no puedes garantizar esa llegada, no permitas que el dron inicie el trayecto. Mientras está en tránsito no ocupa ni A ni B, sí ocupa la conexión durante el periodo que definas como tránsito.

El wording del subject deja un pequeño margen sobre el instante exacto en que un enlace queda libre en la llegada. Elige una semántica coherente, escríbela en el README y úsala siempre. Una opción sencilla es resolver primero las llegadas del turno, liberar sus enlaces y después permitir nuevas salidas; así un enlace puede reutilizarse en el turno en que el dron anterior llega. Lo imprescindible es que nunca haya espera adicional dentro de una conexión restringida.

### 4. Distribución de drones y optimización

Una única ruta más corta no basta: los enlaces y zonas tienen capacidad. Para una primera versión útil:

- calcula varias rutas candidatas simples por cada zona (sin ciclos y sin `blocked`);
- estima su tiempo de llegada con las reservas actuales, no solo su coste geométrico;
- elige para cada dron la ruta con llegada estimada más temprana;
- si no puede moverse, deja que espere en vez de enviarlo a un desvío sin salida;
- reevalúa en cada turno cuando una ruta se congestiona.

Una tabla de reservas por turno lo vuelve explícito:

```text
zone_reservations[(turno, nombre_zona)] -> plazas ya prometidas
link_reservations[(turno, clave_enlace)] -> tránsitos ya prometidos
```

No empezaría con un solucionador global óptimo. Cuando el simulador sea correcto y tengas mediciones, un grafo expandido en el tiempo / flujo de coste mínimo puede buscar el mínimo número de turnos, pero es bastante más complejo. Es una buena mejora posterior o de bonus, no el primer objetivo.

## Ruta concreta para mañana

### Objetivo del día

Acabar el día con `python3 main.py maps/easy/01_linear_path.txt` produciendo una traza válida, y con errores de parseo claros para entradas inválidas. No persigas aún los mapas hard ni el récord challenger.

1. **Limpieza de estructura (30–45 min).** Decide si continúas con Pydantic o cambias a `dataclass`; no mezcles ambos modelos. Crea modelos completos y pequeños. Elimina o deja fuera del flujo los módulos incompletos para que el proyecto vuelva a importar.
2. **Parser (60–90 min).** Implementa el procesamiento línea a línea anterior y prueba todos los mapas proporcionados. Imprime para ti un resumen: drones, inicio, final, número de zonas y conexiones.
3. **Grafo y Dijkstra (45–60 min).** Construye adyacencias y encuentra un camino que ignore bloqueadas. Añade un error de ejecución comprensible si no hay ruta de inicio a fin.
4. **Simulación de una ruta (45–60 min).** Empieza por movimientos de coste 1 y un dron. Implementa el estado por turno y el formato exacto de salida.
5. **Capacidades y simultaneidad (60–90 min).** Haz atómico el turno, añade capacidad de zona y enlace, y prueba `03_basic_capacity.txt`.
6. **Restringidas (45–60 min).** Añade `Transit` y reservas; comprueba `02_simple_fork.txt`.
7. **Cierre (15 min).** Guarda las mediciones: turnos por mapa y casos que aún fallan. Actualiza README cuando el comportamiento ya sea real, no antes.

Si no da tiempo a todo, detente después del punto 3 con parser y ruta fiables. Una base comprobable vale más que un simulador a medio hacer.

## Pruebas que más rentabilidad dan

Las pruebas no necesitan ser sofisticadas. `unittest` de la librería estándar basta y no añade una dependencia.

### Parser

- Cada mapa proporcionado se parsea y conserva todas sus zonas/conexiones.
- `nb_drones` ausente, cero, negativo o no entero.
- Inicio o final duplicado/ausente.
- Nombre con espacio o guion; nombre repetido; coordenadas no enteras.
- Tipo de zona desconocido; capacidad cero, negativa o no numérica.
- Metadato repetido/desconocido o corchete sin cerrar.
- Conexión a una zona aún no definida, conexión duplicada también en sentido inverso, y auto-conexión.
- Comentarios, líneas vacías y etiquetas en órdenes diferentes.

### Simulación

- Dos drones no entran en una zona de capacidad 1 en el mismo turno.
- Un dron que sale libera esa plaza para otro en ese mismo turno.
- Un enlace de capacidad 1 no admite dos salidas simultáneas.
- Inicio y final aceptan todos los drones necesarios.
- Una zona `blocked` jamás aparece como destino.
- Un dron a zona restringida se muestra en tránsito y llega al turno siguiente sin poder quedarse esperando.
- Cada línea producida puede volver a validarse contra el estado anterior. Un pequeño validador de trazas independiente detectará muchos errores de planificación.

Úsalas como pruebas de regresión: cuando mejores la optimización, no aceptes una solución que rompa una regla ya validada solo porque usa menos turnos.

## Cómo medir si mejoras de verdad

Para cada mapa guarda: válido/no válido, número de turnos, drones entregados y, en modo debug, motivo de espera. Compara después con los objetivos del subject:

| Grupo | Mapas | Objetivo |
| --- | --- | --- |
| Easy | 2 / 4 / 4 drones | <= 6, <= 8, <= 6 turnos |
| Medium | 5 / 6 / 5 drones | <= 12, <= 15, <= 12 turnos |
| Hard | 8 / 12 / 15 drones | <= 30, <= 35, <= 45 turnos |
| Challenger (bonus) | 25 drones | intentar <= 45 turnos |

No confundas “termina” con “es válido”: una ejecución que entrega todos los drones pero excede una capacidad no sirve. Tampoco optimices un resultado cuyo validador de trazas todavía no existe.

## Prioridades finales

1. Parser correcto y datos estáticos claros.
2. Motor de turnos legal y comprobable.
3. Primer recorrido completo en mapas easy.
4. Varias rutas y distribución por congestión.
5. Visualización de terminal: primero salida oficial limpia; después, si quieres color, actívalo con una opción para no contaminar la traza que se evalúa.
6. README raíz en inglés, documentación del algoritmo y métricas reales.
7. Optimización hard/challenger solo cuando los seis puntos anteriores estén cerrados.

## Preguntas que deberías poder responder en la evaluación

- ¿Por qué la ocupación está en `SimulationState` y no dentro de cada zona?
- ¿Qué ocurre si dos drones quieren una zona de capacidad 1 en el mismo turno?
- ¿Cómo representas un dron que va a una zona restringida y cómo garantizas que no espera en medio?
- ¿Cómo evitas rutas con zonas bloqueadas, ciclos inútiles y callejones sin salida?
- ¿Por qué tu planificador distribuye drones entre rutas y cuándo decide esperar?
- ¿Qué complejidad tiene tu Dijkstra y qué datos cacheas?
- ¿Cómo verificas que la salida impresa respeta las reglas?

Si puedes responderlas con ejemplos de tu propio código y tus pruebas, estarás claramente en el buen camino.


# Dijkstra

Tu Pathfinder aplica Dijkstra para encontrar la ruta que le cuesta menos turnos a un dron. Empieza en start con coste cero y siempre explora la zona pendiente a la que puede llegar en menos turnos. Si dos rutas cuestan lo mismo, favorece la que pasa por más zonas priority. [path_finder.py (line 12)](/home/stelescu/42Cursus/Milestone_3/Fly_in/creation/path_finder.py:12)
Pseudocódigo
```
Obtener el inicio y la meta del grafo

Guardar que llegar al inicio cuesta (0 turnos, 0 de prioridad)
Poner el inicio en la cola de pendientes

Mientras haya zonas pendientes
    Sacar la zona con el menor coste de la cola

    Si esta entrada tiene un coste antiguo
        Saltarla

    Si la zona es la meta
        Terminar la búsqueda

    Para cada vecino de la zona actual
        Si el vecino está bloqueado
            Saltarlo

        Sumar 2 turnos si el vecino es restricted, o 1 en los demás casos
        Restar 1 a la puntuación si el vecino es priority

        Si es la primera vez que encontramos al vecino
        o si el nuevo coste mejora el que ya tenía
            Guardar su nuevo coste
            Guardar desde qué zona llegamos a él
            Añadirlo a la cola

Si nunca encontramos la meta
    Devolver None

Reconstruir la ruta desde la meta siguiendo las zonas anteriores
Invertir la ruta para que empiece en el inicio
Devolver la ruta y sus turnos
```

Código línea por línea
Preparar la búsqueda
Líneas	Qué hacen
1	Importa heappop y heappush. La primera función saca la entrada más pequeña de la cola y la segunda inserta una entrada manteniendo esa propiedad.
3	Importa MapGraph, que proporciona el inicio, la meta y los vecinos.
6–10	Declara Pathfinder y su docstring. Cuando haces Pathfinder(graph), el constructor guarda el grafo en self.graph.
12–13	Declara shortest_path(). Devuelve una pareja (ruta, turnos) o None si no hay forma de llegar a la meta.
14–15	Obtiene los nombres del inicio y de la meta. Esos nombres servirán como claves de los diccionarios.
17	best guarda el mejor coste conocido para cada zona. Empieza con {"start": (0, 0)} si el inicio se llama start.
18	previous guarda desde qué zona llegaste a cada destino cuando encontraste su mejor coste. Empieza vacío.
19	pending es la cola de pendientes. Cada entrada tiene la forma ((turnos, puntuación), nombre). Al principio solo contiene el inicio.


Explorar el grafo
Líneas	Qué hacen
21–22	Mientras queden entradas, heappop(pending) saca la de menor coste. cost recibe la pareja de números y current recibe el nombre de la zona.
24–25	Si el coste de la entrada ya no coincide con best[current], continue pasa a la siguiente entrada. Esto puede suceder si primero añadiste una zona con coste de cinco turnos y después encontraste una ruta de tres.
26–27	Si la zona extraída es la meta, break termina la búsqueda. En ese momento tiene el menor coste pendiente. Como cada movimiento añade al menos un turno, seguir explorando desde las demás entradas no puede mejorar esa llegada.
29	Desempaqueta cost en turns y priority_score.
31	Recorre los vecinos de current. neighbors() devuelve parejas (zona, conexión). Aquí _ recibe la conexión, porque para calcular el coste de esta ruta basta con el tipo de la zona vecina.
32–33	Salta el vecino si es blocked. Este continue pasa al siguiente vecino, porque está dentro del for.
35	Calcula cuánto cuesta entrar en el vecino. Son dos turnos si es restricted y uno si es normal o priority.
36–39	Construye next_cost. Suma los turnos del movimiento y resta uno a la puntuación si el vecino es priority. Python compara las tuplas por orden, así que (4, -1) gana a (4, 0), y (3, 0) gana a las dos.
41–42	Busca el coste anterior de ese vecino. Lo actualiza si todavía no tenía uno (None) o si next_cost es menor.
43–45	Guarda el coste en best, apunta en previous que llegaste desde current y añade la nueva entrada a pending para explorar esa zona más adelante.


Recuperar la ruta
Líneas	Qué hacen
47–48	Si la meta nunca apareció en best, devuelve None.
50	Empieza la ruta con [end], porque los enlaces de previous apuntan hacia atrás.
51–52	route[-1] es el último nombre añadido. Busca su zona anterior con previous[route[-1]] y la añade. Repite hasta llegar a start.
54	Invierte la lista para que vaya del inicio a la meta.
55	Devuelve la lista y best[end][0]. Ese [0] extrae los turnos, que son el primer elemento de la pareja de coste.


Ejemplo con tu mapa 02_simple_fork.txt
Zona que sale de pending	Turnos acumulados	Qué ocurre
start	0	Descubre junction con coste 1.
junction	1	Descubre path_a con coste 3. Salta path_b porque es blocked. Volver a start costaría 2, pero ya se conoce con coste 0.
path_a	3	Descubre goal con coste 4.
goal	4	Termina la búsqueda.


Al reconstruir, previous te lleva de goal a path_a, de ahí a junction y finalmente a start. reverse() pone esos nombres en orden de vuelo, así que el resultado es (["start", "junction", "path_a", "goal"], 4). [02_simple_fork.txt (line 4)](/home/stelescu/42Cursus/Milestone_3/Fly_in/maps/easy/02_simple_fork.txt:4)