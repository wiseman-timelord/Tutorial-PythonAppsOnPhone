#!/usr/bin/env python3
"""PhoneSight entry point (v3). Prefer ./venv/bin/python launcher.py"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="PhoneSight – orientation-aware RF radar")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--no-demo", action="store_true")
    args = parser.parse_args()

    try:
        from scripts.configure import (
            APP_NAME,
            APP_VERSION,
            DEFAULT_HOST,
            DEFAULT_PORT,
            VENV_DIR,
            ensure_data_dir,
            get_config,
            venv_exists,
        )

        ensure_data_dir()
        cfg = get_config()
    except Exception as e:
        print(f"[launcher] Config / import error: {e}")
        print("           Run:  python installer.py")
        print(f"           Or:   bash {ROOT / 'phonesight.sh'}")
        return 1

    if not venv_exists():
        print(f"[launcher] WARNING: venv not found at {VENV_DIR}")
        print("           Run installer (menu option 2) first.")
        print()

    host = args.host or DEFAULT_HOST
    port = args.port or DEFAULT_PORT

    print(f"{APP_NAME} v{cfg.get('version', APP_VERSION)}")
    print(f"  Location {ROOT}")
    print(f"  Binding  http://{host}:{port}")
    print("  Open that URL on the phone browser.")
    print("  Exit button in the UI or Ctrl-C here to stop.")
    print()

    try:
        if args.no_demo:
            from scripts import detections as det_mod

            _orig = det_mod.DetectionManager.__init__

            def _patched(self, *a, **k):
                _orig(self, *a, **k)
                self._demo_enabled = False

            det_mod.DetectionManager.__init__ = _patched

        from scripts.displays import run_gui

        run_gui(host=host, port=port)
    except ImportError as e:
        print(f"[launcher] Missing dependency: {e}")
        print("           Run installer (menu option 2).")
        return 1
    except KeyboardInterrupt:
        print("\n[launcher] Interrupted – bye.")
        return 0
    except Exception as e:
        print(f"[launcher] Fatal: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
