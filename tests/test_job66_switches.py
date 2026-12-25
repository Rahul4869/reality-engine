"""JOB 66 (24 Dec 2026): what the pipeline does when a model it uses is ended by its maker. One section a part; offline, stand-ins only."""
import datetime as dt, json, os, re
import pytest, time_machine
from whatifs import core, drift as DR

D = dt.timedelta(days=1)
def _utc(*a): return dt.datetime(*a, tzinfo=dt.timezone.utc)
def _at(t): return time_machine.travel(t, tick=False)
def plain(text): assert text.isascii() and not re.search(r"\b[A-Z]+_[A-Z_]+\b|\w+\.py|None|TRUE|FALSE", text), text


# ------------------------------------------------------------------ part 1: the end of a judge's model is known before it comes
# Google's page of ending models in the form it has today (read 25 Dec 2026 at drift.ENDS_PAGE): a table per family, the columns Model, Release date,
# Shutdown date, Recommended replacement; a row a model; days as "Month D, YYYY" or "Month YYYY". The ids are stand-ins (no model name is typed in code).
PAGE = """<html><body><nav>Docs</nav><h1>Gemini deprecations</h1>
<p>The shutdown dates listed in the table indicate the earliest possible dates on which a model might be retired.</p>
<h2>Pro models</h2><table><thead><tr><th>Model</th><th>Release date</th><th>Shutdown date</th><th>Recommended replacement</th></tr></thead><tbody>
<tr><td><code>judgepro-b</code></td><td>June 17, 2026</td><td>No shutdown date announced</td><td></td></tr>
<tr><td><code>judgepro-a</code></td><td>June 17, 2025</td><td>February 3, 2027</td><td><code>judgepro-b</code></td></tr>
<tr><td>Preview models</td><td></td><td></td><td></td></tr>
<tr><td><code>judgepro-a-preview</code></td><td>March 3, 2025</td><td>December 2, 2025</td><td><code>judgepro-a</code></td></tr>
</tbody></table>
<h2>Flash models</h2><table><thead><tr><th>Model</th><th>Release date</th><th>Shutdown date</th><th>Recommended replacement</th></tr></thead><tbody>
<tr><td><code>judgeflash-b</code></td><td>August 13, 2026</td><td>N/A</td><td><code>judgeflash-c</code></td></tr>
<tr><td><code>judgeflash-old</code></td><td>February 5, 2025</td><td>June 1, 2026</td><td><code>judgeflash-a</code></td></tr>
<tr><td><code>judgeflash-x</code></td><td></td><td>March 2027</td><td><code>judgeflash-b</code></td></tr>
</tbody></table></body></html>"""

def _page(): return DR._lines(PAGE)
def _ends(): return {r["item"]: r["expires"] for r in core.store().rows("Expiry_Calendar")}

def test_66_1_the_page_gives_the_right_day_for_the_right_model_and_nothing_for_a_replacement_or_another_row():
    t = _page()
    assert DR.ends_of(t, "judgepro-a") == "2027-02-03", "the shutdown cell of its own row"
    assert DR.ends_of(t, "models/judgepro-a") == "2027-02-03"
    assert DR.ends_of(t, "judgepro-b") == "", "no shutdown announced; it is the replacement of another row, never that row's end"
    assert DR.ends_of(t, "judgeflash-a") == "", "named only as the one to go to"
    assert DR.ends_of(t, "judgeflash-b") == "", "N/A is no end"
    assert DR.ends_of(t, "judgeflash-x") == "2027-03-01", "a month alone: its first day, the earliest"
    assert DR.ends_of(t, "judgepro") == "" and DR.ends_of(t, "judgepro-a-preview") == "2025-12-02", "a whole id, never a part of one"
    assert DR.ends_of("<h1>Models</h1><p>judgepro-a ends on February 3, 2027</p>", "judgepro-a") is None, "another form: unknown, not 'no end'"

