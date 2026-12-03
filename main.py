from pathlib import Path

from creation.map_parser import MapMenu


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


if __name__ == "__main__":
    main()