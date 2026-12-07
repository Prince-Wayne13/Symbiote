"""Symbiote one-click installer (Windows, Mac, Linux). Run by INSTALL_SYMBIOTE.bat / install_symbiote.sh.

  python install/install_symbiote.py            auto: picks Lite mode on small / slow laptops
  python install/install_symbiote.py --lite     force Lite mode (least CPU, memory and screen use)
  python install/install_symbiote.py --full     force normal mode
  python install/install_symbiote.py --no-autostart
  python install/install_symbiote.py --uninstall   remove shortcuts and the start-at-login entry (your data stays)
"""
import os, sys, json, subprocess, argparse, shutil, plistlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
DATA = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')
WIN = os.name == 'nt'
MAC = sys.platform == 'darwin'

# Lite mode: the same program, asked to look less often and draw less. Written to config.json (edit any time, no restart).
LITE = {'front_poll_seconds': 2.0, 'front_heartbeat_seconds': 60, 'input_move_poll_seconds': 0.25,
        'device_poll_seconds': 10.0, 'programs_poll_seconds': 6.0, 'mascot_fps': 3, 'mascot_poll_seconds': 60,
        'max_dots_drawn': 1200, 'max_links_drawn': 2500, 'max_bolts': 150,
        'force_layout_max_nodes': 250, 'star_layout_max_nodes': 2500, 'hub_split_children': 80}


def say(*a):
    print(*a, flush=True)


def ram_gb():
    try:
        if WIN:
            import ctypes
            class MS(ctypes.Structure):
                _fields_ = [('l', ctypes.c_ulong), ('m', ctypes.c_ulong), ('total', ctypes.c_ulonglong)] + \
                           [(n, ctypes.c_ulonglong) for n in ('a', 'b', 'c', 'd', 'e')]
            m = MS(); m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.total / 2**30
        if MAC:
            return int(subprocess.check_output(['sysctl', '-n', 'hw.memsize']).strip()) / 2**30
        for line in open('/proc/meminfo'):
            if line.startswith('MemTotal'):
                return int(line.split()[1]) / 2**20
    except Exception:
        pass
    return None


def screen_px():
    try:
        if WIN:
            import ctypes
            return ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)
        import tkinter
        r = tkinter.Tk(); r.withdraw()
        wh = (r.winfo_screenwidth(), r.winfo_screenheight()); r.destroy()
        return wh
    except Exception:
        return None


def choose_mode(force):
    if force:
        return force
    ram, cores, scr = ram_gb(), os.cpu_count() or 2, screen_px()
    say('  This computer: RAM %s, %d CPU threads, screen %s' % ('%.1f GB' % ram if ram else '?', cores, '%dx%d' % scr if scr else '?'))
    small = (ram is not None and ram <= 4.5) or cores <= 2 or (scr is not None and scr[0] <= 1366)
    return 'lite' if small else 'full'


def write_config(mode):
    os.makedirs(DATA, exist_ok=True)
    p = os.path.join(DATA, 'config.json')
    try:
        cfg = json.load(open(p, encoding='utf-8'))
    except Exception:
        cfg = {}
    if mode == 'lite':
        cfg.update(LITE)
    else:
        for k in LITE:
            cfg.pop(k, None)                 # back to the program's own defaults
    json.dump(cfg, open(p, 'w', encoding='utf-8'), indent=2)
    say('  Mode: %s  (settings file: %s)' % (mode.upper(), p))


def pip_install():
    say('  Installing packages (numpy, pyzipper%s) ...' % (', pycaw, pywebview' if WIN else ''))
    r = subprocess.call([sys.executable, '-m', 'pip', 'install', '--user', '--disable-pip-version-check', '-r', os.path.join(ROOT, 'requirements.txt')])
    if r != 0:
        say('  ! Some packages failed. Check your internet, then run this installer again.')
    return r == 0


def bg_python():
    if WIN:
        w = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        if os.path.exists(w):
            return w
    return sys.executable


KEEP = os.path.join(ROOT, 'tools', 'keep_running.py')      # watcher + restart loop, no console window with pythonw
LAUNCH = os.path.join(SRC, 'symbiote_watch.py')            # opens the Symbiote window/setup page
ICON = os.path.join(SRC, 'assets', 'symbiote.ico')


def win_shortcut(folder_kind, name, target, args, icon=ICON):
    ps = ("$s=New-Object -ComObject WScript.Shell;$d=[Environment]::GetFolderPath('%s');"
          "$l=$s.CreateShortcut($d+'\\%s.lnk');$l.TargetPath='%s';$l.Arguments='\"%s\"';"
          "$l.WorkingDirectory='%s';$l.IconLocation='%s';$l.WindowStyle=7;$l.Save()") % (folder_kind, name, target, args, ROOT, icon)
    return subprocess.call(['powershell', '-NoProfile', '-Command', ps]) == 0


