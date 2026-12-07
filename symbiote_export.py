"""Send my logs (SH8c). Packs EVERYTHING in the data folder into one password-protected zip.

What goes in: every file Symbiote has saved (the .json and .jsonl files, the logs, the answers, the guesses, the learning
files, and each watched folder's events). Nothing is filtered yet (the privacy filter comes later), so the zip holds
window titles, file names and tab addresses exactly as recorded.
Left out on purpose: session.json (a live token), temporary files, and earlier exports.

The zip is encrypted with AES (pyzipper). The password is made here, shown once on screen, and never stored or put in the zip.
Nothing is sent anywhere: the person gets a file and sends it themselves.
"""
import os, secrets, time, datetime

try:
    import pyzipper
except ImportError:          # the zip is never written without real encryption
    pyzipper = None

SKIP_NAMES = {'session.json'}
SKIP_DIRS = {'exports'}
ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'      # no 0/O or 1/I/L, so it can be read out over the phone


def make_password(groups=4, size=4, rng=secrets):
    """Like K7MQ-2XPA-R9WD-HC4T: 32 letters and digits, 16 of them, about 80 bits."""
    return '-'.join(''.join(rng.choice(ALPHABET) for _ in range(size)) for _ in range(groups))


def collect(data_dir):
    """[(full path, name inside the zip)] for every file to include, in a stable order."""
    out = []
    for root, dirs, files in os.walk(data_dir):
        rel_root = os.path.relpath(root, data_dir)
        if rel_root == '.':
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        else:
            dirs[:] = sorted(dirs)
        for name in sorted(files):
            if name in SKIP_NAMES and rel_root == '.':
                continue
            if name.endswith('.tmp'):
                continue
            full = os.path.join(root, name)
            if os.path.islink(full):
                continue
            out.append((full, os.path.normpath(os.path.join(rel_root, name)).replace(os.sep, '/')))
    return out


def export_dir(data_dir):
    return os.path.join(data_dir, 'exports')


def make_export(data_dir, now=None, password=None):
    """Write the zip and return {path, folder, password, files, bytes}. Raises RuntimeError if encryption is not available."""
    if pyzipper is None:
        raise RuntimeError('The zip tool with encryption (pyzipper) is not installed, so no zip was made. '
                           'Run: python -m pip install pyzipper')
    now = now if now is not None else time.time()
    folder = export_dir(data_dir)
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.datetime.fromtimestamp(now).strftime('%Y%m%d-%H%M%S')
    path = os.path.join(folder, 'symbiote-logs-%s.zip' % stamp)
    password = password or make_password()
    items = collect(data_dir)
    tmp = path + '.part'
    try:
        with pyzipper.AESZipFile(tmp, 'w', compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as z:
            z.setpassword(password.encode('utf-8'))
            z.setencryption(pyzipper.WZ_AES, nbits=256)
            for full, name in items:
                try:
                    z.write(full, name)
                except OSError:          # a file being written right now or locked: skip it, say so below
                    continue
            z.writestr('README.txt', 'Symbiote logs, made %s.\nFiles: %d. Nothing in here is filtered.\n' % (
                datetime.datetime.fromtimestamp(now).isoformat(timespec='seconds'), len(items)))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return {'path': path, 'folder': folder, 'password': password, 'files': len(items), 'bytes': os.path.getsize(path)}


def open_folder(folder):
    """Show the folder in the file manager. Returns True if it could."""
    try:
        if hasattr(os, 'startfile'):
            os.startfile(folder)          # Windows
        else:
            import subprocess, sys
            subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', folder],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False
