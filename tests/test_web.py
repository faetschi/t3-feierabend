import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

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
            self.assertFalse((client / "t3-bim.js").exists())
            index.write_bytes(b"<body>another app</body>")
            with self.assertRaises(ValueError):
                web.patch(client, web.MARKER)

    def test_only_transit_data(self):
        self.assertTrue(web.MONITOR.fullmatch("/monitor?stopId=113&stopId=2915"))
        self.assertTrue(web.MONITOR.fullmatch("/monitor?diva=60201025"))
        self.assertFalse(web.MONITOR.fullmatch("/monitor?stopId=113&other=1"))
        self.assertFalse(web.CATALOG.fullmatch("/doku/ogd/unknown.csv"))
