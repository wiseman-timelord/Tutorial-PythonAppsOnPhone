"""
PhoneSight – central configuration, constants, maps, and paths.

All shared globals / constants / lookup tables live here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
DATA_DIR = ROOT / "data"
VENV_DIR = ROOT / "venv"

CONFIG_PATH = DATA_DIR / "config.json"
DETECTIONS_PATH = DATA_DIR / "detections.json"
CALIBRATION_PATH = DATA_DIR / "calibration.json"
MODES_PATH = DATA_DIR / "modes.json"

# ---------------------------------------------------------------------------
# App identity
# ---------------------------------------------------------------------------

APP_NAME = "PhoneSight"
APP_VERSION = "1.2.0"
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8080

# ---------------------------------------------------------------------------
# Screen / radar geometry
# ---------------------------------------------------------------------------

SCREEN_ORIENTATION = "portrait"
RADAR_SIZE_PX = 560
RADAR_UPDATE_HZ = 15
RADAR_MAX_RANGE_M = 50.0
RADAR_RING_FRACTIONS: Tuple[float, ...] = (0.25, 0.5, 0.75, 1.0)

# ---------------------------------------------------------------------------
# Detection colours
# ---------------------------------------------------------------------------

COLOR_PERSON = "#4CAF50"       # green  – people
COLOR_HIGHPOWER = "#FFC107"    # yellow – high-power 1-5
COLOR_WIFI = "#F44336"         # red    – WiFi 1-5
COLOR_BLUETOOTH = "#2196F3"    # blue   – Bluetooth
COLOR_ACCENT = "#00BCD4"
COLOR_BG = "#0d1117"
COLOR_CARD = "#161b22"
COLOR_RING = "#30363d"
COLOR_RING_DIM = "#21262d"
COLOR_TEXT = "#e6edf3"
COLOR_MUTED = "#8b949e"
COLOR_ICON_ON = "#00BCD4"
COLOR_ICON_OFF = "#484f58"

# ---------------------------------------------------------------------------
# Mode definitions (toolbar icons)
# kind keys used in Detection.kind
# ---------------------------------------------------------------------------

MODE_ALL = "all"
MODE_PERSON = "person"
MODE_HIGHPOWER = "highpower"
MODE_WIFI = "wifi"
MODE_BLUETOOTH = "bluetooth"
MODE_CONFIG = "config"

# (id, label, icon emoji/text, color when active)
MODE_BUTTONS: List[Dict[str, str]] = [
    {"id": MODE_ALL, "label": "All", "icon": "◎", "color": COLOR_ACCENT},
    {"id": MODE_PERSON, "label": "People", "icon": "●", "color": COLOR_PERSON},
    {"id": MODE_HIGHPOWER, "label": "HP", "icon": "●", "color": COLOR_HIGHPOWER},
    {"id": MODE_WIFI, "label": "WiFi", "icon": "●", "color": COLOR_WIFI},
    {"id": MODE_BLUETOOTH, "label": "BT", "icon": "●", "color": COLOR_BLUETOOTH},
    {"id": MODE_CONFIG, "label": "Config", "icon": "⚙", "color": COLOR_MUTED},
]

DEFAULT_ACTIVE_MODES: List[str] = [
    MODE_PERSON,
    MODE_HIGHPOWER,
    MODE_WIFI,
    MODE_BLUETOOTH,
]

# ---------------------------------------------------------------------------
# Sensor defaults
# ---------------------------------------------------------------------------

SENSOR_PREFERRED = "Rotation Vector"
SENSOR_FALLBACK = "Game Rotation Vector"
SENSOR_POLL_MS = 66
SENSOR_SMOOTH_ALPHA = 0.25

SENSOR_CANDIDATES: List[str] = [
    "Rotation Vector",
    "Game Rotation Vector",
    "Orientation",
    "Geomagnetic Rotation Vector",
]

# ---------------------------------------------------------------------------
# WiFi / Bluetooth defaults
# ---------------------------------------------------------------------------

WIFI_SCAN_INTERVAL_S = 8.0
WIFI_STRENGTH_LEVELS = 5
WIFI_MIN_RSSI = -95
WIFI_MAX_RSSI = -30

BT_SCAN_INTERVAL_S = 10.0

# ---------------------------------------------------------------------------
# Detection defaults
# ---------------------------------------------------------------------------

DETECTION_PERSIST_S = 30.0
DETECTION_KINDS = ("person", "highpower", "wifi", "bluetooth")

DEMO_DETECTIONS: List[Dict[str, Any]] = [
    {"id": "person-1", "kind": "person", "label": "Person", "strength": 1, "angle_deg": 45.0, "range_m": 12.0},
    {"id": "person-2", "kind": "person", "label": "Person", "strength": 1, "angle_deg": 200.0, "range_m": 8.0},
    {"id": "hp-1", "kind": "highpower", "label": "HP-3", "strength": 3, "angle_deg": 110.0, "range_m": 25.0},
    {"id": "hp-2", "kind": "highpower", "label": "HP-5", "strength": 5, "angle_deg": 300.0, "range_m": 18.0},
    {"id": "bt-1", "kind": "bluetooth", "label": "BT", "strength": 2, "angle_deg": 75.0, "range_m": 6.0},
    {"id": "bt-2", "kind": "bluetooth", "label": "BT", "strength": 4, "angle_deg": 250.0, "range_m": 15.0},
]

# ---------------------------------------------------------------------------
# Termux / system commands
# ---------------------------------------------------------------------------

TERMUX_SENSOR_CMD = "termux-sensor"
TERMUX_WIFI_CMD = "termux-wifi-scaninfo"
TERMUX_BT_SCAN_CMD = "termux-bluetooth-scaninfo"  # may not exist on all builds
TERMUX_PKG = "pkg"
TERMUX_API_PKG = "termux-api"

REQUIRED_PIP_PACKAGES: List[str] = [
    "nicegui",
]

# ---------------------------------------------------------------------------
# Factory JSON payloads
# ---------------------------------------------------------------------------

DEFAULT_CONFIG: Dict[str, Any] = {
    "app_name": APP_NAME,
    "version": APP_VERSION,
    "screen": {
        "orientation": SCREEN_ORIENTATION,
        "radar_size_px": RADAR_SIZE_PX,
        "update_hz": RADAR_UPDATE_HZ,
    },
    "sensors": {
        "preferred": SENSOR_PREFERRED,
        "fallback": SENSOR_FALLBACK,
        "poll_interval_ms": SENSOR_POLL_MS,
        "smoothing_alpha": SENSOR_SMOOTH_ALPHA,
    },
    "wifi": {
        "scan_interval_s": WIFI_SCAN_INTERVAL_S,
        "strength_levels": WIFI_STRENGTH_LEVELS,
        "min_rssi": WIFI_MIN_RSSI,
        "max_rssi": WIFI_MAX_RSSI,
    },
    "bluetooth": {
        "scan_interval_s": BT_SCAN_INTERVAL_S,
        "enabled": True,
    },
    "detections": {
        "people_color": COLOR_PERSON,
        "highpower_color": COLOR_HIGHPOWER,
        "wifi_color": COLOR_WIFI,
        "bluetooth_color": COLOR_BLUETOOTH,
        "max_range_m": RADAR_MAX_RANGE_M,
        "persist_seconds": DETECTION_PERSIST_S,
    },
    "ui": {
        "theme": "dark",
        "show_heading": True,
        "show_status_bar": True,
        "exit_confirm": False,
        "toolbar_position": "bottom",
    },
}

DEFAULT_DETECTIONS: Dict[str, Any] = {
    "last_update": None,
    "people": [],
    "highpower": [],
    "wifi": [],
    "bluetooth": [],
    "notes": "Runtime detection state. Re-created by installer if missing or corrupted.",
}

DEFAULT_CALIBRATION: Dict[str, Any] = {
    "heading_offset_deg": 0.0,
    "magnetometer_available": True,
    "last_calibrated": None,
    "notes": "Heading offset can be adjusted if the radar north does not match real-world north.",
}

DEFAULT_MODES: Dict[str, Any] = {
    "active": list(DEFAULT_ACTIVE_MODES),
    "notes": "Which detection kinds are visible on the radar.",
}

# ---------------------------------------------------------------------------
# Runtime helpers
# ---------------------------------------------------------------------------


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path: Path, default: Dict[str, Any] | None = None) -> Dict[str, Any]:
    ensure_data_dir()
    if not path.exists():
        if default is not None:
            save_json(path, default)
            return dict(default)
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        if default is not None:
            save_json(path, default)
            return dict(default)
        return {}


def save_json(path: Path, data: Dict[str, Any]) -> None:
    ensure_data_dir()
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_config() -> Dict[str, Any]:
    return load_json(CONFIG_PATH, DEFAULT_CONFIG)


def get_calibration() -> Dict[str, Any]:
    return load_json(CALIBRATION_PATH, DEFAULT_CALIBRATION)


def get_detections_state() -> Dict[str, Any]:
    return load_json(DETECTIONS_PATH, DEFAULT_DETECTIONS)


def save_detections_state(state: Dict[str, Any]) -> None:
    save_json(DETECTIONS_PATH, state)


def get_modes() -> Dict[str, Any]:
    return load_json(MODES_PATH, DEFAULT_MODES)


def save_modes(state: Dict[str, Any]) -> None:
    save_json(MODES_PATH, state)


def venv_python() -> Path:
    return VENV_DIR / "bin" / "python"


def venv_exists() -> bool:
    return venv_python().is_file()
