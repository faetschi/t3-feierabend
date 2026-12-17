# Manual installation

Use these steps if you want to manage installation and startup yourself. Clone this repository or download and extract the ZIP.

## T3 web client

For a local Linux T3 CLI installation, including a devcontainer, start T3 as usual. From the repository root on the same machine, run the installer with Python 3.11+ and curl available.

```sh
python3 web.py install
```

Refresh your T3 tab and [add a connection](../README.md#usage). No browser extension is needed.

This unofficial integration adds a script tag to the installed T3 web client and runs a local data relay. It expects the standard `~/.t3/runtime/versions` layout. Only install code you trust, as the script runs inside T3. The helper reapplies the integration when it detects a compatible new CLI version.

Rerun the install command to update. To remove it, run `python3 ~/.t3/tools/t3-feierabend-web/web.py uninstall` and refresh T3. If you used Quick install, also run the installer again and select **4. Disable**. Your selections stay in the browser.

## Browser extension

Use this option if you prefer to leave the T3 installation unchanged.

1. Open `chrome://extensions` or `edge://extensions` on the computer running your browser.
2. Enable **Developer mode**, click **Load unpacked** and select the folder shown by Quick install or the [extension](../extension) folder in the repository.
3. Refresh T3 and [add a connection](../README.md#usage).

To uninstall, click **Remove** on the browser’s extensions page.

The extension matches `localhost:3773` and `127.0.0.1:3773` by default. For another trusted T3 address, update both `matches` and `include_globs` in the [manifest](../extension/manifest.json) and reload the extension.

## Read-only theme helper

For T3 servers that support [environment themes](https://t3.codes/docs/appearance), run `python3 install.py` on the server and select **t3-feierabend · Wiener Linien** in **Settings → Appearance**. This mode uses the four example connections and has no clickable controls.

Edit `~/.t3/tools/t3-feierabend/config.json` to change routes. Set `baseTheme` to a published theme ID from `t3 theme show` to keep its colors. After a restart, run `~/.t3/tools/t3-feierabend/t3-feierabend start`. To remove it, disable Bash autostart if enabled, switch back to your original theme and run `~/.t3/tools/t3-feierabend/t3-feierabend uninstall`.
