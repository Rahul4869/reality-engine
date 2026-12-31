"""v12 B7 step 6 - the floor (DESIGN_B7 step 6): MISS B 188 - a stop after the viewing was filed removes that file; looks the log refuses are
tried twice and, if still lost, kept beside the film and filed FIRST at the next finish (no jury is paid twice for looks already paid).
MISS B 193 - the real critique is made BEFORE the floor is asked, and the floor is asked only for a film the two critique-fed checks do not hold."""
import inspect, json, os
from types import SimpleNamespace
from whatifs import core, contract as CON, episode as EP, publish as PUB
from whatifs.org import floor as FL
from tests.test_v12_floor import floor_on, media                    # noqa: F401 - the floor's own fixtures (its module media, its switch)

def _film(monkeypatch, media): monkeypatch.setattr(FL, "view", lambda src, base, s: media["film"])      # the new film is the offline film that passes

def _filed(monkeypatch):
    """Drive's files, counted: (name, id) of every upload; the ids removed."""
    up, gone = [], []; real = PUB.drive_upload
    def upload(path, name, *a, **k):
        r = real(path, name, *a, **k); up.append((name, r[0])); return r
    monkeypatch.setattr(PUB, "drive_upload", upload); monkeypatch.setattr(PUB, "drive_delete", lambda vid: gone.append(vid))
    return up, gone

def _refuse(monkeypatch, n):
    """The Sheet refuses the floor's log `n` times, then writes it; every other tab as before."""
    st = core.store(); real = st.append; seen = []
    def append(tab, *a, **k):
        if tab == FL.LOG:
            seen.append(1)
            if len(seen) <= n: raise RuntimeError("the Sheet refused the write")
        return real(tab, *a, **k)
    monkeypatch.setattr(st, "append", append); return seen

def _logged(ep): return [r for r in core.store().rows(FL.LOG) if str(r.get("episode_id") or "") == ep]

def _lost(tmp_path): return os.path.join(str(tmp_path), "floor", "lost.json")

def _view(up, ep): return [i for n, i in up if n == f"{ep}_view.mp4"]

