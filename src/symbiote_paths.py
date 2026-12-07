"""Where Symbiote keeps what it records (SH8).

One folder, never beside the program: ~/.symbiote (on Windows C:\\Users\\<you>\\.symbiote), or $SYMBIOTE_HOME if set.
The program folder can then be read-only (Program Files) or replaced by an update without touching anyone's data.

migrate_legacy() runs once at start: files an older version left beside the program are moved into the data folder.
It never overwrites a file that is already there, and it never deletes anything it could not move.
"""
import os, json, time, shutil

AGREEMENT_VERSION = '2'      # raise this when the agreement text changes in a way people must see again

# The files and folders older versions wrote beside the program.
LEGACY_NAMES = (
    'front.jsonl', 'browser_tabs.jsonl', 'input.jsonl', 'device.jsonl', 'symbiote_data.log', 'watcher_gaps.jsonl',
    'setup.json', 'answers.jsonl', 'checkin_state.json', 'mascot_command.txt',
    'time_table.jsonl', 'receipts.jsonl', 'weights.json', 'learn_log.jsonl', 'cycle_status.json', 'review.md',
    'weights_history',
)


def data_dir():
    """The data folder, created if missing."""
    d = os.environ.get('SYMBIOTE_HOME') or os.path.join(os.path.expanduser('~'), '.symbiote')
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        pass
    return d


def program_dir():
    return os.path.dirname(os.path.abspath(__file__))


def migrate_legacy(src=None, dst=None):
    """Move old data from beside the program into the data folder. Returns the names moved."""
    if src is None:                          # the program now lives in src/; older versions kept their data in the folder above it
        moved = []
        for folder in (program_dir(), os.path.dirname(program_dir())):
            moved += migrate_legacy(folder, dst)
        return moved
    dst = dst or data_dir()
    moved = []
    if os.path.realpath(src) == os.path.realpath(dst):
        return moved
    names = list(LEGACY_NAMES)
    try:
        names += [n for n in os.listdir(src) if n.startswith('receipts') and n.endswith('.jsonl') and n not in names]
    except OSError:
        return moved
    for name in names:
        a, b = os.path.join(src, name), os.path.join(dst, name)
        if not os.path.exists(a) or os.path.exists(b):
            continue
        try:
            shutil.move(a, b)
            moved.append(name)
        except OSError:
            pass
    return moved


def agreement_file():
    return os.path.join(data_dir(), 'agreement.json')


def agreement_accepted():
    """True only if this person accepted the current version of the agreement on this PC."""
    try:
        with open(agreement_file(), encoding='utf-8') as f:
            return json.load(f).get('version') == AGREEMENT_VERSION
    except (OSError, ValueError, AttributeError):
        return False


def setup_done_file():
    return os.path.join(data_dir(), 'setup_done.json')


def setup_done():
    """True once the person pressed Finish on the setup page. Someone who already used an older version (it had
    recorded something here before) counts as done, so an update does not stop their recording."""
    if os.path.exists(setup_done_file()):
        return True
    return any(os.path.exists(os.path.join(data_dir(), n)) for n in ('front.jsonl', 'answers.jsonl'))


def finish_setup(now=None):
    rec = {'finished_at': now if now is not None else time.time()}
    tmp = setup_done_file() + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(rec, f)
    os.replace(tmp, setup_done_file())
    return rec


def recording_allowed():
    """Nothing is read from this computer until the agreement is accepted AND setup is finished."""
    return agreement_accepted() and setup_done()


def accept_agreement(now=None):
    rec = {'version': AGREEMENT_VERSION, 'accepted_at': now if now is not None else time.time()}
    tmp = agreement_file() + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(rec, f)
    os.replace(tmp, agreement_file())
    return rec
