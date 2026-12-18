from dataclasses import dataclass
from collections import Counter
from heapq import heappop, heappush

from .map_base import FlightPath
from .map_graph import MapGraph
from .path_finder import Pathfinder

@dataclass(frozen=True)
class Action:
    origin: str
    destination: str
    depart: int
    arrive: int
    link: FlightPath | None = None

    @property
    def link_key(self) -> frozenset[str]:
        return frozenset((self.origin, self.destination))


class Reservations:
    """Track zone occupancy and link usage by turn."""

    def __init__(self) -> None:
        self.zones: Counter[tuple[str, int]] = Counter()
        self.links: Counter[tuple[frozenset[str], int]] = Counter()

    def reserve(self, plan: list[Action]) -> None:
        """Reserve the resources used by a chosen plan."""
        for action in plan:
            self.zones[action.destination, action.arrive] += 1
            if action.link is not None:
                self.links[action.link_key, action.depart + 1] += 1

class CooperativePlanner:
    def __init__(self, graph: MapGraph) -> None:
        self.graph = graph
        self.goal = graph.end.name
        self.h = Pathfinder(graph).reverse_finder()

    def search(self,
               initial: tuple[str, int],
               horizon: int,
               reservations: Reservations,
               ) -> list[Action] | None:
        """Find a plan for one drone within the turn limit."""

        zone, turn = initial
        if zone not in self.h or turn > horizon:
            return None

        queue = [(turn + self.h[zone], 0, self.h[zone], initial)]
        seen = {initial}
        previous: dict[tuple[str, int], tuple[tuple[str, int], Action]] = {}

        while queue:
            _, _, _, state = heappop(queue)
            zone, turn = state

            if zone == self.goal:
                plan: list[Action] = []
                while state != initial:
                    state, action = previous[state]
                    plan.append(action)
                plan.reverse()
                return plan

            actions = [Action(zone, zone, turn, turn + 1)]
            for neighbor, link in self.graph.neighbors(zone):
                if neighbor.name not in self.h or neighbor.name == zone:
                    continue
                duration = Pathfinder.entry_cost(neighbor)
                actions.append(
                    Action(zone,neighbor.name, turn, turn + duration, link)
                )

            for action in actions:
                successor = (action.destination, action.arrive)
                if action.arrive > horizon or successor in seen:
                    continue

                target = self.graph.zones[action.destination]
                if (
                    target.hub_type == "hub"
                    and reservations.zones[successor] >= target.max_drones
                ):
                    continue

                if (
                    action.link is not None
                    and reservations.links[action.link_key, action.depart + 1]
                    >= action.link.max_capacity
                ):
                    continue

                seen.add(successor)
                previous[successor] = (state, action)

                h = self.h[target.name]
                priority = -int(target.zone == "priority")
                heappush(queue, (action.arrive + h, priority, h, successor))

        return None

    def plan_full(self, nb_drones: int) -> dict[int, list[Action]]:
        """Plan all drones from the start to the goal."""
        start = self.graph.start.name
        if start not in self.h:
            raise ValueError("No route found")

        horizon = self.h[start] + nb_drones - 1
        table = Reservations()
        plans: dict[int, list[Action]] = {}

        for drone_id in range(1, nb_drones + 1):
            plan = self.search((start, 0), horizon, table)
            if plan is None:
                raise ValueError(f"No plan for D{drone_id} by turn {horizon}")

            table.reserve(plan)
            plans[drone_id] = plan

        return plans
