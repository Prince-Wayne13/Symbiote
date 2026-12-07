#!/usr/bin/env python3
"""Symbiote mascot (build step MC1). Standard library only (tkinter ships with Python on Windows).

C-BOT, your small white bot, floats over your screen (the pictures are in the assets folder; if they are
missing, a simple drawn bot is used instead). The report bubble follows the brain page's look (black glass,
thin white edges, corner brackets, mono labels).

    left click   opens the brain page in Symbiote's window
    right click  menu: show or hide the report bubble, play an animation, animation on or off, quit
    drag         moves it; the position is remembered

Animations: idle bob and blink, wave, jump, cheer, look around, and walk off screen and back. It can also go
away (walk off and stay hidden) and show up again (walk in from the edge it left by, wave, then show a bubble):
that is how the check-in question will reach you. Anything can ask for it by writing one word (wave, look, cheer,
jump, walk, leave or arrive) into mascot_command.txt in the Symbiote folder; the mascot reads it and deletes it.
If nothing calls it back, it returns by itself after "mascot_away_minutes" (default 10). Every so often
it plays one by itself (turn that off with "mascot_random_animations": false in config.json), or pick one from
the right-click menu. The pictures for them are drawn by tools/make_cbot.py.

It is a viewer (D-33). It reads the daemon's session file and asks the local API; it computes no
report, changes no file and opens no folder. If it stops, the daemon carries on.

Run:   python symbiote_mascot.py
Needs the daemon for the brain page and the status line:   python symbiote_watch.py

MC1 shows placeholder report text. Real reports and "you are in folder X" arrive in MC2.
"""
import os, sys, json, math, time, struct, random, threading, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import symbiote_paths
import symbiote_supervisor
import symbiote_front        # for the shared log (symbiote_data.log)
import symbiote_window       # the pages in Symbiote's own window (SH11)

# Settings (design 5.13). Read from the same config.json as the daemon; these are the fallbacks.
DEFAULTS = {'mascot_fps': 5, 'mascot_always_on_top': True, 'mascot_hello_on_start': True,
            'mascot_poll_seconds': 30, 'mascot_random_animations': True, 'mascot_away_minutes': 10,
            'checkin_enabled': True}
BUBBLE_SECONDS = 8        # how long the hello bubble stays when the mascot starts
ACTIVE_SECONDS = 60       # after a click or drag the bob keeps going this long, then it rests
CLICK_PIXELS = 4          # a press that moves less than this is a click, not a drag
KEY = '#010203'           # colour made transparent on Windows
BLINK_EVERY = 25          # frames between blinks (about 5 s at the default 5 fps)
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
IMG_OPEN, IMG_BLINK = 'c-bot.png', 'c-bot-blink.png'     # PNG with see-through background, eyes open and closed
ICON_FILE = 'symbiote-icon-128.png'      # the Symbiote icon, shown as the window and taskbar icon
IMG_PAD = 3               # blank rows above and below the picture so the bob never clips it
WALK_STEP, WALK_MS, WALK_PAUSE_MS = 6, 45, 1500   # pixels per step, ms per step, time spent off screen
RANDOM_EVERY = (25, 60)   # seconds between animations it picks by itself
CHECKIN_POLL_SECONDS = 2  # how often it looks at the front-window line to see whether it is time to ask
TOPMOST_SECONDS = 1.0     # how often it puts itself back above other windows
CHECKIN_SECOND_SECONDS = 30   # time to give for the second row once the first tap is made
DATA_DIR = symbiote_paths.data_dir()     # where front.jsonl, setup.json and answers.jsonl live (SH8: the user's folder)

# Animations built from pictures: name -> frames as (picture, window lift in pixels; negative is up) and ms per frame.
_JUMP = [('c-bot-jump-1', 0), ('c-bot-jump-2', -10), ('c-bot-jump-3', -22), ('c-bot-jump-2', -10)]
ANIMATIONS = {
    'wave': {'ms': 130, 'frames': [('c-bot-wave-%d' % (1 + i % 4), 0) for i in range(12)] + [('c-bot', 0)]},
    'jump': {'ms': 120, 'frames': _JUMP + _JUMP + [('c-bot-jump-1', 0), ('c-bot', 0)]},
    'cheer': {'ms': 170, 'frames': [('c-bot-cheer-%d' % (1 + i % 2), 0) for i in range(10)] + [('c-bot', 0)]},
    'look': {'ms': 420, 'frames': [('c-bot-look-left', 0), ('c-bot-look-left', 0), ('c-bot', 0),
                                   ('c-bot-look-right', 0), ('c-bot-look-right', 0), ('c-bot', 0)]},
}
WALK_FRAMES = ['c-bot-walk-%s-%d' % (s, i) for s in ('left', 'right') for i in (1, 2)]
ANIMATION_NAMES = ('wave', 'look', 'cheer', 'jump', 'walk')
COMMANDS = ANIMATION_NAMES + ('leave', 'arrive', 'checkin', 'quit')    # words that can be written into mascot_command.txt
COMMAND_CHECK_SECONDS = 1
KEEP_BUBBLE = ('wave', 'look', 'cheer')      # these do not move the window, so the report bubble can stay
FRAME_NAMES = sorted({f for a in ANIMATIONS.values() for f, _ in a['frames']} | set(WALK_FRAMES))

# Colours from the brain page
C = {'void': '#05070f', 'edge': '#3a4152', 'line': '#262c3d', 'text': '#e3eeff', 'text2': '#8fa8cf',
     'ice': '#7fd8ff', 'ok': '#1ae6cc', 'bad': '#ff4d5e', 'heat': '#a65cff', 'white': '#ffffff'}

