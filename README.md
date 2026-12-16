# t3-bim · Wiener Linien

You are an Software Engineer, you daily-drive T3 Code

You just barely missed the Bim when leaving work. You are angry because this is inefficient.

# NO MORE!

See the next departures for up to four Vienna trams, U-Bahn lines or buses in the bottom-right corner of your T3 Code chat. 

- Pick each line, stop and direction independently. 
- The display refreshes every five seconds by default.

![Four example connections in the T3 composer, with a red or green signal beside each live countdown](docs/connections.png)

Choose one installation method. The **T3 web client** and **browser extension** offer the same clickable controls. The **theme helper** is read-only.

## 1. T3 web client

For a local Linux T3 CLI installation, including a devcontainer, start T3 as usual. In a second terminal in the extracted repository, run the following with Python 3.11+ and curl installed.

```sh
python3 web.py install
```

Refresh the T3 tab at `http://localhost:3773`. Open **⋯ → Add connection** in the bottom-right corner. This version works with your current theme. It stores selections in the browser's local storage for this T3 origin. Disable the extension if you previously installed it.

**What changes.** This is an unofficial modification of the installed web client. It adds one script tag to the CLI runtime's `client/index.html` and places a local script and cached Wiener Linien data alongside it. Only install code you trust, as this script runs in the T3 page. The installer checks the running Linux process and expects the standard `~/.t3/runtime/versions` layout. It leaves the T3 executable and existing JavaScript bundles alone. The helper detects a new running CLI version and reapplies the integration to recognized clients. Future T3 changes can break compatibility.

**Devcontainers.** Forward local TCP ports **3773** (T3) and **3774** (Wiener Linien data relay). Use the same port numbers on both sides. For a running VS Code session, open **Ports → Forward a Port**. For future starts, merge the relevant entries into your devcontainer configuration and persist `~/.t3`.

```json
{
  "forwardPorts": [3773, 3774],
  "postStartCommand": {
    "startBim": ["sh", "-c", "if [ -f ~/.t3/tools/t3-bim-web/settings.json ]; then python3 ~/.t3/tools/t3-bim-web/web.py start; fi"]
  }
}
```

The relay accepts only local HTTP T3 origins and specific Wiener Linien requests. Use `--port 3775` during installation if 3774 is busy, and forward the chosen port. For remote HTTPS deployments, use the browser extension.

**Optional defaults.** Run `python3 web.py install --config config.json` to seed new browsers. Use only settings you can share with anyone who can load your T3 client. The helper publishes default departures every refresh interval on T3's own port while the server runs. With a single configured platform, it also requests the other directions at that station. The line catalog, station list and these cached departures work even without the relay port. Other station lookups require the relay. Saved browser selections take precedence over defaults.

**Update or remove.** Rerun the install command to update. To remove the integration, run `python3 web.py uninstall` and reload the tab. This stops the relay and removes the managed tag and assets. Browser selections remain local. The log lives at `~/.t3/tools/t3-bim-web/worker.log`.

## 2. Browser extension

1. Download this repository with **Code → Download ZIP** and extract it, or clone it. Keep the extracted folder on the computer running your browser.
2. Open `chrome://extensions` in Chrome or `edge://extensions` in Edge, enable **Developer mode**, choose **Load unpacked**, and select the **extension** directory containing [manifest.json](extension/manifest.json). If you received the extension-only ZIP, select its extracted directory.
3. Refresh your T3 Code chat at `http://localhost:3773`. Click **⋯ → Add connection**, choose a line, search for your station and select a direction.

If T3 runs in a devcontainer, install the extension in your host browser. The default configuration targets HTTP and HTTPS on `localhost:3773` and `127.0.0.1:3773`. For another trusted T3 host or port, edit both `matches` and `include_globs` in the manifest, reload the extension and refresh the chat. Keep the match patterns limited to your T3 host.

## Interactive controls

<img src="docs/lines.png" width="342" alt="Line picker with search and colored U-Bahn, tram and bus badges">

| Control | Action |
| --- | --- |
| Line badge | Choose a new line, then a station and direction. |
| Station name | Change the stop or direction on the same line. Hover to see the current direction. |
| ⋯ → Add connection | Add a connection. This option disappears at four. |
| ⋯ → Show direction | Show the short destination beside the station. Off by default. |
| Remove connection | Open a line or station and remove it from the strip. |
| ⋯ → Edit JSON | Paste, edit or copy JSON. Reorder entries in the routes array to change their display order. |

Search accepts `13a`, `U6` and spellings like `Plossl` for `Plößlgasse`. The catalog comes from Wiener Linien. Directions come from the current station monitor, so a direction can be absent outside operating hours. Select **Retry** after a connection error.

The extension stores its configuration in the local browser profile. It pauses polling in hidden tabs. Update by replacing the extension files in the same folder, clicking **Reload** in the extensions manager and refreshing T3. Copy your JSON before removing the extension if you want to keep it.

## Reading the display

- The numbers show minutes until departure. A stationary **\*** means zero minutes.
- A green signal means the prediction is less than the configured delay threshold behind schedule. Red means it reached that threshold. The default is 60 seconds. This is a local calculation and can differ from WienMobil.
- Gray numbers have scheduled times only. A dash means no current match or unavailable data.

The screenshots use sample countdowns. The monitor may update less often than the polling interval. Check Wiener Linien for disruptions and last connections.

