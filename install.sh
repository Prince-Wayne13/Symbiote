#!/bin/sh
# Symbiote installer for Mac/Linux: puts a "symbiote" command on your PATH.
HERE="$(cd "$(dirname "$0")" && pwd)"
command -v python3 >/dev/null || { echo "Python 3 is needed."; exit 1; }
chmod +x "$HERE/symbiote"
mkdir -p "$HOME/.local/bin" && ln -sf "$HERE/symbiote" "$HOME/.local/bin/symbiote"
echo "Done. Run: symbiote   (add ~/.local/bin to PATH if needed)"
