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
