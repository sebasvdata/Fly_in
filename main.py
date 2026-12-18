from pathlib import Path

from creation.map_parser import MapMenu
from creation.map_graph import MapGraph
from creation.cooperation import CooperativePlanner
from creation.simulation_output import SimulationOutput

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

    try:
        planner = CooperativePlanner(graph)
        plans = planner.plan_full(config.nb_drones)
    except ValueError as error:
        print(error)
        return

    output = SimulationOutput(plans)
    movements = output.format_turns()
    for line in movements:
        print(line)

    print(f"Turns: {len(movements)}")

if __name__ == "__main__":
    main()