# Bim-Driven-Development

AI saved you five minutes. Your tram left two minutes ago.

**t3-feierabend** shows the next two departures for up to four Vienna tram, U-Bahn or bus lines in T3 Code. Times update every five seconds.

![Live departures in the bottom-right corner of a T3 Code chat](docs/hero.png)

## Quick install

1. Install Python 3.11+ and curl.
2. Run the installer command from your terminal:

   **Bash** on Linux, WSL, macOS or in a devcontainer

   ```bash
   curl -fsSL https://raw.githubusercontent.com/faetschi/t3-feierabend/main/bootstrap.py | python3 -I -
   ```

   **Windows PowerShell** for the browser extension

   ```powershell
   curl.exe -fsSL https://raw.githubusercontent.com/faetschi/t3-feierabend/main/bootstrap.py | py -3 -I -
   ```

3. Select an option in the installer.

   - **1. CLI** for the interactive widget on Linux or WSL. Run `t3` in a new Bash terminal. If T3 is open, refresh the tab.
   - **2. Browser** for Chrome or Edge. Follow the [browser instructions](docs/manual-installation.md#browser-extension).
   - **3. Theme** for a read-only widget on Linux or macOS. Select **t3-feierabend · Wiener Linien** in **Settings → Appearance**.
   - **4. Disable** turns off automatic startup from options 1 and 3. Use it if you want `t3` to stop launching Feierabend in new Bash terminals. Feierabend stays installed.

If you operate in a [devcontainer](#devcontainers), forward ports 3773 and 3774.

## For agents

```text
Install t3-feierabend from this README. Use the CLI option if possible. Keep my theme and connections. Verify that live departures appear.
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

## Manual installation

See the [manual installation guide](docs/manual-installation.md) for all three options.

## Start automatically with `t3`

For Linux, WSL, Windows and macOS, see the [autostart guide](docs/autostart.md).

### Devcontainers

1. Inside the container, choose **1. CLI** in [Quick install](#quick-install) or [install the web integration manually](docs/manual-installation.md#t3-web-client). Persist the T3 data directory so the helper and settings survive rebuilds. Keep any existing `~/.t3` mount. Otherwise back up your data before mounting an empty volume over it.
2. Merge these entries into `.devcontainer/devcontainer.json`. Adjust the home path for users other than `vscode`. Keep existing ports and startup commands, including your nightly updater. If `postStartCommand` is a string or array, move its value under a separate key in the object alongside `startFeierabend`.

   ```json
   {
     "mounts": ["source=devcontainer-t3,target=/home/vscode/.t3,type=volume"],
     "forwardPorts": [3773, 3774],
     "postStartCommand": {
       "startFeierabend": ["sh", "-c", "if [ -f ~/.t3/tools/t3-feierabend-web/settings.json ]; then python3 ~/.t3/tools/t3-feierabend-web/web.py start; fi"]
     }
   }
   ```

3. In VS Code press **F1 → Dev Containers: Rebuild Container** once. Restarting an existing container can leave its old startup command in place. If you created a new volume, restore your T3 data or reinstall the helper in it.
4. Start `t3` normally. In **Ports**, verify that **3773** (T3) and **3774** (departures) are forwarded to the same local port numbers. If either is missing, choose **Forward a Port** and enter its number. Wait a few seconds and refresh the chat.

The hook runs at container startup, even before T3 is running. To start the helper on every CLI launch instead, use the Bash setup from **1. CLI** in [Quick install](#quick-install) or the [manual Bash launcher](docs/autostart.md#linux-or-wsl-with-bash) and keep both ports forwarded.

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