def win_paths():
    out = subprocess.check_output(['powershell', '-NoProfile', '-Command',
        "[Environment]::GetFolderPath('Desktop');[Environment]::GetFolderPath('Programs');[Environment]::GetFolderPath('Startup')"], text=True).split()
    return dict(zip(('Desktop', 'Programs', 'Startup'), out))


def install_shortcuts(autostart):
    py = bg_python()
    if WIN:
        win_shortcut('Desktop', 'Symbiote', py, LAUNCH)
        win_shortcut('Programs', 'Symbiote', py, LAUNCH)
        if autostart:
            win_shortcut('Startup', 'Symbiote (autostart)', py, KEEP)
            say('  Autostart: ON (starts quietly when you sign in to Windows, restarts itself if it stops)')
    elif MAC:
        if autostart:
            d = os.path.expanduser('~/Library/LaunchAgents'); os.makedirs(d, exist_ok=True)
            plistlib.dump({'Label': 'com.symbiote.app', 'ProgramArguments': [sys.executable, KEEP], 'RunAtLoad': True,
                           'KeepAlive': False, 'WorkingDirectory': ROOT}, open(os.path.join(d, 'com.symbiote.app.plist'), 'wb'))
            say('  Autostart: ON (LaunchAgent)')
    else:
        b = os.path.expanduser('~/.local/bin'); os.makedirs(b, exist_ok=True)
        sh = os.path.join(ROOT, 'run', 'symbiote.sh')
        os.chmod(sh, 0o755)
        link = os.path.join(b, 'symbiote')
        if os.path.lexists(link): os.remove(link)
        os.symlink(sh, link)
        apps = os.path.expanduser('~/.local/share/applications'); os.makedirs(apps, exist_ok=True)
        entry = '[Desktop Entry]\nType=Application\nName=Symbiote\nExec=%s %s\nIcon=%s\nTerminal=false\n' % (sys.executable, LAUNCH, os.path.join(SRC, 'assets', 'symbiote-icon-128.png'))
        open(os.path.join(apps, 'symbiote.desktop'), 'w').write(entry)
        if autostart:
            a = os.path.expanduser('~/.config/autostart'); os.makedirs(a, exist_ok=True)
            open(os.path.join(a, 'symbiote.desktop'), 'w').write(entry.replace(LAUNCH, KEEP).replace('Name=Symbiote', 'Name=Symbiote (autostart)'))
            say('  Autostart: ON (~/.config/autostart)')


def uninstall():
    targets = []
    if WIN:
        for k, v in win_paths().items():
            targets += [os.path.join(v, 'Symbiote.lnk'), os.path.join(v, 'Symbiote (autostart).lnk')]
    elif MAC:
        targets = [os.path.expanduser('~/Library/LaunchAgents/com.symbiote.app.plist')]
    else:
        targets = [os.path.expanduser(p) for p in ('~/.config/autostart/symbiote.desktop', '~/.local/share/applications/symbiote.desktop', '~/.local/bin/symbiote')]
    for t in targets:
        if os.path.lexists(t):
            os.remove(t); say('  removed', t)
    subprocess.call([sys.executable, LAUNCH, 'stop'])
    say('Uninstalled. Your recorded data is still in %s (delete that folder to remove it).' % DATA)


def start_now():
    kw = {}
    if WIN:
        kw['creationflags'] = 0x08000000
    subprocess.Popen([bg_python(), KEEP], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    subprocess.Popen([bg_python(), LAUNCH], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--lite', action='store_true'); g.add_argument('--full', action='store_true')
    ap.add_argument('--no-autostart', action='store_true'); ap.add_argument('--uninstall', action='store_true')
    ap.add_argument('--skip-pip', action='store_true'); ap.add_argument('--no-start', action='store_true')
    a = ap.parse_args(argv)
    if sys.version_info < (3, 10):
        say('Symbiote needs Python 3.10 or newer (you have %s).' % sys.version.split()[0]); return 1
    if a.uninstall:
        uninstall(); return 0
    say('Installing Symbiote from %s' % ROOT)
    if not a.skip_pip:
        pip_install()
    write_config(choose_mode('lite' if a.lite else 'full' if a.full else None))
    install_shortcuts(not a.no_autostart)
    if not a.no_start:
        say('  Starting Symbiote now ...'); start_now()
    say('\nDone. Use the "Symbiote" shortcut any time. Nothing is recorded until you accept the agreement and finish setup.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
