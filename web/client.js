// Runs in the T3 page. All scripts come from the installed client, never from the data relay.
function startWebBim(defaults, port) {
  if (!["localhost", "127.0.0.1"].includes(location.hostname)) return;
  const key = "t3-bim:config:1";
  let notify;
  const load = () => JSON.parse(localStorage.getItem(key)) ?? defaults;
  const request = createTransit(async (path) => {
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
        "Cannot reach t3-bim. Check the helper and localhost port " +
          port +
          ".",
      );
    }
    if (!response.ok)
      throw Error("Departure data unavailable (" + response.status + ")");
    return response;
  });
  mountBim({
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
