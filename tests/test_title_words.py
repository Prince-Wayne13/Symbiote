import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "learning"))
import title_words as tw

MV = "Elliot James Reay - I Think They Call This Love (Official Music Video) - YouTube"
MV_URL = "https://www.youtube.com/watch?v=e1mOmdykmwI&list=RDe1mOmdykmwI&start_radio=1"


def test_music_video_leans_resting():
    m = tw.match(MV, MV_URL)
    assert m["lean"] == "resting" and "official music video" in m["resting_strong"]
    assert "list=RD+start_radio" in m["address"]


def test_lecture_leans_learning():
    assert tw.match("Organic Chemistry Lecture 5: Enzymes")["lean"] == "learning"


def test_no_match_is_none_not_against():
    m = tw.match("Why is my cat sneezing - YouTube")
    assert m["lean"] == "none" and m["silenced"] == ""


def test_whole_words_only():
    assert tw.match("Mixture and solutions in chemistry")["lean"] == "none"
    assert tw.match("Mixed fractions")["lean"] == "none"


def test_weak_words_need_a_second_clue():
    assert tw.match("React tutorial for beginners")["lean"] == "learning_needs_second_clue"
    assert tw.match("lofi hip hop mix")["lean"] == "resting_needs_second_clue"


def test_both_sides_say_nothing():
    m = tw.match("Lecture 3 highlights")
    assert m["lean"] == "none" and m["silenced"] == "both_sides"


def test_study_music_is_silenced():
    m = tw.match("lofi beats to study to (official audio)")
    assert m["lean"] == "none" and m["silenced"] == "study_music"


def test_radio_mix_needs_both_address_pieces():
    assert tw.match("x", "https://youtube.com/watch?v=a&list=RDa")["address"] == []
    assert tw.match("x", "https://youtube.com/shorts/abc")["lean"] == "resting"


def test_season_episode_pattern():
    assert tw.match("Show Name S02E05")["lean"] == "resting"
    assert tw.match("Show Name season 2 episode 5")["lean"] == "resting"


def test_sports_highlights_and_gameplay():
    assert tw.match("Arsenal vs Spurs | Extended Highlights")["lean"] == "resting"
    assert tw.match("Minecraft Let's Play #4")["lean"] == "resting"


def test_version_is_reported():
    assert tw.match("x")["list_version"] == "title_words_v1"
