from typing import Literal, Any
from pydantic import BaseModel, Field, ValidationError, field_validator
from .map_base import Zone, FlightPath, MapConfig


class ReadMap:
    def __init__(self, map_file: str):

        with open(map_file, "r") as file:
            content = file.read()

        env = self.convert_env(content)
        num_drones = self.parse_nb_drones(env)

        self.zones_by_name: dict[str, Zone] = {}
        self.flight_path_list: list[FlightPath] = []
        self.seen_connections: set[frozenset[str]] = set()
        self.hub_lines: dict[str, int] = {}

        for line_number, directive, value in env[1:]:
            if directive in ("start_hub", "hub", "end_hub"):
                zone = self.parse_zone(line_number, directive, value)
                if zone.name in self.zones_by_name:
                    raise ValueError(
                        f"Line {line_number}: duplicate zone '{zone.name}'"
                        )
                if directive in ("start_hub", "end_hub"):
                    if directive in self.hub_lines:
                        first_line = self.hub_lines[directive]
                        raise ValueError(
                            f"Line {line_number}: duplicate {directive} "
                            f"(first declared on line {first_line})"
                        )
                    self.hub_lines[directive] = line_number

                self.zones_by_name[zone.name] = zone

            elif directive == "connection":
                path = self.parse_connection(line_number, value)
                pair = frozenset((path.home.name, path.destiny.name))
                if pair in self.seen_connections:
                    raise ValueError(
                        f"Line {line_number}: duplicate connection '{value}'"
                        )
                self.seen_connections.add(pair)
                self.flight_path_list.append(path)

            else:
                raise ValueError(
                    f"Line {line_number}: unexpected directive '{directive}'")

        for required_hub in ("start_hub", "end_hub"):
            if required_hub not in self.hub_lines:
                raise ValueError(f"End of file: missing '{required_hub}'")

        self.config = MapConfig(
            nb_drones=num_drones,
            zones=list(self.zones_by_name.values()),
            connections=self.flight_path_list,
        )

    @staticmethod
    def convert_env(content: str) -> list[tuple[int, str, str]]:
        """Returns the line number, directive, and content of each entry."""
        entries: list[tuple[int, str, str]] = []

        for line_number, raw_line in enumerate(content.splitlines(), start=1):
            line = raw_line.partition("#")[0].strip()
            if not line:
                continue

            directive, separator, value = line.partition(":")
            if not separator:
                raise ValueError(f"Line {line_number}: misses ':'")

            directive = directive.strip().lower()
            value = value.strip()
            if not directive:
                raise ValueError(f"Line {line_number}: has not valid configuration")
            if not value:
                raise ValueError(f"Line {line_number}: {directive} has no value")

            entries.append((line_number, directive, value))

        return entries

    @staticmethod
    def parse_nb_drones(entries: list[tuple[int, str, str]]) -> int:
        """Read the drone count from the first map entry."""
        if not entries:
            raise ValueError("End of file: missing 'nb_drones'")

        line_number, directive, value = entries[0]
        if directive != "nb_drones":
            raise ValueError(f"Line {line_number}: expected 'nb_drones'")

        if not value.isdecimal():
            raise ValueError(
                f"Line {line_number}: 'nb_drones' must be a positive integer"
                )

        count = int(value)
        if count < 1:
            raise ValueError(
                f"Line {line_number}: 'nb_drones' must be greater than zero"
                )

        return count

    @staticmethod
    def parse_zone(line_number: int, directive: str, value: str) -> Zone:
        """Parse one hub entry and build its zone."""
        parts = value.split(maxsplit=3)
        if len(parts) < 3:
            raise ValueError(
                f"Line {line_number}: expected a name and two coordinates"
                )

        name, raw_x, raw_y = parts[:3]
        try:
            x = int(raw_x)
            y = int(raw_y)
        except ValueError as error:
            raise ValueError(
                f"Line {line_number}: coordinates must be integers"
            ) from error

        metadata: dict[str, str] = {}
        if len(parts) == 4:
            block = parts[3]
            if not (block.startswith("[") and block.endswith("]")):
                raise ValueError(
                    f"Line {line_number}: expected metadata in brackets"
                )

            for item in block[1:-1].split():
                key, separator, text = item.partition("=")
                key = key.lower()
                if key in ("zone", "color"):
                    text = text.lower()

                if not separator \
                    or not text \
                        or any(char in text for char in "[]="):
                    raise ValueError(
                        f"Line {line_number}: invalid metadata '{item}'"
                        )
                if key not in ("zone", "color", "max_drones"):
                    raise ValueError(
                        f"Line {line_number}: unknown metadata '{key}'"
                        )
                if key in metadata:
                    raise ValueError(
                        f"Line {line_number}: repeated metadata '{key}'"
                        )
                metadata[key] = text

        if directive in ("start_hub", "end_hub"):
            metadata.pop("max_drones", None)
        elif "max_drones" in metadata \
            and not metadata["max_drones"].isdecimal():
            raise ValueError(
                f"Line {line_number}: max_drones must be a positive integer"
            )

        try:
            return Zone.model_validate({
                "name": name,
                "x": x,
                "y": y,
                "hub_type": directive,
                **metadata,
            })
        except ValidationError as error:
            raise ValueError(f"Line {line_number}: {error}") from error


    def parse_connection(
        self,
        line_number: int,
        value: str,
        ) -> FlightPath:
        """Build a connection between two previously declared zones."""

        parts = value.split(maxsplit=1)
        names = parts[0].split("-")
        if len(names) != 2 or not all(names):
            raise ValueError(f"Line {line_number}: expected 'zone1-zone2'")

        origin, destination = names
        for name in names:
            if name not in self.zones_by_name:
                raise ValueError(f"Line {line_number}: unknown zone '{name}'")

        capacity = 1
        if len(parts) == 2:
            block = parts[1]
            if not (block.startswith("[") and block.endswith("]")):
                raise ValueError(
                    f"Line {line_number}: expected metadata in brackets"
                    )

            metadata = block[1:-1].strip()
            key, separator, raw_capacity = metadata.partition("=")

            if key != "max_link_capacity" or not separator:
                raise ValueError(
                    f"Line {line_number}: expected 'max_link_capacity=number'"
                    )

            if not raw_capacity.isdecimal():
                raise ValueError(
                    f"Line {line_number}: capacity must be a positive integer"
                    )

            capacity = int(raw_capacity)
            if capacity < 1:
                raise ValueError(f"Line {line_number}: capacity must be positive")

        return FlightPath(
            home=self.zones_by_name[origin],
            destiny=self.zones_by_name[destination],
            max_capacity=capacity,
        )