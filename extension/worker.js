// Only the extension worker talks to Wiener Linien. No T3 credentials or content leave the page.
const api = "https://www.wienerlinien.at/ogd_realtime/";
async function get(path) {
  const response = await fetch(api + path, {
    credentials: "omit",
    cache: "no-store",
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw Error("Wiener Linien returned " + response.status);
  return response;
}
async function csv(name) {
  const text = await (
    await get("doku/ogd/wienerlinien-ogd-" + name + ".csv")
  ).text();
  return text
    .trim()
    .split(/\r?\n/)
    .slice(1)
    .map((row) => row.split(";"));
}
async function catalog() {
  const [lines, stops, paths] = await Promise.all(
    ["linien", "haltepunkte", "fahrwegverlaeufe"].map(csv),
  );
  const types = {
    ptMetro: "U-Bahn",
    ptTram: "Tram",
    ptBusCity: "Bus",
    ptBusNight: "Night bus",
    ptRufBus: "Bus",
  };
  const byId = new Map(stops.map(([id, diva, name]) => [id, { diva, name }]));
  const routes = new Map();
  for (const [id, line, , , type] of lines)
    if (types[type]) routes.set(id, { line, mode: types[type], stations: {} });
  for (const [id, , , stop] of paths) {
    const route = routes.get(id),
      station = byId.get(stop);
    if (route && station?.diva) route.stations[station.diva] = station.name;
  }
  const unique = new Map();
  for (const route of routes.values()) {
    const existing = unique.get(route.line);
    if (existing) Object.assign(existing.stations, route.stations);
    else if (Object.keys(route.stations).length) unique.set(route.line, route);
  }
  return [...unique.values()];
}
let cached;
async function monitor(params) {
  const { message, data } = await (await get("monitor?" + params)).json();
  const server = Date.parse(message.serverTime);
  if (
    message.messageCode !== 1 ||
    !Number.isFinite(server) ||
    Math.abs(Date.now() - server) > 75000
  )
    throw Error("No fresh departure data");
  return data.monitors.flatMap((m) =>
    m.lines.map((l) => ({
      ...l,
      stopId: Number(m.locationStop.properties.attributes.rbl),
    })),
  );
}
async function request({ action, diva, line, config }) {
  if (action === "catalog") {
    if (!cached || Date.now() - cached.time > 6 * 3600000)
      cached = {
        time: Date.now(),
        data: catalog().catch((e) => {
          cached = null;
          throw e;
        }),
      };
    return cached.data;
  }
  if (action === "directions") {
    const lines = await monitor(new URLSearchParams({ diva }));
    return lines
      .filter((l) => l.name === line)
      .map((l) => ({ stopId: l.stopId, direction: l.towards }));
  }
  if (action !== "departures") throw Error("Unknown action");
  const params = new URLSearchParams();
  for (const id of new Set(config.routes.map((r) => r.stopId)))
    params.append("stopId", id);
  const lines = await monitor(params);
  return config.routes.map((r) =>
    lines
      .filter((l) => l.stopId === r.stopId)
      .flatMap((l) =>
        l.departures.departure.flatMap(({ vehicle, departureTime: t }) => {
          const v = { ...l, ...vehicle };
          if (
            v.name.toLowerCase() !== r.line.toLowerCase() ||
            v.towards.toLowerCase() !== r.direction.toLowerCase() ||
            t.countdown < 0
          )
            return [];
          const planned = Date.parse(t.timePlanned),
            arrival = Date.parse(t.timeReal || t.timePlanned);
          const status = !t.timeReal
            ? "scheduled"
            : arrival - planned >= config.lateAfterSeconds * 1000
              ? "late"
              : "on";
          return [{ minutes: t.countdown, arrival, status }];
        }),
      )
      .sort((a, b) => a.arrival - b.arrival)
      .slice(0, 2),
  );
}
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  request(message).then(
    (result) => reply({ result }),
    (error) => reply({ error: error.message }),
  );
  return true;
});
