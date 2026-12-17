# Bim-Driven-Development

AI saved you five minutes. Your tram left two minutes ago.

**t3-feierabend** shows the next two departures for up to four Vienna tram, U-Bahn or bus lines in T3 Code. Times update every five seconds.

![Live departures in the bottom-right corner of a T3 Code chat](docs/hero.png)

## Quick install

1. Install Python 3.11+ and curl.
2. Run the installer command for your terminal.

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
   - **2. Browser** for Chrome or Edge. Follow the [browser instructions](#browser-extension). Use the folder that the installer shows.
   - **3. Theme** for a read-only widget on Linux or macOS. Select **t3-feierabend · Wiener Linien** in **Settings → Appearance**.

Options 1 and 3 add autostart to `~/.bashrc`. To remove autostart, select option 4.

In a [devcontainer](#devcontainers), forward ports 3773 and 3774.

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

Use these steps if you want to manage installation and startup yourself. Clone this repository or download and extract the ZIP.

### T3 web client

For a local Linux T3 CLI installation, including a devcontainer, start T3 as usual. From the repository root on the same machine, run the installer with Python 3.11+ and curl available.

```sh
python3 web.py install
```

Refresh your T3 tab and [add a connection](#usage). No browser extension is needed.

This unofficial integration adds a script tag to the installed T3 web client and runs a local data relay. It expects the standard `~/.t3/runtime/versions` layout. Only install code you trust, as the script runs inside T3. The helper reapplies the integration when it detects a compatible new CLI version.

Rerun the install command to update. To remove it, run `python3 ~/.t3/tools/t3-feierabend-web/web.py uninstall` and refresh T3. If you used Quick install, also choose option 4. Your selections stay in the browser.

### Browser extension

Use this option if you prefer to leave the T3 installation unchanged.

1. Open `chrome://extensions` or `edge://extensions` on the computer running your browser.
2. Enable **Developer mode**, click **Load unpacked** and select the [extension](extension) folder containing `manifest.json`.
3. Refresh T3 and [add a connection](#usage).

To uninstall, click **Remove** on the browser’s extensions page.

The extension matches `localhost:3773` and `127.0.0.1:3773` by default. For another trusted T3 address, update both `matches` and `include_globs` in the [manifest](extension/manifest.json) and reload the extension.

### Read-only theme helper

For T3 servers that support [environment themes](https://t3.codes/docs/appearance), run `python3 install.py` on the server and select **t3-feierabend · Wiener Linien** in **Settings → Appearance**. This mode uses the four example connections and has no clickable controls.

Edit `~/.t3/tools/t3-feierabend/config.json` to change routes. Set `baseTheme` to a published theme ID from `t3 theme show` to keep its colors. After a restart, run `~/.t3/tools/t3-feierabend/t3-feierabend start`. To remove it, disable Bash autostart if enabled, switch back to your original theme and run `~/.t3/tools/t3-feierabend/t3-feierabend uninstall`.

## Start automatically with `t3`

Skip the manual Bash launcher if you used [Quick install](#quick-install). The installer already configured your Bash function.

| Where T3 runs | One-time setup |
| --- | --- |
| Linux or WSL with Bash | [Bash launcher](#linux-or-wsl-with-bash) |
| Native Windows with PowerShell or macOS | [Browser extension](#native-windows-or-macos) |
| WSL launched from Windows PowerShell | [PowerShell profile](#start-wsl-from-powershell) |
| VS Code devcontainer | [Container startup hook](#devcontainers) |

### Linux or WSL with Bash

1. Start `t3`. In a second terminal on the same machine, [install the web integration](#t3-web-client) once as the same user.
2. Create a launcher outside T3’s installation directory. Paste this entire block into Bash.

```bash
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/t3-with-feierabend" <<'SH'
#!/bin/sh
state=${T3CODE_HOME:-"$HOME/.t3"}
app="$state/tools/t3-feierabend-web"
if [ -f "$app/settings.json" ]; then
    python3 "$app/web.py" start || echo 'Feierabend could not start. Continuing with T3.' >&2
fi
exec t3 "$@"
SH
chmod +x "$HOME/.local/bin/t3-with-feierabend"
```

3. Add this line once to `~/.bashrc`. Replace any existing `t3` alias or function there. For login shells, make sure your Bash login profile loads `~/.bashrc`.

```bash
t3() { "$HOME/.local/bin/t3-with-feierabend" "$@"; }
```

4. Stop the old T3 server, open a fresh Bash terminal and run these commands.

```bash
type t3   # should say “t3 is a function”
t3
```

The launcher starts the helper if needed and passes your arguments to the real CLI. The nightly updater can replace its own `t3` executable without overwriting the launcher. Every three seconds, the helper checks for a running T3 server and reapplies the widget to compatible new versions. After an update, wait a few seconds and refresh the chat tab. Changes to T3’s client layout can still break this unofficial integration.

If T3 is already running, start just the helper and refresh the tab.

```bash
python3 "${T3CODE_HOME:-$HOME/.t3}/tools/t3-feierabend-web/web.py" start
```

To undo autostart, remove the function from `~/.bashrc` and open a new terminal. To remove the widget too, run `python3 web.py uninstall` from the repository root.

### Native Windows or macOS

The direct helper requires Linux process files and file locking. For native Windows PowerShell or macOS, [load the browser extension](#browser-extension) once and keep its folder in place. Start T3 normally with `t3` and open `http://localhost:3773` in the same browser profile. The extension loads with the chat page, including after CLI updates. No shell profile, Python helper or port 3774 is required.

### Start WSL from PowerShell

Use this option for the direct integration when **T3 itself runs inside WSL**. It starts the Linux CLI with your WSL settings. No container is required.

1. In your [default WSL distribution](https://learn.microsoft.com/en-us/windows/wsl/basic-commands), install T3 and choose **1** in [Quick install](#quick-install) or complete the [manual Bash setup](#linux-or-wsl-with-bash). Verify that `t3` works there, then stop it.
2. In Windows PowerShell, open your [PowerShell profile](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_profiles). These commands preserve an existing profile.

```powershell
if (!(Test-Path -LiteralPath $PROFILE)) {
    New-Item -ItemType File -Path $PROFILE -Force | Out-Null
}
notepad.exe $PROFILE
```

3. Add this function, save and open a new PowerShell window.

```powershell
function t3 {
    wsl.exe --exec bash -ic 't3 "$@"' t3 @args
}
```

4. Run `Get-Command t3` and check that it reports a function. Run `t3`, then open `http://localhost:3773`. Remove the function from `$PROFILE` to return to the native Windows CLI.

### Devcontainers

1. [Install the web integration](#t3-web-client) inside the container. Persist the T3 data directory so the helper and settings survive rebuilds. Keep any existing `~/.t3` mount. Otherwise back up your data before mounting an empty volume over it.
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

The hook runs at container startup, even before T3 is running. To start the helper on every CLI launch instead, use the [Bash launcher](#linux-or-wsl-with-bash) inside the container and keep both ports forwarded.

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
