import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import web


class Web(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as tmp:
            client = Path(tmp)
            index = client / "index.html"
            original = b"<body>t3code:\r\n</body>"
            index.write_bytes(original)
            for _ in range(2):
                web.patch(client, web.build(None, 3774))
            self.assertEqual(index.read_bytes().count(web.TAG.encode()), 1)
            web.patch(client, None)
            self.assertEqual(index.read_bytes(), original)
            self.assertFalse((client / "t3-feierabend.js").exists())
            index.write_bytes(b"<body>another app</body>")
            with self.assertRaises(ValueError):
                web.patch(client, web.MARKER)

    def test_only_transit_data(self):
        self.assertTrue(web.MONITOR.fullmatch("/monitor?stopId=113&stopId=2915"))
        self.assertTrue(web.MONITOR.fullmatch("/monitor?diva=60201025"))
        self.assertFalse(web.MONITOR.fullmatch("/monitor?stopId=113&other=1"))
        self.assertFalse(web.CATALOG.fullmatch("/doku/ogd/unknown.csv"))

    def test_local_directory_and_both_directions(self):
        with TemporaryDirectory() as tmp:
            client = Path(tmp)
            data = "StopID;DIVA;StopText\n113;60201025;Plößlgasse\n"
            with patch.object(web.transit, "get", return_value=data) as get:
                web.catalog(client)
                web.catalog(client)
                self.assertEqual(get.call_count, 3)
            settings = {"routes": [{"stopId": 113}]}
            with patch.object(web.transit, "monitors", return_value={}) as monitor:
                web.snapshot(client, settings)
                monitor.assert_called_once_with({"diva": "60201025"})
            self.assertEqual(
                json.loads((client / "t3-feierabend-monitor.json").read_text())[
                    "station"
                ],
                "60201025",
            )
