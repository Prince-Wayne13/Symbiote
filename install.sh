#!/bin/sh
# Symbiote installer for Mac/Linux: puts a "symbiote" command on your PATH.
HERE="$(cd "$(dirname "$0")" && pwd)"
command -v python3 >/dev/null || { echo "Python 3 is needed."; exit 1; }
chmod +x "$HERE/symbiote"
python3 -c "import numpy" 2>/dev/null || python3 -m pip install --user -r "$HERE/requirements.txt" || echo "Could not install numpy. Run: python3 -m pip install numpy"
mkdir -p "$HOME/.local/bin" && ln -sf "$HERE/symbiote" "$HOME/.local/bin/symbiote"
echo "Done. Run: symbiote   (add ~/.local/bin to PATH if needed)"
