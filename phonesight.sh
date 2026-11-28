#!/data/data/com.termux/files/usr/bin/bash
# PhoneSight menu launcher for Termux (Moto G7 Power / similar)
# Always runs from the directory that contains this script (like %~dp0).

set -e

# ---- resolve script directory (Termux / Linux portable) ----
SCRIPT_PATH="${BASH_SOURCE[0]}"
while [ -L "$SCRIPT_PATH" ]; do
  SCRIPT_DIR="$(cd -P "$(dirname "$SCRIPT_PATH")" && pwd)"
  SCRIPT_PATH="$(readlink "$SCRIPT_PATH")"
  [[ $SCRIPT_PATH != /* ]] && SCRIPT_PATH="$SCRIPT_DIR/$SCRIPT_PATH"
done
ROOT="$(cd -P "$(dirname "$SCRIPT_PATH")" && pwd)"
cd "$ROOT" || exit 1

VENV_PY="$ROOT/venv/bin/python"
SYS_PY="python3"
if [ -x "$VENV_PY" ]; then
  PY="$VENV_PY"
else
  PY="$SYS_PY"
fi

clear_screen() {
  clear 2>/dev/null || printf '\033c'
}

banner_main() {
  clear_screen
  cat <<'BANNER'
 ================================================================
      PhoneSight - Bash Menu
 ================================================================




    1. Launch PhoneSight

    2. Installation / Setup




 ================================================================
BANNER
  printf " Selection; Menu Options = 1-2, Exit = X: "
}

banner_launch() {
  clear_screen
  cat <<'BANNER'
 ================================================================
      PhoneSight - Launch App
 ================================================================

  Program folder:
BANNER
  echo "    $ROOT"
  echo
  echo "  Starting server… open browser to:"
  echo "    http://127.0.0.1:8080"
  echo
  echo "  Press Ctrl-C here to stop the server."
  echo " ================================================================"
  echo
}

banner_install() {
  clear_screen
  cat <<'BANNER'
 ================================================================
      PhoneSight - Installation
 ================================================================

  Program folder:
BANNER
  echo "    $ROOT"
  echo
  echo "  Running installer (venv, packages, termux-api, data)…"
  echo " ================================================================"
  echo
}

do_launch() {
  banner_launch
  if [ ! -f "$ROOT/launcher.py" ]; then
    echo "ERROR: launcher.py not found in $ROOT"
    echo "Press Enter to return to menu."
    read -r _
    return
  fi
  if [ ! -x "$VENV_PY" ]; then
    echo "NOTE: venv not found – run option 2 (Installation) first."
    echo "Falling back to system python: $SYS_PY"
    echo
    PY="$SYS_PY"
  fi
  "$PY" "$ROOT/launcher.py" || true
  echo
  echo "Server stopped. Press Enter to return to menu."
  read -r _
}

do_install() {
  banner_install
  if [ ! -f "$ROOT/installer.py" ]; then
    echo "ERROR: installer.py not found in $ROOT"
    echo "Press Enter to return to menu."
    read -r _
    return
  fi
  # Installer itself uses system python to bootstrap the venv
  "$SYS_PY" "$ROOT/installer.py" || true
  echo
  echo "Press Enter to return to menu."
  read -r _
}

# ---- main loop ----
while true; do
  banner_main
  read -r choice
  case "$choice" in
    1)
      do_launch
      ;;
    2)
      do_install
      ;;
    [xX])
      clear_screen
      echo "PhoneSight – bye."
      exit 0
      ;;
    *)
      echo
      echo "  Invalid selection. Use 1, 2, or X."
      sleep 1
      ;;
  esac
done
