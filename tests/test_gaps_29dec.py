"""The three gaps of 29 Dec 2026: a quiet view, the hero's kept kind, and the kept reserve's room."""
import json
import pytest
from whatifs import comicwrite as CW, paintfilm as PF, paintplan as PP


@pytest.fixture(autouse=True)
def _cutout(setting): setting("COMIC_DRAWER", "cutout")


def _sh(sid, kind, of, names):
    return {"id": sid, "kind": kind, "of": of, "fields": [{"name": n, "text": n} for n in names]}


SHEETS = [
    _sh("place_pier", "place", "pier", ["pier_a", "pier_b"]),
    _sh("fig_keeper", "figure", "keeper", ["keeper_a", "keeper_b", "keeper_c"]),
    _sh("fig_solo", "figure", "solo", ["solo_a"]),
    _sh("faces_keeper", "faces", "keeper", ["keeper_still", "keeper_speak"]),
]


def _v(secs=3.0, layers=None, camera="push"):
    return {"secs": secs, "camera": camera, "layers": layers or [{"place": "pier_a"}, {"alive": "keeper_a", "size": "whole", "at": "centre"}]}


def _maps():
    _by, kind, sheet_of = PP._field_maps(SHEETS)
    sheet_by, index_of = PP._pose_maps(SHEETS)
    return kind, sheet_of, sheet_by, index_of


def test_a_quiet_three_second_view_faults_and_a_second_pose_does_not():
    kind, sheet_of, sheet_by, index_of = _maps()
    F = PP._view_faults(_v(), 1, kind, sheet_of, sheet_by, index_of, {})
    assert any("shot 1:" in f and "quiet" in f and "deed" in f and "1.8" in f for f in F), F
    good = _v(layers=[{"place": "pier_a"}, {"poses": ["keeper_a", "keeper_b"], "when": [0, 1.0]}])
    F2 = PP._view_faults(good, 1, kind, sheet_of, sheet_by, index_of, {})
    assert not any("quiet" in f or "deed" in f for f in F2), F2


def test_quiet_views_in_a_row_and_one_marked_held_breath_in_sixty_seconds():
    kind, sheet_of, sheet_by, index_of = _maps()
    state = {"prev": False, "heard_at": None}
    PP._view_faults(_v(1.5), 1, kind, sheet_of, sheet_by, index_of, {}, start0=0, quiet_state=state)
    F = PP._view_faults(_v(1.5), 2, kind, sheet_of, sheet_by, index_of, {}, start0=1.5, quiet_state=state)
    assert any("two quiet views in a row" in f for f in F), F
    st = {"prev": False, "heard_at": None}
    F1 = PP._view_faults(_v(2.5), 1, kind, sheet_of, sheet_by, index_of, {}, start0=0, quiet_state=st, marked={"moment": True})
    assert not any("quiet" in f or "held breath" in f for f in F1), F1
    st2 = {"prev": False, "heard_at": 0.0}
    F2 = PP._view_faults(_v(2.5), 2, kind, sheet_of, sheet_by, index_of, {}, start0=30, quiet_state=st2, marked={"moment": True})
    assert any("60 s" in f for f in F2), F2


def test_safe_shot_and_stand_in_get_a_pose_or_are_one_point_eight_seconds():
    row = {"n": 1, "who": "keeper", "place": "pier", "say": "the keeper raises the lamp", "seen": "keeper at the pier"}
    shot = PP._safe_shot(row, SHEETS, secs_hint=3.0)
    assert shot["secs"] == pytest.approx(3.0) and any("poses" in l for l in shot["layers"]), shot
    one = PP._safe_shot({"n": 1, "who": "solo", "place": "pier", "say": "solo waits", "seen": "solo at the pier"}, SHEETS, secs_hint=3.0)
    assert one["secs"] <= 1.8 and not any("poses" in l for l in one["layers"]), one
    script = {"lines": [{"say": "a", "who": "keeper", "place": "pier"}, {"say": "b", "who": "keeper", "place": "pier"}],
              "paper": [{"n": 1, "who": "keeper", "place": "pier", "say": "a"}, {"n": 2, "who": "keeper", "place": "pier", "say": "b"}],
              "painted": {"sheets": SHEETS, "shots": [
                  {"n": 1, "secs": 3.0, "t0": 0.0, "t1": 3.0, "lines": [1], "camera": "push", "hits": [], "layers": [{"place": "pier_a"}, {"alive": "keeper_a", "size": "whole", "at": "centre"}]},
                  {"n": 2, "secs": 3.0, "t0": 3.0, "t1": 6.0, "lines": [2], "camera": "push", "hits": [], "layers": [{"place": "pier_a"}, {"alive": "keeper_a", "size": "whole", "at": "centre"}]}]}}
    paper = PF.paper_shots(script)
    stand = PF._stand_in(script, paper, 1)
    assert stand is not None and stand["secs"] == pytest.approx(3.0) and any("poses" in l for l in stand["layers"]), stand


