"""Interactive setup for the CLI, browser extension and read-only theme."""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BEGIN = "# >>> t3-feierabend >>>"
END = "# <<< t3-feierabend <<<"
PROGRAMS = {
    "cli": "t3-feierabend-web/web.py",
    "theme": "t3-feierabend/t3-feierabend",
}


def profile_text(original, mode):
    if BEGIN in original or END in original:
        if original.count(BEGIN) != 1 or original.count(END) != 1:
            raise ValueError("Check the t3-feierabend markers in ~/.bashrc.")
        before, _, rest = original.partition(BEGIN)
        block, end, after = rest.partition(END)
        if (
            not end
            or (before and not before.endswith("\n"))
            or not block.startswith("\n")
            or not block.endswith("\n")
            or (after and not after.startswith("\n"))
        ):
            raise ValueError("Check the t3-feierabend markers in ~/.bashrc.")
        original = before + after.removeprefix("\n")
    if mode == "disable":
        return original
    if re.search(r"(?m)^\s*(?:alias\s+t3=|function\s+t3\b|t3\s*\(\s*\))", original):
        raise ValueError(
            "Existing t3 alias or function in ~/.bashrc. Resolve it first."
        )
    if original and not original.endswith("\n"):
        original += "\n"
    return (
        original
        + f"""{BEGIN}
function t3 {{
    local helper="${{T3CODE_HOME:-$HOME/.t3}}/tools/{PROGRAMS[mode]}"
    if [[ -f "$helper" && ( "$helper" != */web.py || -f "${{helper%/*}}/settings.json" ) ]]; then
        python3 "$helper" start || echo 'Feierabend could not start. Continuing with T3.' >&2
    fi
    command t3 "$@"
}}
{END}
"""
    )


def browser():
    target = Path.home() / ".t3-feierabend" / "extension"
    marker = target.parent / ".managed"
    if target.exists() and not marker.exists():
        raise ValueError(f"Refusing to overwrite an existing folder: {target}")
    target.parent.mkdir(exist_ok=True)
    marker.touch()
    shutil.copytree(ROOT / "extension", target, dirs_exist_ok=True)
    print(f"""Extension files installed in {target}
Open chrome://extensions or edge://extensions and enable Developer mode.
Choose Load unpacked and select that folder. On updates, click Reload.
Refresh your T3 tab on localhost:3773. Keep the folder in place.""")


def setup(mode):
    if mode == "browser":
        browser()
        return
    rc = Path.home() / ".bashrc"
    original = rc.read_bytes().decode() if rc.exists() else ""
    updated = profile_text(original, mode)
    if mode != "disable":
        if not sys.platform.startswith("linux") and not (
            mode == "theme" and os.name == "posix"
        ):
            raise ValueError("Use browser mode here or run setup inside Linux/WSL.")
        for tool in ("t3", "curl", "bash", "python3"):
            if not shutil.which(tool):
                raise ValueError(f"Missing {tool} on PATH.")
        command = (
            ["web.py", "install", "--wait-for-t3"] if mode == "cli" else ["install.py"]
        )
        subprocess.run([sys.executable, *command], cwd=ROOT, check=True)
    if updated != original:
        if (rc.read_bytes() if rc.exists() else b"") != original.encode():
            raise ValueError("~/.bashrc changed during setup. Run setup again.")
        if updated.startswith(original):
            with rc.open("ab") as profile:
                profile.write(updated[len(original) :].encode())
        else:
            rc.write_bytes(updated.encode())
    if mode == "disable":
        print("Bash autostart disabled. Open a new terminal.")
    else:
        print(f"Autostart configured in {rc}. Open a new Bash terminal and run t3.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = ["cli", "browser", "theme", "disable"]
    parser.add_argument("mode", nargs="?", choices=modes)
    args = parser.parse_args()
    mode = args.mode
    if not mode:
        print("""t3-feierabend | Choose one setup
1  CLI      Interactive widget, local relay and Bash autostart (Linux/WSL)
2  Browser  Chrome or Edge extension files (run on your browser machine)
3  Theme    Read-only departures and Bash autostart (Linux/macOS)
4  Disable  Remove the Bash autostart block only
CLI patches compatible T3 clients. CLI and Theme manage a t3 function
in ~/.bashrc. Browser and Theme require one manual selection afterwards.""")
        choice = input("Choose 1-4 or press Enter to cancel: ").strip()
        if not choice:
            return
        if choice not in ("1", "2", "3", "4"):
            parser.error("Choose a number from 1 to 4.")
        mode = modes[int(choice) - 1]
    try:
        setup(mode)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)


if __name__ == "__main__":
    main()
