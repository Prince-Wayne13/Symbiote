"""Builds the Symbiote setup program on Windows.   Double-click build_installer.bat  (or: python installer/build_installer.py)

Steps: read the version -> PyInstaller bundles the program (Symbiote.exe, with the icon and version info) -> Inno Setup
makes Symbiote-Setup-<version>.exe. Everything lands inside this folder and is in .gitignore:

  installer/build/<version>/   scratch space (PyInstaller work files and the bundled program)
  installer/dist/<version>/    the finished setup:  Symbiote-Setup-<version>.exe  and  SHA256.txt

The version comes from VERSION in src/symbiote_watch.py (the same one the program reports), so the setup, the .exe's
Properties > Details tab, "Apps & features" and the running program always agree. Change it there, then build.
Needs on the build PC: Python 3.10+, `pip install pyinstaller` (done for you), and Inno Setup 6 (winget install JRSoftware.InnoSetup).
Add --dry-run to see the plan without building (works on any OS).
"""
import os, re, sys, shutil, hashlib, argparse, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
ICON = os.path.join(SRC, 'assets', 'symbiote.ico')
ISS = os.path.join(HERE, 'symbiote.iss')


def read_version():
    m = re.search(r"^VERSION\s*=\s*['\"]([^'\"]+)['\"]", open(os.path.join(SRC, 'symbiote_watch.py'), encoding='utf-8').read(), re.M)
    if not m:
        sys.exit('Could not find VERSION in src/symbiote_watch.py')
    full = m.group(1)                                          # e.g. 0.3.0-milestone1
    n = re.match(r'(\d+)\.(\d+)(?:\.(\d+))?', full)
    if not n:
        sys.exit('VERSION must start with numbers like 0.3.0 (got %r)' % full)
    numeric = '%s.%s.%s.0' % (n.group(1), n.group(2), n.group(3) or '0')
    safe = re.sub(r'[^0-9A-Za-z._-]', '-', full)               # safe for a file or folder name
    return full, numeric, safe


def version_file(path, full, numeric):
    t = tuple(int(x) for x in numeric.split('.'))
    open(path, 'w', encoding='utf-8').write('''VSVersionInfo(
  ffi=FixedFileInfo(filevers=%s, prodvers=%s, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Prince Wayne'), StringStruct('FileDescription', 'Symbiote'),
    StringStruct('FileVersion', '%s'), StringStruct('InternalName', 'Symbiote'),
    StringStruct('OriginalFilename', 'Symbiote.exe'), StringStruct('ProductName', 'Symbiote'),
    StringStruct('ProductVersion', '%s')])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])
''' % (t, t, full, full))


def find_iscc():
    for p in (shutil.which('ISCC'), shutil.which('iscc'),
              r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe', r'C:\Program Files\Inno Setup 6\ISCC.exe',
              os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Inno Setup 6', 'ISCC.exe')):
        if p and os.path.exists(p):
            return p
    return None


def run(cmd, dry):
    print('  >', ' '.join('"%s"' % c if ' ' in c else c for c in cmd))
    if not dry and subprocess.call(cmd) != 0:
        sys.exit('That step failed (see above).')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    full, numeric, safe = read_version()
    work = os.path.join(HERE, 'build', safe)
    out = os.path.join(HERE, 'dist', safe)
    bundle = os.path.join(work, 'bundle')
    print('Symbiote %s  (file version %s)\n  scratch: %s\n  result : %s' % (full, numeric, work, out))
    if not a.dry_run:
        if os.name != 'nt':
            sys.exit('Build the Windows setup on Windows (PyInstaller and Inno Setup make Windows programs only). Use --dry-run to preview.')
        iscc = find_iscc()
        if not iscc:
            sys.exit('Inno Setup 6 is not installed. Run: winget install JRSoftware.InnoSetup   then build again.')
        shutil.rmtree(work, ignore_errors=True)
    else:
        iscc = 'ISCC.exe'
    os.makedirs(work, exist_ok=True)
    vfile = os.path.join(work, 'version_info.txt')
    if not a.dry_run:
        version_file(vfile, full, numeric)
    sep = ';' if os.name == 'nt' else ':'
    data = [('web', 'web'), ('assets', 'assets'), (os.path.join('learning', 'title_words.json'), '.'),
            (os.path.join('learning', 'title_words.json'), 'learning')]
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--noconsole', '--name', 'Symbiote',
           '--icon', ICON, '--version-file', vfile, '--distpath', bundle, '--workpath', os.path.join(work, 'pyi'),
           '--specpath', work, '--paths', SRC, '--paths', os.path.join(SRC, 'learning'),
           '--collect-all', 'webview', '--hidden-import', 'pycaw', '--hidden-import', 'comtypes']
    for s, d in data:
        cmd += ['--add-data', os.path.join(SRC, s) + sep + d]
    cmd.append(os.path.join(SRC, 'symbiote_watch.py'))
    print('\n[1/2] Bundling the program with PyInstaller')
    if not a.dry_run:
        subprocess.call([sys.executable, '-m', 'pip', 'install', '--user', '-q', 'pyinstaller', '-r', os.path.join(ROOT, 'requirements.txt')])
    run(cmd, a.dry_run)
    print('\n[2/2] Making the setup with Inno Setup')
    os.makedirs(out, exist_ok=True)
    run([iscc, '/Qp', '/DAppVersion=' + full, '/DVersionNumeric=' + numeric, '/DBundleDir=' + os.path.join(bundle, 'Symbiote'),
         '/DOutDir=' + out, ISS], a.dry_run)
    exe = os.path.join(out, 'Symbiote-Setup-%s.exe' % full)
    if not a.dry_run:
        h = hashlib.sha256(open(exe, 'rb').read()).hexdigest()
        open(os.path.join(out, 'SHA256.txt'), 'w').write('%s  %s\n' % (h, os.path.basename(exe)))
        print('\nDone: %s\nSHA-256: %s' % (exe, h))
        os.startfile(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