## JSON configuration

Paste this into **⋯ → Edit JSON** or use it as the helper's `config.json`. See [example.json](example.json) for four connections.

```json
{
  "baseTheme": null,
  "showDirection": false,
  "refreshSeconds": 5,
  "lateAfterSeconds": 60,
  "routes": [
    {
      "line": "U1",
      "label": "Stephansplatz",
      "stopId": 4111,
      "direction": "Leopoldau",
      "color": "#ce151c"
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `routes` | One to four entries. The extension also accepts an empty list to clear the display. |
| `line` | Wiener Linien service name, up to 6 characters. |
| `stopId` | Numeric platform ID (RBL). Different directions can use different IDs at the same station. |
| `direction` | Full destination from the monitor, up to 160 characters. Use the picker or CLI search to get the exact name. |
| `label` | Display name, up to 40 characters. Short names work best. |
| `color` | Optional badge background in `#RRGGBB` format. Defaults depend on the line. |
| `refreshSeconds` | Optional integer from 5 to 300. Defaults to 5. |
| `lateAfterSeconds` | Optional integer from 1 to 3600. Defaults to 60. |
| `showDirection` | Optional boolean. Defaults to `false`. Only the text before the first comma is shown. Filtering still uses the full destination. |
| `baseTheme` | Theme helper only. Use a published environment theme ID or `null` for the supplied neutral palette. |

The three installation methods store their settings separately. Copy the JSON manually to move between them. The extension hides the helper's strip in the same composer. Stop the helper if you no longer need its background requests.

## 3. Read-only theme helper

Run these commands **on the T3 server** from the extracted repository root. You need Python 3.11+, curl, a Unix environment with file locking, and a T3 Code CLI supporting [environment themes](https://t3.codes/docs/appearance). Check with `t3 theme show`. No pip install or admin access is required.

```sh
python3 install.py
```

Select **T3 Bim · Wiener Linien** in **Settings → Appearance** on the web app served directly by your T3 server. The helper uses the four example connections on first install. To start with your own JSON instead, use `python3 install.py --config /path/to/config.json` on the first run.

```sh
BIM="${T3CODE_HOME:-$HOME/.t3}/tools/t3-bim/t3-bim"
"$BIM" search "Stephansplatz"
"$BIM" check
"$BIM" status
```

Edit `~/.t3/tools/t3-bim/config.json`. The worker rereads it every cycle. If you use a custom T3 data directory, set `T3CODE_HOME` consistently for installation and startup. Logs are in `tools/t3-bim/worker.log` under that directory.

**Keep your colors.** Use the published theme ID from `t3 theme show` as `baseTheme`, without the JSON extension. For a browser-only theme, export a compatible T3 theme JSON and place it in `~/.t3/userdata/themes/my-theme.json`, then use `"baseTheme": "my-theme"`. The helper copies palette values, variants and CSS into `t3-bim.json` without editing the original. It cannot inherit a built-in theme by name or copy a separate background image automatically. T3 limits the combined CSS to 100,000 characters.

**Startup.** The installer starts a background process that waits for the T3 server. After a reboot, run `"$BIM" start` or add the following command to your devcontainer's existing post-start tasks. Keep the T3 data directory on a persistent volume.

```json
{
  "postStartCommand": {
    "startBim": ["sh", "-c", "if [ -x ~/.t3/tools/t3-bim/t3-bim ]; then ~/.t3/tools/t3-bim/t3-bim start; fi"]
  }
}
```

Repeated starts are safe. Rerun `python3 install.py` to upgrade while keeping the configuration. Use `"$BIM" stop` to pause it. To remove it, switch back to your original T3 theme, remove the startup task and run `"$BIM" uninstall`. The helper keeps your settings and log for reuse.

## Compatibility and privacy

Tested with the T3 Code web composer structure from nightly `0.1.17-nightly.20261216.6303`, Chrome for Testing 156 and Linux. The extension uses Manifest V3 and the Popover API. T3 UI changes can affect placement. If the strip disappears, check that the chat contains an element matching `[data-workspace-area="composer"][data-chat-composer-overlay]`. The helper needs the server's environment theme watcher and a valid `userdata/server-runtime.json`.

The extension requests local storage, access to the configured browser pages and permission to fetch Wiener Linien data. It sends station or platform IDs to Wiener Linien, never chat content. The helper makes one combined monitor request per refresh while the server runs. Its generated theme can be seen by other clients using that server. Keep personal configuration files out of public commits.

## Development

```sh
python3 -m unittest -v
node --test tests/worker.test.cjs
```

Tests use fixtures and isolated directories. The Python installer test starts and stops a temporary worker. For a live check, run the CLI's `check` command, or add a line in Chrome, switch its direction and reload the chat.

## Credits and license

Data provided by [Wiener Linien Open Data](https://www.wienerlinien.at/web/wiener-linien/open-data) under CC BY. See the [real-time API](https://www.wienerlinien.at/ogd_realtime/doku/ogd/wienerlinien-echtzeitdaten-dokumentation.pdf) and [line and stop catalogs](https://www.wienerlinien.at/ogd_realtime/doku/ogd/wienerlinien_ogd_Beschreibung.pdf). The badges are drawn with text and colors. This independent project is unaffiliated with Wiener Linien and T3 Code.

Source code is available under the [MIT license](LICENSE).
