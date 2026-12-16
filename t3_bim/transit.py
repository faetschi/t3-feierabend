"""Wiener Linien open data. One monitor request per refresh, even for shared platforms."""

import csv
import json
import subprocess
from datetime import datetime
from urllib.parse import urlencode

API = "https://www.wienerlinien.at/ogd_realtime/"


def get(path):
    return subprocess.check_output(
        ["curl", "-fsS", "--max-time", "5", API + path]
    ).decode("utf-8-sig")


def monitors(params):
    data = json.loads(get("monitor?" + urlencode(params, doseq=True)))
    if data["message"]["messageCode"] != 1:
        raise ValueError(data["message"]["value"])
    return data


def fetch(config):
    return monitors({"stopId": list(dict.fromkeys(r.stopId for r in config.routes))})


def lines(data):
    for monitor in data["data"]["monitors"]:
        stop = monitor["locationStop"]["properties"]
        for line in monitor["lines"]:
            yield int(stop["attributes"]["rbl"]), line


def search(query):
    rows = csv.DictReader(
        get("doku/ogd/wienerlinien-ogd-haltestellen.csv").splitlines(), delimiter=";"
    )
    matches = [r for r in rows if query.casefold() in r["PlatformText"].casefold()]
    exact = [r for r in matches if r["PlatformText"].casefold() == query.casefold()]
    if not matches:
        raise ValueError("No matching station")
    if len(exact or matches) > 1:
        return sorted({r["PlatformText"] for r in matches})
    stop = (exact or matches)[0]
    return [
        {
            "stopId": i,
            "line": line["name"],
            "direction": line["towards"],
            "label": stop["PlatformText"],
        }
        for i, line in lines(monitors({"diva": stop["DIVA"]}))
    ]


def departures(data, config, now):
    stamp = datetime.fromisoformat(data["message"]["serverTime"])
    if abs((now - stamp).total_seconds()) > 75:
        raise ValueError("Stale monitor response")
    result = []
    for route in config.routes:
        trips = []
        for stop, line in lines(data):
            if stop != route.stopId:
                continue
            for entry in line["departures"]["departure"]:
                vehicle = {**line, **(entry.get("vehicle") or {})}
                if (
                    vehicle["name"].casefold() != route.line.casefold()
                    or vehicle["towards"].casefold() != route.direction.casefold()
                ):
                    continue
                times = entry["departureTime"]
                minutes = int(times["countdown"])
                if minutes < 0:
                    continue
                planned = datetime.fromisoformat(times["timePlanned"])
                real = times.get("timeReal")
                arrival = datetime.fromisoformat(real) if real else planned
                status = "scheduled"
                if real:
                    status = (
                        "late"
                        if (arrival - planned).total_seconds()
                        >= config.lateAfterSeconds
                        else "on"
                    )
                trips.append((arrival, minutes, status))
        result.append([(m, s) for _, m, s in sorted(trips)[:2]])
    return result
