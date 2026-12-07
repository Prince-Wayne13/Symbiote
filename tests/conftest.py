import os, sys, json, time, datetime, tempfile, pytest
# SH8: the data folder defaults to the user's real ~/.symbiote; tests must never touch it.
os.environ.setdefault('SYMBIOTE_HOME', tempfile.mkdtemp(prefix='symbiote_test_home_'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import symbiote_watch as sw


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / 'symhome'
    h.mkdir()
    monkeypatch.setenv('SYMBIOTE_HOME', str(h))
    (h / 'config.json').write_text(json.dumps({'debounce_seconds': 0, 'stable_checks': 2, 'poll_seconds': 0.05, 'report_refresh_seconds': 0}))
    import symbiote_paths
    symbiote_paths.accept_agreement()      # SH8b: tests start as someone who already agreed; gate tests remove it
    symbiote_paths.finish_setup()          # and who already finished setup; the setup gate tests remove it
    sw.Clock.offset = 0.0
    sw._cfg_cache.update(mt=None, cfg=None, path=None)
    sw.AUDIT.clear()
    yield h
    sw.Clock.offset = 0.0


def freeze_to(y, m, d, hour=12):
    """Make the daemon's clock say it is this local date (fixtures use real mtimes)."""
    sw.Clock.offset = datetime.datetime(y, m, d, hour).timestamp() - time.time()
