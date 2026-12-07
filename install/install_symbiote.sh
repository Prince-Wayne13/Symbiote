#!/bin/sh
# One-click installer for Mac/Linux:  sh install_symbiote.sh [--lite|--full|--no-autostart|--uninstall]
# Needs Python 3.11 or newer. If it is already installed it is used as it is; otherwise it is installed for you.
cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"
PYVER="3.12.10"
PY=""

say() { printf '%s\n' "$*"; }

find_python() {
  PY=""
  for c in python3.14 python3.13 python3.12 python3.11 python3 python \
           /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
           /opt/homebrew/bin/python3 /usr/local/bin/python3 "$HOME/.local/bin/python3"; do
    p="$(command -v "$c" 2>/dev/null)" || continue
    if "$p" -c 'import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)' >/dev/null 2>&1; then
      PY="$p"
      return 0
    fi
  done
  return 1
}

install_mac() {
  command -v curl >/dev/null 2>&1 || return 1
  PKG="${TMPDIR:-/tmp}/python-$PYVER-macos11.pkg"
  URL="https://www.python.org/ftp/python/$PYVER/python-$PYVER-macos11.pkg"
  rm -f "$PKG"
  curl -fL --progress-bar -o "$PKG" "$URL" || return 1
  pkgutil --check-signature "$PKG" 2>/dev/null | grep -q "Python Software Foundation" || { say "Downloaded file failed the signature check. Stopping."; rm -f "$PKG"; return 1; }
  osascript -e "do shell script \"/usr/sbin/installer -pkg '$PKG' -target /\" with administrator privileges" || { rm -f "$PKG"; return 1; }
  rm -f "$PKG"
  return 0
}

install_linux() {
  if [ "$(id -u)" -eq 0 ]; then
    S=""
  elif command -v sudo >/dev/null 2>&1; then
    S="sudo"
  else
    return 1
  fi
  if command -v apt-get >/dev/null 2>&1; then
    $S apt-get update -y
    $S apt-get install -y python3.12 python3.12-venv python3-pip python3-tk \
      || $S apt-get install -y python3 python3-venv python3-pip python3-tk
  elif command -v dnf >/dev/null 2>&1; then
    $S dnf install -y python3.12 python3-pip python3-tkinter \
      || $S dnf install -y python3 python3-pip python3-tkinter
  elif command -v pacman >/dev/null 2>&1; then
    $S pacman -S --noconfirm --needed python python-pip tk
  elif command -v zypper >/dev/null 2>&1; then
    $S zypper --non-interactive install python312 python312-pip python312-tk \
      || $S zypper --non-interactive install python3 python3-pip python3-tk
  elif command -v apk >/dev/null 2>&1; then
    $S apk add python3 py3-pip py3-tkinter
  else
    return 1
  fi
}

if ! find_python; then
  say "Python 3.11 or newer was not found. Installing Python $PYVER ..."
  if [ "$(uname)" = "Darwin" ]; then
    install_mac
  else
    install_linux
  fi
  find_python || {
    say ""
    say "Could not install Python 3.11+ automatically."
    say "Install it from https://www.python.org/downloads/ and run this file again."
    exit 1
  }
fi

say "Using: $PY"
"$PY" -m pip --version >/dev/null 2>&1 || "$PY" -m ensurepip --user >/dev/null 2>&1
export PIP_BREAK_SYSTEM_PACKAGES=1

"$PY" "$ROOT/install/install_symbiote.py" "$@"
rc=$?

if [ "$rc" -eq 0 ] && [ "$(uname)" != "Darwin" ]; then
  case " $* " in
    *" --uninstall "*) ;;
    *)
      mkdir -p "$HOME/.local/bin"
      rm -f "$HOME/.local/bin/symbiote"
      printf '#!/bin/sh\nexec "%s" "%s/src/symbiote_watch.py" "$@"\n' "$PY" "$ROOT" > "$HOME/.local/bin/symbiote"
      chmod +x "$HOME/.local/bin/symbiote"
      ;;
  esac
fi
exit "$rc"
