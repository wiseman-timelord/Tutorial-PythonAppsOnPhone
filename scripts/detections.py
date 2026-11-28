"""Detection fusion: people (green), high-power (yellow), WiFi (red), Bluetooth (blue)."""

from __future__ import annotations

import threading
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Set

from .bluetooth_scanner import BtDevice
from .configure import (
    COLOR_BLUETOOTH,
    COLOR_HIGHPOWER,
    COLOR_PERSON,
    COLOR_WIFI,
    DEMO_DETECTIONS,
    DETECTION_PERSIST_S,
    MODE_ALL,
    MODE_BLUETOOTH,
    MODE_HIGHPOWER,
    MODE_PERSON,
    MODE_WIFI,
    RADAR_MAX_RANGE_M,
    get_config,
    get_modes,
    save_detections_state,
    save_modes,
)
from .wifi_scanner import WifiAp


@dataclass
class Detection:
    id: str
    kind: str  # person | highpower | wifi | bluetooth
    label: str
    strength: int
    angle_deg: float
    range_m: float
    color: str
    last_seen: float = field(default_factory=time.time)
    meta: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class DetectionManager:
    def __init__(self) -> None:
        cfg = get_config().get("detections", {})
        self.people_color = cfg.get("people_color", COLOR_PERSON)
        self.highpower_color = cfg.get("highpower_color", COLOR_HIGHPOWER)
        self.wifi_color = cfg.get("wifi_color", COLOR_WIFI)
        self.bt_color = cfg.get("bluetooth_color", COLOR_BLUETOOTH)
        self.max_range = float(cfg.get("max_range_m", RADAR_MAX_RANGE_M))
        self.persist = float(cfg.get("persist_seconds", DETECTION_PERSIST_S))

        modes = get_modes()
        self._active: Set[str] = set(modes.get("active") or [])
        self._detections: List[Detection] = []
        self._lock = threading.Lock()
        self._demo_enabled = True
        self._demo_seeded = False

    # ---- mode filter -------------------------------------------------

    def get_active_modes(self) -> Set[str]:
        with self._lock:
            return set(self._active)

    def set_active_modes(self, modes: Set[str]) -> None:
        with self._lock:
            self._active = set(modes)
        save_modes({"active": sorted(self._active)})

    def toggle_mode(self, mode: str) -> Set[str]:
        with self._lock:
            if mode == MODE_ALL:
                # enable everything
                self._active = {MODE_PERSON, MODE_HIGHPOWER, MODE_WIFI, MODE_BLUETOOTH}
            elif mode in self._active:
                self._active.discard(mode)
            else:
                self._active.add(mode)
            active = set(self._active)
        save_modes({"active": sorted(active)})
        return active

    def enable_demo(self, enabled: bool = True) -> None:
        self._demo_enabled = enabled

    # ---- ingest ------------------------------------------------------

    def update_from_wifi(self, aps: List[WifiAp], phone_heading: float) -> None:
        now = time.time()
        new_wifi: List[Detection] = []
        for ap in aps:
            h = hash(ap.bssid or ap.ssid) & 0xFFFFFFFF
            angle = (h % 3600) / 10.0
            new_wifi.append(
                Detection(
                    id=f"wifi-{ap.bssid or ap.ssid}",
                    kind="wifi",
                    label=ap.ssid or "WiFi",
                    strength=ap.strength,
                    angle_deg=angle,
                    range_m=min(self.max_range, ap.range_m),
                    color=self.wifi_color,
                    last_seen=now,
                    meta={"rssi": ap.rssi, "bssid": ap.bssid, "freq": ap.frequency},
                )
            )
        with self._lock:
            others = [d for d in self._detections if d.kind != "wifi"]
            self._detections = others + new_wifi
            self._expire_locked(now)

    def update_from_bluetooth(self, devices: List[BtDevice], phone_heading: float) -> None:
        now = time.time()
        new_bt: List[Detection] = []
        for dev in devices:
            h = hash(dev.address or dev.name) & 0xFFFFFFFF
            angle = (h % 3600) / 10.0
            new_bt.append(
                Detection(
                    id=f"bt-{dev.address or dev.name}",
                    kind="bluetooth",
                    label=dev.name or "BT",
                    strength=dev.strength,
                    angle_deg=angle,
                    range_m=min(self.max_range, dev.range_m),
                    color=self.bt_color,
                    last_seen=now,
                    meta={"rssi": dev.rssi, "address": dev.address},
                )
            )
        with self._lock:
            others = [d for d in self._detections if d.kind != "bluetooth"]
            self._detections = others + new_bt
            self._expire_locked(now)

    def _seed_demo(self) -> None:
        if self._demo_seeded or not self._demo_enabled:
            return
        now = time.time()
        color_map = {
            "person": self.people_color,
            "highpower": self.highpower_color,
            "wifi": self.wifi_color,
            "bluetooth": self.bt_color,
        }
        demos = []
        for raw in DEMO_DETECTIONS:
            demos.append(
                Detection(
                    id=raw["id"],
                    kind=raw["kind"],
                    label=raw["label"],
                    strength=raw["strength"],
                    angle_deg=raw["angle_deg"],
                    range_m=raw["range_m"],
                    color=color_map.get(raw["kind"], "#FFFFFF"),
                    last_seen=now,
                )
            )
        with self._lock:
            self._detections.extend(demos)
        self._demo_seeded = True

    def tick(self, phone_heading: float) -> None:
        self._seed_demo()
        now = time.time()
        with self._lock:
            self._expire_locked(now)

    def _expire_locked(self, now: float) -> None:
        self._detections = [
            d
            for d in self._detections
            if (now - d.last_seen) <= self.persist or d.kind in ("person", "highpower")
        ]

    def get_all(self) -> List[Detection]:
        with self._lock:
            return list(self._detections)

    def get_for_radar(self, phone_heading: float) -> List[Dict[str, Any]]:
        active = self.get_active_modes()
        result = []
        for d in self.get_all():
            if d.kind not in active:
                continue
            display_angle = (d.angle_deg - phone_heading) % 360.0
            result.append(
                {
                    "id": d.id,
                    "kind": d.kind,
                    "label": d.label,
                    "strength": d.strength,
                    "angle_deg": display_angle,
                    "world_angle_deg": d.angle_deg,
                    "range_m": d.range_m,
                    "color": d.color,
                    "meta": d.meta,
                }
            )
        return result

    def persist(self) -> None:
        all_d = self.get_all()
        state = {
            "last_update": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "people": [d.to_dict() for d in all_d if d.kind == "person"],
            "highpower": [d.to_dict() for d in all_d if d.kind == "highpower"],
            "wifi": [d.to_dict() for d in all_d if d.kind == "wifi"],
            "bluetooth": [d.to_dict() for d in all_d if d.kind == "bluetooth"],
        }
        save_detections_state(state)
