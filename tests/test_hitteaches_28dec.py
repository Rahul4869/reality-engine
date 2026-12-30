"""28 Dec 2026: the hit that proved a wish teaches the film that carries it. The hit film is watched once, whole and low,
by the viewer who also writes films, before the first writing step of the film that carries the wish; the answer is cleaned
(no word, name, number or address of theirs) and goes to that film's writer as one block. Made-up hits only."""
import json
import re

import pytest

from whatifs import core, comicwrite as CW, costguard as CG, outlier_lab as OLB
from whatifs.outlier_lab import BLOCK_LEAD, SYSTEM_LINE
from tests.test_comicwrite import IDEA, Writer

HIT = "hitTeach1aa"
TITLE = "A Film About Kettles"
CARD = {"want": "to be seen holding on", "against": "the wish is thin against",
        "climb": [{"at": 30, "what": "a moment that grips more", "stronger": "why"}],
        "returns": "early thing comes back", "peak": {"at": 200, "why": "the moment hits hardest"},
        "end": "the last ten seconds change it", "never": "nothing weaker films do here"}


@pytest.fixture(autouse=True)
def _the_flat_drawer(setting):
    setting("COMIC_DRAWER", "cutout")


def plant():
    core.store().append("Small_Watch", [{"id": "SW1", "ts": core.iso(core.now_utc()), "video_id": HIT,
                                          "title": TITLE, "length_s": 480}])


def idea(**kw):
    d = dict(IDEA)
    d["hit"] = HIT
    d.update(kw)
    return d


def fake_ask(calls):
    def ask(system, prompt, url, seconds=60, **kw):
        calls.append({"system": system, "prompt": prompt, "url": url, "seconds": seconds, **kw})
        return CARD
    return ask


def test_the_cell_is_declared_true():
    assert core.DEFAULTS["HIT_TEACHES_ON"][0] == "TRUE"


def test_the_study_is_a_line_of_the_cost_model():
    L = CG.lines("hit_teach", seconds=480)
    assert len(L) == 1 and L[0]["key"] == "hit_teach" and abs(L[0]["inr"] - 11.5) < 1e-6, L      # 180 s of the beginning and 120 s of the end


def test_study_hit_watches_the_hit_film_once_its_beginning_and_end_and_low(monkeypatch):
    plant()
    calls, needs = [], []

    def allowed(need, kind="extra", ref=None):
        needs.append(need)
        return True, "ok"

    monkeypatch.setattr("whatifs.governor.extras_allowed", allowed)
    monkeypatch.setattr("whatifs.models.ask_video", fake_ask(calls))
    res = OLB.study_hit(idea())
    assert len(calls) == 1, calls
    c = calls[0]
    assert c["system"] == SYSTEM_LINE
    assert c["prompt"].startswith("Why could a viewer not leave this film?")
    assert c["url"] == f"https://www.youtube.com/watch?v={HIT}"
    assert c["seconds"] == 180 and c["tail"] == (360, 480)
    assert c["low"] is True and c["max_tokens"] == 3000
    assert len(needs) == 1 and abs(needs[0] - 2.3 * 5) < 1e-6, needs
    assert res is not None and res.startswith(BLOCK_LEAD) and len(res) <= 900, res


def test_the_study_is_booked_under_its_own_role(monkeypatch):
    plant()
    import whatifs.models as MDL
    roles = []

    def ask(system, prompt, url, seconds=60, **kw):
        roles.append(getattr(MDL._CUR, "task", None))
        return CARD

    monkeypatch.setattr("whatifs.models.ask_video", ask)
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))
    assert OLB.study_hit(idea()) is not None
    assert roles == ["hit_teach"], roles


def test_the_study_is_not_asked_twice(monkeypatch):
    plant()
    calls = []
    monkeypatch.setattr("whatifs.models.ask_video", fake_ask(calls))
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))
    i = idea()
    first = OLB.study_hit(i)
    second = OLB.study_hit(i)
    assert len(calls) == 1, calls
    assert second == first


def test_no_study_without_hit_or_kept_film_or_cell(monkeypatch):
    plant()
    calls = []
    monkeypatch.setattr("whatifs.models.ask_video", fake_ask(calls))
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))
    monkeypatch.setitem(core.DEFAULTS, "HIT_TEACHES_ON", ("FALSE", core.DEFAULTS["HIT_TEACHES_ON"][1]))
    assert OLB.study_hit(idea()) is None                      # the cell is off
    monkeypatch.setitem(core.DEFAULTS, "HIT_TEACHES_ON", ("TRUE", core.DEFAULTS["HIT_TEACHES_ON"][1]))
    assert OLB.study_hit({"title": "x", "wish": "y"}) is None   # no hit
    i = idea()
    i["hit"] = "goneGone0000"
    assert OLB.study_hit(i) is None                            # the film is gone
    assert calls == []


def test_a_broken_answer_is_no_answer(monkeypatch):
    plant()
    bad = {"want": "only two", "against": "and that", "returns": "no more"}
    monkeypatch.setattr("whatifs.models.ask_video", lambda *a, **k: bad)
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))
    assert OLB.study_hit(idea()) is None
    assert not [r for r in core.store().rows("Outlier_Lab") if str(r.get("status")) == "hit_teach"]


