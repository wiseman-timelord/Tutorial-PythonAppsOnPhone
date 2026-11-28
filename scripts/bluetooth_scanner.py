"""Bluetooth scanning – Termux:API when available, otherwise empty set."""

from __future__ import annotations

import json
import subprocess
import threading
import time
from dataclasses import asdict, dataclass
from typing import Callable, List, Optional

from .configure import BT_SCAN_INTERVAL_S, TERMUX_BT_SCAN_CMD, get_config


@dataclass
class BtDevice:
    name: str
    address: str
    rssi: int
    strength: int  # 1..5
    range_m: float = 10.0

    def to_dict(self) -> dict:
        return asdict(self)


class BluetoothScanner:
    def __init__(self) -> None:
        cfg = get_config().get("bluetooth", {})
        self.interval = float(cfg.get("scan_interval_s", BT_SCAN_INTERVAL_S))
        self.enabled = bool(cfg.get("enabled", True))
        self._devices: List[BtDevice] = []
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._listeners: List[Callable[[List[BtDevice]], None]] = []
        self._last_error: Optional[str] = None
        self._available: Optional[bool] = None

    @property
    def devices(self) -> List[BtDevice]:
        with self._lock:
            return list(self._devices)

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    def add_listener(self, cb: Callable[[List[BtDevice]], None]) -> None:
        self._listeners.append(cb)

    def start(self) -> None:
        if self._running or not self.enabled:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, name="BluetoothScanner", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def _rssi_to_strength(self, rssi: int) -> int:
        # typical BT RSSI roughly -100 .. -40
        if rssi <= -90:
            return 1
        if rssi >= -45:
            return 5
        ratio = (rssi + 90) / 45.0
        return max(1, min(5, 1 + int(ratio * 4)))

    def _scan_once(self) -> List[BtDevice]:
        # termux-bluetooth-scaninfo is not on every Termux:API build;
        # fail soft and return empty list.
        try:
            out = subprocess.check_output(
                [TERMUX_BT_SCAN_CMD],
                stderr=subprocess.STDOUT,
                text=True,
                timeout=20,
            )
            data = json.loads(out)
            if not isinstance(data, list):
                return []
            results: List[BtDevice] = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                name = item.get("name") or item.get("Name") or "BT"
                addr = item.get("address") or item.get("mac") or item.get("Address") or ""
                rssi = int(item.get("rssi") or item.get("RSSI") or -80)
                strength = self._rssi_to_strength(rssi)
                range_m = max(1.0, min(30.0, (-rssi - 30) * 0.4))
                results.append(
                    BtDevice(
                        name=str(name)[:24],
                        address=str(addr),
                        rssi=rssi,
                        strength=strength,
                        range_m=range_m,
                    )
                )
            self._last_error = None
            self._available = True
            return results
        except FileNotFoundError:
            self._available = False
            self._last_error = None  # not an error – feature simply unavailable
            return []
        except Exception as e:
            self._last_error = f"bt scan: {e}"
            return []

    def _loop(self) -> None:
        while self._running:
            devs = self._scan_once()
            with self._lock:
                self._devices = devs
            for cb in self._listeners:
                try:
                    cb(devs)
                except Exception:
                    pass
            elapsed = 0.0
            while self._running and elapsed < self.interval:
                time.sleep(0.25)
                elapsed += 0.25