def test_66_1_once_a_week_the_day_stands_in_the_calendar_for_the_judge_on_that_model(setting, monkeypatch):
    core.store().append("Models", [{"role": "gem_pro", "model": "judgepro-a"}, {"role": "gem_flash", "model": "judgeflash-a"}, {"role": "opus", "model": "writer-a"}])
    asked = []
    def fetch(url): asked.append(url); return _page()
    monkeypatch.setattr(DR, "_fetch_page", fetch)
    with _at(_utc(2026, 12, 28, 6)):
        DR._expiry(DR.judge_ends(DR._current()), DR._current())
        assert asked == [DR.ENDS_PAGE] and _ends() == {"Text model gem_pro (judgepro-a) is retired by its maker": "2027-02-03"}, "the flash judge's model is only a replacement on the page"
    with _at(_utc(2026, 12, 31, 6)): assert DR.judge_ends(DR._current()) == {} and len(asked) == 1, "the second reading in the same week asks nobody"
    with _at(_utc(2027, 1, 4, 6)): DR.judge_ends(DR._current()); assert len(asked) == 2, "the next week it is read again"

def test_66_1_a_page_not_read_or_of_another_form_changes_nothing_and_is_one_log_line(setting, monkeypatch):
    core.store().append("Models", [{"role": "gem_pro", "model": "judgepro-a"}, {"role": "gem_flash", "model": "judgeflash-a"}])
    core.store().append("Expiry_Calendar", [{"item": "Text model gem_pro (judgepro-a) is retired by its maker", "expires": "2027-02-03", "renew": "x", "reminded": ""}])
    lines = []; monkeypatch.setattr(DR, "log", lambda msg, *a, **k: lines.append(msg))
    def down(url): raise OSError("no connection")
    with _at(_utc(2026, 12, 28, 6)):
        assert DR.judge_ends(DR._current(), fetch=down) == {} and len(lines) == 1 and "not read" in lines[0]
        assert DR.judge_ends(DR._current(), fetch=lambda u: "<h1>Models</h1><p>judgepro-a ends on May 1, 2027</p>") == {} and len(lines) == 2 and "form" in lines[1]
        assert DR.judge_ends(DR._current(), fetch=lambda u: _page()) == {}, "the week's reading is spent on the page of another form"
    assert _ends() == {"Text model gem_pro (judgepro-a) is retired by its maker": "2027-02-03"}, "never taken as 'no end'"

def test_66_1_discover_reads_the_page_beside_claude_s_list(setting, monkeypatch):
    setting("DRIFT_ON", "TRUE"); core.store().append("Models", [{"role": "gem_pro", "model": "judgepro-a"}])
    monkeypatch.setattr(DR, "_fetch_page", lambda url: _page())
    def get(url): return {"data": [], "models": []}
    with _at(_utc(2026, 12, 28, 6)): DR.discover(get=get)
    assert _ends() == {"Text model gem_pro (judgepro-a) is retired by its maker": "2027-02-03"}


# ------------------------------------------------------------------ part 2: the successor of a judge is proven while the old one still answers
DAY0 = _utc(2027, 2, 1, 6)                       # the end is announced for day 40
def day(n, hour=6): return DAY0 + n * D + dt.timedelta(hours=hour - 6)
END = (DAY0 + 40 * D).date()

def _listing(*ids):
    """Google's model list as drift.list_gemini reads it (one page)."""
    return lambda url: {"models": [{"name": f"models/{i}", "baseModelId": i, "supportedGenerationMethods": ["generateContent"]} for i in ids]}