# The fallback bot, used only if the pictures are missing. As data: (kind, coordinates, options, tag). One list, drawn by the window and by the preview.
# Everything but the shadow has the tag 'bob' and moves with the bob; 'eye' and 'lid' make the blink.
BOT_W, BOT_H = 64, 82
BOT = [
    ('oval', (16, 72, 48, 79), {'fill': '#151c33', 'outline': ''}, 'static'),                       # ground shadow
    ('line', (32, 15, 32, 7), {'fill': '#c9d3e8', 'width': 2}, 'bob'),                              # antenna
    ('oval', (27, 0, 37, 10), {'fill': C['ok'], 'outline': '#e8fffb', 'width': 1}, 'bob'),          # antenna glow
    ('oval', (4, 46, 17, 60), {'fill': '#f4f7fb', 'outline': '#aab6cf', 'width': 2}, 'bob'),        # arms
    ('oval', (47, 46, 60, 60), {'fill': '#f4f7fb', 'outline': '#aab6cf', 'width': 2}, 'bob'),
    ('oval', (15, 47, 49, 73), {'fill': '#ffffff', 'outline': '#aab6cf', 'width': 2}, 'bob'),       # body
    ('oval', (28, 56, 36, 64), {'fill': C['ok'], 'outline': '#bff7ef', 'width': 1}, 'bob'),         # chest light
    ('oval', (1, 27, 9, 41), {'fill': '#dfe6f2', 'outline': '#aab6cf', 'width': 1}, 'bob'),         # ears
    ('oval', (55, 27, 63, 41), {'fill': '#dfe6f2', 'outline': '#aab6cf', 'width': 1}, 'bob'),
    ('oval', (5, 12, 59, 54), {'fill': '#ffffff', 'outline': '#aab6cf', 'width': 2}, 'bob'),        # head
    ('oval', (11, 20, 53, 48), {'fill': '#0b1226', 'outline': '#3b4a73', 'width': 1}, 'bob'),       # visor
    ('oval', (18, 26, 28, 39), {'fill': C['ice'], 'outline': ''}, 'bob eye'),                       # eyes
    ('oval', (36, 26, 46, 39), {'fill': C['ice'], 'outline': ''}, 'bob eye'),
    ('oval', (20, 28, 24, 32), {'fill': '#ffffff', 'outline': ''}, 'bob eye'),                      # eye shine
    ('oval', (38, 28, 42, 32), {'fill': '#ffffff', 'outline': ''}, 'bob eye'),
    ('line', (18, 34, 28, 34), {'fill': C['ice'], 'width': 3, 'state': 'hidden'}, 'bob lid'),       # closed eyes
    ('line', (36, 34, 46, 34), {'fill': C['ice'], 'width': 3, 'state': 'hidden'}, 'bob lid'),
    ('oval', (13, 39, 19, 44), {'fill': '#ff9fb5', 'outline': ''}, 'bob'),                          # cheeks
    ('oval', (45, 39, 51, 44), {'fill': '#ff9fb5', 'outline': ''}, 'bob'),
    ('arc', (26, 36, 38, 45), {'start': 205, 'extent': 130, 'style': 'arc', 'outline': C['ice'], 'width': 2}, 'bob'),
]


# ───────────────────────────── plain logic (no window, testable) ─────────────────────────────
def home_dir():
    return os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')


def load_settings():
    cfg = dict(DEFAULTS)
    try:
        with open(os.path.join(home_dir(), 'config.json'), encoding='utf-8') as f:
            user = json.load(f)
        for k, default in DEFAULTS.items():
            v = user.get(k)
            if isinstance(default, bool):
                if isinstance(v, bool):
                    cfg[k] = v
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                cfg[k] = v
    except (OSError, ValueError, AttributeError):
        pass
    cfg['mascot_fps'] = max(0, min(15, cfg['mascot_fps']))          # 0 turns the animation off
    cfg['mascot_poll_seconds'] = max(5, cfg['mascot_poll_seconds'])
    cfg['mascot_away_minutes'] = max(1, cfg['mascot_away_minutes'])
    return cfg


def read_session():
    """The daemon's port and token, or None when it is not running."""
    try:
        with open(os.path.join(home_dir(), 'session.json'), encoding='utf-8') as f:
            s = json.load(f)
        if isinstance(s.get('port'), int) and isinstance(s.get('token'), str):
            return s
    except (OSError, ValueError, AttributeError):
        pass
    return None


def daemon_url(sess):
    return 'http://127.0.0.1:%d/' % sess['port']


def get_health(sess, timeout=2):
    """Ask the daemon how it is. Returns its answer, or None if it cannot be reached."""
    if not sess:
        return None
    req = urllib.request.Request(daemon_url(sess) + 'api/health', headers={'X-Symbiote-Token': sess['token']})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode() or '{}')
        return data if isinstance(data, dict) and data.get('ok') else None
    except Exception:
        return None


def png_size(path):
    """(width, height, colour type) of a PNG read from its header, or None if it is not a PNG."""
    try:
        with open(path, 'rb') as f:
            head = f.read(26)
        if head[:8] == b'\x89PNG\r\n\x1a\n' and head[12:16] == b'IHDR':
            w, h = struct.unpack('>II', head[16:24])
            return w, h, head[25]
    except (OSError, struct.error):
        pass
    return None


def position_path():
    return os.path.join(home_dir(), 'mascot.json')


def load_position():
    try:
        with open(position_path(), encoding='utf-8') as f:
            p = json.load(f)
        x, y = p.get('x'), p.get('y')
        if isinstance(x, int) and isinstance(y, int) and not isinstance(x, bool) and not isinstance(y, bool):
            return x, y
    except (OSError, ValueError, AttributeError):
        pass
    return None


def save_position(x, y):
    try:
        os.makedirs(home_dir(), exist_ok=True)
        tmp = position_path() + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'x': int(x), 'y': int(y)}, f)
        os.replace(tmp, position_path())
    except OSError:
        pass


def clamp_position(x, y, w, h, screen_w, screen_h):
    """Keep the whole window on the screen (a saved spot may belong to a monitor that is gone)."""
    return max(0, min(x, max(0, screen_w - w))), max(0, min(y, max(0, screen_h - h)))


def status_to_announce(status, already_told):
    """The time of a 'could not restart' note the mascot has not spoken about yet, else None (it speaks once per note)."""
    if status and status.get('state') == 'gave_up' and status.get('t') != already_told:
        return status.get('t')
    return None