# ------------------------------------------------------------------ MISS B 188: the floor cleans up and keeps its looks
def test_a_stop_after_the_viewing_was_filed_removes_it(floor_on, monkeypatch, media, tmp_path):
    _film(monkeypatch, media); up, gone = _filed(monkeypatch)
    monkeypatch.setattr(FL, "session", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the jury's call stopped")))
    r = FL.plain(FL.run(None, "EPB7F1", media["src"], str(tmp_path), (), ()))
    vid = _view(up, "EPB7F1")
    assert r["status"] == "void" and r["why"] == "the floor could not run: RuntimeError" and len(vid) == 1 and gone == vid

def test_looks_the_log_refused_once_are_filed_at_the_second_try(floor_on, monkeypatch, media, tmp_path):
    _film(monkeypatch, media); _filed(monkeypatch); seen = _refuse(monkeypatch, 1)
    r = FL.plain(FL.run(None, "EPB7F2", media["src"], str(tmp_path), (), ()))
    assert r["status"] == "pass" and len(seen) == 2 and len(_logged("EPB7F2")) == len(r["looks"]) > 0 and not os.path.exists(_lost(tmp_path))

def test_looks_the_log_lost_are_kept_and_filed_first_at_the_next_finish(floor_on, monkeypatch, media, tmp_path):
    from tests.paid_calls import watch
    _film(monkeypatch, media); up, gone = _filed(monkeypatch); seen = _refuse(monkeypatch, 2)
    r1 = FL.plain(FL.run(None, "EPB7F3", media["src"], str(tmp_path), (), ()))
    vid = _view(up, "EPB7F3")
    assert r1["status"] == "pass" and r1["notes"][-1].startswith("the floor's log refused these looks twice") and len(seen) == 2 and not _logged("EPB7F3")      # RULINGS_U2k 5: the paid verdict stands (was: void)
    with open(_lost(tmp_path), encoding="utf-8") as f: kept = json.load(f)
    assert kept and len(vid) == 1 and gone == [] and {k.get("view") for k in kept} == set(vid)             # the looks are kept beside the film; the viewing they name stays
    c = watch(monkeypatch)
    r2 = FL.plain(FL.run(None, "EPB7F3", media["src"], str(tmp_path), (), ()))                               # the next finish
    rows = _logged("EPB7F3")
    assert not [k for k in c if k.startswith("watch:")] and len(rows) == len(kept) and not os.path.exists(_lost(tmp_path))      # no look is paid twice
    assert r2["status"] == FL.again(rows)["status"] == "pass" and r2["view"] == vid[0] and r2["notes"] == ["answered from the log: a refusal stands, and so does a pass"]

# ------------------------------------------------------------------ MISS B 193: the floor is asked after the real critique
def _finish_floor(monkeypatch, tmp_path, score, failed=()):
    """`episode._finish`'s own two lines, read from its source: the critique (moved up, directly after the measured checks) and the floor's line (K6)."""
    src = [l.strip() for l in inspect.getsource(EP._finish).splitlines()]
    i = next(n for n, l in enumerate(src) if l.startswith('pre = CON.run("final"'))
    assert src[i + 1] == 'cctx["ledger_rows"] = pre["rows"]; cctx["critique"] = CON.critique(cctx, ep)' and src[i + 3].startswith('if FLOOR.on() and not pre["failed"]')
    asked = []
    monkeypatch.setattr(FL, "on", lambda: True)
    monkeypatch.setattr(FL, "run", lambda b, ep, master, out, refs, downs: (asked.append(ep), {"status": "pass"})[1])
    monkeypatch.setattr(CON, "critique", lambda ctx, ep: {k: score for k in CON.CRIT_KEYS})
    ns = {"CON": CON, "FLOOR": FL, "ORG": SimpleNamespace(work=lambda d, t, ep, fn, **k: fn(None)), "VER": SimpleNamespace(references=lambda ep: [], downs=lambda ep: []),
          "cctx": {}, "pre": {"failed": list(failed), "rows": []}, "ep": "EPB7F6", "master": "master.mp4", "out": str(tmp_path)}
    for n in (i + 1, i + 3): exec(src[n], ns)
    return asked, ns["cctx"]

def test_a_film_the_critique_holds_is_not_paid_a_jury(monkeypatch, tmp_path):
    asked, cctx = _finish_floor(monkeypatch, tmp_path, 1)
    assert asked == [] and "floor" not in cctx and set(cctx["critique"].values()) == {1}

def test_a_film_the_critique_passes_is_judged_by_the_floor_as_before(monkeypatch, tmp_path):
    asked, cctx = _finish_floor(monkeypatch, tmp_path, 10)
    assert asked == ["EPB7F6"] and cctx["floor"] == {"status": "pass"}
    asked, cctx = _finish_floor(monkeypatch, tmp_path, 10, failed=[("joke_density", "a gap")])          # a measured check failed: no jury, as before
    assert asked == [] and "floor" not in cctx

def test_only_judges_the_named_probes_and_writes_nothing():
    fid = next(f for f, _s, p, _w in CON.FEATURES if p is CON.p_critique)
    before = len(core.store().rows("Feature_Ledger"))
    r = CON.run("final", {"critique": {k: 1 for k in CON.CRIT_KEYS}}, "EPB7F7", write=False, only=(CON.p_critique,))
    assert [x["feature"] for x in r["rows"]] == [fid] and [f for f, _e in r["failed"]] == [fid] and len(core.store().rows("Feature_Ledger")) == before

def test_lost_looks_keep_their_verdict(floor_on, monkeypatch, media, tmp_path):
    """RULINGS_U2k 5 (CR-B7 2): the log refuses the looks twice - a paid fail STANDS (looks kept beside the film, the viewing kept, filed first at the
    next finish, which answers "fail" from the log with no jury paid); a void session stays void and its viewing is removed."""
    from tests.paid_calls import watch
    _film(monkeypatch, media); up, gone = _filed(monkeypatch); real = FL.again
    monkeypatch.setattr(FL, "again", lambda rows: dict(real(rows), status="fail")); seen = _refuse(monkeypatch, 2)
    r1 = FL.plain(FL.run(None, "EPB7F8", media["src"], str(tmp_path), (), ()))
    vid = _view(up, "EPB7F8")
    with open(_lost(tmp_path), encoding="utf-8") as f: kept = json.load(f)
    assert r1["status"] == "fail" and len(seen) == 2 and kept and len(vid) == 1 and gone == [] and not _logged("EPB7F8")
    c = watch(monkeypatch)
    r2 = FL.plain(FL.run(None, "EPB7F8", media["src"], str(tmp_path), (), ()))
    assert r2["status"] == "fail" and not [k for k in c if k.startswith("watch:")] and len(_logged("EPB7F8")) == len(kept)
    t2 = tmp_path / "void"; t2.mkdir()
    monkeypatch.setattr(FL, "again", lambda rows: dict(real(rows), status="void")); seen.clear()
    r3 = FL.plain(FL.run(None, "EPB7F9", media["src"], str(t2), (), ()))
    v3 = _view(up, "EPB7F9")
    assert r3["status"] == "void" and len(v3) == 1 and gone == v3
