import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Installation(unittest.TestCase):
    def test_isolated_upgrade_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            app = home / "tools/t3-feierabend"
            program = app / "t3-feierabend"
            themes = home / "userdata/themes"
            themes.mkdir(parents=True)
            base = themes / "sample.json"
            original = json.dumps(
                {"appearance": "dark", "accent": "#ff1100", "css": "/* custom */"}
            )
            base.write_text(original)
            stub = home / "t3"
            stub.write_text("#!/bin/sh\nexit 0\n")
            stub.chmod(0o755)

            def run(*cmd):
                return subprocess.check_output(
                    cmd,
                    text=True,
                    env={
                        **os.environ,
                        "T3CODE_HOME": tmp,
                        "PATH": tmp + os.pathsep + os.environ["PATH"],
                    },
                )

            try:
                run(sys.executable, "install.py")
                self.assertIn("running", run(program, "status"))
                run(program, "start")
                path = app / "config.json"
                edited = json.loads(path.read_text())
                edited["baseTheme"] = "sample"
                path.write_text(json.dumps(edited))
                run(sys.executable, "install.py")
                self.assertEqual(json.loads(path.read_text()), edited)
                output = themes / "t3-feierabend.json"
                self.assertTrue(
                    json.loads(output.read_text())["css"].startswith("/* custom */")
                )
                self.assertEqual(base.read_text(), original)
                run(program, "uninstall")
                self.assertFalse(output.exists())
                self.assertTrue(path.exists())
            finally:
                if program.exists():
                    run(program, "stop")
