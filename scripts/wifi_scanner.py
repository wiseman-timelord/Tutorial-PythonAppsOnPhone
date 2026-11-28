"""WiFi scanning via Termux:API and strength mapping."""

from __future__ import annotations

import json
import subprocess
import threading
import time
from dataclasses import asdict, dataclass
from typing import Callable, List, Optional

from .configure import (
    TERMUX_WIFI_CMD,
    WIFI_MAX_RSSI,
    WIFI_MIN_RSSI,
    WIFI_SCAN_INTERVAL_S,
    WIFI_STRENGTH_LEVELS,
    get_config,
)


@dataclass
class WifiAp:
    ssid: str
    bssid: str
    rssi: int
    frequency: int
    strength: int  # 1..5
    angle_deg: float = 0.0
    range_m: float = 20.0

    def to_dict(self) -> dict:
        return asdict(self)


class WifiScanner:
    def __init__(self) -> None:
        cfg = get_config().get("wifi", {})
        self.interval = float(cfg.get("scan_interval_s", WIFI_SCAN_INTERVAL_S))
        self.levels = int(cfg.get("strength_levels", WIFI_STRENGTH_LEVELS))
        self.min_rssi = int(cfg.get("min_rssi", WIFI_MIN_RSSI))
        self.max_rssi = int(cfg.get("max_rssi", WIFI_MAX_RSSI))

        self._aps: List[WifiAp] = []
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._listeners: List[Callable[[List[WifiAp]], None]] = []
        self._last_error: Optional[str] = None

    @property
    def access_points(self) -> List[WifiAp]:
        with self._lock:
            return list(self._aps)

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    def add_listener(self, cb: Callable[[List[WifiAp]], None]) -> None:
        self._listeners.append(cb)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, name="WifiScanner", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def _rssi_to_strength(self, rssi: int) -> int:
        if rssi <= self.min_rssi:
            return 1
        if rssi >= self.max_rssi:
            return self.levels
        ratio = (rssi - self.min_rssi) / max(1, (self.max_rssi - self.min_rssi))
        level = 1 + int(ratio * (self.levels - 1))
        return max(1, min(self.levels, level))

    def _scan_once(self) -> List[WifiAp]:
        try:
            out = subprocess.check_output(
                [TERMUX_WIFI_CMD],
                stderr=subprocess.STDOUT,
                text=True,
                timeout=15,
            )
            data = json.loads(out)
            if not isinstance(data, list):
                return []
            results: List[WifiAp] = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                ssid = item.get("ssid") or item.get("SSID") or "<hidden>"
                bssid = item.get("bssid") or item.get("BSSID") or ""
                rssi = int(item.get("rssi") or item.get("level") or item.get("RSSI") or -100)
                freq = int(item.get("frequency") or item.get("freq") or 0)
                strength = self._rssi_to_strength(rssi)
                range_m = max(2.0, min(50.0, (self.max_rssi - rssi) * 0.8 + 5.0))
                results.append(
                    WifiAp(
                        ssid=str(ssid)[:32],
                        bssid=str(bssid),
                        rssi=rssi,
                        frequency=freq,
                        strength=strength,
                        range_m=range_m,
                    )
                )
            results.sort(key=lambda a: a.rssi, reverse=True)
            self._last_error = None
            return results
        except FileNotFoundError:
            self._last_error = f"{TERMUX_WIFI_CMD} not found – install termux-api"
            return []
        except Exception as e:
            self._last_error = f"wifi scan: {e}"
            return []

    def _loop(self) -> None:
        while self._running:
            aps = self._scan_once()
            with self._lock:
                self._aps = aps
            for cb in self._listeners:
                try:
                    cb(aps)
                except Exception:
                    pass
            elapsed = 0.0
            while self._running and elapsed < self.interval:
                time.sleep(0.25)
                elapsed += 0.25
