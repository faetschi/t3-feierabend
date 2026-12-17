import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from setup_feierabend import profile_text


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = {
            **os.environ,
            "HOME": tmp.name,
            "T3CODE_HOME": str(self.home / "state dir"),
            "PATH": tmp.name + os.pathsep + os.environ["PATH"],
        }
        self.rc = self.home / ".bashrc"
        self.rc.write_text("# existing settings\n")
        cli = self.home / "t3"
        cli.write_text('#!/bin/sh\nprintf "<%s>\\n" "$@"\n')
        cli.chmod(0o755)

    def invoke(self, *args, choice=None):
        return subprocess.check_output(args, text=True, env=self.env, input=choice)

    def test_browser_menu(self):
        for _ in range(2):
            self.invoke(sys.executable, "setup_feierabend.py", choice="2\n")
        target = self.home / ".t3-feierabend/extension"
        for src in Path("extension").iterdir():
            self.assertEqual((target / src.name).read_bytes(), src.read_bytes())
        self.assertEqual(self.rc.read_text(), "# existing settings\n")

    def test_profile(self):
        original = self.rc.read_text()
        cli = profile_text(original, "cli")
        self.assertEqual(profile_text(cli, "cli"), cli)
        theme = profile_text(cli, "theme")
        self.assertIn("/tools/t3-feierabend/t3-feierabend", theme)
        self.assertNotIn("/tools/t3-feierabend-web", theme)
        self.assertEqual(profile_text(theme, "disable"), original)
        for text in ("alias t3=custom", "t3() { true; }", "# >>> t3-feierabend >>>"):
            with self.assertRaises(ValueError):
                profile_text(text, "cli")

    def test_theme_restart(self):
        self.invoke(sys.executable, "setup_feierabend.py", choice="3\n")
        program = Path(self.env["T3CODE_HOME"]) / "tools/t3-feierabend/t3-feierabend"
        self.addCleanup(self.invoke, program, "stop")
        self.invoke(program, "stop")
        self.invoke("bash", "-c", "source ~/.bashrc; t3")
        self.assertIn("running", self.invoke(program, "status"))

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux CLI")
    def test_cli_before_t3_and_after_restart(self):
        app = Path(self.env["T3CODE_HOME"]) / "tools/t3-feierabend-web"
        app.mkdir(parents=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        settings = '{"port": %d, "defaults": null}' % port
        (app / "settings.json").write_text(settings)
        helper = app / "web.py"
        self.invoke(sys.executable, "setup_feierabend.py", "cli")
        self.addCleanup(self.invoke, sys.executable, helper, "stop")
        self.assertEqual((app / "settings.json").read_text(), settings)
        self.invoke(sys.executable, helper, "stop")
        self.assertEqual(
            self.invoke("bash", "-c", 'source ~/.bashrc; t3 serve "two words"'),
            "<serve>\n<two words>\n",
        )
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            pass
        self.invoke(sys.executable, "setup_feierabend.py", "disable")
        self.assertEqual(self.rc.read_text(), "# existing settings\n")