def bubble_content(health, hello=False, status=None):
    """What the bubble shows. MC1 placeholder; MC2 puts the real report for the folder you are in in `note`.
    `status` is watcher_status.json: when the watcher cannot answer, it says why (SH5)."""
    n = health.get('places') if health else None
    state = (status or {}).get('state') if not health else None
    if state == 'restarting' and time.time() - status.get('t', time.time()) > 120:
        state = None                      # an old note nobody updated: the supervisor is gone, so it is not "restarting"
    label, colour = ('RUNNING', C['ok']) if health else ('NOT RUNNING', C['bad'])
    note, hint = 'Placeholder text. Real reports arrive in the next step.', None
    if state == 'restarting':
        label, colour, note = 'RESTARTING', C['text'], status.get('message') or symbiote_supervisor.RESTARTING_TEXT
    elif state == 'gave_up':
        label, note = 'STOPPED', status.get('message') or symbiote_supervisor.GAVE_UP_TEXT
        hint = '> open Symbiote again'
    rows = [('STATUS', label, colour)]
    if isinstance(n, int):
        rows.append(('FOLDERS', str(n), C['text']))
    return {'title': 'HELLO' if hello else 'REPORT',
            'greeting': 'Hello.' if hello else '',
            'online': bool(health),
            'rows': rows,
            'note': note,
            'hint': '> click C-BOT to open the brain' if health else (hint or '> start Symbiote, then click C-BOT')}


def bob_offset(frame, steps=8, amplitude=2):
    """Vertical shift in pixels for a slow up-and-down bob."""
    return round(amplitude * math.sin(2 * math.pi * (frame % steps) / steps))


def is_click(press, release, limit=CLICK_PIXELS):
    return abs(release[0] - press[0]) < limit and abs(release[1] - press[1]) < limit


def bubble_position(mx, my, mw, bw, bh, screen_w, screen_h):
    """Beside the mascot: to its right, or to its left if there is no room."""
    x = mx + mw + 6
    if x + bw > screen_w:
        x = mx - bw - 6
    return max(0, x), max(0, min(my, screen_h - bh))


def walk_direction(x, w, screen_w):
    """+1 to walk off the right edge, -1 the left edge: whichever is nearer."""
    return 1 if x + w / 2 >= screen_w / 2 else -1


def walk_between(a, b, step=WALK_STEP):
    """Window x positions from a to b in steps, ending exactly on b."""
    if a == b:
        return [a]
    s = step if b > a else -step
    xs = list(range(a, b, s))
    xs.append(b)
    return xs


