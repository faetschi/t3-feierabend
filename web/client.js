// Runs in the T3 page. All scripts come from the installed client, never from the data relay.
function startWebFeierabend(defaults, port) {
  if (!["localhost", "127.0.0.1"].includes(location.hostname)) return;
  const key = "t3-feierabend:config:1";
  // Preserve selections saved before the project was renamed.
  const previous = localStorage.getItem("t3-bim:config:1");
  if (previous !== null && localStorage.getItem(key) === null) {
    localStorage.setItem(key, previous);
  }
  let notify;
  const load = () => JSON.parse(localStorage.getItem(key)) ?? defaults;
  let directory;
  async function localData(path) {
    if (path.startsWith("doku/")) {
      if (!directory || Date.now() - directory.time > 21600000) {
        directory = {
          time: Date.now(),
          data: fetch("/t3-feierabend-catalog.json")
            .then((r) => r.json())
            .catch(() => {
              directory = null;
              return null;
            }),
        };
      }
      const table = (await directory.data)?.tables[path];
      return table ? new Response(table) : null;
    }
    if (!defaults?.routes?.length) return null;
    const cached = await fetch("/t3-feierabend-monitor.json", { cache: "no-store" });
    const stamp = Date.parse(cached.headers.get("last-modified"));
    if (
      !cached.ok ||
      !cached.headers.get("content-type")?.includes("application/json") ||
      !(Date.now() - stamp < defaults.refreshSeconds * 3000)
    )
      return null;
    const params = new URLSearchParams(path.split("?")[1]);
    const data = await cached.clone().json();
    if (params.has("diva"))
      return data.station === params.get("diva") ? cached : null;
    const ids = new Set(
      data.data.monitors.map((m) =>
        String(m.locationStop.properties.attributes.rbl),
      ),
    );
    return params.getAll("stopId").every((id) => ids.has(id)) ? cached : null;
  }
  const request = createTransit(async (path) => {
    const local = await localData(path).catch(() => null);
    if (local) return local;
    let response;
    try {
      response = await fetch(
        "http://" + location.hostname + ":" + port + "/" + path,
        {
          credentials: "omit",
          cache: "no-store",
          signal: AbortSignal.timeout(9000),
        },
      );
    } catch {
      throw Error(
        "Cannot reach t3-feierabend. Check the helper and localhost port " +
          port +
          ".",
      );
    }
    if (!response.ok)
      throw Error("Departure data unavailable (" + response.status + ")");
    return response;
  });
  mountFeierabend({
    load,
    save: (config) => {
      localStorage.setItem(key, JSON.stringify(config));
      notify(config);
    },
    subscribe: (fn) => {
      notify = fn;
      window.addEventListener("storage", (e) => {
        if (e.key === key) fn(load());
      });
    },
    request: async (message) => ({ result: await request(message) }),
  });
}
