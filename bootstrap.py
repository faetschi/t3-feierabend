"""Download the public source archive and run the setup menu from a temporary copy."""

import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

URL = "https://codeload.github.com/faetschi/t3-feierabend/zip/refs/heads/main"


def main():
    if sys.version_info < (3, 11):
        sys.exit("Use Python 3.11 or newer.")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.zip"
        with urllib.request.urlopen(URL, timeout=30) as response:
            archive.write_bytes(response.read())
        with zipfile.ZipFile(archive) as source:
            source.extractall(tmp)
        script = Path(tmp) / "t3-feierabend-main/setup_feierabend.py"
        # The pipe supplies this program. Read menu choices from the terminal.
        with open("CONIN$" if os.name == "nt" else "/dev/tty") as terminal:
            return subprocess.call([sys.executable, str(script)], stdin=terminal)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, zipfile.BadZipFile) as error:
        sys.exit(f"Setup failed: {error}")