def walk_frame(i, direction, every=3):
    """Which walking picture to show at step i: feet alternate every few steps, eyes look where it goes."""
    return 'c-bot-walk-%s-%d' % ('right' if direction > 0 else 'left', 1 + (i // every) % 2)


def walk_off_path(x0, w, screen_w, step=WALK_STEP):
    """Steps from the resting spot to just past the nearer screen edge: a list of (x, direction)."""
    d = walk_direction(x0, w, screen_w)
    return [(x, d) for x in walk_between(x0, screen_w if d > 0 else -w, step)]


def walk_on_path(x0, w, screen_w, left_by, step=WALK_STEP):
    """Steps back in from the edge it left by (left_by is +1 for the right edge, -1 for the left), facing inward."""
    return [(x, -left_by) for x in walk_between(screen_w if left_by > 0 else -w, x0, step)]


def walk_path(x0, w, screen_w, step=WALK_STEP, pause_steps=WALK_PAUSE_MS // WALK_MS):
    """Every step of a walk off screen and back: a list of (x, direction); x is None while it waits out of sight."""
    off = walk_off_path(x0, w, screen_w, step)
    return off + [(None, 0)] * pause_steps + walk_on_path(x0, w, screen_w, off[0][1], step)


def command_path():
    return os.path.join(home_dir(), 'mascot_command.txt')


def read_command(remove=True):
    """The one-word command waiting in mascot_command.txt (and delete the file), or None. Unknown words are ignored."""
    path = command_path()
    try:
        with open(path, encoding='utf-8') as f:
            word = f.read().strip().lower()
    except (OSError, ValueError):
        return None
    if remove:
        try:
            os.remove(path)
        except OSError:
            pass
    return word if word in COMMANDS else None


def pick_animation(r):
    """Choose an animation from a number 0 to 1: wave and look most often, walking off screen least."""
    for name, upto in (('wave', 0.30), ('look', 0.55), ('cheer', 0.72), ('jump', 0.87)):
        if r < upto:
            return name
    return 'walk'


def stop_watcher(sess):
    """A stop on purpose: the supervisor is told first, so it does not start the watcher again."""
    symbiote_supervisor.request_stop(DATA_DIR)
    if not sess:
        return False
    try:
        req = urllib.request.Request('http://127.0.0.1:%d/api/shutdown' % sess['port'], data=b'{}', method='POST',
                                     headers={'X-Symbiote-Token': sess['token'], 'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=3).close()
        return True
    except Exception:
        return False


def raise_without_focus(widget_id):
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.WinDLL('user32')
    u32.GetAncestor.restype = wintypes.HWND
    u32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    hwnd = u32.GetAncestor(widget_id, 2)                                  # the real window around the Tk widget
    u32.SetWindowPos(hwnd, wintypes.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)   # topmost; no size, move, focus


_instance = None


def only_instance(data_dir=None):
    """True for the first mascot, False while another one is running. The hold ends when the process does."""
    global _instance
    path = os.path.join(data_dir or DATA_DIR, 'mascot.lock')
    try:
        if os.name == 'nt':
            import ctypes, hashlib
            k32 = ctypes.WinDLL('kernel32', use_last_error=True)
            k32.CreateMutexW.restype = ctypes.c_void_p
            name = 'Local\\SymbioteMascot-' + hashlib.sha1(path.lower().encode('utf-8')).hexdigest()[:12]
            handle = k32.CreateMutexW(None, False, name)
            if ctypes.get_last_error() == 183:                            # it already exists
                return False
            _instance = handle
        else:
            import fcntl
            f = open(path, 'a')
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                f.close()
                return False
            _instance = f
    except Exception:                      # if the check itself fails, a mascot is better than none
        symbiote_front.get_logger().exception('mascot: could not check for another mascot')
    return True


# ───────────────────────────── the window ─────────────────────────────
BUBBLE_W, TAIL = 280, 8


class Mascot:
    def __init__(self, cfg):
        import tkinter as tk              # imported here so the logic above works where tkinter is missing
        self.tk = tk
        self.cfg = cfg
        self.root = tk.Tk()
        # errors inside button presses and timers do not reach sys.excepthook, so tkinter needs its own
        self.root.report_callback_exception = lambda kind, value, tb: symbiote_front.get_logger().error(
            'mascot: unexpected error', exc_info=(kind, value, tb))
        self.root.title('Symbiote')
        self.root.overrideredirect(True)  # no title bar or border
        self.on_windows = sys.platform.startswith('win')
        self.bg = KEY if self.on_windows else C['void']
        self.root.configure(bg=self.bg)
        if self.on_windows:
            try:
                self.root.attributes('-transparentcolor', KEY)
            except tk.TclError:
                self.bg = C['void']
        if self.on_windows:
            try:
                self.root.iconbitmap(default=os.path.join(ASSET_DIR, 'symbiote.ico'))
            except tk.TclError:
                pass
        try:
            self.icon = tk.PhotoImage(file=os.path.join(ASSET_DIR, ICON_FILE))
            self.root.iconphoto(True, self.icon)
        except tk.TclError:
            self.icon = None
        self.set_topmost(cfg['mascot_always_on_top'])
        self.img_open = self.img_blink = None
        self.frames = {}
        self.busy = False
        self.anim_origin = None
        self.away = False                 # walked off and hidden
        self.home = None                  # where it stands when it is here
        self.left_by = 1
        self.leaving = False
        self.walked_in = False
        self.then = None                  # what to do once it has walked back in
        self.pending = None               # a command that arrived while it was busy
        self.away_until = 0
        self.next_cmd_check = 0
        self.next_anim_at = time.time() + 20
        try:
            self.img_open = tk.PhotoImage(file=os.path.join(ASSET_DIR, IMG_OPEN))
            self.img_blink = tk.PhotoImage(file=os.path.join(ASSET_DIR, IMG_BLINK))
            if (self.img_open.width(), self.img_open.height()) != (self.img_blink.width(), self.img_blink.height()):
                raise tk.TclError('the two pictures differ in size')
            self.w, self.h = self.img_open.width(), self.img_open.height() + 2 * IMG_PAD
            self.frames['c-bot'] = self.img_open
            for name in FRAME_NAMES:                      # the animation pictures; any that are missing are just skipped
                try:
                    img = tk.PhotoImage(file=os.path.join(ASSET_DIR, name + '.png'))
                except tk.TclError:
                    continue
                if (img.width(), img.height()) == (self.img_open.width(), self.img_open.height()):
                    self.frames[name] = img
        except tk.TclError:                       # a picture is missing or unreadable: use the drawn bot
            self.img_open = self.img_blink = None
            self.frames = {}
            self.w, self.h = BOT_W, BOT_H
        self.canvas = tk.Canvas(self.root, width=self.w, height=self.h, bg=self.bg, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.draw()
        self.frame = 0
        self.dy = 0
        self.animate = cfg['mascot_fps'] > 0
        self.active_until = time.time() + ACTIVE_SECONDS
        self.bubble = None
        self.bubble_after = None
        self.bubble_is_checkin = False
        self.init_checkin()
        self.press = None
        self.drag_from = None
        self.place()
        for ev, fn in (('<ButtonPress-1>', self.on_press), ('<B1-Motion>', self.on_drag),
                       ('<ButtonRelease-1>', self.on_release), ('<Button-3>', self.on_menu)):
            self.canvas.bind(ev, fn)
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label='Open Symbiote', command=self.open_brain)
        self.menu.add_command(label='Show or hide report', command=self.toggle_bubble)
        self.menu.add_command(label='Ask me now', command=lambda: self.command('checkin'))
        self.menu.add_command(label='What it has learned', command=lambda: self.open_page('habits'))
        self.menu.add_command(label='Setup', command=lambda: self.open_page('setup'))
        self.menu.add_command(label='Send my logs', command=lambda: self.open_page('setup#logs'))
        self.menu.add_separator()
        anim_menu = tk.Menu(self.menu, tearoff=0)
        for label, name in (('Wave', 'wave'), ('Jump', 'jump'), ('Cheer', 'cheer'), ('Look around', 'look'),
                            ('Walk off screen and back', 'walk'), ('Go away for a while', 'leave'),
                            ('Come back', 'arrive')):
            anim_menu.add_command(label=label, command=lambda n=name: self.command(n))
        self.menu.add_cascade(label='Play animation', menu=anim_menu)
        self.menu.add_command(label='Animation on or off', command=self.toggle_animation)
        self.menu.add_separator()
        self.menu.add_command(label='Close the mascot only', command=self.quit)
        self.menu.add_command(label='Stop Symbiote', command=self.stop_symbiote)
        self.root.protocol('WM_DELETE_WINDOW', self.quit)
        self.tick()
        if cfg['mascot_hello_on_start']:
            self.walk_in_hello()

    # -- drawing: the C-BOT picture, or the BOT shape list above if the pictures are missing
    def draw(self):
        c = self.canvas
        if self.img_open is not None:
            c.create_image(0, IMG_PAD, image=self.img_open, anchor='nw', tags=('bob', 'pic'))
            c.configure(cursor='hand2')
            return
        makers = {'oval': c.create_oval, 'line': c.create_line, 'arc': c.create_arc, 'rect': c.create_rectangle}
        for kind, coords, opts, tag in BOT:
            makers[kind](*coords, tags=tuple(tag.split()), **opts)
        c.configure(cursor='hand2')

    def place(self):
        sw_, sh_ = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        pos = load_position() or (sw_ - self.w - 40, sh_ - self.h - 120)
        x, y = clamp_position(pos[0], pos[1], self.w, self.h, sw_, sh_)
        self.root.geometry('%dx%d+%d+%d' % (self.w, self.h, x, y))
        self.home = (x, y)

    def set_topmost(self, on):
        try:
            self.root.attributes('-topmost', bool(on))
        except self.tk.TclError:
            pass

    menu_open = False
    next_raise = 0

    def stay_on_top(self):
        """Other always-on-top windows and the taskbar can cover a window that asked only once, so ask again each
        second. The keyboard focus is never taken. A full-screen game that owns the screen can still hide it."""
        now = time.time()
        if now < self.next_raise or not self.cfg['mascot_always_on_top'] or self.menu_open or self.away:
            return
        self.next_raise = now + TOPMOST_SECONDS
        for window in (self.root, self.bubble):          # the bubble last, so it is never under the bot
            if window is None:
                continue
            try:
                if self.on_windows:
                    raise_without_focus(window.winfo_id())
                else:
                    window.attributes('-topmost', True)
                    window.lift()
            except Exception:
                self.log_error('could not stay on top')
                self.next_raise = now + 60

    # -- animation: low frame rate, rests when nothing has happened for a minute
    def tick(self):
        fps = self.cfg['mascot_fps']
        delay = int(1000 / fps) if fps > 0 else 1000
        c = self.canvas
        self.check_commands()
        self.stay_on_top()
        self.poll_checkin()
        self.poll_watcher()
        if (self.animate and not self.busy and not self.away and self.cfg['mascot_random_animations']
                and self.img_open is not None and time.time() >= self.next_anim_at):
            self.next_anim_at = time.time() + random.uniform(*RANDOM_EVERY)
            self.play(pick_animation(random.random()))
        if (self.animate and fps > 0 and not self.busy
                and (self.bubble is not None or time.time() < self.active_until)):
            self.frame += 1
            target = bob_offset(self.frame)
            if target != self.dy:
                c.move('bob', 0, target - self.dy)
                self.dy = target
            blink = self.frame % BLINK_EVERY == 0
            if self.img_open is not None:
                c.itemconfigure('pic', image=self.img_blink if blink else self.img_open)
            else:
                c.itemconfigure('eye', state='hidden' if blink else 'normal')
                c.itemconfigure('lid', state='normal' if blink else 'hidden')
        self.root.after(delay, self.tick)

    def wake(self):
        self.active_until = time.time() + ACTIVE_SECONDS

    # -- animations made of pictures: wave, jump, cheer, look around, walk off screen
    def walk_in_hello(self):
        """At start it is not simply there: it stays out of sight, walks in from the right edge, waves, then says hello.
        With no walking pictures it just appears and says hello."""
        hello = lambda: self.show_bubble(hello=True, seconds=BUBBLE_SECONDS)
        if self.home is not None and self.can_play('arrive'):
            self.left_by = 1
            self.away = True
            self.root.withdraw()
            if self.play('arrive', hello):
                return
            self.away = False
            self.root.deiconify()
        self.root.after(400, self.say_hello)

    def say_hello(self):
        self.show_bubble(hello=True, seconds=BUBBLE_SECONDS)
        self.play('wave')

    def can_play(self, name):
        if self.img_open is None:
            return False
        need = WALK_FRAMES if name in ('walk', 'leave', 'arrive') else [f for f, _ in ANIMATIONS[name]['frames']]
        return all(f in self.frames for f in need)

    def command(self, name):
        """Do what was asked, or do it as soon as the current animation is over."""
        if self.busy:
            self.pending = name
        elif name == 'arrive':
            self.show_up()
        elif name == 'checkin':
            self.start_checkin()
        elif name == 'quit':
            self.quit()
        else:
            self.play(name)

    def check_commands(self):
        now = time.time()
        if now >= self.next_cmd_check:
            self.next_cmd_check = now + COMMAND_CHECK_SECONDS
            word = read_command()
            if word:
                self.pending = word
        if self.away and not self.busy and self.away_until and now >= self.away_until:
            self.pending = 'arrive'                       # nobody called it back: it comes back by itself
        if self.pending and not self.busy:
            word, self.pending = self.pending, None
            self.command(word)

    def show_up(self, then=None):
        """Walk in from the screen edge and wave, then run `then` (for example, show the check-in bubble).
        If it is already here, just wave to get attention."""
        if not self.away:
            ok = self.play('wave')
            if then:
                then()
            return ok
        return self.play('arrive', then)

    def play(self, name, then=None):
        if self.busy or name not in COMMANDS or not self.can_play(name):
            return False
        if self.away and name != 'arrive':
            return False
        self.busy = True
        self.wake()
        self.set_dy(0)
        sw_ = self.root.winfo_screenwidth()
        if name == 'arrive':
            self.anim_origin = self.home
            self.away, self.then, self.walked_in = False, then, True
            self.path = walk_on_path(self.home[0], self.w, sw_, self.left_by)
            self.root.geometry('+%d+%d' % (self.path[0][0], self.home[1]))
            self.root.deiconify()
            self.step_i = 0
            self.walk_step()
            return True
        self.anim_origin = self.home = (self.root.winfo_x(), self.root.winfo_y())
        if name not in KEEP_BUBBLE:
            self.hide_bubble()
        if name in ('walk', 'leave'):
            self.path = walk_path(self.home[0], self.w, sw_) if name == 'walk' else walk_off_path(self.home[0], self.w, sw_)
            self.left_by = self.path[0][1]
            self.leaving = name == 'leave'
            self.step_i = 0
            self.walk_step()
        else:
            self.seq, self.step_i = ANIMATIONS[name]['frames'], 0
            self.seq_step(ANIMATIONS[name]['ms'])
        return True

    def show_frame(self, frame, lift=0):
        self.canvas.itemconfigure('pic', image=self.frames[frame])
        ox, oy = self.anim_origin
        self.root.geometry('+%d+%d' % (ox, oy + lift))

    def seq_step(self, ms):
        if self.step_i >= len(self.seq):
            self.end_animation()
            return
        frame, lift = self.seq[self.step_i]
        self.step_i += 1
        self.show_frame(frame, lift)
        self.root.after(ms, lambda: self.seq_step(ms))

    def walk_step(self):
        if self.step_i >= len(self.path):
            self.end_animation()
            return
        x, direction = self.path[self.step_i]
        if x is not None:
            self.canvas.itemconfigure('pic', image=self.frames[walk_frame(self.step_i, direction)])
            self.root.geometry('+%d+%d' % (x, self.anim_origin[1]))
        self.step_i += 1
        self.root.after(WALK_MS, self.walk_step)

    def end_animation(self):
        self.canvas.itemconfigure('pic', image=self.img_open)
        self.root.geometry('+%d+%d' % self.anim_origin)
        leaving, then, self.leaving, self.then = self.leaving, self.then, False, None
        if leaving:
            self.root.withdraw()                           # out of sight until it is called back
            self.away = True
            self.away_until = time.time() + self.cfg['mascot_away_minutes'] * 60
        self.busy = False
        self.anim_origin = None
        self.wake()
        if self.walked_in:                                  # it has just come back in: wave, then the follow-up
            self.walked_in = False
            self.root.after(150, lambda: (self.play('wave'), then() if then else None))

    def set_dy(self, target):
        if target != self.dy:
            self.canvas.move('bob', 0, target - self.dy)
            self.dy = target

    # -- mouse
    def on_press(self, e):
        if self.busy:
            self.press = self.drag_from = None      # it is busy with an animation; wait for it to finish
            return
        self.press = (e.x_root, e.y_root)
        self.drag_from = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())
        self.wake()

    def on_drag(self, e):
        if self.drag_from:
            self.root.geometry('+%d+%d' % (e.x_root - self.drag_from[0], e.y_root - self.drag_from[1]))
            if self.bubble is not None and self.bubble_is_checkin:
                self.move_bubble()          # a question is not thrown away by a drag
            elif self.bubble is not None:
                self.hide_bubble()          # its tail would point at the wrong side once the bot has moved

    def on_release(self, e):
        if self.press is None:
            return
        if self.press and is_click(self.press, (e.x_root, e.y_root)):
            self.open_brain()
        else:
            save_position(self.root.winfo_x(), self.root.winfo_y())
            if self.flow is not None and self.bubble_is_checkin:
                self.show_checkin()         # draw it again so the tail points at the bot's new side
        self.press = self.drag_from = None

    def on_menu(self, e):
        self.wake()
        self.menu_open = True                # raising the bot now would cover the menu
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()
            self.menu_open = False

    # -- actions
    def open_brain(self):
        self.open_page('')

    def open_page(self, page):
        if get_health(read_session()):
            try:
                symbiote_window.launch(page)
            except OSError:
                self.log_error('could not open the page')
        else:
            self.show_bubble(seconds=BUBBLE_SECONDS)       # explains that the daemon is not running

    def stop_symbiote(self):
        """Stops recording and closes the mascot, after a yes."""
        from tkinter import messagebox
        self.menu_open = True
        try:
            yes = messagebox.askyesno('Symbiote', 'Stop Symbiote? Nothing will be recorded until you open it again.',
                                      parent=self.root)
        finally:
            self.menu_open = False
        if yes:
            stop_watcher(read_session())
            self.quit()

    def toggle_animation(self):
        self.animate = not self.animate and self.cfg['mascot_fps'] > 0
        self.wake()

    def toggle_bubble(self):
        if self.bubble is not None:
            self.hide_bubble()
        else:
            self.show_bubble()

    def draw_frame(self, cv, ox, bh, accent, side_right, tail):
        """The panel behind the text, the accent line on top, corner brackets and a tail pointing at the bot."""
        left, right = ox, ox + BUBBLE_W - 1
        back = cv.create_rectangle(left, 0, right, bh - 1, fill=C['void'], outline=C['edge'])
        cv.tag_lower(back)
        cv.create_rectangle(left, 0, right, 2, fill=accent, outline='')
        for cx, cy, dx, dy_ in ((left + 1, 3, 1, 1), (right, 3, -1, 1), (left + 1, bh - 2, 1, -1), (right, bh - 2, -1, -1)):
            cv.create_line(cx, cy, cx + 10 * dx, cy, fill=C['white'], width=2)
            cv.create_line(cx, cy, cx, cy + 10 * dy_, fill=C['white'], width=2)
        if tail:
            ty = int(self.h * 0.27)                           # level with the bot's eyes
            if side_right:
                cv.create_polygon(ox, ty - 7, 0, ty, ox, ty + 7, fill=C['void'], outline=C['edge'])
                cv.create_line(ox, ty - 6, ox, ty + 6, fill=C['void'])
            else:
                cv.create_polygon(right, ty - 7, right + tail, ty, right, ty + 7, fill=C['void'], outline=C['edge'])
                cv.create_line(right, ty - 6, right, ty + 6, fill=C['void'])

    def show_bubble(self, hello=False, seconds=None):
        tk = self.tk
        import tkinter.font as tkfont
        self.hide_bubble()
        content = bubble_content(get_health(read_session()), hello, symbiote_supervisor.read_status(DATA_DIR))
        mx, my = self.root.winfo_x(), self.root.winfo_y()
        sw_, sh_ = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        tail = TAIL if self.on_windows else 0                  # the tail sits in a see-through margin, Windows only
        side_right = mx + self.w + 6 + BUBBLE_W + tail <= sw_       # bubble goes to the right of the bot, else to the left
        ox = tail if side_right else 0
        mono = 'Consolas' if self.on_windows else 'Courier'
        sans = 'Segoe UI' if self.on_windows else 'Helvetica'
        f_brand, f_label, f_value = (mono, 9, 'bold'), (mono, 8), (mono, 9, 'bold')
        f_hello, f_note, f_hint = (sans, 14, 'bold'), (sans, 9), (mono, 8)
        accent = C['ok'] if content['online'] else C['bad']
        b = tk.Toplevel(self.root)
        b.overrideredirect(True)
        try:
            b.attributes('-topmost', True)
            if tail:
                b.attributes('-transparentcolor', KEY)
        except tk.TclError:
            pass
        cv = tk.Canvas(b, bg=KEY if tail else C['void'], highlightthickness=0, bd=0, cursor='hand2')
        cv.pack()
        pad, x0, x1 = 14, ox + 14, ox + BUBBLE_W - 14
        lh = lambda f: tkfont.Font(family=f[0], size=f[1], weight=f[2] if len(f) > 2 else 'normal').metrics('linespace')
        y = 12
        cv.create_text(x0, y, anchor='nw', text='SYMBIOTE', font=f_brand, fill=C['white'])
        cv.create_text(x0 + 78, y, anchor='nw', text='/  ' + content['title'], font=f_label, fill=C['text2'])
        cv.create_text(x1, y - 1, anchor='ne', text='x', font=f_label, fill=C['text2'])
        cv.create_oval(x1 - 22, y + 3, x1 - 15, y + 10, fill=accent, outline='')
        y += lh(f_brand) + 8
        cv.create_line(x0, y, x1, y, fill=C['line'])
        y += 10
        if content['greeting']:
            cv.create_text(x0, y, anchor='nw', text=content['greeting'], font=f_hello, fill=C['white'])
            y += lh(f_hello) + 6
        for label, value, colour in content['rows']:
            cv.create_text(x0, y, anchor='nw', text=label, font=f_label, fill=C['text2'])
            cv.create_text(x0 + 76, y, anchor='nw', text=value, font=f_value, fill=colour)
            y += lh(f_value) + 5
        y += 3
        cv.create_line(x0, y, x1, y, fill=C['line'])
        y += 10
        note = cv.create_text(x0, y, anchor='nw', text=content['note'], font=f_note, fill=C['text2'], width=x1 - x0)
        y = cv.bbox(note)[3] + 10
        cv.create_text(x0, y, anchor='nw', text=content['hint'], font=f_hint, fill=C['ice'])
        bh = y + lh(f_hint) + 14
        cv.configure(width=ox + BUBBLE_W + (0 if side_right else tail), height=bh)
        self.draw_frame(cv, ox, bh, accent, side_right, tail)
        cv.bind('<Button-1>', lambda _e: self.hide_bubble())        # click the bubble to close it
        self.bubble = b
        self.bubble_is_checkin = False
        b.update_idletasks()
        self.move_bubble()
        if seconds:
            self.bubble_after = self.root.after(int(seconds * 1000), self.hide_bubble)

    def move_bubble(self):
        b = self.bubble
        x, y = bubble_position(self.root.winfo_x(), self.root.winfo_y(), self.w, b.winfo_reqwidth(), b.winfo_reqheight(),
                               self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        b.geometry('+%d+%d' % (x, y))

    def hide_bubble(self):
        if self.bubble is not None and self.bubble_is_checkin:
            self.finish_checkin()                   # closing it, or anything else replacing it, ends the question
            return
        self.destroy_bubble()

    def destroy_bubble(self):
        if self.bubble_after is not None:
            try:
                self.root.after_cancel(self.bubble_after)
            except Exception:
                pass
            self.bubble_after = None
        if self.bubble is not None:
            try:
                self.bubble.destroy()
            except Exception:
                pass
            self.bubble = None

    def log_error(self, what):
        """Write the current exception to symbiote_data.log. Never raises: logging must not stop the mascot."""
        try:
            symbiote_front.get_logger().exception('mascot: %s', what)
        except Exception:
            pass

    # -- the check-in bubble (SH4): a question, one row per option, tap one. The steps are in learning/symbiote_checkin.py
    def init_checkin(self):
        self.flow = None                  # the question being asked, or None
        self.flow_after = None
        self.checkin_busy = False         # working out the guess in the background
        self.next_checkin_poll = 0
        self.checkin_mod = self.sched = None
        if not self.cfg.get('checkin_enabled', True):
            return
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'learning'))    # the code, not the data folder
            import symbiote_checkin as K
            self.checkin_mod = K
            state_file = os.path.join(DATA_DIR, 'checkin_state.json')
            self.sched = K.Scheduler(K.load_state(state_file))
            if not self.sched.s.get('last_asked'):          # first time ever: the first question comes after a wait, not at once
                self.sched.s['last_asked'] = time.time()
                self.sched.s['wait'] = K.FIRST_ASK_AFTER
                K.save_state(state_file, self.sched)
        except Exception:                 # no check-in logic here: the mascot still works without it
            self.log_error('the check-in could not start')
            self.checkin_mod = self.sched = None

    next_status_poll = 0
    told_gave_up = None

    def poll_watcher(self):
        """Every few seconds: if Symbiote's watcher stopped and could not start itself again, say so (SH5)."""
        now = time.time()
        if now < self.next_status_poll:
            return
        self.next_status_poll = now + 5
        t = status_to_announce(symbiote_supervisor.read_status(DATA_DIR), self.told_gave_up)
        if t is not None and not self.busy:
            self.told_gave_up = t
            self.wake()
            self.show_bubble(seconds=BUBBLE_SECONDS)

    def poll_checkin(self):
        """Every couple of seconds: read the newest front-window line and let the scheduler say whether it is time (R-10)."""
        now = time.time()
        if self.checkin_mod is None or now < self.next_checkin_poll:
            return
        self.next_checkin_poll = now + CHECKIN_POLL_SECONDS
        f = self.checkin_mod.last_front(DATA_DIR)
        if not f or now - f.get('t', 0) >= 90 or self.flow is not None or self.checkin_busy or self.busy:
            return
        if self.sched.update(now, f.get('exe'), f.get('idle'), bool(f.get('away'))):
            self.sched.asked(now, f.get('exe'))
            self.start_checkin()

    def start_checkin(self):
        """Work out the guess in the background (it rebuilds the time table), then show up and ask."""
        K = self.checkin_mod
        if K is None or self.flow is not None or self.checkin_busy:
            return False
        self.checkin_busy = True
        holder = {}

        def work():
            try:
                holder['rc'] = K.current_guess(DATA_DIR)
            except Exception:              # ask anyway, with no guess
                self.log_error('could not work out a guess')
                holder['rc'] = None
            holder['done'] = True
        threading.Thread(target=work, daemon=True).start()
        self.root.after(200, lambda: self.checkin_ready(holder))
        return True

    def checkin_ready(self, holder):
        if not holder.get('done') or self.busy:
            self.root.after(300, lambda: self.checkin_ready(holder))     # still working, or it is in the middle of an animation
            return
        self.checkin_busy = False
        if self.flow is not None:
            return
        try:
            self.flow = self.checkin_mod.CheckinFlow(DATA_DIR, holder.get('rc'))
        except Exception:
            self.log_error('could not build the question')
            return

        def begin():
            if self.flow is None:
                return
            self.flow.shown_at = time.time()                              # from when you can see it, not from when it was made
            self.show_checkin()
            self.arm_checkin(self.checkin_mod.IGNORE_AFTER)
        if self.away:
            if not self.play('arrive', begin):                            # no walking pictures: just appear
                self.away = False
                self.root.deiconify()
                begin()
        else:
            self.play('wave')
            begin()

    def arm_checkin(self, seconds):
        if self.flow_after is not None:
            try:
                self.root.after_cancel(self.flow_after)
            except Exception:
                pass
        self.flow_after = self.root.after(int(seconds * 1000), self.finish_checkin)

    def checkin_tap(self, key):
        if self.flow is None:
            return
        try:
            stage = self.flow.tap(key)
            if stage == 'done' and getattr(self.flow, 'answer', None) == 'new':
                self.open_page('setup?program=' + self.flow.exe)       # you cannot type in the bubble
        except Exception:                   # for example the answers file is locked: say so in the log, close the bubble
            self.log_error('your answer could not be saved')
            self.finish_checkin()
            return
        if stage == 'second':
            self.show_checkin()
            self.arm_checkin(CHECKIN_SECOND_SECONDS)
        elif self.flow.stage == 'done':
            flow = self.flow
            self.finish_checkin()
            if not hasattr(flow, 'exe') and flow.answered():      # you are here and answering: a good moment (SH12)
                self.ask_about_program()

    def finish_checkin(self):
        """The question is over: tapped, ignored or closed. Saves what there is, tells the scheduler, closes the bubble."""
        flow, self.flow = self.flow, None
        if self.flow_after is not None:
            try:
                self.root.after_cancel(self.flow_after)
            except Exception:
                pass
            self.flow_after = None
        if flow is not None and hasattr(flow, 'exe'):        # the question about a program: not part of check-in timing
            flow.expire()
        elif flow is not None:
            try:
                flow.expire()
                self.sched.result(flow.answered())
                self.checkin_mod.save_state(os.path.join(DATA_DIR, 'checkin_state.json'), self.sched)
            except Exception:
                self.log_error('could not save the check-in')
        self.destroy_bubble()

    def ask_about_program(self):
        """SH12: after an answered check-in, one question about a program Symbiote does not know, if one is waiting."""
        try:
            import symbiote_programs as P
            f = self.checkin_mod.last_front(DATA_DIR) or {}
            found = P.next_program(DATA_DIR, f.get('exe'))
            if not found:
                return False
            self.flow = P.ProgramFlow(DATA_DIR, found[0], found[1])
            self.show_checkin()
            self.flow.shown()
            self.arm_checkin(self.checkin_mod.IGNORE_AFTER)
            return True
        except Exception:
            self.log_error('could not ask about a program')
            self.flow = None
            return False

    def show_checkin(self):
        tk = self.tk
        import tkinter.font as tkfont
        flow = self.flow
        if flow is None:
            return
        self.destroy_bubble()
        mx, my = self.root.winfo_x(), self.root.winfo_y()
        sw_ = self.root.winfo_screenwidth()
        tail = TAIL if self.on_windows else 0
        side_right = mx + self.w + 6 + BUBBLE_W + tail <= sw_
        ox = tail if side_right else 0
        mono = 'Consolas' if self.on_windows else 'Courier'
        sans = 'Segoe UI' if self.on_windows else 'Helvetica'
        f_brand, f_label, f_ask, f_opt, f_hint = (mono, 9, 'bold'), (mono, 8), (sans, 11, 'bold'), (mono, 9, 'bold'), (mono, 8)
        b = tk.Toplevel(self.root)
        b.overrideredirect(True)
        try:
            b.attributes('-topmost', True)
            if tail:
                b.attributes('-transparentcolor', KEY)
        except tk.TclError:
            pass
        cv = tk.Canvas(b, bg=KEY if tail else C['void'], highlightthickness=0, bd=0)
        cv.pack()
        x0, x1 = ox + 14, ox + BUBBLE_W - 14
        lh = lambda f: tkfont.Font(family=f[0], size=f[1], weight=f[2] if len(f) > 2 else 'normal').metrics('linespace')
        y = 12
        cv.create_text(x0, y, anchor='nw', text='SYMBIOTE', font=f_brand, fill=C['white'])
        cv.create_text(x0 + 78, y, anchor='nw', text='/  CHECK-IN', font=f_label, fill=C['text2'])
        close = cv.create_text(x1, y - 1, anchor='ne', text='x', font=f_label, fill=C['text2'], tags='close')
        cv.tag_bind('close', '<Button-1>', lambda _e: self.finish_checkin())
        y += lh(f_brand) + 8
        cv.create_line(x0, y, x1, y, fill=C['line'])
        y += 10
        ask = cv.create_text(x0, y, anchor='nw', text=flow.question(), font=f_ask, fill=C['white'], width=x1 - x0)
        y = cv.bbox(ask)[3] + 10
        row_h = lh(f_opt) + 12
        for i, (key, text) in enumerate(flow.buttons()):
            quiet = key in ('something_else', 'skip')            # the last two are plainer, so the four kinds come first
            tag = 'opt%d' % i
            box = cv.create_rectangle(x0, y, x1, y + row_h, fill=C['void'], outline=C['line'] if quiet else C['edge'], tags=tag)
            cv.create_text(x0 + 10, y + row_h // 2, anchor='w', text=text, font=f_opt,
                           fill=C['text2'] if quiet else C['text'], tags=tag)
            cv.tag_bind(tag, '<Enter>', lambda _e, bx=box: cv.itemconfigure(bx, outline=C['ice']))
            cv.tag_bind(tag, '<Leave>', lambda _e, bx=box, q=quiet: cv.itemconfigure(bx, outline=C['line'] if q else C['edge']))
            cv.tag_bind(tag, '<Button-1>', lambda _e, k=key: self.checkin_tap(k))
            y += row_h + 5
        y += 4
        hint = '> tap one, or ignore it' if flow.stage in ('first', 'program') else '> or ignore it: your first tap is kept'
        cv.create_text(x0, y, anchor='nw', text=hint, font=f_hint, fill=C['ice'])
        bh = y + lh(f_hint) + 14
        cv.configure(width=ox + BUBBLE_W + (0 if side_right else tail), height=bh)
        self.draw_frame(cv, ox, bh, C['ice'], side_right, tail)
        self.bubble = b
        self.bubble_is_checkin = True
        b.update_idletasks()
        self.move_bubble()

    def quit(self):
        if self.flow is not None:
            self.finish_checkin()
        x, y = self.anim_origin or (self.root.winfo_x(), self.root.winfo_y())     # not the middle of a walk
        save_position(x, y)
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    symbiote_supervisor.quiet_streams()
    symbiote_paths.migrate_legacy()
    symbiote_front.log_uncaught('mascot')
    if not only_instance():
        return 0                          # one mascot is enough
    read_command()                        # throw away a word left from before, such as an old 'quit'
    symbiote_supervisor.set_app_id()
    cfg = load_settings()
    try:
        app = Mascot(cfg)
    except ImportError:
        print('tkinter is not available in this Python, so the mascot cannot open a window.')
        print('On Windows, reinstall Python from python.org and keep "tcl/tk and IDLE" ticked.')
        return 1
    app.run()
    return 0


if __name__ == '__main__':
    sys.exit(main())
