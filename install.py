"""Install a self-contained executable without pip, root or changes to T3's runtime."""

import argparse
import shutil
import sys
import zipfile
from pathlib import Path

from t3_feierabend import config
from t3_feierabend import runtime as rt

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config", type=Path, help="Initial JSON file for a new installation"
    )
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Use Python 3.11 or later")
    for command in ("curl", "t3"):
        if not shutil.which(command):
            parser.error(f"{command} is required on PATH")
    rt.APP.mkdir(parents=True, exist_ok=True)
    if rt.SETTINGS.exists() and args.config:
        parser.error(f"Edit {rt.SETTINGS} directly instead of overwriting it")
    src = rt.SETTINGS if rt.SETTINGS.exists() else args.config or ROOT / "example.json"
    try:
        settings = config.load(src)
        rt.theme(settings, [[] for _ in settings.routes])
        if not rt.SETTINGS.exists():
            shutil.copyfile(src, rt.SETTINGS)
        tmp = rt.APP / "t3-feierabend.tmp"
        tmp.write_bytes(b"#!/usr/bin/env python3\n")
        with zipfile.ZipFile(tmp, "a") as archive:
            for path in sorted((ROOT / "t3_feierabend").glob("*.py")):
                archive.write(path, path.relative_to(ROOT))
            archive.writestr(
                "__main__.py", "from t3_feierabend.cli import main\nmain()\n"
            )
        tmp.chmod(0o755)
        rt.stop()
        tmp.replace(rt.PROGRAM)
        rt.start()
    except (*rt.ERRORS, RuntimeError) as error:
        parser.error(str(error))
    print(
        f"Select {rt.NAME} in T3 Settings → Appearance.\nEdit {rt.SETTINGS}\nCheck departures with {rt.PROGRAM} check"
    )


if __name__ == "__main__":
    main()
