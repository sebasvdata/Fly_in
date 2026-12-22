from pathlib import Path

from creation.map_menu import MapMenu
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

    output = SimulationOutput(plans, graph)
    movements = output.format_turns(use_color=True)
    for turn, line in enumerate(movements, start=1):
        print(f"\n[Turn] {turn}")
        print(line)

    print(f"\nTurns: {len(movements)}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nClosing simulator")