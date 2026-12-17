# Bim-Driven-Development

You work in Vienna. You use T3 Code every day. You adopted **AI to save time**.

Now you're spending that time waiting for the next tram because you left work too late.

# **No more!**

![T3 Code chat with live departures from Plößlgasse in the bottom-right corner](docs/hero.png)

With **t3-feierabend**, you’ll never miss your ride home again. See the next two departures for up to four Vienna trams, U-Bahn lines or buses in the bottom-right corner of your T3 Code chat. Times refresh every five seconds by default.

## For Agents

Point your agent at this README for a quick install. You can paste this into T3 Code.

```text
Install t3-feierabend using this README. Check my setup and use the direct web integration if supported. Keep my current theme and connections. Verify that live departures load and tell me when to refresh the tab.
```

## Usage

Follow **Line → Station → Direction** to add a connection. Here’s how to set up the D tram at Plößlgasse.

1. Open **⋯** in the bottom-right corner of your chat and click **Add connection**.

   <img src="docs/add-connection.png" width="366" alt="Connections menu with Add connection highlighted">

2. Browse the **lines** and click a badge, for example **D** under **Tram**. Scroll to see buses and night buses.

   <img src="docs/lines.png" width="366" alt="Full line picker with U-Bahn, tram, bus and night bus badges">

3. Scroll through the **stations** and select **Plößlgasse**.

   <img src="docs/station.png" width="366" alt="Unfiltered D stops with Plößlgasse between Parlament and Polkorabplatz">

4. Choose your **direction**. This example uses **Nußdorf, Beethovengang**. The options depend on current service.

   <img src="docs/direction.png" width="366" alt="Nußdorf, Beethovengang highlighted above Absberggasse">

5. Check the next two departures. Click **D** to switch lines or **Plößlgasse** to change the stop or direction. Both menus offer **Remove connection**.

   <img src="docs/departures.png" width="366" alt="D at Plößlgasse with departures in one and seven minutes">

6. If you want to see the destination, turn on **⋯ → Show direction**. It’s hidden by default.

   <img src="docs/show-direction.png" width="366" alt="Show direction enabled with Plößlgasse → Nußdorf visible below the menu">

- Numbers show minutes until departure. 
- `*` means the vehicle is arriving now. 
- A green signal means the predicted delay is under a minute. Red means a minute or more. 
- Gray means timetable only, and a dash means no departure data is available.

## Installation

Clone this repository or download and extract the ZIP.

### T3 web client

For a local Linux T3 CLI installation, including a devcontainer, start T3 as usual. From the repository root on the same machine, run the installer with Python 3.11+ and curl available.

```sh
python3 web.py install
```

Refresh your T3 tab and [add a connection](#usage). No browser extension is needed.

This unofficial integration adds a script tag to the installed T3 web client and runs a local data relay. It expects the standard `~/.t3/runtime/versions` layout. Only install code you trust, as the script runs inside T3. The helper reapplies the integration when it detects a compatible new CLI version.

Rerun the install command to update. To remove it, run `python3 web.py uninstall` and refresh T3. Your selections stay in the browser.

#### Start Feierabend with T3

After installing, save this launcher as `~/.local/bin/t3-with-feierabend`. It starts the helper and passes your arguments to the T3 CLI.

```sh
#!/bin/sh
set -eu

t3_state_dir=${T3CODE_HOME:-"$HOME/.t3"}
feierabend="$t3_state_dir/tools/t3-feierabend-web/web.py"

if [ -f "$feierabend" ]; then
    if ! python3 "$feierabend" start; then
        printf '%s\n' 'Feierabend could not start. Continuing with T3.' >&2
    fi
else
    printf '%s\n' 'Feierabend is not installed for this T3 data directory.' >&2
fi

exec t3 "$@"
```

Make it executable once, then use the launcher whenever you start T3.

```sh
chmod +x ~/.local/bin/t3-with-feierabend
~/.local/bin/t3-with-feierabend serve --port 3773
```

If T3 is already running, start the helper on its own and refresh the chat tab.

```sh
python3 "${T3CODE_HOME:-$HOME/.t3}/tools/t3-feierabend-web/web.py" start
```

#### Devcontainers

Forward **3773** for T3 and **3774** for the data relay. If the picker opens but directions fail to load, use **VS Code → Ports → Forward a Port** and make sure local port `3774` maps to container port `3774`.

To start Feierabend automatically when VS Code starts the container, persist `~/.t3` and merge these entries into your existing `devcontainer.json`. Use **Dev Containers → Rebuild Container** once to apply the updated configuration to an existing container. Then start T3 as usual.

```json
{
  "forwardPorts": [3773, 3774],
  "postStartCommand": {
    "startFeierabend": ["sh", "-c", "if [ -f ~/.t3/tools/t3-feierabend-web/settings.json ]; then python3 ~/.t3/tools/t3-feierabend-web/web.py start; fi"]
  }
}
```

### Browser extension

Use this option if you prefer to leave the T3 installation unchanged.

1. Open `chrome://extensions` or `edge://extensions` on the computer running your browser.
2. Enable **Developer mode**, click **Load unpacked** and select the [extension](extension) folder containing `manifest.json`.
3. Refresh T3 and [add a connection](#usage).

The extension matches `localhost:3773` and `127.0.0.1:3773` by default. For another trusted T3 address, update both `matches` and `include_globs` in the [manifest](extension/manifest.json) and reload the extension.

### Read-only theme helper

For T3 servers that support [environment themes](https://t3.codes/docs/appearance), run `python3 install.py` on the server and select **t3-feierabend · Wiener Linien** in **Settings → Appearance**. This mode uses the four example connections and has no clickable controls.

Edit `~/.t3/tools/t3-feierabend/config.json` to change routes. Set `baseTheme` to a published theme ID from `t3 theme show` to keep its colors. After a restart, run `~/.t3/tools/t3-feierabend/t3-feierabend start`. To remove it, switch back to your original theme and run `~/.t3/tools/t3-feierabend/t3-feierabend uninstall`.

## Optional JSON settings

Open **⋯ → Edit JSON** to copy, paste or reorder connections. See [example.json](example.json) for a complete configuration.

| Setting | Value or default | What it controls |
| --- | --- | --- |
| `routes` | One to four connections | Each entry needs `line`, `label`, platform `stopId` and the full `direction`. Add `color` in `#RRGGBB` format to override the badge color. |
| `showDirection` | `false` | Show the short destination beside the station. |
| `refreshSeconds` | `5` | Refresh interval in seconds, from 5 to 300. |
| `lateAfterSeconds` | `60` | Delay threshold for the red signal, from 1 to 3600 seconds. |

To give new browsers default connections, run `python3 web.py install --config config.json`. Anyone who can load your T3 client can see those defaults. Saved browser choices take precedence. The line catalog and cached default departures work through T3’s own port. Other station lookups need the relay.

## Credits and license

Data provided by [Wiener Linien Open Data](https://www.wienerlinien.at/web/wiener-linien/open-data) under CC BY. See the [real-time API](https://www.wienerlinien.at/ogd_realtime/doku/ogd/wienerlinien-echtzeitdaten-dokumentation.pdf) and [line and stop catalogs](https://www.wienerlinien.at/ogd_realtime/doku/ogd/wienerlinien_ogd_Beschreibung.pdf). This independent project is unaffiliated with Wiener Linien and T3 Code.

Source code is available under the [MIT license](LICENSE).

Safe travels! -@faetschi