def test_the_answer_is_cleaned_of_their_words_numbers_and_addresses(monkeypatch):
    plant()
    dirty = {"want": f"the film {TITLE} holds {HIT} at 12 seconds https://youtube.com/watch?v={HIT}",
             "against": "the wish is thin against", "returns": "early thing comes back",
             "end": "the last ten seconds change it", "never": "nothing weaker films do here",
             "climb": [{"at": 30, "what": f"the film {TITLE} at 12 seconds", "stronger": "why"}],
             "peak": {"at": 200, "why": "the moment hits hardest"}}
    monkeypatch.setattr("whatifs.models.ask_video", lambda *a, **k: dirty)
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))
    b = OLB.study_hit(idea())
    assert b is not None
    for bad in (HIT, TITLE, "http", "12", "30", "200"):
        assert bad not in b, (bad, b)
    assert re.search(r"\d", b) is None
    assert BLOCK_LEAD in b


def test_seconds_become_places_of_the_films_length():
    assert OLB._place(100, 480) == "early"
    assert OLB._place(160, 480) == "a third in"
    assert OLB._place(320, 480) == "two thirds in"
    assert OLB._place(470, 480) == "near the end"


def test_the_block_is_kept_with_the_films_plan(monkeypatch):
    plant()
    monkeypatch.setattr("whatifs.models.ask_video", fake_ask([]))
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))
    b = OLB.study_hit(idea())
    rows = [r for r in core.store().rows("Outlier_Lab") if str(r.get("status")) == "hit_teach"]
    assert len(rows) == 1 and b in json.loads(rows[0]["shape"])["block"]
    i = idea()
    assert OLB.study_hit(i) == b


def test_the_block_stands_in_the_spine_and_words_prompts_only(tmp_path, monkeypatch):
    plant()
    calls = []

    def ask(system, prompt, url, seconds=60, **kw):
        calls.append((system, prompt, url, seconds, kw))
        return CARD

    monkeypatch.setattr("whatifs.models.ask_video", ask)
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))

    class Cap(Writer):
        def __call__(self, role, prompt, **kw):
            if kw.get("step") in ("spine", "words", "shots"):
                self.seen = getattr(self, "seen", []) + [(kw["step"], prompt)]
            return super().__call__(role, prompt, **kw)

    i = idea()
    w = Cap()
    CW.run(i, "E1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert len(calls) == 1, calls
    block = i["hit_teaches"]
    assert block.startswith(BLOCK_LEAD) and len(block) <= 900
    seen = getattr(w, "seen", [])
    steps_seen = [s for s, _p in seen]
    assert "spine" in steps_seen and "words" in steps_seen, steps_seen
    for st, p in seen:
        if st in ("spine", "words"):
            assert ("\n\n" + block) in p, (st, p[:300])
        else:
            assert block not in p


def test_a_second_film_in_the_same_process_gets_no_lesson_of_the_first(tmp_path, monkeypatch):
    plant()
    monkeypatch.setattr("whatifs.models.ask_video", fake_ask([]))
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda need, kind="extra", ref=None: (True, "ok"))

    class Cap(Writer):
        def __call__(self, role, prompt, **kw):
            if kw.get("step") in ("spine", "words"):
                self.seen = getattr(self, "seen", []) + [prompt]
            return super().__call__(role, prompt, **kw)

    first, second = idea(), dict(IDEA)
    second.pop("hit", None)
    w1, w2 = Cap(), Cap()
    CW.run(first, "E1", ask=w1, spent=lambda ep: 0.0, work=str(tmp_path / "a"))
    CW.run(second, "E2", ask=w2, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert any(BLOCK_LEAD in p for p in w1.seen)
    assert w2.seen and not any(BLOCK_LEAD in p for p in w2.seen)


def test_a_short_hit_is_watched_whole_and_a_long_one_in_two_windows():
    assert OLB.windows(240) == (240, None) and OLB.look_s(240) == 240
    assert OLB.windows(1080) == (180, (960, 1080)) and OLB.look_s(1080) == 300


def test_two_windows_go_to_the_model_as_two_parts_of_the_one_address(monkeypatch):
    import whatifs.models as MDL
    sent = []
    monkeypatch.setattr(MDL, "FAKE", False)
    monkeypatch.setattr(MDL, "learn_paused", lambda: False)
    monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setattr(MDL, "_gemini", lambda *a, **k: sent.append(k["video"]) or "{}")
    MDL.ask_video("s", "p", "https://www.youtube.com/watch?v=abc", 180, low=True, tail=(960, 1080))
    assert sent == [("https://www.youtube.com/watch?v=abc", 180, "low", (960, 1080))]
    assert MDL._gem_in_most("", "", video=sent[0]) == 300 * 300


def test_no_hit_and_a_gone_film_are_said_once(monkeypatch):
    said = []
    monkeypatch.setattr(OLB, "log", lambda text, *a, **k: said.append(text))
    assert OLB.study_hit({"title": "x"}) is None
    assert OLB.study_hit({"hit": "goneGone000"}) is None
    assert said == ["hit teaches: no hit on this idea", "hit teaches: the hit film is gone"]
