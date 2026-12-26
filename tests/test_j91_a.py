"""JOB 91 A: a film of our own stage is measured again on the clock of its real voice. Made-up lines only, fake mode, no keys."""
import json, os
from whatifs import comicwrite as CW, core, stagerows as SR, stagewrite as ST
from tests import test_stagewrite as W


def _got(tmp_path):
    return W.run(tmp_path, W.Planted())

def _slow(lines, k=1.25):
    c = CW.estimate(lines)
    return {"words": [dict(w, t0=round(w["t0"] * k, 3), t1=round(w["t1"] * k, 3)) for w in c["words"]], "lines": c["lines"]}

def _measure(got, clock, rows=None):
    return ST.measure(rows or got["rows"], got["lines"], got["paper"], got["rooms"], clock)

def _doubles(rows): return [i for i in range(1, len(rows)) if rows[i - 1]["kind"] == rows[i]["kind"] == "insert"]


def test_a_voice_that_fits_leaves_the_rows_byte_for_byte(tmp_path):
    got = _got(tmp_path); was = json.dumps(got["rows"])
    assert json.dumps(_measure(got, CW.estimate(got["lines"]))) == was == json.dumps(got["rows"])


def test_a_voice_a_quarter_slower_is_cut_to_the_rules(tmp_path):
    got = _got(tmp_path); rows, lines = got["rows"], got["lines"]; clock = _slow(lines); d = CW.lengths(rows, lines, clock)
    assert max(d) > CW.LONGEST_S or sum(d) / len(d) > SR.MEAN_MOST      # the made-up voice does break the table
    new = _measure(got, clock); d = CW.lengths(new, lines, clock)
    assert max(d) <= CW.LONGEST_S + 1e-6 and sum(d) / len(d) <= SR.MEAN_MOST + 1e-6 and not _doubles(new)
    assert {(r["line"], r["word"]) for r in rows} <= {(r["line"], r["word"]) for r in new}
    assert ST.hard_faults(new, lines, CW.cast(lines, got["paper"]), got["rooms"], clock) == []
    assert sum(r["kind"] == "insert" for r in new) >= sum(r["kind"] == "insert" for r in rows) > 0


def test_two_inserts_in_a_row_become_one(tmp_path):
    got = _got(tmp_path); rows = got["rows"]; k = next(i for i, r in enumerate(rows) if r["kind"] == "insert" and i + 1 < len(rows) and rows[i + 1]["kind"] != "insert")
    n = rows[k + 1]; bad = rows[:k + 1] + [dict(rows[k], line=n["line"], word=n["word"])] + rows[k + 2:]
    assert _doubles(bad) and not _doubles(_measure(got, CW.estimate(got["lines"]), bad))


class Stop(Exception): pass

def test_the_film_keeps_the_rows_measured_on_its_voice(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, setfilm as SF, stagesound as SO
    got = _got(tmp_path); lines = got["lines"]; clock = _slow(lines); kept = {}
    script = {"drawer": "stage", "paper": got["paper"], "lines": lines, "rows": got["rows"], "rooms": got["rooms"], "chapters": got["chapters"]}
    wd = tmp_path / "film"; wd.mkdir(); (wd / "script.json").write_text(json.dumps(script), encoding="utf-8")
    def store(p, what, d, names, note=None): kept[what] = json.load(open(os.path.join(d, names[-1] if what == "voice" else names[0]), encoding="utf-8"))
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(CF, "speak", lambda *a, **k: {"seconds": clock["words"][-1]["t1"], "units": [], "clock": clock}); monkeypatch.setattr(SO, "held", lambda s, c: []); monkeypatch.setattr(CF, "SECONDS", (1.0, 9999.0))
    def stop(*a, **k): raise Stop
    monkeypatch.setattr(CF, "scenes", stop)
    try: CF.make({"id": "SC9"}, str(wd), core.now_utc(), have={"script": 1})
    except Stop: pass
    assert kept["script"]["rows"] == _measure(got, clock) != got["rows"]
