"""SH11: Symbiote's pages in a window of its own (pywebview on Microsoft's WebView2), not a browser tab.

launch(page)  starts a separate, windowless-console process that shows the page. The mascot and the starter use it.
show(page)    is that process. If a proper window cannot open (not Windows, pywebview missing, WebView2 missing),
              the page opens in your normal browser instead and the reason goes to symbiote_data.log.
pywebview on its own falls back to the old Internet Explorer engine when WebView2 is missing, which cannot draw
these pages, so that case is checked here and sent to the browser.
"""
import os, subprocess, webbrowser, urllib.parse

import symbiote_front
import symbiote_paths
import symbiote_supervisor

TITLE = 'Symbiote · window'      # starts like the pages, so looking at it is not counted as your activity
PAGES = ('', 'setup', 'habits', 'agreement')
ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'symbiote.ico')


def set_window_icon(window, icon=ICON, log=None):
    """pywebview ignores its icon option on Windows, so the window and taskbar icon are set directly (WM_SETICON).
    Never raises: when it cannot, the window simply keeps the default icon and the reason goes to the log."""
    log = log or symbiote_front.get_logger().info
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = 0
        try:
            hwnd = int(window.native.Handle.ToInt64())
        except Exception as ex:                                      # not reachable that way: find the window by its title
            log('window handle not read directly (%s); looking it up by title', ex)
        if not hwnd:
            user32.FindWindowW.restype = ctypes.c_void_p
            hwnd = int(user32.FindWindowW(None, TITLE) or 0)
        if not hwnd:
            raise RuntimeError('the window was not found')
        user32.LoadImageW.restype = ctypes.c_void_p
        user32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        for which, size in ((1, 32), (0, 16)):                      # ICON_BIG for the taskbar, ICON_SMALL for the title bar
            h = user32.LoadImageW(None, icon, 1, size, size, 0x10)   # IMAGE_ICON, LR_LOADFROMFILE
            if h:
                user32.SendMessageW(hwnd, 0x80, which, h)            # WM_SETICON
        return True
    except Exception as ex:
        log('could not set the window icon (%s: %s)', type(ex).__name__, ex)
        return False


def clean_page(page):
    """Only Symbiote's own pages, with the one query the setup page understands (?program=name.exe)."""
    u = urllib.parse.urlsplit(str(page or ''))
    name = u.path.strip('/')
    if name not in PAGES:
        return ''
    program = (urllib.parse.parse_qs(u.query).get('program') or [''])[0]
    if name == 'setup' and program:
        return 'setup?program=' + urllib.parse.quote(program[:80])
    if name == 'setup' and u.fragment == 'logs':
        return 'setup#logs'
    return name


def _start(args, popen):
    kw = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
    if os.name == 'nt':
        kw['creationflags'] = symbiote_supervisor.no_window_flags()
    return popen(symbiote_supervisor.self_command(*args), **kw)


def window_size(screen=None):
    """(width, height, min_size) that fits the screen: 1100x800 on a big screen, smaller on a small laptop."""
    sw = sh = 0
    if screen:
        sw, sh = screen
    elif os.name == 'nt':
        try:
            import ctypes
            sw, sh = ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)
        except Exception:
            pass
    if not sw or not sh:
        return 1100, 800, (480, 400)
    w, h = min(1100, int(sw * 0.9)), min(800, int(sh * 0.85))
    return w, h, (min(480, w), min(400, h))


def launch(page='', popen=subprocess.Popen):
    return _start(('window', clean_page(page)), popen)


def launch_mascot(popen=subprocess.Popen):
    return _start(('mascot',), popen)


def close_mascot():
    """Asks a running mascot to close (it reads this word within a second or two)."""
    try:
        with open(os.path.join(symbiote_paths.data_dir(), 'mascot_command.txt'), 'w', encoding='utf-8') as f:
            f.write('quit')
    except OSError:
        pass


def load_webview():
    """The webview module when a proper window can open here, else (None, why)."""
    if os.name != 'nt':
        return None, 'the own window is only set up for Windows'
    try:
        import webview
        from webview.platforms import winforms
    except Exception as ex:
        return None, 'pywebview could not be loaded (%s: %s)' % (type(ex).__name__, ex)
    if getattr(winforms, 'renderer', None) != 'edgechromium':
        return None, 'the Microsoft Edge WebView2 part is not on this PC'
    return webview, None


def show(page, start_background, loader=load_webview, browser=webbrowser.open):
    """Returns 'window' or 'browser', whichever showed the page."""
    session = start_background()
    url = 'http://127.0.0.1:%d/%s' % (session['port'], clean_page(page))
    webview, why = loader()
    if webview is not None:
        try:
            w, h, min_size = window_size()
            win = webview.create_window(TITLE, url, width=w, height=h, min_size=min_size, text_select=True)
            try:
                win.events.shown += lambda: set_window_icon(win)
                win.events.loaded += lambda: set_window_icon(win)    # again once a page is in: some builds draw the frame late
            except Exception as ex:
                symbiote_front.get_logger().info('could not hook the window icon (%s)', ex)
            symbiote_supervisor.set_app_id()
            webview.start(gui='edgechromium', icon=ICON)
            return 'window'
        except Exception as ex:
            why = 'the window failed to open (%s: %s)' % (type(ex).__name__, ex)
    symbiote_front.get_logger().info('opening in the browser: %s', why)
    browser(url)
    return 'browser'
