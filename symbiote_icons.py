"""Program icons for the setup page (SH3). Standard library only; nothing is executed.

The page shows a real icon next to each program. The icon is read from the program file itself (Windows only: the
same icon Explorer shows). Anywhere else, or when anything fails, `png()` gives None and the page draws a letter tile.

Only programs Symbiote already knows from the Start Menu shortcuts and the registry "App Paths" keys can be asked for:
the page sends a program name, never a path, so it cannot be used to read an arbitrary file.
"""
import os, re, struct, zlib, threading

EXE_RE = re.compile(r'^[^\\/:*?"<>|]{1,76}\.exe$')
SIZE = 32


def available():
    """True when real icons can be read here."""
    return os.name == 'nt'


def valid_exe(exe):
    return isinstance(exe, str) and bool(EXE_RE.match(exe))


def encode_png(w, h, rgba):
    """A PNG from w*h*4 bytes of RGBA (top row first)."""
    raw = b''.join(b'\x00' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def bgra_to_rgba(buf, mask=None):
    """Windows gives blue-green-red-alpha. Old icons have no alpha: then the AND mask says which pixels are see-through."""
    out = bytearray(len(buf))
    out[0::4], out[1::4], out[2::4], out[3::4] = buf[2::4], buf[1::4], buf[0::4], buf[3::4]
    if mask is not None and not any(out[3::4]):
        for i in range(0, len(out), 4):
            out[i + 3] = 0 if mask[i] or mask[i + 1] or mask[i + 2] else 255
    return bytes(out)


def read_icon_windows(path):
    """(w, h, rgba) of the large icon of a program file, or None. Windows only."""
    if os.name != 'nt' or not path:
        return None
    try:
        import ctypes
        from ctypes import wintypes as W

        class SHFILEINFOW(ctypes.Structure):
            _fields_ = [('hIcon', W.HANDLE), ('iIcon', ctypes.c_int), ('dwAttributes', W.DWORD),
                        ('szDisplayName', W.WCHAR * 260), ('szTypeName', W.WCHAR * 80)]

        class ICONINFO(ctypes.Structure):
            _fields_ = [('fIcon', W.BOOL), ('xHotspot', W.DWORD), ('yHotspot', W.DWORD),
                        ('hbmMask', W.HBITMAP), ('hbmColor', W.HBITMAP)]

        class BITMAP(ctypes.Structure):
            _fields_ = [('bmType', W.LONG), ('bmWidth', W.LONG), ('bmHeight', W.LONG), ('bmWidthBytes', W.LONG),
                        ('bmPlanes', W.WORD), ('bmBitsPixel', W.WORD), ('bmBits', W.LPVOID)]

        class BMIH(ctypes.Structure):
            _fields_ = [('biSize', W.DWORD), ('biWidth', W.LONG), ('biHeight', W.LONG), ('biPlanes', W.WORD),
                        ('biBitCount', W.WORD), ('biCompression', W.DWORD), ('biSizeImage', W.DWORD),
                        ('biXPelsPerMeter', W.LONG), ('biYPelsPerMeter', W.LONG), ('biClrUsed', W.DWORD),
                        ('biClrImportant', W.DWORD)]

        shell32, user32, gdi32 = ctypes.windll.shell32, ctypes.windll.user32, ctypes.windll.gdi32
        shell32.SHGetFileInfoW.restype = ctypes.c_size_t
        shell32.SHGetFileInfoW.argtypes = [W.LPCWSTR, W.DWORD, ctypes.POINTER(SHFILEINFOW), W.UINT, W.UINT]
        user32.GetIconInfo.argtypes = [W.HANDLE, ctypes.POINTER(ICONINFO)]
        user32.DestroyIcon.argtypes = [W.HANDLE]
        gdi32.GetObjectW.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p]
        gdi32.CreateCompatibleDC.restype = W.HDC
        gdi32.CreateCompatibleDC.argtypes = [W.HDC]
        gdi32.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
        gdi32.DeleteObject.argtypes = [W.HANDLE]
        gdi32.DeleteDC.argtypes = [W.HDC]

        info = SHFILEINFOW()
        if not shell32.SHGetFileInfoW(path, 0, ctypes.byref(info), ctypes.sizeof(info), 0x100):   # SHGFI_ICON (large)
            return None
        hicon = info.hIcon
        ii = ICONINFO()
        if not hicon or not user32.GetIconInfo(hicon, ctypes.byref(ii)):
            return None
        dc = gdi32.CreateCompatibleDC(None)
        try:
            if not ii.hbmColor:
                return None
            bm = BITMAP()
            gdi32.GetObjectW(ii.hbmColor, ctypes.sizeof(bm), ctypes.byref(bm))
            w, h = bm.bmWidth, bm.bmHeight
            if not (0 < w <= 256 and 0 < h <= 256):
                return None

            def bits(hbm):
                hdr = BMIH(ctypes.sizeof(BMIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)    # negative height = top row first
                buf = ctypes.create_string_buffer(w * h * 4)
                if not gdi32.GetDIBits(dc, hbm, 0, h, buf, ctypes.byref(hdr), 0):
                    return None
                return bytes(buf)
            color = bits(ii.hbmColor)
            if color is None:
                return None
            mask = bits(ii.hbmMask) if ii.hbmMask else None
            return w, h, bgra_to_rgba(color, mask)
        finally:
            if ii.hbmColor:
                gdi32.DeleteObject(ii.hbmColor)
            if ii.hbmMask:
                gdi32.DeleteObject(ii.hbmMask)
            gdi32.DeleteDC(dc)
            user32.DestroyIcon(hicon)
    except Exception:
        return None


def app_path_values():
    """{exe: full path} from the registry's App Paths keys (Windows only; empty elsewhere or on any failure)."""
    try:
        import winreg
    except ImportError:
        return {}
    found = {}
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths') as k:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(k, i)
                    except OSError:
                        break
                    i += 1
                    if not sub.lower().endswith('.exe'):
                        continue
                    try:
                        val = winreg.QueryValue(k, sub)
                    except OSError:
                        continue
                    val = (val or '').strip().strip('"')
                    if val.lower().endswith('.exe'):
                        found.setdefault(sub.lower(), val)
        except OSError:
            continue
    return found


class Icons:
    """Finds a program's file from what Windows lists, and keeps the icons it has read."""

    def __init__(self, parse_target, start_menu_dirs, reader=read_icon_windows, path_values=app_path_values):
        self.parse_target, self.start_menu_dirs = parse_target, start_menu_dirs
        self.reader, self.path_values = reader, path_values
        self.paths = None
        self.cache = {}
        self.lock = threading.Lock()

    def _build(self):
        import symbiote_apps
        found = {}

        def record(p):
            tgt = self.parse_target(p)
            if tgt and tgt.lower().endswith('.exe'):
                found.setdefault(os.path.basename(tgt.replace('\\', '/')).lower(), tgt)
            return tgt
        symbiote_apps.scan_shortcuts(self.start_menu_dirs(), record)
        for exe, p in self.path_values().items():
            found.setdefault(exe, p)
        return found

    def path_for(self, exe):
        exe = (exe or '').lower()
        if not valid_exe(exe):
            return None
        with self.lock:
            if self.paths is None:
                self.paths = self._build()
            return self.paths.get(exe)

    def png(self, exe):
        """PNG bytes of the program's icon, or None (unknown program, not Windows, or the icon could not be read)."""
        exe = (exe or '').lower()
        with self.lock:
            if exe in self.cache:
                return self.cache[exe]
        path = self.path_for(exe)
        out = None
        if path:
            got = self.reader(path)
            if got:
                out = encode_png(*got)
        with self.lock:
            self.cache[exe] = out
        return out
