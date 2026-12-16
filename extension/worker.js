importScripts("transit.js");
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
const request = createTransit(get);
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  request(message).then(
    (result) => reply({ result }),
    (error) => reply({ error: error.message }),
  );
  return true;
});
