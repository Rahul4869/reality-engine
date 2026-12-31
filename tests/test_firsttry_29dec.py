"""The long film's first try (29 Dec 2026): the paper says who is the hero, two people never share a voice, and one row a film says what was right at the first go and what came again. Fake mode, no keys."""
import datetime as dt
import importlib, json, os
import pytest

from whatifs import comicfilm as CF, core, dash as DS, digests as DGS, firsttry as FT
from whatifs import paintbuy as PB, setplan as SPL, storyshort as ST


def _now(): return core.parse_iso("2026-12-29T10:00:00Z")


def _paper(kind="hero", look="", people=None, painted=None):
    p = {"people": people or [{"name": "hero", "look": look}], "hero_kind": kind}
    if painted is not None: p["painted"] = painted
    return p


def test_paper_kind_sets_the_hero_voice_and_no_clue_is_he():
    assert CF.hero_voice(_paper("child")) == "CHILD"
    assert CF.hero_voice({"hero_kind": {"age": "old", "sex": "her"}}) == "OLDWOMAN"
    assert CF.hero_voice({"hero_kind": {"age": "old", "sex": "him"}}) == "OLDMAN"
    assert CF.hero_voice({"hero_kind": {"sex": "her"}}) == "SHE"
    assert CF.hero_voice({"hero_kind": {"sex": "him"}}) == "HE"
    assert CF.hero_voice({}) == "HE"


def test_the_look_says_it_when_the_paper_has_no_kind():
    """K30 4h: a look's words still tell the age; he or she comes only from the cast's own field "sex"."""
    assert CF.hero_voice({"people": [{"name": "hero", "look": "a small girl of nine"}]}) == "CHILD"
    assert CF.hero_voice({"people": [{"name": "hero", "sex": "she"}], "painted": {"sheets": [{"kind": "figure", "of": "hero", "look": "an old woman with grey hair"}]}}) == "OLDWOMAN"
    assert CF.hero_voice({"people": [{"name": "hero", "look": "a man of forty"}]}) == "HE"


def test_two_speakers_get_different_voices_and_hero_kind_beats_a_written_one():
    got = CF.cast_voices(["hero", "lady"], [{"name": "hero", "voice": "oldwoman"}, {"name": "lady", "voice": "oldwoman"}], {"hero_kind": {"sex": "her"}})
    assert got["hero"] == "SHE" and got["lady"] != got["hero"]
    assert CF.cast_voices(["hero"], [{"name": "hero", "voice": "MAN"}], {"hero_kind": {"sex": "her"}})["hero"] == "SHE"
    assert CF.cast_voices(["hero"], [{"name": "hero", "voice": "MAN"}])["hero"] == "MAN"


def test_a_named_heroine_gets_the_voice_of_a_woman():
    """K30 4h: by the cast's own field "sex", never by the word "woman" in her look."""
    people = [{"name": "Mira", "look": "a woman of thirty", "sex": "she"}]
    assert CF.cast_voices(["Mira"], people, {"people": people})["Mira"] == "SHE"


def test_the_hero_want_says_her_when_no_look_does():
    """K30 4h: the words of a want say nothing of who she is; the cast's own field "sex" does."""
    assert CF.hero_voice({"people": [{"name": "Mira", "want": "save her child"}]}) == "HE"
    assert CF.hero_voice({"people": [{"name": "Mira", "want": "save her child", "sex": "she"}]}) == "SHE"


def test_years_old_is_not_an_old_man():
    assert CF.hero_voice({"people": [{"name": "hero", "look": "a man of forty years old"}]}) == "HE"