@pytest.fixture
def chain(monkeypatch, setting):
    """Both judges proven by their paid exams on the models in use (tab Models: the real one); every look is a stand-in that records which model it was asked of."""
    from whatifs import filmjudge as FJ, models as M, stillsproof as SPF, publicdoor as DOOR, stranger as ST, judgejob as JJ, builds as BLD, manage as MG
    monkeypatch.setattr(DOOR, "LEGACY", False)
    for k, v in (("PAUSED", "FALSE"), ("DRIFT_ON", "TRUE")): setting(k, v)
    core.store().replace("Models", [{"role": "gem_pro", "provider": "google", "model": "judgepro-a"}, {"role": "gem_flash", "provider": "google", "model": "judgeflash-a"}])
    monkeypatch.setattr(M, "model", lambda role: {r["role"]: r["model"] for r in core.store().rows("Models")}.get(role))
    FJ.write_row("D", "pass", 6.5, {}, 0.0); SPF.write_row("pass", {}, 0.0)
    monkeypatch.setattr(ST, "small_copy", lambda p, out, seconds=None: open(out, "wb").write(b"x") and out); monkeypatch.setattr(FJ, "plant", lambda p, kind, out: open(out, "wb").write(b"x") and out)
    monkeypatch.setattr(FJ, "_duration", lambda p: 8.0); monkeypatch.setattr(FJ, "_worst_inr", lambda s: 2.0)
    w = type("W", (), {})(); w.seen = []; w.blind = {}; w.ids = ["judgepro-a", "judgepro-c"]; w.dead = set(); w.sent = []
    def asked(role): return (getattr(M.FORCED, "ids", None) or {}).get(role) or M.model(role)
    def look(src, seconds=75, episode=None):
        mid = asked("gem_pro"); core.cost("gem_pro", "gemini", 1, 0.02, episode); name = os.path.basename(str(src)); w.seen.append((name, mid)); b = w.blind.get(mid, ())
        return {"captions_ok": "_text" not in name or "text" in b, "ends_clean": "_slate" not in name or "slate" in b}
    monkeypatch.setattr(FJ, "look", look)
    monkeypatch.setattr(DR, "_get", lambda url: _listing(*w.ids)(url) if "pageSize" in url else {"data": []})
    monkeypatch.setattr(DR, "_answers", lambda role, mid: (False, "gemini 404: model not found") if mid in w.dead else (True, ""))
    monkeypatch.setattr(DR, "_fetch_page", lambda url: "")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_models", None)
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": w.sent.append((wf, inputs)) or True); monkeypatch.setattr(JJ, "can_look", lambda: False); monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": []})
    DR._expiry({"gem_pro": END.isoformat()}, DR._current())              # part 1 wrote the day
    return w

def _tap_cards(): return [r for r in core.store().rows("Owner_Actions") if r["status"] == "OPEN" and json.loads(r.get("buttons") or "[]")]
def _film_looks(w): return [s for s in w.seen if s[0] == "film.mp4"]

def test_66_2_the_successor_passes_on_day_5_and_takes_over_the_day_the_old_one_ends(chain):
    from whatifs import filmjudge as FJ, judgejob as JJ, judgenext as JN, smallproof as SMP, publicdoor as DOOR, models as M, caretaker as CT
    from whatifs import drift
    v_fj, v_sp = FJ.version(), __import__("whatifs.stillsproof", fromlist=["x"]).version()
    with _at(day(5)):
        assert JJ.start() and chain.sent == [("special.yml", {"kind": "judge"})], "the tick starts the judge's own job for it"
        assert JN.run(get=DR._get)["gem_pro"] == "judgepro-c pass"
        assert {m for _n, m in chain.seen} == {"judgepro-c"} and len(chain.seen) == 3, "the successor sat the small proof: one clean look, two planted faults"
        assert M.model("gem_pro") == "judgepro-a" and FJ._model() == "judgepro-a" and FJ.version() == v_fj, "the judge in use did not change"
        assert DOOR.judge_ready("D")[0]; FJ.look("film.mp4"); assert _film_looks(chain) == [("film.mp4", "judgepro-a")], "films go on under the old one"
        assert JN.proven("gem_pro") == "judgepro-c" and not JJ.start(), "one start a day"
    with _at(day(26)): assert CT.expiry_check() == [], "no reminder of the old model's end asks him for a tap"
    with _at(day(40)):
        chain.dead.add("judgepro-a"); chain.ids = ["judgepro-a", "judgepro-c", "judgepro-d"]; n = len(chain.seen)       # a newer one came that has not sat the proof
        M.discover_models(dead=("gem_pro",))
        assert M.model("gem_pro") == "judgepro-c", "the proven one takes over before the newer one"
        assert DOOR.judge_ready("D")[0] and SMP.owed() == [], "its proof counts at once"
        SMP.run(); assert len(chain.seen) == n, "no second proof is paid"
        FJ.look("film.mp4"); assert _film_looks(chain)[-1] == ("film.mp4", "judgepro-c"), "the next film is judged by the proven one the same day"
        assert _tap_cards() == [], "no card asks for a tap"
        line, = [r for r in core.store().rows("Owner_Actions") if r["dedupe_key"] == "drift|switch|gem_pro|judgepro-c"]; plain(line["text"]); assert "Nothing for you to do" in line["text"]
        assert CT.expiry_check() == []
    assert __import__("whatifs.stillsproof", fromlist=["x"]).version() == v_sp

