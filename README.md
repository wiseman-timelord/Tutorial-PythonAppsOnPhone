# PhoneSight v3

Orientation-aware radar for Termux on Motorola G7 Power (LineageOS 22.2) / Python 3.14.

## Detections

| Kind | Colour | Label |
|------|--------|-------|
| People | **Green** | individual dots |
| High-power | **Yellow** | strength 1–5 |
| WiFi | **Red** | strength 1–5 |
| Bluetooth | **Blue** | BT devices |

Bottom toolbar toggles which kinds are shown, plus **Config** (⚙) and **Exit**.

## Quick start

```bash
unzip PhoneSight_v3.zip
cd PhoneSight
bash phonesight.sh
```

Menu:

1. Launch PhoneSight  
2. Installation / Setup  
X. Exit  

`phonesight.sh` always `cd`s to its own folder (Termux equivalent of `%~dp0`).

## Installer

Creates `./venv/`, installs `nicegui` into it, installs `termux-api` via `pkg` only if missing, recreates `data/*.json`, and **asks** whether to create a home-screen shortcut.

```
python installer.py
python installer.py --yes-shortcut
python installer.py --no-shortcut
```

Program location is printed clearly throughout.

## Layout

```
PhoneSight/
├── phonesight.sh          # bash menu
├── installer.py
├── launcher.py
├── run_phonesight.sh      # created by installer (shortcut target)
├── data/
│   ├── config.json
│   ├── detections.json
│   ├── calibration.json
│   └── modes.json
├── scripts/
│   ├── configure.py       # all globals / constants / maps
│   ├── sensors.py
│   ├── wifi_scanner.py
│   ├── bluetooth_scanner.py
│   ├── detections.py
│   └── displays.py        # GUI + toolbar + config dialog
└── venv/                  # created by installer
```

## Config dialog

Tap ⚙ → popup with heading offset, radar size, max range, update rate, WiFi interval.  
Closing the dialog (X) **auto-saves**.

## Notes

- People / high-power / some BT dots may be demo until real detectors are wired in.
- WiFi/BT angles use stable ID hashes (single antenna → no true AoA).
- Install **Termux:API** Android app from F-Droid and grant sensor permissions.
