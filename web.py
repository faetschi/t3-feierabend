"""Install a reversible, local-only T3 web client add-on and Wiener Linien data relay."""

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile

from t3_feierabend import config, transit
from t3_feierabend.process import HOME, Worker

ROOT = Path(__file__).resolve().parent
APP = HOME / "tools/t3-feierabend-web"
RUNTIME = HOME / "runtime/versions"
service = Worker(APP / "web.py")
SETTINGS = APP / "settings.json"
TAG = '<script defer src="/t3-feierabend.js" data-t3-feierabend></script>'
MARKER = b"/* t3-feierabend managed web client */"
CATALOG = re.compile(
    r"/doku/ogd/wienerlinien-ogd-(linien|haltepunkte|fahrwegverlaeufe)\.csv"
)
MONITOR = re.compile(
    r"/monitor\?(?:diva=[0-9]{8}|stopId=[0-9]{1,6}(?:&stopId=[0-9]{1,6}){0,3})"
)


def active_client():
    info = json.loads((HOME / "userdata/server-runtime.json").read_text())
    binary = Path(f"/proc/{int(info['pid'])}/exe").resolve(strict=True)
    if binary.name != "t3" or binary.parent.parent != RUNTIME.resolve():
        raise ValueError("Expected the T3 CLI binary in T3CODE_HOME/runtime/versions")
    client = binary.parent / "client"
    if client.is_symlink() or not (client / "index.html").is_file():
        raise ValueError("Expected the T3 CLI web client directory")
    return client, int(info["port"])


