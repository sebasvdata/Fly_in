from heapq import heappop, heappush
from collections import Counter

from .map_graph import MapGraph
from .map_base import Zone


class Pathfinder:
    """Find a minimum-turn route through a map."""

    def __init__(self, graph: MapGraph):
        self.graph = graph


    @staticmethod
    def entry_cost(zone: Zone) -> int:
        """Return the cost of entering a traversable zone."""
        return 2 if zone.zone == "restricted" else 1

    def reverse_finder(self) -> dict[str, int]:
        """Compute static turn distances with reverse Dijkstra."""
        goal = self.graph.end
        if goal.zone == "blocked":
            return {}

        distances = {goal.name: 0}
        queue = [(0, goal.name)]

        while queue:
            cost, current = heappop(queue)
            if cost != distances[current]:
                continue

            candidate = cost + self.entry_cost(self.graph.zones[current])
            for previous, _ in self.graph.neighbors(current):
                if previous.zone == "blocked":
                    continue

                old = distances.get(previous.name)
                if old is None or candidate < old:
                    distances[previous.name] = candidate
                    heappush(queue, (candidate, previous.name))

        return distances
