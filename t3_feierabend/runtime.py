"""Publish an independent environment theme and manage one worker per T3 home."""

import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import config, render, transit
from .process import HOME, Worker

APP = HOME / "tools/t3-feierabend"
SETTINGS = APP / "config.json"
PROGRAM = APP / "t3-feierabend"
THEMES = HOME / "userdata/themes"
OUTPUT = THEMES / "t3-feierabend.json"
service = Worker(PROGRAM)
running = service.running
stop = service.stop
NAME = "t3-feierabend · Wiener Linien"
ERRORS = (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError)


def theme(settings, rows):
    base = {
        "appearance": "light",
        "canvas": "#ffffff",
        "accent": "#4755ad",
        "variants": {"dark": {"canvas": "#191b20", "accent": "#9fa9ff"}},
    }
    if settings.baseTheme:
        base = json.loads((THEMES / f"{settings.baseTheme}.json").read_text())
    output = {
        k: base[k]
        for k in ("appearance", "canvas", "accent", "colors", "variants")
        if k in base
    }
    if output.get("appearance") not in ("light", "dark"):
        raise ValueError(
            "Expected a T3 environment theme with appearance light or dark"
        )
    css = base.get("css", "") + render.stylesheet(settings, rows, time.time_ns())
    if len(css) > 100000:
        raise ValueError("Combined CSS exceeds T3's 100,000 character limit")
    return dict(output, version=1, name=NAME, css=css)


def publish(settings, rows):
    payload = theme(settings, rows)
    THEMES.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists() and json.loads(OUTPUT.read_text()).get("name") != NAME:
        raise ValueError(f"Refusing to overwrite an unrelated theme at {OUTPUT}")
    with NamedTemporaryFile("w", dir=THEMES, delete=False) as tmp:
        json.dump(payload, tmp, ensure_ascii=False)
    Path(tmp.name).replace(OUTPUT)


def server_active():
    try:
        pid = json.loads((HOME / "userdata/server-runtime.json").read_text())["pid"]
        os.kill(pid, 0)
        return True
    except ERRORS:
        return False


def worker():
    service.run(_poll)


def _poll():
    last_error = None
    active = False
    while not service.stopping.exists():
        started = time.monotonic()
        interval = 5
        try:
            settings = config.load(SETTINGS)
            if server_active():
                interval = settings.refreshSeconds
                rows = transit.departures(
                    transit.fetch(settings), settings, datetime.now(UTC)
                )
                publish(settings, rows)
                active = True
            elif active:
                publish(settings, [[] for _ in settings.routes])
                active = False
            last_error = None
        except ERRORS as error:
            if str(error) != last_error:
                print(time.ctime(), error, file=sys.stderr, flush=True)
                last_error = str(error)
            # Publish dashes immediately on outages. Bad settings expire via CSS.
            if active:
                active = False
                try:
                    publish(settings, [[] for _ in settings.routes])
                except ERRORS:
                    pass
        while not service.stopping.exists() and time.monotonic() - started < interval:
            time.sleep(0.2)


def start():
    if running():
        return
    settings = config.load(SETTINGS)
    publish(settings, [[] for _ in settings.routes])
    service.start()
