import os, sys, json, time, subprocess, threading, logging, pytest
import symbiote_supervisor as sup
import symbiote_watch as sw
import symbiote_mascot as m


@pytest.fixture(autouse=True)
def fresh_logger():
    logging.getLogger('symbiote_keep').handlers.clear()
    yield
    logging.getLogger('symbiote_keep').handlers.clear()


def run(cmd, tmp_path, **kw):
    args = dict(wait=0, quick=20, max_quick=99, max_runs=3, log_dir=str(tmp_path), sleep=lambda s: None)
    args.update(kw)
    return sup.supervise(cmd, **args)


def test_restarts_each_time_it_stops(tmp_path):
    assert run([sys.executable, '-c', 'pass'], tmp_path) == 3
    log = (tmp_path / 'symbiote_data.log').read_text()
    assert log.count('starting the watcher') == 3 and 'stopped after' in log
    assert sup.read_status(str(tmp_path))['state'] == 'restarting'


def test_gives_up_after_quick_crashes_and_says_so(tmp_path):
    n = run([sys.executable, '-c', 'raise SystemExit(3)'], tmp_path, max_quick=2, max_runs=10)
    assert n == 2
    st = sup.read_status(str(tmp_path))
    assert st['state'] == 'gave_up' and st['last_exit'] == '3' and 'could not start itself again' in st['message']
    assert 'not restarting' in (tmp_path / 'symbiote_data.log').read_text()


def test_a_program_that_cannot_even_start_counts_as_a_crash(tmp_path):
    n = run([os.path.join(str(tmp_path), 'no-such-program')], tmp_path, max_quick=2, max_runs=10)
    assert n == 2 and sup.read_status(str(tmp_path))['state'] == 'gave_up'


def test_a_stop_on_purpose_is_not_restarted(tmp_path):
    d = str(tmp_path)
    cmd = [sys.executable, '-c', 'import sys; open(sys.argv[1], "w").write("x")', os.path.join(d, sup.STOP_FILE)]
    assert run(cmd, tmp_path, max_runs=10) == 1                 # the child asks for a stop, then exits
    assert sup.read_status(d)['state'] == 'stopped'


def test_a_stop_asked_while_waiting_to_restart_is_honoured(tmp_path):
    d = str(tmp_path)
    n = run([sys.executable, '-c', 'pass'], tmp_path, max_runs=10, sleep=lambda s: sup.request_stop(d))
    assert n == 1 and sup.read_status(d)['state'] == 'stopped'


def test_stop_marker_helpers(tmp_path):
    d = str(tmp_path)
    assert not sup.stop_requested(d)
    sup.request_stop(d); assert sup.stop_requested(d)
    sup.clear_stop(d); assert not sup.stop_requested(d)


def test_self_command_from_source_and_when_bundled(monkeypatch):
    c = sup.self_command('serve')
    assert c[0] == sys.executable and c[1].endswith('symbiote_watch.py') and c[2] == 'serve'
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    assert sup.self_command('serve') == [sys.executable, 'serve']          # no separate python, no script
    assert sup.self_command('pick-folder', 'out.txt') == [sys.executable, 'pick-folder', 'out.txt']


def test_direct_writes_do_not_crash_a_program_with_no_window(monkeypatch):
    """print() alone is safe with no stdout, but sys.stderr.write() (argparse errors, libraries) raises."""
    monkeypatch.setattr(sys, 'stdout', None)
    monkeypatch.setattr(sys, 'stderr', None)
    monkeypatch.setattr(sys, 'stdin', None)
    with pytest.raises(AttributeError):
        sys.stderr.write('this is what a windowless program would hit')
    sup.quiet_streams()
    sys.stderr.write('now it is fine')
    sys.stdout.flush()
    print('also print', flush=True)


def test_no_console_run_really_survives_without_stdout(tmp_path):
    """A real process started with its output closed (like pythonw) still gets through a print."""
    code = ("import sys; sys.stdout = None; sys.stderr = None\n"
            "sys.path.insert(0, %r)\nimport symbiote_supervisor as s; s.quiet_streams()\nsys.stderr.write('x'); sys.stdout.flush(); open(%r, 'w').write('ok')"
            % (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'), str(tmp_path / 'done')))
    assert subprocess.call([sys.executable, '-c', code]) == 0 and (tmp_path / 'done').read_text() == 'ok'


def test_the_folder_picker_asks_a_symbiote_process_not_python(monkeypatch):
    seen = []
    monkeypatch.setattr(sw.os, 'name', 'posix')
    monkeypatch.setattr(sw.sys, 'platform', 'linux')
    monkeypatch.setattr(sw, '_run_picker', lambda cmd, **kw: (seen.append(cmd), (1, '', 'no dialog'))[1])
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    sw.pick_folder_native()
    tk = [c for c in seen if 'pick-folder' in c]
    assert tk and tk[0][0] == sys.executable and tk[0][1] == 'pick-folder' and '-c' not in tk[0]


def test_picker_answer_comes_back_through_a_file(monkeypatch, tmp_path):
    target = tmp_path / 'chosen'; target.mkdir()
    monkeypatch.setattr(sw.os, 'name', 'posix')
    monkeypatch.setattr(sw.sys, 'platform', 'linux')

    def fake(cmd, **kw):
        if 'pick-folder' in cmd:
            open(cmd[-1], 'w').write(str(target))
            return 0, '', ''
        return 1, '', 'no dialog'
    monkeypatch.setattr(sw, '_run_picker', fake)
    assert sw.pick_folder_native() == (str(target), None)


def test_shutdown_through_the_api_marks_a_stop_on_purpose(home):
    d = sw.Daemon()
    server = sw.make_server(d, 19300)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        from test_api import call
        t = call(d.port, '/api/session')[1]['token']
        assert not sup.stop_requested(str(home))
        d.httpd = server
        assert call(d.port, '/api/shutdown', 'POST', {}, token=t)[0] == 200
        assert sup.stop_requested(str(home))
    finally:
        server.server_close(); d.shutdown()


def test_the_mascot_says_when_the_watcher_stopped_for_good():
    st = {'state': 'gave_up', 'message': sup.GAVE_UP_TEXT, 't': 100.0}
    c = m.bubble_content(None, status=st)
    assert c['rows'][0] == ('STATUS', 'STOPPED', m.C['bad']) and 'could not start itself again' in c['note'] and 'open Symbiote again' in c['hint']
    assert m.bubble_content({'ok': True}, status=st)['rows'][0][1] == 'RUNNING'       # it is running: the old note does not matter
    assert m.bubble_content(None, status={'state': 'stopped'})['rows'][0][1] == 'NOT RUNNING'


def test_restarting_note_goes_stale():
    fresh = {'state': 'restarting', 'message': sup.RESTARTING_TEXT, 't': time.time()}
    assert m.bubble_content(None, status=fresh)['rows'][0][1] == 'RESTARTING'
    old = dict(fresh, t=time.time() - 600)
    assert m.bubble_content(None, status=old)['rows'][0][1] == 'NOT RUNNING'


def test_the_mascot_speaks_once_per_note():
    st = {'state': 'gave_up', 't': 5.0}
    assert m.status_to_announce(st, None) == 5.0
    assert m.status_to_announce(st, 5.0) is None
    assert m.status_to_announce({'state': 'gave_up', 't': 9.0}, 5.0) == 9.0
    assert m.status_to_announce({'state': 'running', 't': 9.0}, None) is None
    assert m.status_to_announce(None, None) is None
