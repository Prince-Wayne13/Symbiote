import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import symbiote_paths as sp


def test_data_dir_follows_env_and_is_created(tmp_path, monkeypatch):
    target = tmp_path / 'mine' / '.symbiote'
    monkeypatch.setenv('SYMBIOTE_HOME', str(target))
    assert sp.data_dir() == str(target)
    assert target.is_dir()


def test_default_is_under_the_user_home_not_the_program(monkeypatch):
    monkeypatch.delenv('SYMBIOTE_HOME', raising=False)
    monkeypatch.setattr(sp, 'os', os)
    monkeypatch.setattr(os.path, 'expanduser', lambda p: '/nonexistent/home' if p == '~' else p)
    assert sp.data_dir() == os.path.join('/nonexistent/home', '.symbiote')


def test_migrate_moves_old_files_and_never_overwrites(tmp_path):
    src, dst = tmp_path / 'app', tmp_path / 'data'
    src.mkdir(); dst.mkdir()
    (src / 'front.jsonl').write_text('old front')
    (src / 'setup.json').write_text('old setup')
    (src / 'receipts_test.jsonl').write_text('r')
    (src / 'weights_history').mkdir()
    (src / 'weights_history' / 'weights_x.json').write_text('{}')
    (src / 'symbiote_watch.py').write_text('code stays')
    (dst / 'setup.json').write_text('NEW setup')
    moved = sp.migrate_legacy(str(src), str(dst))
    assert set(moved) == {'front.jsonl', 'receipts_test.jsonl', 'weights_history'}
    assert (dst / 'front.jsonl').read_text() == 'old front'
    assert (dst / 'weights_history' / 'weights_x.json').exists()
    assert (dst / 'setup.json').read_text() == 'NEW setup'      # not overwritten
    assert (src / 'setup.json').exists()                         # left in place, nothing lost
    assert (src / 'symbiote_watch.py').exists()                  # program files never touched


def test_migrate_does_nothing_when_folders_are_the_same(tmp_path):
    (tmp_path / 'front.jsonl').write_text('x')
    assert sp.migrate_legacy(str(tmp_path), str(tmp_path)) == []
    assert (tmp_path / 'front.jsonl').exists()


def test_modules_no_longer_write_beside_the_program():
    import symbiote_front, symbiote_browser, symbiote_mascot, symbiote_watch
    program = os.path.dirname(os.path.abspath(symbiote_watch.__file__))
    for p in (symbiote_front.LOG_DIR, symbiote_browser.LOG_DIR, symbiote_mascot.DATA_DIR, os.path.dirname(symbiote_watch.SETUP_FILE)):
        assert os.path.realpath(p) != os.path.realpath(program)
        assert os.path.realpath(p) == os.path.realpath(sp.data_dir())
