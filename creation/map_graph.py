from .map_base import FlightPath, MapConfig, Zone

class MapGraph:
    """Expose the start, end, and connections of a parsed map."""

    def __init__(self, config: MapConfig) -> None:
        self.start = next(
            zone for zone in config.zones if zone.hub_type == "start_hub"
        )
        self.end = next(
            zone for zone in config.zones if zone.hub_type == "end_hub"
        )

        self._neighbors: dict[str, list[tuple[Zone, FlightPath]]] = {
            zone.name: [] for zone in config.zones
        }

        self.zones = {zone.name: zone for zone in config.zones}

        for path in config.connections:
            origin = path.home
            destination = path.destiny

            self._neighbors[origin.name].append((destination, path))
            if origin.name != destination.name:
                self._neighbors[destination.name].append((origin, path))

    def neighbors(self, zone_name: str) -> list[tuple[Zone, FlightPath]]:
        """Return the neighboring zones and their connections."""
        return self._neighbors[zone_name]