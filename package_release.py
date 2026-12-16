"""Build local and CI archives using only tracked files at HEAD."""

import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def main():
    root = Path(__file__).resolve().parent
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    subprocess.run(
        [
            "git",
            "archive",
            "--format=zip",
            "--prefix=t3-feierabend/",
            "-o",
            str(dist / "t3-feierabend.zip"),
            "HEAD",
        ],
        cwd=root,
        check=True,
    )
    with (
        ZipFile(dist / "t3-feierabend.zip") as source,
        ZipFile(dist / "t3-feierabend-extension.zip", "w", ZIP_DEFLATED) as extension,
    ):
        for name in source.namelist():
            if name.startswith("t3-feierabend/extension/") and not name.endswith("/"):
                extension.writestr(
                    name.removeprefix("t3-feierabend/extension/"), source.read(name)
                )
        extension.writestr("LICENSE", source.read("t3-feierabend/LICENSE"))
        extension.writestr(
            "INSTALL.txt",
            "t3-feierabend · Wiener Linien\nLoad this folder unpacked at chrome://extensions in Developer mode.\nRefresh your T3 chat on localhost:3773 and click ... > Add connection.\nData: Wiener Linien Open Data (CC BY), https://www.wienerlinien.at/open-data\n",
        )
        if "manifest.json" not in extension.namelist():
            raise ValueError("Missing extension manifest")


if __name__ == "__main__":
    main()
