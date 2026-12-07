#!/bin/sh
# One-click installer for Mac/Linux:  sh install_symbiote.sh [--lite|--full|--no-autostart|--uninstall]
cd "$(dirname "$0")/.." || exit 1
command -v python3 >/dev/null || { echo "Python 3.10+ is needed (Linux: sudo apt install python3 python3-pip python3-tk)."; exit 1; }
exec python3 install/install_symbiote.py "$@"