def atomic_write(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    tmp = Path(tmp.name)
    tmp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
    tmp.replace(path)


def patch(client, bundle):
    index = client / "index.html"
    script = client / "t3-feierabend.js"
    original = index.read_bytes()
    if script.exists() and not script.read_bytes().startswith(MARKER):
        raise ValueError("Existing t3-feierabend.js is not managed by this installer")
    if bundle is None:
        if TAG.encode() in original:
            atomic_write(index, original.replace(TAG.encode(), b""))
        script.unlink(missing_ok=True)
        (client / "t3-feierabend-monitor.json").unlink(missing_ok=True)
        (client / "t3-feierabend-catalog.json").unlink(missing_ok=True)
        return
    if original.count(b"</body>") != 1 or b"t3code:" not in original:
        raise ValueError("Unrecognized T3 client. No changes made.")
    atomic_write(script, bundle)
    if TAG.encode() not in original:
        atomic_write(index, original.replace(b"</body>", TAG.encode() + b"</body>"))


def build(defaults, port):
    css = (ROOT / "extension/layout.css").read_text()
    files = ["extension/transit.js", "extension/picker.js", "web/client.js"]
    js = "\n".join((ROOT / path).read_text() for path in files)
    return (
        MARKER
        + f"""
(()=>{{
const style=document.createElement("style");
style.textContent={json.dumps(css)};
document.head.append(style);
{js}
startWebFeierabend({json.dumps(defaults)}, {port});
}})();
""".encode()
    )


class Relay(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        origin = self.headers.get("Origin")
        if origin not in self.server.origins:
            return self.send_error(403)
        if not (CATALOG.fullmatch(self.path) or MONITOR.fullmatch(self.path)):
            return self.send_error(404)
        try:
            body = transit.get(self.path[1:]).encode()
            status = 200
        except (OSError, ValueError, subprocess.SubprocessError):
            body = b"Data unavailable"
            status = 502
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # A hidden or reloaded tab may abandon an in-flight response.
            pass


def catalog(client):
    """Keep the public stop directory on the same origin as the T3 page."""
    target = client / "t3-feierabend-catalog.json"
    try:
        if target.is_file() and time.time() - target.stat().st_mtime < 21600:
            return
        tables = {}
        for name in ("linien", "haltepunkte", "fahrwegverlaeufe"):
            path = f"doku/ogd/wienerlinien-ogd-{name}.csv"
            tables[path] = transit.get(path)
        stops = tables["doku/ogd/wienerlinien-ogd-haltepunkte.csv"]
        stations = {
            s["StopID"]: s["DIVA"]
            for s in csv.DictReader(stops.splitlines(), delimiter=";")
            if s["DIVA"]
        }
        atomic_write(
            target,
            json.dumps(
                {"tables": tables, "stations": stations}, ensure_ascii=False
            ).encode(),
        )
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print("Station catalog unavailable:", error, file=sys.stderr, flush=True)


def snapshot(client, defaults):
    """Serve the configured platforms through T3 even without port forwarding."""
    ids = list(dict.fromkeys(r["stopId"] for r in defaults["routes"]))
    try:
        params = {"stopId": ids}
        directory = client / "t3-feierabend-catalog.json"
        if len(ids) == 1 and directory.exists():
            station = json.loads(directory.read_text())["stations"].get(str(ids[0]))
            if station:
                params = {"diva": station}
        data = transit.monitors(params)
        data["station"] = params.get("diva")
        atomic_write(client / "t3-feierabend-monitor.json", json.dumps(data).encode())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print("Default departures unavailable:", error, file=sys.stderr, flush=True)


def serve():
    settings = json.loads(SETTINGS.read_text())
    defaults = settings["defaults"]
    next_refresh = 0
    pending = None
    next_catalog = 0
    with (
        ThreadPoolExecutor(max_workers=2) as pool,
        ThreadingHTTPServer(("127.0.0.1", settings["port"]), Relay) as server,
    ):
        server.timeout = 0.5
        server.origins = set()
        current = None
        last_error = None
        check_at = 0
        while not service.stopping.exists():
            if time.monotonic() >= check_at:
                check_at = time.monotonic() + 3
                try:
                    client, port = active_client()
                    if (client, port) != current:
                        patch(client, (APP / "bundle.js").read_bytes())
                        server.origins = {
                            f"http://{host}:{port}"
                            for host in ("localhost", "127.0.0.1")
                        }
                        current = (client, port)
                        next_catalog = next_refresh = 0
                        last_error = None
                except (OSError, ValueError, KeyError) as error:
                    current = None
                    if str(error) != last_error:
                        print("Waiting for T3:", error, file=sys.stderr, flush=True)
                        last_error = str(error)
            if current and time.monotonic() >= next_catalog:
                pool.submit(catalog, current[0])
                next_catalog = time.monotonic() + 300
            if (
                defaults
                and current
                and time.monotonic() >= next_refresh
                and (pending is None or pending.done())
            ):
                next_refresh = time.monotonic() + defaults["refreshSeconds"]
                pending = pool.submit(snapshot, current[0], defaults)
            server.handle_request()


def install(args):
    if args.port is None:
        args.port = (
            json.loads(SETTINGS.read_text())["port"] if SETTINGS.exists() else 3774
        )
    if not shutil.which("curl") or not 1024 <= args.port <= 65535:
        raise ValueError("Requires curl and a relay port between 1024 and 65535")
    try:
        client, port = active_client()
    except FileNotFoundError:
        if not args.wait_for_t3:
            raise
        client, port = None, None
    if port == args.port:
        raise ValueError("Relay port must differ from T3 port")
    if args.config:
        from dataclasses import asdict

        defaults = asdict(config.load(args.config))
    elif SETTINGS.exists():
        defaults = json.loads(SETTINGS.read_text())["defaults"]
    else:
        defaults = None
    bundle = build(defaults, args.port)
    APP.mkdir(exist_ok=True, parents=True)
    service.stop()
    (APP / "t3_feierabend").mkdir(exist_ok=True)
    for name in (
        "web.py",
        "t3_feierabend/__init__.py",
        "t3_feierabend/config.py",
        "t3_feierabend/transit.py",
        "t3_feierabend/process.py",
    ):
        shutil.copyfile(ROOT / name, APP / name)
    atomic_write(APP / "bundle.js", bundle)
    atomic_write(SETTINGS, json.dumps(dict(port=args.port, defaults=defaults)).encode())
    service.start()
    if client is None:
        print(f"Installed. Waiting for T3. Forward localhost:{args.port} if needed.")
        return
    for _ in range(40):
        if (
            (client / "t3-feierabend.js").exists()
            and (client / "t3-feierabend.js").read_bytes() == bundle
            and TAG.encode() in (client / "index.html").read_bytes()
        ):
            print(f"Installed. Forward localhost:{args.port} if needed and reload T3.")
            return
        time.sleep(0.1)
    raise RuntimeError(f"Check {service.log}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["install", "start", "run", "stop", "uninstall"]
    )
    parser.add_argument("--wait-for-t3", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    if args.command == "install":
        install(args)
    elif not SETTINGS.exists():
        parser.error("Run python3 web.py install from the repository first")
    elif args.command == "run":
        service.run(serve)
    elif args.command == "start":
        service.start()
    else:
        service.stop()
        if args.command == "uninstall":
            for client in RUNTIME.glob("*/client"):
                if (client / "t3-feierabend.js").exists() and (
                    client / "t3-feierabend.js"
                ).read_bytes().startswith(MARKER):
                    patch(client, None)
            SETTINGS.unlink()
            (APP / "bundle.js").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
