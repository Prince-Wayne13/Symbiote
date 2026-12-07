"""Title-word matcher (Decision Register R-16, R-18). Pure facts, no scoring.

It says which listed phrases a page title (and address) contains. It never decides
what you are doing. The clue stage turns matches into leans later.

Review your own titles (the 'tight' check) with:
    python learning/title_words.py path/to/browser_tabs.jsonl
It prints every title that matched, every video that matched nothing, and the totals.
"""
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
WORDS_PATH = os.path.join(_HERE, "title_words.json")


def load_words(path=WORDS_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _tokens(text):
    return re.findall(r"[a-z0-9']+", (text or "").lower().replace("\u2019", "'"))


def _has_phrase(tokens, phrase):
    p = _tokens(phrase)
    n = len(p)
    return n > 0 and any(tokens[i:i + n] == p for i in range(len(tokens) - n + 1))


_SEASON_EP = re.compile(r"\bs\d{1,2}\s*e\d{1,3}\b|\bseason\s*\d+\s*episode\s*\d+\b", re.I)


def match(title, url="", words=None):
    """Return a plain dict of facts about one title and address. No scores."""
    w = words or load_words()
    t = _tokens(title)
    out = {"list_version": w["version"], "resting_strong": [], "resting_weak": [], "learning_strong": [],
           "learning_weak": [], "address": [], "study_music": False, "silenced": "", "lean": "none"}
    for side in ("resting", "learning"):
        for tier in ("strong", "weak"):
            out[f"{side}_{tier}"] = [p for p in w[side][tier] if _has_phrase(t, p)]
    if "season_episode" in w["resting"].get("patterns", []) and _SEASON_EP.search(title or ""):
        out["resting_strong"].append("season_episode")
    u = (url or "")
    out["address"] = [a for a in w["resting"].get("address_pieces", []) if a in u]
    if "list=RD" in u and "start_radio" not in u and "list=RD" in out["address"]:
        out["address"].remove("list=RD")          # radio mix needs both pieces
    if "list=RD" in out["address"]:
        out["address"] = [a for a in out["address"] if a != "list=RD"] + ["list=RD+start_radio"]
    out["study_music"] = any(_has_phrase(t, p) for p in w["study_music_cancel"])

    rest = out["resting_strong"] or out["resting_weak"] or out["address"]
    learn = out["learning_strong"] or out["learning_weak"]
    if out["study_music"] and rest:
        out["silenced"] = "study_music"
    elif rest and learn:
        out["silenced"] = "both_sides"
    elif rest:
        out["lean"] = "resting" if (out["resting_strong"] or out["address"]) else "resting_needs_second_clue"
    elif learn:
        out["lean"] = "learning" if out["learning_strong"] else "learning_needs_second_clue"
    return out


def print_matches(path):
    w = load_words()
    seen, counts, nomatch = set(), {}, []
    for line in open(path, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        title = re.sub(r"^\(\d+\)\s*", "", r.get("title", ""))
        key = (title, r.get("url", ""))
        if key in seen:
            continue
        seen.add(key)
        m = match(title, r.get("url", ""), w)
        tag = m["silenced"] and "silenced:" + m["silenced"] or m["lean"]
        counts[tag] = counts.get(tag, 0) + 1
        if m["lean"] == "none" and not m["silenced"]:
            if r.get("kind") == "video":
                nomatch.append(title)
        else:
            hits = m["resting_strong"] + m["resting_weak"] + m["learning_strong"] + m["learning_weak"] + m["address"]
            print(f"[{tag}] {title}  <- {hits}")
    print("\nVideos that matched nothing (read these, they are the misses):")
    for t in nomatch:
        print("  ", t)
    print("\nTotals:", counts)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    else:
        print_matches(sys.argv[1])
