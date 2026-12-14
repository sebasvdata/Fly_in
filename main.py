from pathlib import Path

from creation.map_parser import MapMenu
from creation.map_graph import MapGraph
from creation.path_finder import Pathfinder, Simulation


def main() -> None:
    """Let the user choose a map and display its size."""
    project_dir = Path(__file__).resolve().parent
    maps_dir = project_dir / "maps"

    config = MapMenu(maps_dir).choose()
    if config is None:
        return

    print(f"Drones: {config.nb_drones}")
    print(f"Zones: {len(config.zones)}")
    print(f"Connections: {len(config.connections)}")

    graph = MapGraph(config)

    result = Pathfinder(graph).shortest_path()
    if result is None:
        print("No route found")
        return

    route, _ = result
    try:
        second_result = Pathfinder(graph).shortest_path(
            excluded_zones=frozenset(route[1:-1]),
            excluded_link=frozenset(route[:2]),
        )
        simulation = Simulation(graph)

        if second_result is None:
            movements = simulation.simulate_many(route, config.nb_drones)
        else:
            second_route, _ = second_result
            movements = simulation.simulate_two_routes(
                route, second_route, config.nb_drones
            )

    except ValueError as error:
        print(error)
        return

    turns = 0
    for movement in movements:
        print(movement)
        turns += 1
    print(f"Turns: {turns}")

if __name__ == "__main__":
    main()