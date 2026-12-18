from .cooperation import Action


class SimulationOutput:
    """Manage the presentation of drone movements."""

    def __init__(self, plans: dict[int, list[Action]]) -> None:
        self.plans = plans

    def format_turns(self) -> list[str]:
        """Format the planned drone movements, one line per turn."""
        events: dict[int, list[str]] = {}

        for drone_id in sorted(self.plans):
            for action in self.plans[drone_id]:
                link = action.link
                if link is None:
                    continue

                if action.arrive - action.depart == 2:
                    connection = f"{link.home.name}-{link.destiny.name}"
                    events.setdefault(action.depart + 1, []).append(
                        f"D{drone_id}-{connection}"
                    )

                events.setdefault(action.arrive, []).append(
                    f"D{drone_id}-{action.destination}"
                )

        last_turn = max(events, default=0)
        return [
            " ".join(events.get(turn, []))
            for turn in range(1, last_turn + 1)
        ]