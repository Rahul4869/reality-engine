"""JOB 65 parts 5 and 6 - two cards for the years nobody watches. A HIT LEADS ON: a Short past the line of a hit gets ONE card, once a film - its title, its
own Studio address, the film to choose as its related video and three steps in plain words; it closes itself after seven days or at his Done. ONE CARD A
WEEK: open Studio and look for a warning, a claim or a message - same weekday, one line, Done closes it; not answered, it closes itself when the next one
comes; never two at once, never while the pipeline is paused. Fake mode, no keys."""
import inspect
from tests.test_b_years_24dec import DAY, H, T0, _at, _short
from whatifs import core, notify as NT, plain as PL, unwatched as UNW


def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def _open(kind): return [r for r in _rows(kind) if r.get("status") in ("OPEN", "QUEUED")]


# ------------------------------------------------------------------ part 5
def test_a_hit_gets_one_card_once_with_three_plain_steps_and_it_closes_itself(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("HIT_VIEWS", "20000"); setting("JUDGE_FROM", "2027-01-10T00:00:00Z")
    _short("SH1", "AAAAAAAAAAA", "The hit", 25000); _short("SH2", "BBBBBBBBBBB", "The second film", 3000)
    with _at(T0): UNW.hit_cards()
    c, = _rows("hit_lead"); t = c["text"]
    assert "'The hit'" in t and "https://studio.youtube.com/video/AAAAAAAAAAA/edit" in t and "'The second film' (https://youtu.be/BBBBBBBBBBB)" in t
    assert "1. " in t and "2. " in t and "3. " in t and "4. " not in t and t.isascii()       # three steps in plain words
    assert NT.asks_him(c) and "hit_lead" in NT.KINDS and "hit_lead" in PL.TABLE and NT.REASONS.get("hit_lead") == NT.ONLY_HE
    with _at(T0 + 6 * DAY): NT.expire_defaults(); UNW.hit_cards()
    assert len(_open("hit_lead")) == 1
    with _at(T0 + 7 * DAY + H): NT.expire_defaults(); UNW.hit_cards()
    assert not _open("hit_lead") and len(_rows("hit_lead")) == 1, "it closed itself after seven days, and no second card came for the same film"
    _short("SH3", "CCCCCCCCCCC", "Another hit", 30000)
    with _at(T0 + 8 * DAY): UNW.hit_cards()
    d, = _open("hit_lead"); assert "'Another hit'" in d["text"]
    with _at(T0 + 8 * DAY + H): NT.answer(d["id"], "LINKED"); UNW.hit_cards()
    assert not _open("hit_lead") and len(_rows("hit_lead")) == 2, "his Done closes it; never a second card"


# ------------------------------------------------------------------ part 6
def test_one_studio_card_a_week_same_weekday_one_line_never_two_never_paused(setting, monkeypatch):
    from whatifs import silence as SIL
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "FALSE")
    monkeypatch.setattr(SIL, "last_public", lambda now=None: None)
    with _at(T0): UNW.studio_week()
    assert not _rows("studio_week"), "no film is public: nothing to look for"
    setting("STUDIO_LOOK_MONTH", T0.strftime("%Y-%m"))      # 1 Jan 2027: the month's first look has the longer words (tests/test_gone_1jan.py)
    monkeypatch.setattr(SIL, "last_public", lambda now=None: T0 - DAY)
    for h in (0, 1, 30):
        with _at(T0 + h * H): UNW.studio_week()
    c, = _rows("studio_week"); t = c["text"]
    assert "\n" not in t and "https://studio.youtube.com" in t and "warning" in t and "claim" in t and "message" in t and len(t) <= 220, t      # one line
    assert NT.asks_him(c) and "studio_week" in NT.KINDS and "studio_week" in PL.TABLE
    assert c["default_action"] and core.parse_iso(c["expires_at"]) - core.parse_iso(c["created"]) == 7 * DAY and not _rows("card_rule"), "it says itself when it ends: no error, no fallback of three days"
    for d in range(1, 7):
        with _at(T0 + d * DAY): UNW.studio_week()
    assert len(_rows("studio_week")) == 1, "one a week"
    with _at(T0 + 7 * DAY + 2 * H): UNW.studio_week()                                # not answered: the next one comes on the same weekday ...
    assert len(_rows("studio_week")) == 2 and len(_open("studio_week")) == 1, "... and the old one closed itself: never two at once"
    new, = _open("studio_week"); assert core.parse_iso(new["created"]).weekday() == T0.weekday()
    with _at(T0 + 8 * DAY): NT.answer(new["id"], "DONE")
    assert not _open("studio_week")
    with _at(T0 + 10 * DAY): UNW.studio_week()
    assert len(_rows("studio_week")) == 2, "Done closed it; the next waits for its weekday"
    setting("PAUSED", "TRUE")
    with _at(T0 + 14 * DAY + H): UNW.studio_week()
    assert len(_rows("studio_week")) == 2, "never while the pipeline is paused"
    setting("PAUSED", "FALSE")
    with _at(T0 + 15 * DAY): UNW.studio_week()
    assert len(_rows("studio_week")) == 2, "a missed weekday is not made up on another day"
    with _at(T0 + 21 * DAY + H): UNW.studio_week()
    assert len(_rows("studio_week")) == 3 and len(_open("studio_week")) == 1
    assert "studio_week)" in inspect.getsource(UNW.credit_end)                     # the tick asks it (in a pause too, where it sends nothing)