def test_66_2_a_successor_that_misses_is_not_asked_again_the_next_is_and_none_passing_is_one_card(chain):
    from whatifs import judgenext as JN, caretaker as CT, models as M
    chain.ids = ["judgepro-a", "judgepro-b", "judgepro-c"]; chain.blind = {"judgepro-c": ("slate",), "judgepro-b": ("slate", "text")}
    with _at(day(5)): assert JN.run(get=DR._get)["gem_pro"] == "judgepro-c fail"
    with _at(day(8)): assert JN.run(get=DR._get) == {}, "within 60 days of the end: a look a week"
    with _at(day(12)): assert JN.run(get=DR._get)["gem_pro"] == "judgepro-b fail", "the one that missed is not asked again; the next on the list is"
    assert [m for _n, m in chain.seen].count("judgepro-c") <= 3
    with _at(day(19)): assert JN.run(get=DR._get)["gem_pro"] == "no candidate" and not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_ended"], "no card while 14 days or more are left"
    for d in (26, 27, 33):
        with _at(day(d)): JN.run(get=DR._get); CT.expiry_check()
    c, = [r for r in core.store().rows("Owner_Actions") if r["kind"] in ("model_ended", "expiry")]; plain(c["text"])
    assert c["kind"] == "model_ended" and END.strftime("%d %b %Y") in c["text"] and json.loads(c["buttons"] or "[]") == [], "one card, not two, with the day"
    assert M.model("gem_pro") == "judgepro-a"

def test_66_2_the_month_s_limit_holds_and_no_room_waits_without_a_card(chain):
    from whatifs import judgenext as JN, publicdoor as DOOR
    with _at(day(5)):
        DOOR._put("JUDGE-next-gem_flash", JN.FEATURE, "pass", {"model": "x", "rupees": 119.5})       # the other role spent the month
        assert JN.run(get=DR._get)["gem_pro"] == "waits for money" and chain.seen == [] and not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_ended"]
        assert JN.month_inr() <= JN.MOST_MONTH_INR
    with _at(_utc(2027, 3, 1, 6)): assert JN.run(get=DR._get)["gem_pro"] == "judgepro-c pass", "the next month it is proven"

def test_66_2_a_crash_in_the_middle_gives_the_judge_its_own_model_back(chain, monkeypatch):
    from whatifs import filmjudge as FJ, judgenext as JN, smallproof as SMP, models as M
    def boom(role, room=None): raise KeyboardInterrupt("the machine stopped")
    monkeypatch.setattr(SMP, "_one", boom)
    with _at(day(5)), pytest.raises(KeyboardInterrupt): JN.sit("gem_pro", "judgepro-c", 60.0)
    assert FJ._model() == "judgepro-a" and not (getattr(M.FORCED, "ids", None) or {}).get("gem_pro"), "the judge answers under its own model again"

def test_66_2_with_no_end_known_the_look_is_once_a_month(chain):
    from whatifs import judgenext as JN, judgejob as JJ
    core.store().replace("Expiry_Calendar", [])
    with _at(day(0)): assert JN.run(get=DR._get) == {} and not JJ.start(), "the month starts when this code first runs"
    with _at(day(29)): assert JN.run(get=DR._get) == {} and not JJ.start()
    with _at(day(31)): assert JJ.start(); assert JN.run(get=DR._get)["gem_pro"] == "judgepro-c pass"
    with _at(day(45)): assert JN.run(get=DR._get) == {}
    with _at(day(62)): assert JN.run(get=DR._get)["gem_pro"] == "judgepro-c passed", "a passed one is not paid for again"