def test_a_bought_film_keeps_its_voices(monkeypatch, tmp_path):
    import numpy as np, soundfile as sf
    from whatifs import setfilm as SF, storyvoice as SV
    lines = [{"who": "hero", "say": "One two."}, {"who": "hero", "say": "Three four."}]; seen = []
    def fake(st, ep, wd):
        os.makedirs(wd, exist_ok=True); seen.append({f["id"]: f["voice"] for f in st["figures"]})
        units = [{"line": i, "who": b["lines"][0]["who"], "start": 0.0, "end": 0.5, "words": [{"w": "x", "s": 0.0, "e": 0.4}]} for i, b in enumerate(st["beats"])]
        wav = os.path.join(wd, "voice.wav"); sf.write(wav, np.full(12000, 0.1, np.float32), 24000)
        return {"wav": wav, "timeline": {"units": units}, "seconds": 0.5}
    monkeypatch.setattr(CF, "pieces", lambda ls, *a: [[0], [1]])
    monkeypatch.setattr(SV, "speak", fake)
    for n in ("_sent", "_back_in", "_pays"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(SF, "_clock", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    p = {"id": "SCKEEP", "title": "t", "flags": {}}
    CF.speak(p, lines, str(tmp_path), [{"name": "hero"}], paper={})
    for n in ("voice1.json", "voice1.wav", "voice.json", "voice.wav"):
        (tmp_path / n).unlink(missing_ok=True)
    p.pop("hero_new", None); seen.clear()
    CF.speak(p, lines, str(tmp_path), [{"name": "hero"}], paper={"hero_kind": {"sex": "her"}})
    assert seen and seen[0]["hero"] == "HE"


def test_a_desk_film_keeps_its_voices_too(monkeypatch, tmp_path):
    from whatifs import governor as G, setfilm as SF
    calls = []
    def spy(lines, people=(), paper=None):
        calls.append(paper)
        return {str(l["who"]): "HE" for l in lines}
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    monkeypatch.setattr(CF, "asked", lambda: ("desk", 100.0))
    monkeypatch.setattr(CF, "speak", lambda *a, **k: {"seconds": 0.5})
    monkeypatch.setattr(CF, "_cast", spy)
    for n in ("_keep", "_sent", "_spent", "_had"): monkeypatch.setattr(CF, n, lambda *a, **k: 0.0)
    monkeypatch.setattr(SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(G, "film_holds", lambda *a, **k: True); monkeypatch.setattr(G, "film_over", lambda *a, **k: None)
    q = {"title": "t", "lines": [{"who": "hero", "say": "One."}, {"who": "hero", "say": "Two."}], "paper": {"people": [{"name": "hero"}], "hero_kind": {"sex": "her"}}}
    p = {"id": "SCOWN", "step": "speaking", "jobs": 0, "rounds": 0}
    CF._own_voices(q, p, _now())
    assert calls and calls[0] is None


def _made(fid, sids):
    for sid in sids:
        ST.store().append("Stories", [{"ts": "2026-12-29T09:00:00Z", "kind": "setmade", "id": f"{fid}|paint-{sid}", "json": json.dumps({"sheet": sid})}])


def _retry(fid, sid, inr=9.5):
    SPL._row("sheetagain", f"{fid}|{sid}", _now(), json=SPL._js({"inr": inr}))


def test_a_film_finished_with_two_second_goes_writes_one_row_of_nine_of_eleven_and_its_money():
    fid = "F1"; sids = ["a", "b", "c", "d", "e"]; _made(fid, sids); _retry(fid, "b"); _retry(fid, "d")
    p = {"id": fid, "begun": True, "sheet_ids": sids, "closed": "2026-12-29T10:00:00Z"}
    FT.record(p, _now(), ended=True); FT.record(p, _now(), ended=True)
    rows = [r for r in ST.rows("firsttry") if r["id"] == f"{fid}|firsttry"]
    assert len(rows) == 1
    d = json.loads(rows[0]["json"]); assert (d["right"], d["total"], d["again"], d["money_inr"]) == (9, 11, 2, 19.0)
    assert rows[0]["note"] == "Right at the first try: 9 of 11 steps. Made again: 2 picture sheets, Rs 19."
    assert FT.line(_now()) == rows[0]["note"]


def test_nothing_is_written_before_the_film_ends_and_a_new_day_reads_the_same_row():
    p = {"id": "F2", "begun": True, "sheet_ids": ["a"]}
    assert FT.record(p, _now()) is None and ST.rows("firsttry") == []
    FT.record(dict(p, closed="2026-12-29T10:00:00Z"), _now(), ended=True)
    mod = importlib.reload(FT)
    assert mod.line(_now() + dt.timedelta(days=2)) == "Right at the first try: 7 of 7 steps."


def test_a_second_sheet_is_written_and_counted_and_zero_money_is_not_shown(tmp_path):
    def buy(kind, text, ep, path, refs=(), **kw):
        with open(path, "wb") as f: f.write(b"x")
        return path
    got = PB.buy_sheet("SC6", {"id": "hero", "kind": "faces", "text": "a face"}, str(tmp_path / "w"), buy=buy, pays=lambda need: True, force=True)
    assert got
    row = next(r for r in ST.rows("sheetagain") if r["id"] == "SC6|hero")
    assert json.loads(row["json"])["inr"] == pytest.approx(PB.sheet_inr())
    d = FT.count({"id": "SC6", "begun": True, "sheet_ids": ["hero"], "closed": "2026-12-29T10:00:00Z"})
    assert d["again"] == 1 and d["reasons"]["picture"] == 1 and d["money_inr"] == pytest.approx(PB.sheet_inr())
    assert ", Rs" in FT.row_line(d)
    assert ", Rs" not in FT.row_line(dict(d, money_inr=0))


def test_a_paper_refused_at_the_script_is_not_counted_all_right():
    fid = "F3"
    SPL._row("comicfilm", fid, _now(), short_id="refused: its script: its script: the money stopped it", json=SPL._js({"id": fid, "begun": True, "step": "writing", "jobs": 1}))
    FT.record({"id": fid, "begun": True, "step": "writing", "jobs": 1, "closed": "2026-12-29T10:00:00Z"}, _now(), ended=True)
    d = json.loads(next(r for r in ST.rows("firsttry") if r["id"] == f"{fid}|firsttry")["json"])
    assert (d["right"], d["total"], d["again"]) == (0, 1, 0)
    assert FT.row_line(d) == "Right at the first try: 0 of 1 steps."


def test_a_paper_given_up_later_counts_only_the_steps_it_reached():
    fid = "F4"; _made(fid, ["a", "b"])
    SPL._row("comicfilm", fid, _now(), short_id="none: its check said no", json=SPL._js({"id": fid, "begun": True, "step": "check", "verdict": ["fail", {"why": "x"}], "jobs": 1}))
    d = FT.count({"id": fid, "begun": True, "step": "check", "verdict": ["fail", {"why": "x"}], "jobs": 1, "closed": "2026-12-29T10:00:00Z"})
    assert (d["right"], d["total"], d["again"]) == (6, 7, 0)
    fid2 = "F5"
    SPL._row("comicfilm", fid2, _now(), short_id="none: its voices are too long", json=SPL._js({"id": fid2, "begun": True, "step": "voice", "jobs": 1}))
    d = FT.count({"id": fid2, "begun": True, "step": "voice", "sheet_ids": ["a"], "jobs": 1, "closed": "2026-12-29T10:00:00Z"})
    assert (d["right"], d["total"]) == (1, 2)


def test_two_repeated_reasons_go_to_the_next_film_and_one_alone_does_not():
    SPL._row("firsttry", "solo|firsttry", _now(), note="", short_id="", json=SPL._js({"id": "solo", "right": 9, "total": 11, "again": 2, "reasons": {"picture": 2}, "money_inr": 19}))
    assert FT.lessons() == ""
    for n in range(2):
        d = {"id": f"L{n}", "right": 9, "total": 11, "again": 2, "reasons": {"picture": 2, "check": 1}, "money_inr": 19}
        SPL._row("firsttry", f"L{n}|firsttry", _now(), note=FT.row_line(d), short_id="", json=SPL._js(d))
    line = FT.lessons(); assert "6 picture sheets" in line and "2 checks" in line


def test_dashboard_and_weekly_letter_show_the_long_films_line(monkeypatch):
    d = {"id": "D1", "right": 9, "total": 11, "again": 2, "reasons": {"picture": 2}, "money_inr": 19}
    SPL._row("firsttry", "D1|firsttry", _now(), note=FT.row_line(d), short_id="", json=SPL._js(d))
    monkeypatch.setattr(FT, "now_utc", lambda: _now())
    assert FT.line(_now()) in DS._first_try()
    assert FT.line(_now()) in DGS.head("weekly", _now())


def test_the_switch_off_writes_nothing(monkeypatch):
    monkeypatch.setattr(core, "S", lambda key, cast=str: False if key == "FIRST_TRY_ON" else "8")
    importlib.reload(FT)
    try:
        p = {"id": "OFF", "begun": True, "closed": "2026-12-29T10:00:00Z"}
        assert FT.record(p, _now(), ended=True) is None and FT.rows() == []
    finally:
        importlib.reload(FT)
