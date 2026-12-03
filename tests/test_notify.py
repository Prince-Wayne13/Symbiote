import os, struct, time, threading
import symbiote_watch as sw
import fixtures as fx
from test_watch import mk


def rec(action, name, last=False):
    b = name.encode('utf-16-le')
    size = 12 + len(b)
    size += (-size) % 4
    nxt = 0 if last else size
    return struct.pack('<III', nxt, action, len(b)) + b + b'\x00' * (size - 12 - len(b))


def test_parse_notify_buffer_reads_every_record():
    buf = rec(1, 'a.txt') + rec(3, 'sub\\b c.md') + rec(2, 'é.txt', last=True)
    assert sw.parse_notify_buffer(buf) == [(1, 'a.txt'), (3, 'sub\\b c.md'), (2, 'é.txt')]


def test_ignored_places_do_not_wake_the_watcher():
    cfg = sw.CFG()
    assert not sw.notify_relevant('.git\\index', cfg)
    assert not sw.notify_relevant('_symbiote\\db', cfg)
    assert not sw.notify_relevant('node_modules\\x\\y.js', cfg)
    assert sw.notify_relevant('notes\\a.md', cfg)
    assert sw.notify_relevant('movie.mp4.crdownload', cfg)  # partial downloads still count


class FakeNotifier:
    """Behaves like the Windows notifier: reports names of new entries, and can be told to fail."""
    fail_start = False

    def __init__(self, path, on_event, on_fail):
        self.path, self.on_event, self.on_fail, self.closing = path, on_event, on_fail, False

    @staticmethod
    def supported(path):
        return True, None

    def start(self):
        if FakeNotifier.fail_start:
            raise OSError('simulated failure')
        self.seen = set(os.listdir(self.path))
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.closing:
            cur = set(os.listdir(self.path))
            for n in cur - self.seen:
                self.on_event(n)
            self.seen = cur
            time.sleep(0.02)

    def close(self):
        self.closing = True


def wait(cond, secs=8):
    end = time.time() + secs
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def test_notification_mode_is_idle_then_reacts_to_a_change(home, monkeypatch):
    monkeypatch.setattr(sw, 'WinNotifier', FakeNotifier)
    root, pl = mk(home)
    polls = []
    real = pl.poll
    pl.poll = lambda cfg: (polls.append(1), real(cfg))[1]
    pl.start()
    try:
        assert wait(lambda: pl.detect['mode'] == 'notifications')
        time.sleep(7)  # idle: only the safety-net rescan (every 10 min) could poll, so nothing should
        assert len(polls) == 0
        (root / 'Fresh note.md').write_text('# fresh\n')
        assert wait(lambda: 'Fresh note.md' in pl.mem.nodes)
        assert len(polls) >= 2  # woken, then confirmed stable on repeated checks
    finally:
        pl.shutdown()


def test_failed_selftest_falls_back_to_polling_with_a_reason(home, monkeypatch):
    monkeypatch.setattr(sw, 'WinNotifier', FakeNotifier)
    FakeNotifier.fail_start = True
    try:
        root, pl = mk(home)
        pl.start()
        assert wait(lambda: pl.detect['mode'] == 'polling' and 'simulated failure' in pl.detect['reason'])
        (root / 'Fresh note.md').write_text('# fresh\n')
        assert wait(lambda: 'Fresh note.md' in pl.mem.nodes)  # polling still works
    finally:
        FakeNotifier.fail_start = False
        pl.shutdown()


def test_mid_run_failure_switches_to_polling(home, monkeypatch):
    monkeypatch.setattr(sw, 'WinNotifier', FakeNotifier)
    root, pl = mk(home)
    pl.start()
    try:
        assert wait(lambda: pl.detect['mode'] == 'notifications')
        pl.notify_failed('Windows reported error 5')
        assert pl.detect['mode'] == 'polling' and 'error 5' in pl.detect['reason']
        (root / 'Fresh note.md').write_text('# fresh\n')
        assert wait(lambda: 'Fresh note.md' in pl.mem.nodes)
    finally:
        pl.shutdown()