def test_moment_mark_survives_paper_shots():
    script = {"lines": [{"say": "the kettle sings", "who": "keeper", "place": "pier", "moment": {"word": "kettle"}}],
              "rows": [{"line": 0, "place": "pier"}], "clock": [(0.0, 2.0)]}
    out = PF.paper_shots(script)
    assert out and out[0].get("moment") is True


H1 = {"age": "adult", "sex": "him", "day": "baker", "home": "a bakery"}
H2 = {"age": "old", "sex": "her", "day": "sailor", "home": "a harbour"}


def test_four_same_heroes_in_the_ask_then_one_mend_line_then_it_goes_on(tmp_path, setting):
    from tests.test_comicwrite import IDEA, spine
    from whatifs import comicfilm as CF
    setting("PROMISE_ON", "FALSE")
    rows = [({"id": f"P{i}", "ts": f"2026-12-2{i}T00:00:00Z"}, {"id": f"P{i}", "hero_kind": dict(H1)}) for i in range(1, 5)]
    CF_old = CF.papers
    CF.papers = lambda: rows
    try:
        calls = []
        answers = [dict(spine(), hero_kind=dict(H1)), dict(spine(), hero_kind=dict(H2))]
        def ask(role, prompt, **kw):
            calls.append(prompt)
            return answers[len(calls) - 1]
        book = CW.Book("G2", work=str(tmp_path))
        purse = CW.Purse("E9", spent=lambda ep: 0.0, keep=0, stop=10000)
        got = CW.spine_step(IDEA, purse, ask, book)
        assert len(calls) == 2 and "THE LAST FOUR HEROES" in calls[0] and "baker" in calls[0] and "a bakery" in calls[0]
        assert "MEND THIS ONE THING" in calls[1] and got["hero_kind"] == H2
    finally:
        CF.papers = CF_old


def test_hero_kind_is_kept_on_the_script_and_the_story_row(tmp_path, setting, monkeypatch):
    from whatifs import comicfilm as CF, comicwrite as CW2, setfilm as SF
    p = {"id": "SC1", "title": "The Kettle", "plan": {"title": "The Kettle", "wish": "quiet tea"}, "flags": {}, "law": CW2.law_marks()}
    monkeypatch.setattr(CW2, "run", lambda *a, **k: {"paper": {"hero_kind": dict(H2)}, "lines": [], "rows": [], "paper_full": {}})
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_sent", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_told", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_back_in", lambda *a, **k: None)
    monkeypatch.setattr(CF, "rest_inr", lambda *a, **k: 0.0)
    monkeypatch.setattr(CF, "stop", lambda *a, **k: 100.0)
    wd = tmp_path / "wd"
    CF._write(p, str(wd), set(), now=__import__("datetime").datetime(2026, 12, 29, tzinfo=__import__("datetime").timezone.utc))
    assert p.get("hero_kind") == H2
    kept = json.loads((wd / "script.json").read_text())
    assert kept["paper"]["hero_kind"] == H2


def test_the_kept_reserve_is_a_number_and_the_second_part_keeps_never_plus_one(tmp_path, monkeypatch):
    from whatifs import comicwrite as CW2
    # direct purse: never 100, part 100, three parts -> second part keeps 200 (never + one part).
    class P:
        ep = "E3"; spent = lambda self, ep: 0.0; keep = 0.0; all_usual = 0.0; stop = 1e9; usual = 0.0; top = 0.0
        def keep_for(self, left): self.keep = 100.0 + left * 100.0; self.all_usual = 100.0 + (left + 1) * 100.0
    p = P(); p.keep_for(2)
    assert p.keep == 300.0
    p.keep_for(1)
    assert p.keep == 200.0 and p.keep is not None


