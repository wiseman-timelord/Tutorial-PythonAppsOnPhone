"""
PhoneSight – NiceGUI radar display (portrait).

Bottom toolbar: mode icons (All / People / HP / WiFi / BT / Config) + Exit.
Config opens a dialog; settings auto-save on close.
"""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional, Set

from nicegui import app, ui

from .bluetooth_scanner import BluetoothScanner
from .configure import (
    APP_NAME,
    APP_VERSION,
    CALIBRATION_PATH,
    COLOR_ACCENT,
    COLOR_BG,
    COLOR_BLUETOOTH,
    COLOR_CARD,
    COLOR_HIGHPOWER,
    COLOR_ICON_OFF,
    COLOR_ICON_ON,
    COLOR_MUTED,
    COLOR_PERSON,
    COLOR_RING,
    COLOR_RING_DIM,
    COLOR_TEXT,
    COLOR_WIFI,
    DEFAULT_HOST,
    DEFAULT_PORT,
    MODE_ALL,
    MODE_BLUETOOTH,
    MODE_BUTTONS,
    MODE_CONFIG,
    MODE_HIGHPOWER,
    MODE_PERSON,
    MODE_WIFI,
    RADAR_MAX_RANGE_M,
    RADAR_RING_FRACTIONS,
    RADAR_SIZE_PX,
    RADAR_UPDATE_HZ,
    get_calibration,
    get_config,
    save_json,
)
from .detections import DetectionManager
from .sensors import HeadingProvider
from .wifi_scanner import WifiScanner


