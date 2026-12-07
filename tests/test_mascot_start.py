"""One mascot, started with Symbiote, with no console window; its menu can stop Symbiote."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import symbiote_mascot as m
import symbiote_supervisor as sup
import symbiote_watch as sw


def test_background_uses_pythonw_on_windows_when_present(tmp_path):
    exe = tmp_path / 'python.exe'
    exe.write_text('')
    assert sup.background_python(str(exe), True) == str(exe)          # no pythonw beside it: keep what there is
    (tmp_path / 'pythonw.exe').write_text('')
    assert sup.background_python(str(exe), True) == str(tmp_path / 'pythonw.exe')
    assert sup.background_python(str(exe), False) == str(exe)


def test_only_one_mascot(tmp_path):
    assert m.only_instance(str(tmp_path)) is True
    first = m._instance
    assert m.only_instance(str(tmp_path)) is False
    first.close()
    assert m.only_instance(str(tmp_path)) is True


def test_opening_symbiote_starts_the_mascot(home, monkeypatch):
    started = []
    monkeypatch.delenv('SYMBIOTE_NO_BROWSER', raising=False)
    monkeypatch.setattr(sw, 'start_background', lambda: {'port': 1, 'token': 't'})
    monkeypatch.setattr(sw.symbiote_window, 'launch_mascot', lambda: started.append('mascot'))
    monkeypatch.setattr(sw.symbiote_window, 'launch', lambda page: started.append('window'))
    sw.main([])
    assert started == ['mascot', 'window']


def test_stop_tells_the_supervisor_first(tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'DATA_DIR', str(tmp_path))
    assert m.stop_watcher(None) is False
    assert sup.stop_requested(str(tmp_path))
