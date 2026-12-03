import os, struct, time
import symbiote_watch as sw


def make_lnk(path, target):
    t = target.encode('latin-1') + b'\x00'
    hdr = bytearray(0x4C)
    struct.pack_into('<I', hdr, 0, 0x4C)
    struct.pack_into('<I', hdr, 0x14, 2)  # HasLinkInfo, no id list
    li = struct.pack('<IIIIIII', 0x1C + len(t) + 1, 0x1C, 1, 0, 0x1C, 0, 0) + t + b'\x00'
    open(path, 'wb').write(bytes(hdr) + li)


def test_lnk_target_is_parsed(tmp_path):
    p = tmp_path / 'a.lnk'
    make_lnk(str(p), 'C:\\Users\\me\\Downloads\\movie.mp4')
    assert sw.parse_lnk_target(str(p)) == 'C:\\Users\\me\\Downloads\\movie.mp4'


def test_xbel_opens_are_read_and_only_new_ones_returned(tmp_path, monkeypatch):
    home = tmp_path / 'home'
    d = home / '.local' / 'share'
    d.mkdir(parents=True)
    monkeypatch.setattr(os.path, 'expanduser', lambda p: str(home) if p == '~' else p)
    monkeypatch.setattr(sw.os, 'name', 'posix')
    x = d / 'recently-used.xbel'
    x.write_text('<xbel><bookmark href="file:///data/watched/my%20note.md" visited="2099-01-01T00:00:00Z"/>'
                 '<bookmark href="file:///elsewhere/secret.txt" visited="2099-01-01T00:00:00Z"/></xbel>')
    state = {}
    got = sw.recent_opens(0, state)
    assert ('/data/watched/my note.md', 4070908800.0) in got and len(got) == 2
    assert sw.recent_opens(0, state) == []  # same event is not reported twice
