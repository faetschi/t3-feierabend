# Start automatically with `t3`

For container startup, see [Devcontainers](../README.md#devcontainers).

## Linux or WSL with Bash

If you chose **1. CLI** in [Quick install](../README.md#quick-install), the installer already configured Bash autostart.

1. Start `t3`. In a second terminal on the same machine, [install the web integration](manual-installation.md#t3-web-client) once as the same user.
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

## Native Windows or macOS

The direct helper requires Linux process files and file locking. For native Windows PowerShell or macOS, [load the browser extension](manual-installation.md#browser-extension) once and keep its folder in place. Start T3 normally with `t3` and open `http://localhost:3773` in the same browser profile. The extension loads with the chat page, including after CLI updates. No shell profile, Python helper or port 3774 is required.

## Start WSL from PowerShell

Use this option for the direct integration when **T3 itself runs inside WSL**. It starts the Linux CLI with your WSL settings. No container is required.

1. In your [default WSL distribution](https://learn.microsoft.com/en-us/windows/wsl/basic-commands), install T3 and choose **1** in [Quick install](../README.md#quick-install) or complete the [manual Bash setup](#linux-or-wsl-with-bash). Verify that `t3` works there, then stop it.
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
