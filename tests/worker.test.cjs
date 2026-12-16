const { test } = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
function worker(fetch) {
  let listener;
  const chrome = {
    runtime: {
      onMessage: {
        addListener: (fn) => {
          listener = fn;
        },
      },
    },
  };
  vm.runInNewContext(
    fs.readFileSync("extension/transit.js", "utf8") +
      "\n" +
      fs.readFileSync("extension/worker.js", "utf8"),
    {
      importScripts: () => {},
      chrome,
      fetch,
      AbortSignal,
      URLSearchParams,
    },
  );
  return (message) => new Promise((resolve) => listener(message, {}, resolve));
}
test("Filters stations by line and normalizes duplicate service patterns", async () => {
  const csv = {
    linien: "1;U6;;;ptMetro\n2;13A;;;ptBusCity\n3;U6;;;ptMetro",
    haltepunkte: "9;6020;Westbahnhof\n10;6021;Neubaugasse",
    fahrwegverlaeufe: "1;1;0;9\n2;1;0;10\n3;1;0;9",
  };
  const ask = worker(
    async (url) =>
      new Response("header\n" + csv[url.split("-").pop().split(".")[0]]),
  );
  const { result } = await ask({ action: "catalog" });
  assert.equal(result.length, 2);
  assert.equal(result[0].stations["6020"], "Westbahnhof");
  assert.equal(result[0].stations["6021"], undefined);
});
test("One request, route order, shared platforms and vehicle overrides", async () => {
  let requests = 0;
  const time = new Date().toISOString();
  const entry = (countdown, vehicle) => ({
    vehicle,
    departureTime: {
      countdown,
      timePlanned: time,
      timeReal: new Date(Date.parse(time) + 60000).toISOString(),
    },
  });
  const ask = worker(async (url) => {
    requests++;
    assert.equal(new URL(url).search, "?stopId=113");
    return Response.json({
      message: { messageCode: 1, serverTime: time },
      data: {
        monitors: [
          {
            locationStop: { properties: { attributes: { rbl: 113 } } },
            lines: [
              {
                name: "D",
                towards: "North",
                departures: {
                  departure: [
                    entry(0),
                    entry(5, { towards: "South" }),
                    entry(9),
                  ],
                },
              },
            ],
          },
        ],
      },
    });
  });
  const routes = ["South", "North"].map((direction) => ({
    direction,
    line: "D",
    stopId: 113,
  }));
  const { result } = await ask({
    action: "departures",
    config: { routes, lateAfterSeconds: 60 },
  });
  assert.equal(requests, 1);
  assert.equal(result[0][0].minutes, 5);
  assert.equal(result[1].length, 2);
  assert.equal(result[1][0].minutes, 0);
  assert.equal(result[1][0].status, "late");
});
