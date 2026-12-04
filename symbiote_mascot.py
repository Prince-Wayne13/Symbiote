#!/usr/bin/env python3
"""Symbiote mascot (build step MC1). Standard library only (tkinter ships with Python on Windows).

A small original character that floats over your screen.

    left click   opens the brain page in your browser
    right click  menu: show or hide the report bubble, animation on or off, quit
    drag         moves it; the position is remembered

It is a viewer (D-33). It reads the daemon's session file and asks the local API; it computes no
report, changes no file and opens no folder. If it stops, the daemon carries on.

Run:   python symbiote_mascot.py
Needs the daemon for the brain page and the status line:   python symbiote_watch.py

MC1 shows placeholder report text. Real reports and "you are in folder X" arrive in MC2.
"""
import os, sys, json, math, time, webbrowser, urllib.request

# Settings (design 5.13). Read from the same config.json as the daemon; these are the fallbacks.
DEFAULTS = {'mascot_fps': 5, 'mascot_always_on_top': True, 'mascot_hello_on_start': True,
            'mascot_poll_seconds': 30}
BUBBLE_SECONDS = 8        # how long the hello bubble stays when the mascot starts
ACTIVE_SECONDS = 60       # after a click or drag the bob keeps going this long, then it rests
CLICK_PIXELS = 4          # a press that moves less than this is a click, not a drag
KEY = '#010203'           # colour made transparent on Windows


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


def bubble_text(health, hello=False):
    """MC1 placeholder text. MC2 replaces the middle part with the real report for the folder you are in."""
    lines = ['Hello.' if hello else 'Report']
    lines.append('This is placeholder text.\nReal reports arrive in the next step.')
    if health:
        n = health.get('places')
        lines.append('Symbiote is running' + (' and watching %d folder%s.' % (n, '' if n == 1 else 's') if isinstance(n, int) else '.'))
    else:
        lines.append("Symbiote isn't running.\nStart it, then click me.")
    return '\n\n'.join(lines)


def bob_offset(frame, steps=8, amplitude=3):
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
W, H = 96, 112


class Mascot:
    def __init__(self, cfg):
        import tkinter as tk              # imported here so the logic above works where tkinter is missing
        self.tk = tk
        self.cfg = cfg
        self.root = tk.Tk()
        self.root.title('Symbiote')
        self.root.overrideredirect(True)  # no title bar or border
        self.on_windows = sys.platform.startswith('win')
        self.bg = KEY if self.on_windows else '#0b1020'
        self.root.configure(bg=self.bg)
        if self.on_windows:
            try:
                self.root.attributes('-transparentcolor', KEY)
            except tk.TclError:
                self.bg = '#0b1020'
        self.set_topmost(cfg['mascot_always_on_top'])
        self.canvas = tk.Canvas(self.root, width=W, height=H, bg=self.bg, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.items = self.draw()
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

    # -- drawing: a round teal creature with two eyes and a small glow. An original design.
    def draw(self):
        c = self.canvas
        ids = []
        ids.append(c.create_line(48, 30, 48, 16, fill='#7fd8ff', width=2))                         # antenna
        ids.append(c.create_oval(43, 8, 53, 18, fill='#a65cff', outline='#e3eeff', width=1))        # glow
        ids.append(c.create_oval(12, 28, 84, 100, fill='#1ae6cc', outline='#0b6f66', width=3))      # body
        ids.append(c.create_oval(24, 42, 44, 66, fill='#e3eeff', outline=''))                       # eyes
        ids.append(c.create_oval(52, 42, 72, 66, fill='#e3eeff', outline=''))
        ids.append(c.create_oval(31, 52, 41, 64, fill='#02040c', outline=''))                       # pupils
        ids.append(c.create_oval(59, 52, 69, 64, fill='#02040c', outline=''))
        ids.append(c.create_arc(34, 66, 62, 88, start=200, extent=140, style='arc', outline='#0b6f66', width=3))
        return ids

    def place(self):
        sw_, sh_ = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        pos = load_position() or (sw_ - W - 40, sh_ - H - 120)
        x, y = clamp_position(pos[0], pos[1], W, H, sw_, sh_)
        self.root.geometry('%dx%d+%d+%d' % (W, H, x, y))

    def set_topmost(self, on):
        try:
            self.root.attributes('-topmost', bool(on))
        except self.tk.TclError:
            pass

    # -- animation: low frame rate, rests when nothing has happened for a minute
    def tick(self):
        fps = self.cfg['mascot_fps']
        delay = int(1000 / fps) if fps > 0 else 1000
        if self.animate and fps > 0 and (self.bubble is not None or time.time() < self.active_until):
            self.frame += 1
            target = bob_offset(self.frame)
            if target != self.dy:
                for i in self.items:
                    self.canvas.move(i, 0, target - self.dy)
                self.dy = target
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
                self.move_bubble()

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
        self.hide_bubble()
        text = bubble_text(get_health(read_session()), hello)
        b = tk.Toplevel(self.root)
        b.overrideredirect(True)
        try:
            b.attributes('-topmost', True)
        except tk.TclError:
            pass
        frame = tk.Frame(b, bg='#02040c', highlightbackground='#7fd8ff', highlightthickness=1)
        frame.pack()
        tk.Label(frame, text=text, justify='left', anchor='w', bg='#02040c', fg='#e3eeff', wraplength=240,
                 font=('Segoe UI', 10), padx=12, pady=10).pack()
        for w in (b, frame):
            w.bind('<Button-1>', lambda _e: self.hide_bubble())     # click the bubble to close it
        self.bubble = b
        b.update_idletasks()
        self.move_bubble()
        if seconds:
            self.bubble_after = self.root.after(int(seconds * 1000), self.hide_bubble)

    def move_bubble(self):
        b = self.bubble
        x, y = bubble_position(self.root.winfo_x(), self.root.winfo_y(), W, b.winfo_reqwidth(), b.winfo_reqheight(),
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
