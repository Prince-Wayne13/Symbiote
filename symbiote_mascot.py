#!/usr/bin/env python3
"""Symbiote mascot (build step MC1). Standard library only (tkinter ships with Python on Windows).

C-BOT, your small white bot, floats over your screen (the pictures are in the assets folder; if they are
missing, a simple drawn bot is used instead). The report bubble follows the brain page's look (black glass,
thin white edges, corner brackets, mono labels).

    left click   opens the brain page in your browser
    right click  menu: show or hide the report bubble, animation on or off, quit
    drag         moves it; the position is remembered

It is a viewer (D-33). It reads the daemon's session file and asks the local API; it computes no
report, changes no file and opens no folder. If it stops, the daemon carries on.

Run:   python symbiote_mascot.py
Needs the daemon for the brain page and the status line:   python symbiote_watch.py

MC1 shows placeholder report text. Real reports and "you are in folder X" arrive in MC2.
"""
import os, sys, json, math, time, struct, webbrowser, urllib.request

# Settings (design 5.13). Read from the same config.json as the daemon; these are the fallbacks.
DEFAULTS = {'mascot_fps': 5, 'mascot_always_on_top': True, 'mascot_hello_on_start': True,
            'mascot_poll_seconds': 30}
BUBBLE_SECONDS = 8        # how long the hello bubble stays when the mascot starts
ACTIVE_SECONDS = 60       # after a click or drag the bob keeps going this long, then it rests
CLICK_PIXELS = 4          # a press that moves less than this is a click, not a drag
KEY = '#010203'           # colour made transparent on Windows
BLINK_EVERY = 25          # frames between blinks (about 5 s at the default 5 fps)
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
IMG_OPEN, IMG_BLINK = 'c-bot.png', 'c-bot-blink.png'     # PNG with see-through background, eyes open and closed
ICON_FILE = 'symbiote-icon-128.png'      # the Symbiote icon, shown as the window and taskbar icon
IMG_PAD = 3               # blank rows above and below the picture so the bob never clips it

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


def bubble_content(health, hello=False):
    """What the bubble shows. MC1 placeholder; MC2 puts the real report for the folder you are in in `note`."""
    n = health.get('places') if health else None
    rows = [('STATUS', 'RUNNING' if health else 'NOT RUNNING', C['ok'] if health else C['bad'])]
    if isinstance(n, int):
        rows.append(('FOLDERS', str(n), C['text']))
    return {'title': 'HELLO' if hello else 'REPORT',
            'greeting': 'Hello.' if hello else '',
            'online': bool(health),
            'rows': rows,
            'note': 'Placeholder text. Real reports arrive in the next step.',
            'hint': '> click C-BOT to open the brain' if health else '> start Symbiote, then click C-BOT'}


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


# ───────────────────────────── the window ─────────────────────────────
BUBBLE_W, TAIL = 280, 8


class Mascot:
    def __init__(self, cfg):
        import tkinter as tk              # imported here so the logic above works where tkinter is missing
        self.tk = tk
        self.cfg = cfg
        self.root = tk.Tk()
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
        try:
            self.icon = tk.PhotoImage(file=os.path.join(ASSET_DIR, ICON_FILE))
            self.root.iconphoto(True, self.icon)
        except tk.TclError:
            self.icon = None
        self.set_topmost(cfg['mascot_always_on_top'])
        self.img_open = self.img_blink = None
        try:
            self.img_open = tk.PhotoImage(file=os.path.join(ASSET_DIR, IMG_OPEN))
            self.img_blink = tk.PhotoImage(file=os.path.join(ASSET_DIR, IMG_BLINK))
            if (self.img_open.width(), self.img_open.height()) != (self.img_blink.width(), self.img_blink.height()):
                raise tk.TclError('the two pictures differ in size')
            self.w, self.h = self.img_open.width(), self.img_open.height() + 2 * IMG_PAD
        except tk.TclError:                       # a picture is missing or unreadable: use the drawn bot
            self.img_open = self.img_blink = None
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
        self.press = None
        self.drag_from = None
        self.place()
        for ev, fn in (('<ButtonPress-1>', self.on_press), ('<B1-Motion>', self.on_drag),
                       ('<ButtonRelease-1>', self.on_release), ('<Button-3>', self.on_menu)):
            self.canvas.bind(ev, fn)
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label='Show or hide report', command=self.toggle_bubble)
        self.menu.add_command(label='Animation on or off', command=self.toggle_animation)
        self.menu.add_separator()
        self.menu.add_command(label='Quit', command=self.quit)
        self.root.protocol('WM_DELETE_WINDOW', self.quit)
        self.tick()
        if cfg['mascot_hello_on_start']:
            self.root.after(400, lambda: self.show_bubble(hello=True, seconds=BUBBLE_SECONDS))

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

    def set_topmost(self, on):
        try:
            self.root.attributes('-topmost', bool(on))
        except self.tk.TclError:
            pass

    # -- animation: low frame rate, rests when nothing has happened for a minute
    def tick(self):
        fps = self.cfg['mascot_fps']
        delay = int(1000 / fps) if fps > 0 else 1000
        c = self.canvas
        if self.animate and fps > 0 and (self.bubble is not None or time.time() < self.active_until):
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

    # -- mouse
    def on_press(self, e):
        self.press = (e.x_root, e.y_root)
        self.drag_from = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())
        self.wake()

    def on_drag(self, e):
        if self.drag_from:
            self.root.geometry('+%d+%d' % (e.x_root - self.drag_from[0], e.y_root - self.drag_from[1]))
            if self.bubble is not None:
                self.hide_bubble()          # its tail would point at the wrong side once the bot has moved

    def on_release(self, e):
        if self.press and is_click(self.press, (e.x_root, e.y_root)):
            self.open_brain()
        else:
            save_position(self.root.winfo_x(), self.root.winfo_y())
        self.press = self.drag_from = None

    def on_menu(self, e):
        self.wake()
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    # -- actions
    def open_brain(self):
        sess = read_session()
        if get_health(sess):
            webbrowser.open(daemon_url(sess))
        else:
            self.show_bubble(seconds=BUBBLE_SECONDS)       # explains that the daemon is not running

    def toggle_animation(self):
        self.animate = not self.animate and self.cfg['mascot_fps'] > 0
        self.wake()

    def toggle_bubble(self):
        if self.bubble is not None:
            self.hide_bubble()
        else:
            self.show_bubble()

    def show_bubble(self, hello=False, seconds=None):
        tk = self.tk
        import tkinter.font as tkfont
        self.hide_bubble()
        content = bubble_content(get_health(read_session()), hello)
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
        # the panel behind the text, the accent line on top, corner brackets and a tail pointing at the bot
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
        cv.bind('<Button-1>', lambda _e: self.hide_bubble())        # click the bubble to close it
        self.bubble = b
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

    def quit(self):
        save_position(self.root.winfo_x(), self.root.winfo_y())
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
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
