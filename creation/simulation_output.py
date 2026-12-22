from .cooperation import Action
from .map_graph import MapGraph


class SimulationOutput:
    """Manage the presentation of drone movements."""

    COLORS = {
        "red": (255, 0, 0),
        "green": (0, 255, 0),
        "blue": (0, 128, 255),
        "yellow": (255, 255, 0),
        "orange": (255, 165, 0),
        "purple": (128, 0, 128),
        "cyan": (0, 255, 255),
        "black": (0, 0, 0),
        "brown": (205, 133, 80),
        "crimson": (255, 65, 110),
        "darkred": (220, 75, 65),
        "gold": (255, 215, 0),
        "lime": (170, 255, 0),
        "magenta": (255, 0, 255),
        "maroon": (190, 90, 120),
        "violet": (238, 130, 238),
        "rainbow": (0, 0, 0),
    }
    RESET = "\033[0m"

    def __init__(
            self,
            plans: dict[int, list[Action]],
            graph: MapGraph,
            ) -> None:

        self.plans = plans
        self.graph = graph

    def colorize(self, text: str, color: str | None) -> str:
        if color is None or color not in self.COLORS:
            return text

        if color == "rainbow":
            palette = (
                "red", "orange", "yellow", "green",
                "cyan", "blue", "violet"
            )

            letters = []

            for i, char in enumerate(text):
                name = palette[i % len(palette)]
                letters.append(self.colorize(char, name))

            return "".join(letters)

        elif color == "black":
            start_color = "\033[48;2;230;230;230m"
        else:
            r, g, b = self.COLORS[color]
            start_color = f"\033[38;2;{r};{g};{b}m"

        return start_color + text + self.RESET

    def format_turns(self, use_color: bool = False) -> list[str]:
        """Format the planned drone movements, one line per turn."""
        events: dict[int, list[str]] = {}

        for drone_id in sorted(self.plans):
            for action in self.plans[drone_id]:
                link = action.link
                if link is None:
                    continue

                color = None
                if use_color:
                    color = self.graph.zones[action.destination].color

                if action.arrive - action.depart == 2:
                    connection = f"{link.home.name}-{link.destiny.name}"
                    events.setdefault(action.depart + 1, []).append(
                        self.colorize(f"D{drone_id}-{connection}", color)
                    )

                events.setdefault(action.arrive, []).append(
                    self.colorize(f"D{drone_id}-{action.destination}", color)
                )

        last_turn = max(events, default=0)
        return [
            " ".join(events.get(turn, []))
            for turn in range(1, last_turn + 1)
        ]