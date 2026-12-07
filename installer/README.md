# Building the Symbiote setup

Double-click `build_installer.bat` (needs Python 3.10+ and Inno Setup 6: `winget install JRSoftware.InnoSetup`).

| File | What it is |
|---|---|
| `symbiote.iss` | The Inno Setup script (the wizard: tasks, shortcuts, autostart, Lite mode, icon). |
| `build_installer.py` | Reads the version, bundles with PyInstaller, runs Inno Setup, writes a SHA-256. |
| `build_installer.bat` | Double-click wrapper. |

Output (both folders are in `.gitignore`, so the repo stays clean):

```
installer/build/<version>/   scratch (can be deleted any time)
installer/dist/<version>/Symbiote-Setup-<version>.exe  +  SHA256.txt
```

**Version:** set `VERSION` in `src/symbiote_watch.py` (for example `0.3.0` or `0.3.0-milestone1`). The setup file name, the
wizard, "Apps & features", the .exe's Properties > Details and the running program all use that one number.

**Icon:** `src/assets/symbiote.ico` (16 to 256 px) is used for the setup file, the wizard, `Symbiote.exe`, the shortcuts and "Apps & features".

**Update:** run a newer setup over an old install. It stops Symbiote, replaces the program and keeps your data in `~/.symbiote`.
Uninstall also keeps that data.
