#!/bin/sh
# Symbiote installer for Mac/Linux: puts a "symbiote" command on your PATH.
HERE="$(cd "$(dirname "$0")/.." && pwd)"
command -v python3 >/dev/null || { echo "Python 3 is needed."; exit 1; }
python3 -m pip install --user -r "$HERE/requirements.txt" || echo "Could not install numpy; run: python3 -m pip install numpy"
chmod +x "$HERE/run/symbiote.sh"
mkdir -p "$HOME/.local/bin" && ln -sf "$HERE/run/symbiote.sh" "$HOME/.local/bin/symbiote"
echo "Done. Run: symbiote   (add ~/.local/bin to PATH if needed)"
