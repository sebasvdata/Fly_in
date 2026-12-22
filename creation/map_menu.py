from pathlib import Path

from .conf_validator import ReadMap
from .map_base import MapConfig


class MapMenu:
    """Let the user choose a map from a directory."""

    def __init__(self, maps_dir: Path) -> None:
        self.maps_dir = maps_dir

    def choose(self) -> MapConfig | None:
        """Load the selected map, or return None if the user exists."""
        maps = sorted(path for path in self.maps_dir.rglob("*.txt")
                      if path.is_file())

        if not maps:
            print(f"Maps not found in {self.maps_dir}")
            return None

        order = {
            "easy": 0,
            "medium": 1,
            "hard": 2,
            "challenger": 3,
        }

        maps.sort(key=lambda path: (
            order.get(path.parent.name, len(order)),
            path.name,
        ))
        for number, path in enumerate(maps, start=1):
            print(f"{number}. {path.relative_to(self.maps_dir)}")
        print("0. Exit")

        while True:
            try:
                choice = int(input("Choose a map: "))
            except ValueError:
                print("Enter a valid menu number")
                continue
            except EOFError:
                print("\nClosing simulator")
                return None

            if choice == 0:
                return None
            if choice < 1 or choice > len(maps):
                print(f"Select a number between 0 and {len(maps)}.")
                continue

            selected_path = maps[choice - 1]
            try:
                return ReadMap(str(selected_path)).config
            except (OSError, ValueError) as error:
                print(f"Map could not be load {selected_path.name}: {error}")
                return None