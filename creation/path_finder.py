from heapq import heappop, heappush

from .map_graph import MapGraph


class Pathfinder:
    """Find a minimum-turn route through a map."""

    def __init__(self, graph: MapGraph):
        self.graph = graph

    def shortest_path(self) -> tuple[list[str], int] | None:
        """Return the route and its turn count, or None if unreachable"""
        start = self.graph.start.name
        end = self.graph.end.name

        best: dict[str, tuple[int, int]] = {start: (0, 0)}
        previous: dict[str, str] = {}
        pending: list[tuple[tuple[int, int], str]] = [((0, 0), start)]

        while pending:
            cost, current = heappop(pending)

            if cost != best[current]:
                continue
            if current == end:
                break

            turns, priority_score = cost

            for neighbor, _ in self.graph.neighbors(current):
                if neighbor.zone == "blocked":
                    continue

                move_cost = 2 if neighbor.zone == "restricted" else 1
                next_cost = (
                    turns + move_cost,
                    priority_score - (1 if neighbor.zone == "priority" else 0)
                )

                known_cost = best.get(neighbor.name)
                if known_cost is None or next_cost < known_cost:
                    best[neighbor.name] = next_cost
                    previous[neighbor.name] = current
                    heappush(pending, (next_cost, neighbor.name))

        if end not in best:
            return None

        route = [end]
        while route[-1] != start:
            route.append(previous[route[-1]])

        route.reverse()
        return route, best[end][0]