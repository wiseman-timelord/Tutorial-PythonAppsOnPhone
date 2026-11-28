"""Sensor access via Termux:API – orientation / heading for the radar."""

from __future__ import annotations

import json
import math
import subprocess
import threading
import time
from typing import Callable, List, Optional

from .configure import (
    SENSOR_CANDIDATES,
    SENSOR_FALLBACK,
    SENSOR_POLL_MS,
    SENSOR_PREFERRED,
    SENSOR_SMOOTH_ALPHA,
    TERMUX_SENSOR_CMD,
    get_calibration,
    get_config,
)


class HeadingProvider:
    """
    Continuously reads rotation-vector style sensors through termux-sensor
    and exposes a smoothed heading in degrees (0 = device top pointing
    roughly world-north after offset, increasing clockwise).
    """

    def __init__(self) -> None:
        cfg = get_config()
        sens = cfg.get("sensors", {})
        self.preferred = sens.get("preferred", SENSOR_PREFERRED)
        self.fallback = sens.get("fallback", SENSOR_FALLBACK)
        self.poll_ms = int(sens.get("poll_interval_ms", SENSOR_POLL_MS))
        self.alpha = float(sens.get("smoothing_alpha", SENSOR_SMOOTH_ALPHA))
        self.offset = float(get_calibration().get("heading_offset_deg", 0.0))

        self._heading = 0.0
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._listeners: List[Callable[[float], None]] = []
        self._last_error: Optional[str] = None
        self._sensor_name: Optional[str] = None

    @property
    def heading(self) -> float:
        with self._lock:
            return self._heading

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    @property
    def active_sensor(self) -> Optional[str]:
        return self._sensor_name

    def add_listener(self, cb: Callable[[float], None]) -> None:
        self._listeners.append(cb)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, name="HeadingProvider", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _discover_sensor(self) -> Optional[str]:
        try:
            out = subprocess.check_output(
                [TERMUX_SENSOR_CMD, "-l"],
                stderr=subprocess.STDOUT,
                text=True,
                timeout=8,
            )
            names = [line.strip() for line in out.splitlines() if line.strip()]
            ordered = [self.preferred, self.fallback] + list(SENSOR_CANDIDATES)
            for candidate in ordered:
                for n in names:
                    if candidate.lower() in n.lower():
                        return n
            for n in names:
                if "rotation" in n.lower() or "orientation" in n.lower():
                    return n
        except Exception as e:
            self._last_error = f"sensor list failed: {e}"
        return None

    def _read_once(self, sensor: str) -> Optional[List[float]]:
        try:
            out = subprocess.check_output(
                [TERMUX_SENSOR_CMD, "-s", sensor, "-n", "1", "-d", str(self.poll_ms)],
                stderr=subprocess.STDOUT,
                text=True,
                timeout=5,
            )
            data = json.loads(out)
            if isinstance(data, dict):
                for _key, val in data.items():
                    if isinstance(val, dict) and "values" in val:
                        return list(val["values"])
                    if isinstance(val, list):
                        return val
            if isinstance(data, list) and data:
                evt = data[0]
                if isinstance(evt, dict) and "values" in evt:
                    return list(evt["values"])
        except Exception as e:
            self._last_error = f"read failed: {e}"
        return None

    @staticmethod
    def _quaternion_to_yaw(values: List[float]) -> float:
        if len(values) >= 4:
            x, y, z, w = values[0], values[1], values[2], values[3]
        elif len(values) == 3:
            x, y, z = values
            w = math.sqrt(max(0.0, 1.0 - x * x - y * y - z * z))
        else:
            return 0.0
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        yaw = math.atan2(siny_cosp, cosy_cosp)
        return (math.degrees(yaw) + 360.0) % 360.0

    def _loop(self) -> None:
        sensor = self._discover_sensor()
        self._sensor_name = sensor
        if not sensor:
            self._last_error = "No suitable rotation/orientation sensor found"
            while self._running:
                time.sleep(1.0)
            return

        while self._running:
            values = self._read_once(sensor)
            if values:
                try:
                    raw = (self._quaternion_to_yaw(values) + self.offset) % 360.0
                    with self._lock:
                        diff = (raw - self._heading + 180.0) % 360.0 - 180.0
                        self._heading = (self._heading + self.alpha * diff) % 360.0
                    for cb in self._listeners:
                        try:
                            cb(self._heading)
                        except Exception:
                            pass
                    self._last_error = None
                except Exception as e:
                    self._last_error = f"parse: {e}"
            time.sleep(max(0.02, self.poll_ms / 1000.0))


def list_available_sensors() -> List[str]:
    try:
        out = subprocess.check_output(
            [TERMUX_SENSOR_CMD, "-l"],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=8,
        )
        return [line.strip() for line in out.splitlines() if line.strip()]
    except Exception:
        return []
