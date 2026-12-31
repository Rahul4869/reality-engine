"""JOB 25 PART D, a second reading of T6 (b126fa1) and T8 (b68e7d1). Runs against branch mends-18dec (8054dba).
T6 keeps a repair road's script when that road's new voice fails its first try, and the Short is voiced first at the next run. The next run is a
new job (a new process): the per-job sets that bound the repairs (_EAR_HEARD, _OPEN_RETRIED, _GATE_MENDED) start empty there, so these tests empty
them between the two runs, as the next job would. No keys, no network: fake mode, the harness of tests/test_qc_mend_15dec.py."""
import datetime as dt, json
from whatifs import core
from tests.test_qc_mend_15dec import _a, _short, _specials, _ep, T0

MISS = {"status": "fail", "why": "it understood the topic only at 9 s (by 5 s)", "line": "x",
        "answer": {"about": "Something about the sky.", "understood_at_s": 9, "watch": 4, "watch_why": "I lost the thread",
                   "voice": {"clear": "yes", "person": "yes", "same_tone": "yes", "why": "flat"}}}      # tests/test_m5_voice_roads.py's planted miss


FIRST = set()          # not empty = the first of the two runs


def _first_run_road_voice_fails(monkeypatch):
    """As voice.narrate does: a failed voice of a Short raises NewVoiceOnce; here every repair road's voice (its own folder) fails on
    the first run, and every voice works on the next run."""
    from whatifs import shorts2 as SH, voice as VO
    inner = SH.voice; FIRST.add(1)
    def voice(sc, ep, wd, sub="voice"):
        if sub != "voice" and FIRST: raise VO.NewVoiceOnce("the Shorts' voice could not speak: fal result 503: busy (fake)")
        return inner(sc, ep, wd, sub)
    monkeypatch.setattr(SH, "voice", voice)


def _next_job(monkeypatch):
    from whatifs import shorts2 as SH
    FIRST.clear()
    for name in ("_EAR_HEARD", "_OPEN_RETRIED", "_GATE_MENDED", "_MADE_AGAIN"): monkeypatch.setattr(SH, name, set())


def test_a_short_whose_ear_rewrite_lost_its_voice_is_heard_and_rewritten_a_second_time(monkeypatch):
    """The owner pays for a second stranger's hearing and a second ear rewrite of the same Short, though a Short gets one hearing and one rewrite."""
    from whatifs import shorts2 as SH, stranger as STRG
    monkeypatch.setattr(SH, "_EAR_HEARD", set())
    spy = _short(monkeypatch, _a(mark="first"), fixes=[_a(mark="first"), _a(mark="ear")])
    heard = []; monkeypatch.setattr(STRG, "hear", lambda wav, premise, title, e: (heard.append(e), dict(MISS, heard=wav))[1])
    _first_run_road_voice_fails(monkeypatch); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r.get("skipped") == "voice" and str(_specials(ep)[0]["status"]).startswith(SH.VOICE_WAITING), r      # T6: kept with the ear's rewrite
    _next_job(monkeypatch)
    SH.run(force=True, now=T0 + dt.timedelta(hours=3))                                                           # the next run voices it first
    ear_rewrites = [k for k, m, e in spy["asks"] if e == ep and m == SH.EAR_REWRITE and k == "short_fix"]
    assert len(heard) == 1 and len(ear_rewrites) == 1, f"hearings {len(heard)}, paid ear rewrites {len(ear_rewrites)} for one Short (at most one of each)"


def test_a_short_whose_ear_rewrite_lost_its_voice_is_lost_when_the_gate_holds_the_rewrite(monkeypatch):
    """A Short whose first version passed every check is held and never made, because its ear rewrite's voice failed once and the gate later held that rewrite."""
    from whatifs import shorts2 as SH, stranger as STRG
    monkeypatch.setattr(SH, "_EAR_HEARD", set())
    held_rewrite = _a(1, mark="ear")                                                                             # its scene 1 does not show the subject: short_story holds it
    spy = _short(monkeypatch, _a(mark="first"), fixes=[_a(mark="first"), held_rewrite], mends=[_a(1, mark="mend")])
    monkeypatch.setattr(STRG, "hear", lambda wav, premise, title, e: dict(MISS, heard=wav))
    _first_run_road_voice_fails(monkeypatch); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert spy["gates"][:1] == [("short", [])], (spy["gates"], r)                                              # the first version passed the whole short gate
    # T10 (job 26): the rewrite is checked free BEFORE its voice - short_story holds it there, its voice is never bought (nor lost), and the ear's own
    # rule ("a rewrite the gate holds = the passing first version is kept and made") makes the first version in the same run: its pictures are next
    row = _specials(ep)[0]; r2 = r
    assert not str(row["status"]).startswith(SH.VOICE_WAITING) and "mark" not in (json.loads(row.get("draft") or "{}").get("sc") or {}), row
    assert spy["paid"] == ["still"], f"no picture paid; the Short ended {row['status']!r} ({r2})"
