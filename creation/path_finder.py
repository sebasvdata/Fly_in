from heapq import heappop, heappush
from collections import Counter

from .map_graph import MapGraph
from .map_base import Zone


class Pathfinder:
    """Find a minimum-turn route through a map."""

    def __init__(self, graph: MapGraph):
        self.graph = graph

    def shortest_path(
            self,
            excluded_zones: frozenset[str] = frozenset(),
            excluded_link: frozenset[str] = frozenset(),
            ) -> tuple[list[str], int] | None:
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
                if neighbor.name in excluded_zones:
                    continue
                if excluded_link and frozenset((current, neighbor.name)) \
                    == excluded_link:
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

class Simulation:
    """Build the turn-by-turn movements for one drone."""
    def __init__(self, graph: MapGraph):
        self.graph = graph

    def simulate_one(self, route: list[str]) -> list[str]:
        """Return one movement line per turn for D1."""
        movements: list[str] = []
        for index in range(len(route) - 1):
            origin = route[index]
            destination = route[index + 1]
            connection = next(
                (
                (neighbor, path)
                for neighbor, path in self.graph.neighbors(origin)
                if neighbor.name == destination
                ),
                None,
                )

            if connection is None:
                raise ValueError(
                    f"No connection from {origin} to {destination}"
                    )

            neighbor, path = connection

            if neighbor.zone == "restricted":
                connection_name = f"{path.home.name}-{path.destiny.name}"
                movements.append(f"D1-{connection_name}")

            movements.append(f"D1-{neighbor.name}")

        return movements

    def simulate_many(self, route: list[str], nb_drones: int) -> list[str]:
        """Simulate all drones on one route through one-turn zones."""
        steps: list[list[str]] = []

        for index in range(len(route) - 1):
            origin = route[index]
            destination = route[index + 1]
            zone, path = next(
                (zone, path)
                for zone, path in self.graph.neighbors(origin)
                if zone.name == destination
            )
            steps.append((zone, path))

        goal_index = len(route) - 1
        positions = dict.fromkeys(range(1, nb_drones + 1), 0)
        in_transit: dict[int, int] = {}
        lines: list[str] = []

        def drone_order_key(drone_id: int) -> tuple[int, int]:
            """Sort drones by descending route position, then by ascending ID."""
            return (-positions[drone_id], drone_id)

        while positions or in_transit:
            occupancy = Counter(positions.values())
            occupancy.update(in_transit.values())
            link_usage = Counter(target - 1 for target in in_transit.values())

            next_positions = positions.copy()
            next_transit: dict[int,int] = {}
            movements: dict[int, str] = {}

            for drone_id, target in in_transit.items():
                movements[drone_id] = route[target]
                if target != goal_index:
                    next_positions[drone_id] = target

            for drone_id in sorted(positions, key=drone_order_key):
                current = positions[drone_id]
                target = current + 1
                zone, path = steps[current]

                if link_usage[current] >= path.max_capacity:
                    continue
                if target != goal_index and \
                    occupancy[target] >= zone.max_drones:
                    continue

                occupancy[current] -= 1
                occupancy[target] += 1
                link_usage[current] += 1

                if zone.zone == "restricted":
                    del next_positions[drone_id]
                    next_transit[drone_id] = target
                    movements[drone_id] = (
                        f"{path.home.name}-{path.destiny.name}"
                    )
                else:
                    movements[drone_id] = route[target]
                    if target == goal_index:
                        del next_positions[drone_id]
                    else:
                        next_positions[drone_id] = target

            positions = next_positions
            in_transit = next_transit
            lines.append(" ".join(
                f"D{drone_id}-{movements[drone_id]}"
                for drone_id in sorted(movements)
            ))

        return lines


    def simulate_two_routes(
            self,
            first_route: list[str],
            second_route: list[str],
            nb_drones: int,
    ) -> list[str]:
        """Choose the quickest split between two independent routes."""
        best_first = self.simulate_many(first_route, nb_drones)
        best_second: list[str] = []
        best_split = nb_drones

        for first_count in range(nb_drones):
            second_count = nb_drones - first_count
            first_turns = self.simulate_many(first_route, first_count)
            second_turns = self.simulate_many(second_route, second_count)

            total_turns = max(len(first_turns), len(second_turns))
            if total_turns < max(len(best_first), len(best_second)):
                best_first = first_turns
                best_second = second_turns
                best_split = first_count

        lines: list[str] = []
        for turn in range(max(len(best_first), len(best_second))):
            movements: list[str] = []

            if turn < len(best_first):
                movements.extend(best_first[turn].split())

            if turn < len(best_second):
                for movement in best_second[turn].split():
                    drone, _, place = movement.partition("-")
                    drone_id = int(drone[1:]) + best_split
                    movements.append(f"D{drone_id}-{place}")

            lines.append(" ".join(movements))

        return lines