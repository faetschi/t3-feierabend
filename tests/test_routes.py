import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

from t3_feierabend import config, render, transit

EXAMPLE = Path(__file__).resolve().parents[1] / "example.json"


class Routes(unittest.TestCase):
    def setUp(self):
        self.c = config.load(EXAMPLE)

    def test_settings(self):
        for invalid in [(), self.c.routes * 2]:
            with self.assertRaises(ValueError):
                config.Config(invalid)
        for setting in (
            {"baseTheme": "../secret"},
            {"baseTheme": "t3-feierabend"},
            {"refreshSeconds": 0},
        ):
            with self.assertRaises(ValueError):
                config.Config(self.c.routes, **setting)

    def test_one_fetch(self):
        with patch.object(transit, "monitors") as request:
            transit.fetch(config.Config(self.c.routes[:2] * 2))
            request.assert_called_once_with({"stopId": [4111, 1212]})

    def test_order_direction_and_delay(self):
        now = datetime.now(UTC)

        def trip(m, delay=None, direction="Leopoldau"):
            plan = now + timedelta(minutes=m)
            t = {"timePlanned": plan.isoformat(), "countdown": m}
            if delay is not None:
                t["timeReal"] = (plan + timedelta(seconds=delay)).isoformat()
            return {"departureTime": t, "vehicle": {"towards": direction}}

        entries = [trip(0, 0, "Oberlaa"), trip(7), trip(2, 60), trip(0, 59)]
        line = {
            "name": "U1",
            "towards": "Leopoldau",
            "departures": {"departure": entries},
        }
        stop = {
            "locationStop": {"properties": {"attributes": {"rbl": 4111}}},
            "lines": [line],
        }
        data = {
            "message": {"serverTime": now.isoformat()},
            "data": {"monitors": [stop]},
        }
        self.assertEqual(
            transit.departures(data, self.c, now),
            [[(0, "on"), (2, "late")], [], [], []],
        )
        del entries[2:]
        self.assertEqual(transit.departures(data, self.c, now)[0], [(7, "scheduled")])
        with self.assertRaises(ValueError):
            transit.departures(data, self.c, now + timedelta(minutes=2))

    def test_optional_direction(self):
        route = config.Route(113, "D", "Nußdorf, Beethovengang", "Plößlgasse")
        rows = [[(2, "on")]]
        hidden = unquote(render.stylesheet(config.Config((route,)), rows, 0))
        shown = unquote(
            render.stylesheet(config.Config((route,), showDirection=True), rows, 0)
        )
        self.assertNotIn("Nußdorf", hidden)
        self.assertIn("Plößlgasse → Nußdorf", shown)
        self.assertNotIn("Beethovengang", shown)
        self.assertIn("translate(237 0)", shown)
        with self.assertRaises(TypeError):
            config.Config((route,), showDirection="false")

    def test_layout(self):
        rows = [[(0, "on"), (12, "late")], [], [], []]
        for dark in (True, False):
            svg = unquote(render.badge(self.c.routes, rows, dark, 4))
            self.assertEqual(svg.count("M-12 5v16"), 3)
            self.assertIn(">*</text>", svg)
            self.assertNotIn("animateTransform", svg)
            self.assertIn(">12</text>", svg)
        self.assertLess(len(render.stylesheet(self.c, rows, 0)), 100000)
        route = config.Route(1, "A&B", "Center", "<g>")
        self.assertIn("&lt;g&gt;", unquote(render.badge([route], [[]], False, 1)))
