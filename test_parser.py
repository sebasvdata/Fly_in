from pathlib import Path
from unittest import TestCase
from tempfile import TemporaryDirectory

from creation.conf_validator import ReadMap, parse_zone


class TestMapParser(TestCase):
    def test_basic_capacity(self) -> None:
        """Read zone and connection capacities from the example map."""
        maps_dir = Path(__file__).resolve().parent / "maps"
        config = ReadMap(
            str(maps_dir / "easy" / "03_basic_capacity.txt")
            ).config

        self.assertEqual(config.nb_drones, 4)
        self.assertEqual(len(config.zones), 4)
        self.assertEqual(len(config.connections), 3)

        path = config.connections[0]
        self.assertEqual(path.home.name, "start")
        self.assertEqual(path.destiny.name, "bottleneck")
        self.assertEqual(path.destiny.max_drones, 2)
        self.assertEqual(path.max_capacity, 4)

    def test_linear_path(self):
        """Read zone and connection capacities from the example map."""
        maps_dir = Path(__file__).resolve().parent / "maps"
        config = ReadMap(
            str(maps_dir / "easy" / "01_linear_path.txt")
            ).config

        self.assertEqual(config.nb_drones, 2)
        self.assertEqual(len(config.zones), 4)
        self.assertEqual(len(config.connections), 3)

        path = config.connections[0]
        self.assertEqual(path.home.name, "start")
        self.assertEqual(path.destiny.name, "waypoint1")
        self.assertEqual(path.max_capacity, 1)

    def test_rejects_reversed_connection(self) -> None:
        """Reject a connection already declared in the opposite direction."""
        content = (
            "nb_drones: 1\n"
            "start_hub: start 0 0\n"
            "end_hub: goal 1 0\n"
            "connection: start-goal\n"
            "connection: goal-start\n"
        )

        with TemporaryDirectory() as directory:
            map_file = Path(directory) / "duplicate.txt"
            map_file.write_text(content, encoding="utf-8")

            with self.assertRaises(ValueError) as caught:
                ReadMap(str(map_file))

        self.assertIn("Line 5:", str(caught.exception))
        self.assertIn("duplicate connection", str(caught.exception))

    def test_rejects_unknown_zone_type(self) -> None:
        """Report the line and invalid zone type."""
        value = "path_a 2 1 [color=blue zone=restricte]"

        with self.assertRaises(ValueError) as caught:
            parse_zone(6, "hub", value)

        message = str(caught.exception)
        self.assertIn("Line 6:", message)
        self.assertIn("restricte", message)