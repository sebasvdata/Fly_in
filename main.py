from pathlib import Path

from creation.map_parser import MapMenu
from creation.map_graph import MapGraph
from creation.path_finder import Pathfinder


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

    route, turns = result
    print(" -> ".join(route))
    print(f"Turns: {turns}")

if __name__ == "__main__":
    main()