class RadarDisplay:
    def __init__(self) -> None:
        self.cfg = get_config()
        screen = self.cfg.get("screen", {})
        det_cfg = self.cfg.get("detections", {})

        self.radar_size = int(screen.get("radar_size_px", RADAR_SIZE_PX))
        self.update_hz = float(screen.get("update_hz", RADAR_UPDATE_HZ))
        self.max_range = float(det_cfg.get("max_range_m", RADAR_MAX_RANGE_M))

        self.heading = HeadingProvider()
        self.wifi = WifiScanner()
        self.bt = BluetoothScanner()
        self.detections = DetectionManager()

        self._heading_label: Optional[ui.label] = None
        self._status_label: Optional[ui.label] = None
        self._canvas = None
        self._timer = None
        self._running = False
        self._mode_buttons: Dict[str, Any] = {}
        self._config_dialog = None

    # ------------------------------------------------------------------
    def build(self) -> None:
        ui.dark_mode().enable()
        ui.colors(primary=COLOR_ACCENT, secondary="#607D8B", accent="#FF5722")

        with ui.column().classes("w-full h-screen items-center justify-start p-1 gap-1").style(
            f"max-width: 720px; margin: 0 auto; background: {COLOR_BG};"
        ):
            # ---- top status bar ----
            with ui.row().classes("w-full items-center justify-between px-2 py-1"):
                ui.label(APP_NAME).classes("text-h6 text-weight-bold").style(f"color: {COLOR_ACCENT}")
                self._heading_label = ui.label("Heading: ---°").classes("text-body2").style(
                    f"color: {COLOR_MUTED}"
                )

            self._status_label = (
                ui.label("Starting…")
                .classes("text-caption w-full text-center")
                .style(f"color: {COLOR_MUTED}")
            )

            # ---- radar ----
            with ui.card().classes("w-full items-center q-pa-none").style(
                f"background: {COLOR_CARD}; border: 1px solid {COLOR_RING}; "
                f"width: min(96vw, {self.radar_size + 16}px);"
            ):
                self._canvas = ui.interactive_image(size=(self.radar_size, self.radar_size)).classes(
                    "rounded"
                )
                self._canvas.content = self._make_svg([])

            # ---- legend ----
            with ui.row().classes("w-full justify-center gap-3 text-caption q-mt-xs"):
                ui.label("● People").style(f"color: {COLOR_PERSON}")
                ui.label("● HP 1-5").style(f"color: {COLOR_HIGHPOWER}")
                ui.label("● WiFi 1-5").style(f"color: {COLOR_WIFI}")
                ui.label("● BT").style(f"color: {COLOR_BLUETOOTH}")

            # ---- bottom toolbar (modes + exit) ----
            with ui.row().classes("w-full justify-center items-center gap-1 q-mt-sm q-px-xs").style(
                f"background: {COLOR_CARD}; border-radius: 12px; padding: 6px 4px;"
            ):
                for m in MODE_BUTTONS:
                    btn = (
                        ui.button(f"{m['icon']}\n{m['label']}")
                        .props("flat dense no-caps")
                        .classes("text-center")
                        .style(
                            "min-width: 52px; max-width: 64px; height: 52px; "
                            "font-size: 11px; line-height: 1.15; white-space: pre-line;"
                        )
                    )
                    mid = m["id"]
                    if mid == MODE_CONFIG:
                        btn.on_click(self._open_config)
                    else:
                        btn.on_click(lambda _e, mode=mid: self._on_mode(mode))
                    self._mode_buttons[mid] = (btn, m)
                ui.button("Exit", on_click=self._exit).props("unelevated dense color=negative").classes(
                    "q-ml-sm"
                ).style("height: 44px;")

            self._refresh_mode_styles()

        # wire services
        self.wifi.add_listener(self._on_wifi)
        self.bt.add_listener(self._on_bt)
        self.heading.start()
        self.wifi.start()
        self.bt.start()
        self._running = True

        interval = max(0.05, 1.0 / self.update_hz)
        self._timer = ui.timer(interval, self._update_ui)
        app.on_shutdown(self._shutdown)

    # ------------------------------------------------------------------
    def _refresh_mode_styles(self) -> None:
        active = self.detections.get_active_modes()
        all_on = active >= {MODE_PERSON, MODE_HIGHPOWER, MODE_WIFI, MODE_BLUETOOTH}
        for mid, (btn, meta) in self._mode_buttons.items():
            if mid == MODE_CONFIG:
                btn.style(
                    f"min-width: 52px; max-width: 64px; height: 52px; font-size: 11px; "
                    f"line-height: 1.15; white-space: pre-line; color: {COLOR_MUTED};"
                )
                continue
            on = all_on if mid == MODE_ALL else (mid in active)
            col = meta["color"] if on else COLOR_ICON_OFF
            weight = "font-weight: 700;" if on else "font-weight: 400;"
            btn.style(
                f"min-width: 52px; max-width: 64px; height: 52px; font-size: 11px; "
                f"line-height: 1.15; white-space: pre-line; color: {col}; {weight}"
            )

    def _on_mode(self, mode: str) -> None:
        self.detections.toggle_mode(mode)
        self._refresh_mode_styles()

    # ------------------------------------------------------------------
    def _open_config(self) -> None:
        cfg = get_config()
        cal = get_calibration()

        with ui.dialog() as dialog, ui.card().style(
            f"background: {COLOR_CARD}; min-width: min(92vw, 360px); max-width: 420px;"
        ):
            self._config_dialog = dialog
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Configuration").classes("text-h6").style(f"color: {COLOR_ACCENT}")
                ui.button(icon="close", on_click=lambda: self._close_config(dialog)).props(
                    "flat round dense"
                )

            ui.separator()

            # Heading offset
            offset = float(cal.get("heading_offset_deg", 0.0))
            ui.label("Heading offset (°)").classes("text-caption").style(f"color: {COLOR_MUTED}")
            offset_input = ui.number(value=offset, min=-180, max=360, step=1).classes("w-full")

            # Radar size
            size = int(cfg.get("screen", {}).get("radar_size_px", RADAR_SIZE_PX))
            ui.label("Radar size (px)").classes("text-caption").style(f"color: {COLOR_MUTED}")
            size_input = ui.number(value=size, min=320, max=720, step=10).classes("w-full")

            # Max range
            mx = float(cfg.get("detections", {}).get("max_range_m", RADAR_MAX_RANGE_M))
            ui.label("Max range (m)").classes("text-caption").style(f"color: {COLOR_MUTED}")
            range_input = ui.number(value=mx, min=10, max=200, step=5).classes("w-full")

            # Update Hz
            hz = float(cfg.get("screen", {}).get("update_hz", RADAR_UPDATE_HZ))
            ui.label("UI update rate (Hz)").classes("text-caption").style(f"color: {COLOR_MUTED}")
            hz_input = ui.number(value=hz, min=5, max=30, step=1).classes("w-full")

            # WiFi interval
            wint = float(cfg.get("wifi", {}).get("scan_interval_s", 8))
            ui.label("WiFi scan interval (s)").classes("text-caption").style(f"color: {COLOR_MUTED}")
            wifi_input = ui.number(value=wint, min=3, max=60, step=1).classes("w-full")

            ui.label(
                "Changes are saved automatically when you close this window."
            ).classes("text-caption q-mt-sm").style(f"color: {COLOR_MUTED}")

            # stash widgets for save
            dialog._ps_widgets = {
                "offset": offset_input,
                "size": size_input,
                "range": range_input,
                "hz": hz_input,
                "wifi": wifi_input,
            }

        dialog.on("hide", lambda: self._save_config_from_dialog(dialog))
        dialog.open()

    def _close_config(self, dialog) -> None:
        self._save_config_from_dialog(dialog)
        dialog.close()

    def _save_config_from_dialog(self, dialog) -> None:
        widgets = getattr(dialog, "_ps_widgets", None)
        if not widgets:
            return
        try:
            cfg = get_config()
            cal = get_calibration()

            cal["heading_offset_deg"] = float(widgets["offset"].value or 0)
            self.heading.offset = cal["heading_offset_deg"]
            save_json(CALIBRATION_PATH, cal)

            cfg.setdefault("screen", {})["radar_size_px"] = int(widgets["size"].value or RADAR_SIZE_PX)
            cfg["screen"]["update_hz"] = float(widgets["hz"].value or RADAR_UPDATE_HZ)
            cfg.setdefault("detections", {})["max_range_m"] = float(
                widgets["range"].value or RADAR_MAX_RANGE_M
            )
            self.max_range = cfg["detections"]["max_range_m"]
            cfg.setdefault("wifi", {})["scan_interval_s"] = float(widgets["wifi"].value or 8)
            self.wifi.interval = cfg["wifi"]["scan_interval_s"]

            from .configure import CONFIG_PATH

            save_json(CONFIG_PATH, cfg)
            ui.notify("Settings saved", type="positive", timeout=1500)
        except Exception as e:
            ui.notify(f"Save error: {e}", type="negative")

    # ------------------------------------------------------------------
    def _make_svg(self, items: List[Dict[str, Any]], heading: float = 0.0) -> str:
        s = self.radar_size
        cx = cy = s / 2.0
        max_r = s * 0.42

        parts: List[str] = [
            f'<svg width="{s}" height="{s}" viewBox="0 0 {s} {s}" '
            f'xmlns="http://www.w3.org/2000/svg" style="background:{COLOR_BG};">',
            f'<circle cx="{cx}" cy="{cy}" r="{max_r}" fill="none" '
            f'stroke="{COLOR_RING}" stroke-width="2"/>',
        ]
        for frac in RADAR_RING_FRACTIONS:
            r = max_r * frac
            parts.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                f'stroke="{COLOR_RING_DIM}" stroke-width="1"/>'
            )
        parts.append(
            f'<line x1="{cx}" y1="{cy - max_r}" x2="{cx}" y2="{cy + max_r}" '
            f'stroke="{COLOR_RING}" stroke-width="1"/>'
        )
        parts.append(
            f'<line x1="{cx - max_r}" y1="{cy}" x2="{cx + max_r}" y2="{cy}" '
            f'stroke="{COLOR_RING}" stroke-width="1"/>'
        )
        parts.append(
            f'<polygon points="{cx},{cy - max_r - 8} {cx - 7},{cy - max_r + 4} '
            f'{cx + 7},{cy - max_r + 4}" fill="{COLOR_ACCENT}"/>'
        )
        parts.append(
            f'<text x="{cx}" y="{cy - max_r - 14}" text-anchor="middle" '
            f'fill="{COLOR_ACCENT}" font-size="12" font-family="sans-serif">FWD</text>'
        )

        for it in items:
            ang = math.radians(it["angle_deg"] - 90.0)
            dist = min(1.0, float(it["range_m"]) / self.max_range)
            r = max_r * dist
            x = cx + r * math.cos(ang)
            y = cy + r * math.sin(ang)
            color = it.get("color", "#FFFFFF")
            strength = max(1, min(5, int(it.get("strength", 1))))
            radius = 5 + strength * 2.0
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{color}" '
                f'stroke="#ffffff" stroke-width="1" opacity="0.9"/>'
            )
            label = ""
            if it["kind"] in ("wifi", "highpower"):
                label = str(strength)
            if label:
                parts.append(
                    f'<text x="{x:.1f}" y="{y + radius + 12:.1f}" text-anchor="middle" '
                    f'fill="{COLOR_TEXT}" font-size="11" font-family="sans-serif">{label}</text>'
                )

        parts.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="{COLOR_ACCENT}"/>')
        parts.append("</svg>")
        return "".join(parts)

    def _on_wifi(self, aps) -> None:
        self.detections.update_from_wifi(aps, self.heading.heading)

    def _on_bt(self, devices) -> None:
        self.detections.update_from_bluetooth(devices, self.heading.heading)

    def _update_ui(self) -> None:
        if not self._running:
            return
        h = self.heading.heading
        self.detections.tick(h)
        items = self.detections.get_for_radar(h)

        if self._heading_label:
            self._heading_label.set_text(f"Heading: {h:5.1f}°")

        status: List[str] = []
        if self.heading.active_sensor:
            status.append(self.heading.active_sensor.split()[0])
        if self.heading.last_error:
            status.append(f"Sens:{self.heading.last_error[:28]}")
        if self.wifi.last_error:
            status.append(f"WiFi:{self.wifi.last_error[:28]}")
        if self.bt.last_error:
            status.append(f"BT:{self.bt.last_error[:28]}")
        status.append(f"n={len(items)}")
        if self._status_label:
            self._status_label.set_text(" | ".join(status))

        if self._canvas:
            self._canvas.content = self._make_svg(items, h)

    def _exit(self) -> None:
        self._shutdown()
        ui.notify("Shutting down…", type="warning")
        ui.timer(0.4, lambda: app.shutdown(), once=True)

    def _shutdown(self) -> None:
        self._running = False
        try:
            self.detections.persist()
        except Exception:
            pass
        self.heading.stop()
        self.wifi.stop()
        self.bt.stop()
        if self._timer:
            self._timer.deactivate()


def run_gui(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
    display = RadarDisplay()
    display.build()
    ui.run(
        host=host,
        port=port,
        title=f"{APP_NAME} {APP_VERSION}",
        favicon="📡",
        dark=True,
        reload=False,
        show=False,
    )
