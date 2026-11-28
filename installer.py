#!/usr/bin/env python3
"""
PhoneSight installer / bootstrapper (v3).

  1. Create ./venv/ and install REQUIRED_PIP_PACKAGES into it
  2. Check/install Termux package termux-api only when missing
  3. Recreate missing/corrupt data/*.json
  4. Verify scripts
  5. Optionally create a home-screen launch shortcut

Usage:
    python installer.py
    python installer.py --force-data
    python installer.py --force-venv
    python installer.py --skip-pkg
    python installer.py --yes-shortcut   # non-interactive shortcut create
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import textwrap
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
DATA = ROOT / "data"
VENV_DIR = ROOT / "venv"
VENV_PYTHON = VENV_DIR / "bin" / "python"
VENV_PIP = VENV_DIR / "bin" / "pip"
MENU_SCRIPT = ROOT / "phonesight.sh"
SHORTCUT_SCRIPT = ROOT / "run_phonesight.sh"

REQUIRED_PIP_PACKAGES = ["nicegui"]
TERMUX_API_PKG = "termux-api"
TERMUX_SENSOR_CMD = "termux-sensor"
TERMUX_WIFI_CMD = "termux-wifi-scaninfo"

DEFAULT_CONFIG = {
    "app_name": "PhoneSight",
    "version": "1.2.0",
    "screen": {"orientation": "portrait", "radar_size_px": 560, "update_hz": 15},
    "sensors": {
        "preferred": "Rotation Vector",
        "fallback": "Game Rotation Vector",
        "poll_interval_ms": 66,
        "smoothing_alpha": 0.25,
    },
    "wifi": {"scan_interval_s": 8, "strength_levels": 5, "min_rssi": -95, "max_rssi": -30},
    "bluetooth": {"scan_interval_s": 10, "enabled": True},
    "detections": {
        "people_color": "#4CAF50",
        "highpower_color": "#FFC107",
        "wifi_color": "#F44336",
        "bluetooth_color": "#2196F3",
        "max_range_m": 50,
        "persist_seconds": 30,
    },
    "ui": {
        "theme": "dark",
        "show_heading": True,
        "show_status_bar": True,
        "exit_confirm": False,
        "toolbar_position": "bottom",
    },
}

DEFAULT_DETECTIONS = {
    "last_update": None,
    "people": [],
    "highpower": [],
    "wifi": [],
    "bluetooth": [],
    "notes": "Runtime detection state. Re-created by installer if missing or corrupted.",
}

DEFAULT_CALIBRATION = {
    "heading_offset_deg": 0.0,
    "magnetometer_available": True,
    "last_calibrated": None,
    "notes": "Heading offset can be adjusted if the radar north does not match real-world north.",
}

DEFAULT_MODES = {
    "active": ["person", "highpower", "wifi", "bluetooth"],
    "notes": "Which detection kinds are visible on the radar.",
}

EXPECTED_SCRIPTS = [
    "__init__.py",
    "configure.py",
    "sensors.py",
    "wifi_scanner.py",
    "bluetooth_scanner.py",
    "detections.py",
    "displays.py",
]


def banner() -> None:
    print("=" * 60)
    print("  PhoneSight installer  (v3)")
    print("=" * 60)
    print(f"  Python : {sys.version.split()[0]}  ({platform.machine()})")
    print(f"  Program location (ROOT):")
    print(f"    {ROOT}")
    print()


def ensure_venv(force: bool = False) -> Path:
    if force and VENV_DIR.exists():
        print("[venv]   Removing existing venv (--force-venv)…")
        shutil.rmtree(VENV_DIR, ignore_errors=True)
    if VENV_PYTHON.is_file():
        print(f"[venv]   Already present → {VENV_DIR}")
        return VENV_PYTHON
    print(f"[venv]   Creating {VENV_DIR} …")
    builder = venv.EnvBuilder(with_pip=True, clear=False, symlinks=True)
    builder.create(VENV_DIR)
    if not VENV_PYTHON.is_file():
        print("[venv]   ERROR: venv python not found after creation")
        sys.exit(1)
    print(f"[venv]   Created OK → {VENV_PYTHON}")
    return VENV_PYTHON


def venv_pip_install(packages: list) -> bool:
    if not packages:
        return True
    print(f"[venv]   Installing into venv: {', '.join(packages)}")
    try:
        subprocess.check_call(
            [str(VENV_PIP), "install", "--upgrade", "pip"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
        )
        subprocess.check_call([str(VENV_PIP), "install", "--upgrade"] + packages)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[venv]   pip install failed: {e}")
        return False


def check_venv_packages(packages: list) -> list:
    missing = []
    for pkg in packages:
        mod = pkg.replace("-", "_").split("[")[0]
        try:
            subprocess.check_call(
                [str(VENV_PYTHON), "-c", f"import {mod}"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"[venv]   {pkg}  OK")
        except subprocess.CalledProcessError:
            print(f"[venv]   {pkg}  missing")
            missing.append(pkg)
    return missing


def _pkg_available() -> bool:
    return shutil.which("pkg") is not None


def _termux_api_pkg_installed() -> bool:
    if not _pkg_available():
        return False
    try:
        out = subprocess.check_output(
            ["pkg", "list-installed", TERMUX_API_PKG],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=15,
        )
        return TERMUX_API_PKG in out
    except Exception:
        return shutil.which(TERMUX_SENSOR_CMD) is not None


def ensure_termux_api(skip: bool = False) -> None:
    print("[Termux] Checking termux-api package…")
    if skip:
        print("         skipped (--skip-pkg)")
        return
    if not _pkg_available():
        print("         `pkg` not found – are you running inside Termux?")
        print(f"         Install Termux:API app (F-Droid), then: pkg install {TERMUX_API_PKG}")
        return
    if _termux_api_pkg_installed() and shutil.which(TERMUX_SENSOR_CMD):
        print(f"         {TERMUX_API_PKG}  already installed and commands present")
    else:
        print(f"         {TERMUX_API_PKG}  missing or incomplete – installing…")
        try:
            env = os.environ.copy()
            env["DEBIAN_FRONTEND"] = "noninteractive"
            subprocess.check_call(["pkg", "install", "-y", TERMUX_API_PKG], env=env)
            print(f"         {TERMUX_API_PKG}  installed")
        except subprocess.CalledProcessError as e:
            print(f"         FAILED: {e}")
            print("         Try:  pkg install termux-api")
            print("         Also install the Termux:API Android app from F-Droid.")
    for cmd in (TERMUX_SENSOR_CMD, TERMUX_WIFI_CMD):
        path = shutil.which(cmd)
        print(f"         {cmd}  →  {path or 'NOT FOUND'}")
    if shutil.which(TERMUX_SENSOR_CMD):
        try:
            out = subprocess.check_output(
                [TERMUX_SENSOR_CMD, "-l"], stderr=subprocess.STDOUT, text=True, timeout=8
            )
            lines = [l.strip() for l in out.splitlines() if l.strip()]
            print(f"         Sensors visible: {len(lines)}")
            for name in lines[:6]:
                print(f"           • {name}")
            if len(lines) > 6:
                print(f"           … and {len(lines) - 6} more")
        except Exception as e:
            print(f"         Sensor probe failed: {e}")
            print("         Grant sensor permissions to the Termux:API Android app.")


def write_json(path: Path, data: dict, force: bool) -> None:
    if path.exists() and not force:
        try:
            with path.open("r", encoding="utf-8") as f:
                json.load(f)
            print(f"[data]   {path.name}  OK (kept)")
            return
        except Exception:
            print(f"[data]   {path.name}  corrupted – rewriting")
    else:
        print(f"[data]   {path.name}  {'forced rewrite' if force else 'created'}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def ensure_data(force: bool = False) -> None:
    print("[data]   Ensuring ./data/ JSONs…")
    DATA.mkdir(parents=True, exist_ok=True)
    write_json(DATA / "config.json", DEFAULT_CONFIG, force)
    write_json(DATA / "detections.json", DEFAULT_DETECTIONS, force)
    write_json(DATA / "calibration.json", DEFAULT_CALIBRATION, force)
    write_json(DATA / "modes.json", DEFAULT_MODES, force)


def ensure_scripts_present() -> None:
    print("[scripts] Checking modules…")
    for name in EXPECTED_SCRIPTS:
        p = SCRIPTS / name
        print(f"         {name}  {'OK' if p.is_file() else 'MISSING'}")
    for name in ("launcher.py", "phonesight.sh"):
        p = ROOT / name
        print(f"         {name}  {'OK' if p.is_file() else 'MISSING'}")
    if MENU_SCRIPT.is_file():
        mode = MENU_SCRIPT.stat().st_mode
        if not (mode & stat.S_IXUSR):
            MENU_SCRIPT.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            print("         phonesight.sh  made executable")


def create_run_wrapper() -> Path:
    """Small wrapper that cds to ROOT and starts the venv launcher."""
    content = textwrap.dedent(
        f"""\
        #!/data/data/com.termux/files/usr/bin/bash
        cd "{ROOT}" || exit 1
        if [ -x "{VENV_PYTHON}" ]; then
          exec "{VENV_PYTHON}" launcher.py
        else
          exec python3 launcher.py
        fi
        """
    )
    SHORTCUT_SCRIPT.write_text(content, encoding="utf-8")
    SHORTCUT_SCRIPT.chmod(SHORTCUT_SCRIPT.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return SHORTCUT_SCRIPT


def offer_shortcut(force_yes: bool = False) -> None:
    print()
    print("[shortcut] Home-screen launch icon")
    print(f"  Program location: {ROOT}")
    print(f"  Menu script:      {MENU_SCRIPT}")
    wrapper = create_run_wrapper()
    print(f"  Launch wrapper:   {wrapper}")
    print()

    if not force_yes:
        try:
            ans = input("  Create a Termux home-screen shortcut for PhoneSight? [y/N]: ").strip().lower()
        except EOFError:
            ans = "n"
        if ans not in ("y", "yes"):
            print("  Skipped. You can still run:")
            print(f"    bash {MENU_SCRIPT}")
            print(f"    or  {wrapper}")
            return

    # Prefer termux-create-shortcut if present (from termux-api / termux-tools)
    create_shortcut = shutil.which("termux-create-shortcut")
    if create_shortcut:
        try:
            subprocess.check_call(
                [
                    create_shortcut,
                    "--name",
                    "PhoneSight",
                    "--command",
                    str(wrapper),
                ]
            )
            print("  Shortcut created via termux-create-shortcut.")
            print("  Check your launcher / home screen for 'PhoneSight'.")
            return
        except subprocess.CalledProcessError as e:
            print(f"  termux-create-shortcut failed: {e}")

    # Fallback instructions (Termux:Widget / long-press)
    print("  termux-create-shortcut not available.")
    print("  Manual options:")
    print("    1) Install Termux:Widget (F-Droid), add a widget, point it at:")
    print(f"         {wrapper}")
    print("    2) Or from Termux home screen long-press → add shortcut / widget")
    print("       with command:")
    print(f"         bash {MENU_SCRIPT}")
    print("  Wrapper script is ready either way.")


def main() -> int:
    parser = argparse.ArgumentParser(description="PhoneSight installer v3")
    parser.add_argument("--force-data", action="store_true")
    parser.add_argument("--force-venv", action="store_true")
    parser.add_argument("--skip-pkg", action="store_true")
    parser.add_argument("--skip-pip", action="store_true")
    parser.add_argument("--yes-shortcut", action="store_true", help="Create shortcut without asking")
    parser.add_argument("--no-shortcut", action="store_true", help="Never offer shortcut")
    args = parser.parse_args()

    banner()
    ensure_venv(force=args.force_venv)
    print()

    if not args.skip_pip:
        missing = check_venv_packages(REQUIRED_PIP_PACKAGES)
        if missing:
            if not venv_pip_install(missing):
                print("\nSome packages failed. Activate venv and install manually:")
                print(f"  source {VENV_DIR}/bin/activate")
                print(f"  pip install {' '.join(missing)}")
        else:
            print("[venv]   All required packages present")
    else:
        print("[venv]   pip skipped (--skip-pip)")
    print()

    ensure_termux_api(skip=args.skip_pkg)
    print()
    ensure_data(force=args.force_data)
    print()
    ensure_scripts_present()

    if not args.no_shortcut:
        offer_shortcut(force_yes=args.yes_shortcut)

    print()
    print("=" * 60)
    print("  Installation finished.")
    print()
    print(f"  Program location: {ROOT}")
    print()
    print("  Start the menu:")
    print(f"      bash {MENU_SCRIPT}")
    print()
    print("  Or launch the app directly:")
    print(f"      {VENV_PYTHON} {ROOT / 'launcher.py'}")
    print()
    print("  Browser: http://127.0.0.1:8080")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