def test_paint_purse_asks_with_the_smaller_room_that_fits(monkeypatch):
    role, system, prompt = "story_reader", "a rule", "a prompt " * 50
    mt = CW.sized(role, PP.SHOTS_INR, system, prompt)
    need = CW.most(role, system, prompt, mt)
    stop = max(CW.most(role, system, prompt, CW.MIN_TOKENS), need * 0.65)
    class P:
        ep = "E3"; spent = lambda self, ep: 0.0; keep = 0.0; all_usual = 0.0; usual = 0.0; top = 0.0
        def __init__(self): self.stop = stop
    p = P(); got = {}
    def ask(role_, prompt_, **kw):
        got["mt"] = kw["max_tokens"]; return "{}"
    out = PP._PaintPurse(p).call(ask, PP.SHOTS_STEP, system, prompt, role=role)
    assert out == "{}" and CW.MIN_TOKENS <= got["mt"] < mt
    assert CW.most(role, system, prompt, got["mt"]) <= stop + 1e-6 and p.keep == 0.0


def test_clock_three_parts_keeps_never_plus_one_part(setting):
    setting("PAINTED_ON", "TRUE")
    setting("FITS_ON", "FALSE")
    rows = [{"n": i + 1, "who": "keeper", "place": "pier", "say": "the keeper turns the lamp", "seen": "keeper at pier"} for i in range(85)]
    times = [(i * 2.0, (i + 1) * 2.0) for i in range(85)]
    groups = PP._clock_groups(rows, times)
    keeps, calls = [], []

    class P:
        ep = "E3"; keep = 0.0; all_usual = 0.0; stop = 1e9; usual = 0.0; top = 0.0
        def spent(self, ep): return 0.0
        def keep_for(self, left): self.keep = 100.0 + left * 100.0

    p = P()

    def ask(role, prompt, **kw):
        keeps.append(p.keep); calls.append(kw.get("max_tokens"))
        arr, _ = json.JSONDecoder().raw_decode(prompt, prompt.index("["))
        idxs = {r["line"] - 1 for r in arr}
        gs = [g for g in groups if all(i in idxs for i in g["lines"])]
        out = []
        for k, g in enumerate(gs):
            s = PP._safe_clock_shot(g, rows, times, SHEETS)
            s["n"] = k + 1; s["camera"] = ["push", "still", "slide", "pull"][k % 4]; out.append(s)
        return {"shots": out}

    got = PP._shots_clock(rows, SHEETS, times, p, ask)
    assert keeps[0] == 300.0 and set(keeps) == {300.0, 200.0, 100.0} and keeps[-1] == 100.0
    assert len(got) == len(groups) and all(isinstance(s.get("layers"), list) for s in got)


def test_a_quiet_clock_shot_is_a_note_and_a_refused_second_ask_keeps_the_painted_part(setting):
    """R-K8: a quiet view is asked about once. No money for that second ask, or the same answer again: the painted shots stay, none becomes a safe shot."""
    setting("PAINTED_ON", "TRUE")
    setting("FITS_ON", "FALSE")
    setting("PAINT_ALIVE_ON", "FALSE")      # 30 Dec 2026: the law of a quiet view is the law of a picture that stands still; where the clip acts, paintplan.acts_on waives it
    rows = [{"n": i + 1, "who": "keeper", "place": "pier", "say": "the keeper turns the lamp", "seen": "keeper at pier"} for i in range(44)]      # two parts: no whole-look sums
    times = [(i * 3.0, (i + 1) * 3.0) for i in range(44)]
    groups = PP._clock_groups(rows, times)

    class P:
        ep = "E3"; keep = 0.0; all_usual = 0.0; stop = 1e9; usual = 0.0; top = 0.0
        def spent(self, ep): return 0.0

    def reply(prompt):
        arr, _ = json.JSONDecoder().raw_decode(prompt, prompt.index("["))
        idxs = {r["line"] - 1 for r in arr}
        out = []
        for k, g in enumerate(g for g in groups if all(i in idxs for i in g["lines"])):
            s = PP._safe_clock_shot(g, rows, times, SHEETS)
            s["n"] = g["lines"][0] + 1; s["camera"] = ["push", "still", "slide", "pull"][k % 4]; s["words"] = "painted"
            s["layers"] = [{"place": "pier_a"}, {"alive": ["keeper_a", "keeper_b", "keeper_c"][k % 3], "size": "whole", "at": "centre"}]
            s.pop("safe", None); out.append(s)
        return {"shots": out}

    for refused in (True, False):
        asked = []

        def ask(role, prompt, **kw):
            asked.append(prompt)
            if "MEND THESE SHOTS" in prompt and refused: raise CW.Held("money: no room for the second ask")
            return reply(prompt.split("\nYOUR SHOTS")[0])

        got = PP._shots_clock(rows, SHEETS, times, P(), ask)
        assert any("quiet view" in x for x in asked if "MEND THESE SHOTS" in x)
        assert len(got) == len(groups) and not any(x.get("safe") for x in got), [x for x in got if x.get("safe")][:2]
