import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'learning'))
import symbiote_measure as sm

T0 = 600.0      # a clock minute start


def front(t, exe='chrome.exe'):
    return {'t': t, 'type': 'front', 'exe': exe, 'title': 'x', 'idle': 0, 'away': False}


def tab(t, title, url='https://www.youtube.com/watch?v=1', kind='video', playing=True):
    return {'t': t, 'kind': kind, 'tag': '', 'playing': playing, 'browser': 'chrome', 'domain': 'youtube.com',
            'title': title, 'url': url, 'layout': 'single'}


def test_device_line_lands_in_its_minute_and_unavailable_sound_is_none_not_zero():
    dev = [{'t': T0, 'seconds': 60.0, 'sound_known': True, 'sound_secs': 55.0, 'sound_programs': {'chrome.exe': 55.0},
            'locked_secs': 0.0, 'plugged_in': True, 'battery_percent': 90},
           {'t': T0 + 60, 'seconds': 60.0, 'sound_known': False, 'sound_secs': None, 'sound_programs': {},
            'locked_secs': 0.0, 'plugged_in': True, 'battery_percent': 90}]
    table = sm.rows(sm.build([front(T0), front(T0 + 120)], [], None, (), None, dev), dev_read=True)
    s = table[0]['slots']
    assert s['0']['device']['sound_secs'] == 55.0 and s['0']['device']['sound_programs'] == {'chrome.exe': 55.0}
    assert s['1']['device']['sound_secs'] is None                      # reader unavailable: not the same as silence
    assert s['0']['device']['battery_percent'] == 90


def test_no_device_file_means_device_none():
    table = sm.rows(sm.build([front(T0), front(T0 + 60)], [], None), dev_read=False)
    assert table[0]['slots']['0']['device'] is None


def test_title_words_are_counted_per_minute_with_seconds_and_the_misses_are_kept():
    tabs = [tab(T0, 'Adele - Someone Like You (Official Music Video) - YouTube', 'https://www.youtube.com/watch?v=a'),
            tab(T0 + 30, 'Quantum field theory, part 3 - YouTube', 'https://www.youtube.com/watch?v=b')]
    fr = [front(T0), front(T0 + 60)]
    table = sm.rows(sm.build(fr, tabs, None), version='title_words_v1')
    tw = table[0]['slots']['0']['title_words']
    assert tw['list_version'] == 'title_words_v1'
    assert round(tw['lean_secs']['resting']) == 30 and tw['matched']['official music video'] > 29
    assert round(tw['video_no_match_secs']) == 30                      # the video that matched nothing is saved to read later


def test_minute_without_browser_has_title_words_none():
    table = sm.rows(sm.build([front(T0, 'code.exe'), front(T0 + 60, 'code.exe')], [], None))
    assert table[0]['slots']['0']['title_words'] is None
