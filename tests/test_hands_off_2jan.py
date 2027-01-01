"""2 Jan 2027: THE PROGRAM LEAVES A YOUNG CHANNEL ALONE. It changes no public film's title, words, cover or lists and no word of the channel's page in the film's first 72 hours, nor while YouTube has shown none of our films
(handback.hands_off). Offline, no money."""
import ast, datetime as dt, glob, json, os

import pytest

from whatifs import core, drift as DR, handback as HB, lifetime as LIFE, packaging as PK, publish as PUB, seo as SEO, shown as SHOWN
from tests.test_job67_handback import H
from tests.test_nextfilm_27dec import T0, DAY, on, plant, link_of, desc_of


def seen(kind="short", feed="SHORTS", views=(60, 40), **kw):
    """One film of ours YouTube has shown (or nearly)."""
    core.store().append("Lifetime", [{"yt_id": "SEEN1", "video_key": "SEEN", "kind": kind, "published": core.iso(T0 - 20 * DAY), "sources": json.dumps({feed: [[i, v, 0] for i, v in enumerate(views)]}), "covered": 9, **kw}])


# ------------------------------------------------------------------ hands off
@pytest.mark.parametrize("kind,feed,views,yes", [("short", "SHORTS", (60, 40), True), ("short", "SHORTS", (60, 39), False), ("short", "SHORTS", (0, 0, 900), False), ("short", "YT_SEARCH", (900,), False),
                                                 ("long", "SUBSCRIBER", (10, 20, 30, 40), True), ("long", "RELATED_VIDEO", (0, 0, 0, 0, 0, 0, 100), True), ("long", "EXT_URL", (900,), False)])
def test_shown_is_views_from_youtubes_own_feeds_in_a_films_first_days(kind, feed, views, yes):
    assert HB.shown() is False; seen(kind, feed, views); assert HB.shown() is yes
    assert bool(HB.hands_off(T0, T0 + H(72))) is not yes and HB.hands_off(T0, T0 + H(71)) and HB.hands_off(None, T0) and bool(HB.hands_off(now=T0, page=True)) is not yes


def test_a_report_that_never_comes_locks_nothing_for_good_and_an_old_channels_film_opens_nothing(setting):
    core.store().append("Lifetime", [{"yt_id": "A", "video_key": "A", "kind": "short", "published": core.iso(T0), "sources": "", "days": json.dumps([[0, LIFE.STEP_PASSED, 0]])}]); assert HB.shown()
    setting("JUDGE_FROM", core.iso(T0 + DAY)); assert not HB.shown()


def test_the_next_film_line_waits_three_days_and_for_the_first_film_shown(setting):
    """RED before: a film's words were changed the day the next one went public."""
    on(setting); setting("YT_QUOTA_ON", "TRUE"); now = T0 + 3 * DAY + H(1)
    plant("LONG1", "VIDL1", T0, "long", "Kettle one", "a kettle sings lies"); plant("LONG2", "VIDL2", T0 + 2 * DAY, "long", "Kettle two", "a kettle sings lies")
    was = DR.yt_count("main", now); assert SEO.link_next(now) == 0 and DR.yt_count("main", now) == was      # three days old, and nobody was shown any
    seen(); assert SEO.link_next(T0 + 2 * DAY + H(1)) == 0 and "The next film:" not in desc_of("VIDL1")
    assert SEO.link_next(now) == 1 and link_of("VIDL1").endswith("VIDL2")      # by itself, with no switch
    plant("LONG3", "VIDL3", now, "long", "Kettle three", "a kettle sings lies"); assert SEO.link_next(now + H(1)) == 0      # its day's one change is had; LONG2 is not three days old
    assert SEO.link_next(now + 2 * DAY) >= 1 and "The next film:" in desc_of("VIDL2")      # and it is not forgotten


def test_the_long_films_list_takes_a_film_after_its_first_days(setting, monkeypatch):
    setting("PAUSED", "FALSE"); got = []; monkeypatch.setattr(PUB, "yt_playlist", lambda vid, *a, **k: got.append(vid) or True)
    plant("LONG1", "VIDL1", T0, "long", "Kettle one", "a kettle"); monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [(next(r for r in core.store().rows("Specials") if r["id"] == "LONG1"), T0)])
    assert SEO.long_list(T0 + 9 * DAY) == "" and not got; seen(); assert SEO.long_list(T0 + H(71)) == "" and not got and SEO.long_list(T0 + H(73)) == "LONG1" and got == ["VIDL1"]


def test_no_packaging_change_before_the_gate_opens(setting):
    setting("ANTI_MYTH_ON", "FALSE"); e = {"episode_id": "E1", "slot_et": core.iso(T0)}
    assert PK.may_edit(e, T0 + 30 * DAY) == (False, "YouTube has shown none of our films yet"); seen()
    assert PK.may_edit(e, T0 + H(71))[0] is False and PK.may_edit(e, T0 + H(72)) == (True, "")


# every place that writes a title, words, a cover, a list or the channel's page: it asks the gate (itself or by the function named), or it belongs to the upload, or it is a tap of his own
WRITES = ("yt_set_title", "yt_set_description", "yt_thumbnail", "yt_playlist", "yt_finish", "yt_add_hashtags")
ASKED_BEFORE = {"clickrules._set_cover": "clickrules.after_posting", "daytwo._apply": "daytwo.read", "packaging._switch": "packaging.rotate_tick"}
UPLOAD = {"comicfilm._went", "comicfilm._finish", "comicfilm.owed_tick", "episode", "makingof", "setfilm", "release", "wholefilm"}      # its own first words, cover, captions and list: only what is empty is filled
HIS_TAP = {"packaging.apply_short_title"}


def _writers():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = {}
    for p in glob.glob(os.path.join(root, "whatifs", "**", "*.py"), recursive=True):
        name = os.path.relpath(p, os.path.join(root, "whatifs")).replace(os.sep, "/")[:-3]
        if name == "publish": continue
        src = open(p, encoding="utf-8").read()
        if not any(w in src for w in WRITES + ("brandingSettings",)): continue
        for f in ast.parse(src).body:
            for g in ([f] if isinstance(f, ast.FunctionDef) else f.body if isinstance(f, ast.ClassDef) else []):
                if not isinstance(g, ast.FunctionDef): continue
                text = ast.get_source_segment(src, g)
                calls = {n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "") for n in ast.walk(g) if isinstance(n, ast.Call)}
                if calls & set(WRITES) or "requests.put" in text and "brandingSettings" in text: out[f"{name}.{g.name}"] = text
    return out


def test_no_writer_goes_round_the_gate():
    """A new place that edits a public film of ours must ask handback.hands_off, or stand here by name with its reason."""
    got = _writers(); src = lambda k: ast.get_source_segment(t := open(f"whatifs/{k.rsplit('.', 1)[0]}.py", encoding="utf-8").read(), next(f for f in ast.parse(t).body if getattr(f, "name", "") == k.rsplit(".", 1)[1]))
    free = {k for k in got if k not in HIS_TAP and k not in UPLOAD and k.split(".")[0] not in UPLOAD}
    asks = {k for k in free if "hands_off(" in got[k] or "may_edit(" in got[k]}
    assert free - asks <= set(ASKED_BEFORE), sorted(free - asks - set(ASKED_BEFORE))
    assert all("hands_off(" in src(v) for v in ASKED_BEFORE.values())
