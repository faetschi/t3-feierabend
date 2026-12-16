"""Publish an independent environment theme and manage one worker per T3 home."""

import fcntl
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import config, render, transit

HOME = Path(os.environ.get("T3CODE_HOME", Path.home() / ".t3")).expanduser().resolve()
APP = HOME / "tools/t3-bim"
SETTINGS = APP / "config.json"
PROGRAM = APP / "t3-bim"
THEMES = HOME / "userdata/themes"
OUTPUT = THEMES / "t3-bim.json"
LOCK = APP / "worker.lock"
STOP = APP / "stop"
LOG = APP / "worker.log"
NAME = "T3 Bim · Wiener Linien"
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


def running():
    with LOCK.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False


def server_active():
    try:
        pid = json.loads((HOME / "userdata/server-runtime.json").read_text())["pid"]
        os.kill(pid, 0)
        return True
    except ERRORS:
        return False


def worker():
    with LOCK.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        last_error = None
        active = False
        while not STOP.exists():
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
            while not STOP.exists() and time.monotonic() - started < interval:
                time.sleep(0.2)


def start():
    if running():
        return
    settings = config.load(SETTINGS)
    publish(settings, [[] for _ in settings.routes])
    STOP.unlink(missing_ok=True)
    with LOG.open("a") as log:
        proc = subprocess.Popen(
            [sys.executable, str(PROGRAM), "run"],
            cwd=APP,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
        )
    for _ in range(50):
        time.sleep(0.1)
        if running():
            return
        if proc.poll() is not None:
            break
    raise RuntimeError(f"Could not start worker. See {LOG}")


def stop():
    STOP.touch()
    for _ in range(80):
        if not running():
            return
        time.sleep(0.1)
    raise RuntimeError("Worker is still running")
