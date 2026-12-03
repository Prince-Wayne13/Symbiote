import os, sys, json, time, datetime, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import symbiote_watch as sw


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / 'symhome'
    h.mkdir()
    monkeypatch.setenv('SYMBIOTE_HOME', str(h))
    (h / 'config.json').write_text(json.dumps({'debounce_seconds': 0, 'stable_checks': 2, 'poll_seconds': 0.05, 'report_refresh_seconds': 0}))
    sw.Clock.offset = 0.0
    sw._cfg_cache.update(mt=None, cfg=None, path=None)
    sw.AUDIT.clear()
    yield h
    sw.Clock.offset = 0.0


def freeze_to(y, m, d, hour=12):
    """Make the daemon's clock say it is this local date (fixtures use real mtimes)."""
    sw.Clock.offset = datetime.datetime(y, m, d, hour).timestamp() - time.time()
