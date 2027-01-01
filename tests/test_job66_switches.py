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
    monkeypatch.setattr(DOOR, "LEGACY", False); monkeypatch.setenv("GEMINI_KEY", "made-up")      # the job reads Google's list (a stand-in here)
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
    with _at(day(19)): assert JN.run(get=DR._get)["gem_pro"] == "no candidate" and not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_dead"], "no card while 14 days or more are left"
    for d in (26, 27, 33):
        with _at(day(d)): JN.run(get=DR._get); CT.expiry_check()
    c, = [r for r in core.store().rows("Owner_Actions") if r["kind"] in ("model_dead", "expiry")]; plain(c["text"])
    assert c["kind"] == "model_dead" and END.strftime("%d %b %Y") in c["text"] and json.loads(c["buttons"] or "[]") == [], "one card, not two, with the day"
    assert M.model("gem_pro") == "judgepro-a"

def test_66_2_the_month_s_limit_holds_and_no_room_waits_without_a_card(chain):
    from whatifs import judgenext as JN, publicdoor as DOOR
    with _at(day(5)):
        DOOR._put("JUDGE-next-gem_flash", JN.FEATURE, "pass", {"model": "x", "rupees": 119.5})       # the other role spent the month
        assert JN.run(get=DR._get)["gem_pro"] == "waits for money" and chain.seen == [] and not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_dead"]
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


# ------------------------------------------------------------------ part 3: a clip maker that is gone is remembered
FIRST, SECOND = "clip_heygen_768_5s", "clip_h3turbo_768_3s"

@pytest.fixture
def sellers(monkeypatch, tmp_path):
    """The sellers' door as a stand-in: each clip kind answers as told (a file, or the words of its failure), and every order is recorded."""
    from whatifs import sellers as SL, storypics as PICS
    monkeypatch.setattr(SL, "FAKE", False); w = type("W", (), {})(); w.asked = []; w.said = {}
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        w.asked.append((ep, kind)); why = w.said.get(kind)
        if why: raise RuntimeError(f"{kind}: {why} - nothing billed")
        open(path, "wb").write(b"clip"); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(PICS, "_FILM", {})
    w.pics = {k: str(tmp_path / f"p{k}.png") for k in (1, 2, 3)}
    w.film = lambda ep: PICS.StandIn(ep, str(tmp_path / ep)).clips([(k, f"shot {k} moves", 4.0) for k in (1, 2, 3)], w.pics)
    os.makedirs(tmp_path / "SH1", exist_ok=True); os.makedirs(tmp_path / "SH2", exist_ok=True); os.makedirs(tmp_path / "SH3", exist_ok=True)
    return w

def _kinds(w, ep): return {k for e, k in w.asked if e == ep}

def test_66_3_the_first_maker_gone_one_maker_a_film_and_the_next_film_never_asks_it(sellers):
    from whatifs import filmmodels as FMD
    sellers.said[FIRST] = "fal refused the job (404)"
    got = sellers.film("SH1"); assert len(got) == 3 and _kinds(sellers, "SH1") == {FIRST, SECOND}, "the second maker made ALL its clips: the first brought none"
    assert set(FMD.clip_gone()) == {FIRST} and FMD.clip_maker() == SECOND
    line, = [r for r in core.store().rows("Owner_Actions") if r["dedupe_key"].startswith("clip_gone|")]; plain(line["text"])
    assert "HeyGen" in line["text"] and "MiniMax" in line["text"] and "Rs" in line["text"] and "Nothing for you to do" in line["text"]
    sellers.said.pop(FIRST); assert len(sellers.film("SH2")) == 3 and _kinds(sellers, "SH2") == {SECOND}, "film two never asks the ended one"
    assert len([r for r in core.store().rows("Owner_Actions") if r["dedupe_key"].startswith("clip_gone|")]) == 1, "one line, once"

@pytest.mark.parametrize("why", ["fal refused the job (429)", "fal submit answered 503: it may be queued and billed", "fal: no connection", "fal refused the job (422)", "fal refused the job (403)", "fal: the job ended FAILED"])
def test_66_3_a_busy_or_broken_seller_a_refused_shot_and_an_empty_purse_are_no_end(sellers, why):
    from whatifs import filmmodels as FMD
    sellers.said[FIRST] = why
    sellers.film("SH1"); assert FMD.clip_gone() == {} and FMD.clip_maker() == FIRST
    sellers.said.pop(FIRST); sellers.film("SH2"); assert _kinds(sellers, "SH2") == {FIRST}, "the next film asks the first maker as before"

def test_66_3_an_end_in_the_middle_of_a_film_never_brings_a_second_maker_into_it(sellers):
    from whatifs import filmmodels as FMD, storypics as PICS
    m = PICS.StandIn("SH1", "x"); c = PICS._count("SH1"); c["by"] = FIRST                    # its first clips came from the first maker
    sellers.said[FIRST] = "fal result 410"
    assert m.clips([(4, "shot 4 moves", 4.0)], {4: sellers.pics[1]}) == {} and _kinds(sellers, "SH1") == {FIRST}, "the other is not asked for one shot"
    assert set(FMD.clip_gone()) == {FIRST}
    assert [k for k in FMD.clip_order(PICS.StandIn.CLIPS) if k != c["by"]] == [SECOND], "anew() decides, as today: every clip by the other one"

def test_66_3_both_gone_no_clip_is_ordered_the_film_waits_and_one_card(sellers):
    from whatifs import filmmodels as FMD, storypics as PICS
    sellers.said[FIRST] = sellers.said[SECOND] = "fal refused the job (404)"
    assert sellers.film("SH1") == {} and set(FMD.clip_gone()) == {FIRST, SECOND}
    n = len(sellers.asked)
    for ep in ("SH2", "SH3"):
        with pytest.raises(PICS.Held): sellers.film(ep)
    assert len(sellers.asked) == n, "no clip is ordered"
    with pytest.raises(PICS.Held): PICS.StandIn("SH4", "x")                                   # the next film's bought maker: nothing is bought for it, no picture either (part 4)
    PICS._FREE["SH5"] = True; PICS.StandIn("SH5", "x"); PICS._FREE.pop("SH5")                  # a film the free machine makes goes on
    c, = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_dead"]; plain(c["text"]); assert "pictures already made are kept" in c["text"]
    assert not [r for r in core.store().rows("Owner_Actions") if r["dedupe_key"].startswith("clip_gone|clip_") and r["status"] == "OPEN"], "the line of the first end does not stay beside the card"

def test_66_3_back_on_fal_s_list_the_cell_is_emptied_an_announced_end_is_told_and_a_newer_model_is_one_line(sellers, monkeypatch):
    from whatifs import filmmodels as FMD, scout as SC, samplekinds as SK
    sellers.said[FIRST] = "fal refused the job (404)"; sellers.film("SH1"); assert FMD.clip_gone()
    a, b = SK.KINDS[FIRST]["model"], SK.KINDS[SECOND]["model"]; vendor = a.split("/")[0]
    monkeypatch.setattr(SC, "fal_status", lambda ids: {a: "active", b: "deprecated"})
    monkeypatch.setattr(SC, "fal_catalog", lambda category="image-to-video": [{"endpoint_id": a, "metadata": {"status": "active", "date": "2026-09-01"}},
        {"endpoint_id": f"{vendor}/newer-video/image-to-video", "metadata": {"display_name": "Newer Video", "status": "active", "date": "2026-12-01"}},
        {"endpoint_id": f"{vendor}/older-video/image-to-video", "metadata": {"status": "active", "date": "2026-01-01"}}])
    out = SC.makers_week(); assert FMD.clip_gone() == {} and out[FIRST] == "active"
    rows = core.store().rows("Owner_Actions")
    told, = [r for r in rows if r["dedupe_key"].startswith("clip_ending|")]; plain(told["text"])
    new, = [r for r in rows if r["dedupe_key"].startswith("newer_clip|")]; plain(new["text"]); assert "Newer Video" in new["text"]
    SC.makers_week(); assert len([r for r in core.store().rows("Owner_Actions") if r["dedupe_key"].startswith(("newer_clip|", "clip_ending|"))]) == 2, "once each"
    sellers.said.clear(); sellers.film("SH2"); assert _kinds(sellers, "SH2") == {FIRST}, "back again: the first maker is asked"

def test_66_3_the_money_plan_counts_with_the_maker_that_will_be_asked_and_nothing_moves_while_none_ended(setting):
    from whatifs import costguard as CG, filmmodels as FMD, sellers as SL, storyshort as SS, samplekinds as SK
    setting("STORY_ON", "TRUE"); assert SS.on(), "the story road, as it ships"
    def figures():
        hero, = [x for x in CG.lines("short", fmt="D") if x["key"] == "hero_clips"]
        return hero, SS.prices(), SK.text_most(FMD.clip_maker()), SS.planned()
    u = core.S("USD_INR", float); hero, words, most, plan = figures()
    n = hero["calls"][f"sell:{FIRST}"]                                                       # nothing ended: to the last paisa as today
    assert list(hero["calls"]) == [f"sell:{FIRST}"] and hero["n"] == round(n * SL.SECONDS[FIRST], 1) and hero["unit_inr"] == round(SL.usd(FIRST) / SL.SECONDS[FIRST] * u, 4) or abs(hero["unit_inr"] - SL.usd(FIRST) / SL.SECONDS[FIRST] * u) < 1e-6
    assert f"one more clip about Rs {SL.usd(FIRST) * u:.0f}" in words and most == SK.text_most(FIRST)
    setting("CLIP_GONE", json.dumps({FIRST: "2027-01-05"}))
    hero2, words2, most2, plan2 = figures()
    assert list(hero2["calls"]) == [f"sell:{SECOND}"] and hero2["calls"][f"sell:{SECOND}"] == n and abs(hero2["inr"] - n * SL.usd(SECOND) * u) < 0.05, "the plan counts with the maker that will be asked"
    assert f"one more clip about Rs {SL.usd(SECOND) * u:.0f}" in words2 and most2 == SK.text_most(SECOND)


# ------------------------------------------------------------------ part 4: every other model the films use, on one list
def _cards(): return [r for r in core.store().rows("Owner_Actions") if r["status"] == "OPEN"]
def _two_days(fn):
    """The model answers 'not found' on two days running: what the code does each day (a new job: what one job keeps in memory is gone)."""
    out = []
    for d in (0, 1):
        DR._REVIVED.clear()
        with _at(_utc(2027, 2, 10 + d, 6)): out.append(fn())
    return out

def _text(role, monkeypatch):
    """A text role whose model ends: drift walks the role's tier (models.discover_models -> drift.revive), the next id that answers writes the film."""
    from whatifs import models as M
    core.store().replace("Models", [{"role": role, "provider": "anthropic" if role in M.CLAUDE_FAMILIES else "google", "model": f"{role}-a"}])
    found = {"claude": {"ranked": {role: [f"{role}-b", f"{role}-a"]}}, "gemini": {"ranked": {role: [f"{role}-b", f"{role}-a"]}}}
    probe = lambda r, mid: (mid != f"{role}-a", "" if mid != f"{role}-a" else "404 model not found")
    def day():
        cur = DR._current().get(role)
        if cur == f"{role}-a": DR.revive(role, cur, found, probe=probe)
        return DR._current().get(role)
    return day

def _walk_text(role):
    def walk(monkeypatch):
        got = _two_days(_text(role, monkeypatch)); assert got == [f"{role}-b"] * 2, got
        return "made"
    return walk

def _walk_judge(role):
    def walk(monkeypatch):
        got = _two_days(_text(role, monkeypatch)); assert got == [f"{role}-b"] * 2
        return "made, or waits for the small proof of the new model (smallproof)"
    return walk

def _walk_picture(monkeypatch):
    from whatifs import sellers as SL, samplekinds as SK
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda kind: (True, "")); monkeypatch.setattr(SK, "NEXT", {})
    old = SK.KINDS["pic_google"]["model"]
    def call(kind, text, http=None, start=None, refs=(), voice=None, seed=None):
        mid = SK.NEXT.get(old, old)
        return {"state": "failed", "usd": 0.0, "data": None, "model": mid, "why": "Google refused (404)"} if mid == old else {"state": "paid", "usd": 0.04, "data": b"png", "model": mid, "why": ""}
    monkeypatch.setattr(SK, "call", call); monkeypatch.setattr(SK, "_google_list", lambda http: [{"name": "models/pic-flash-image-b", "baseModelId": "pic-flash-image-b", "supportedGenerationMethods": ["generateContent"]}])
    import tempfile
    out = _two_days(lambda: SL.buy("pic_google", "a picture", "SH1", os.path.join(tempfile.mkdtemp(), "p.png")))
    assert all(os.path.exists(p) for p in out); return "made"

def _walk_clips(monkeypatch):
    from whatifs import sellers as SL, storypics as PICS
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(PICS, "_FILM", {}); asked = []
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        asked.append(kind)
        if kind == FIRST: raise RuntimeError(f"{kind}: fal refused the job (404) - nothing billed")
        open(path, "wb").write(b"clip"); return path
    monkeypatch.setattr(SL, "buy", buy)
    import tempfile
    got = _two_days(lambda: PICS.StandIn(f"SH{len(asked)}", tempfile.mkdtemp()).clips([(1, "moves", 4.0)], {1: "p.png"}))
    assert all(len(g) == 1 for g in got) and asked.count(FIRST) == 1, asked; return "made"

def _walk_voice(monkeypatch):
    from whatifs import eleven as EL, scout as SC
    monkeypatch.setattr(EL, "_call", lambda mid, args, usd: (_ for _ in ()).throw(RuntimeError("fal refused the job (404)"))); monkeypatch.setattr(EL, "door", lambda usd, what: (True, ""))
    def day():
        try: EL.speak("A line.", "Darian", EL.TTS["v4"], 1, episode="SH1|short", only=True); return "spoken"
        except EL.ElevenFailed: return "waits"
    got = _two_days(day); assert got == ["waits", "waits"], got
    monkeypatch.setattr(SC, "fal_status", lambda ids: {i: "missing" if "eleven" in i else "active" for i in ids})
    SC.makers_week(); SC.makers_week()
    c, = [r for r in _cards() if r["kind"] == "model_dead"]; plain(c["text"]); assert EL.TTS["v4"] in c["text"]
    assert core.S("SHORT_VOICE_D") == core.DEFAULTS["SHORT_VOICE_D"][0], "the voice never changes by itself"
    return "waits"

def _walk_sound(monkeypatch):
    import inspect
    from whatifs import storyrun as STR, storysound as SS
    src = inspect.getsource(STR.film)
    assert "SS.piece(" in src and "EL." not in src and "eleven" not in inspect.getsource(SS).split("def piece")[1].split("\ndef ")[0], "a story film's sound buys nothing"
    return "made"

WALKS = {"writer": _walk_text("opus"), "readers": _walk_text("sonnet"), "gem_pro": _walk_judge("gem_pro"), "gem_flash": _walk_judge("gem_flash"), "picture maker": _walk_picture,
         "clip makers": _walk_clips, "voice": _walk_voice, "sounds and music": _walk_sound, "viewer answers": _walk_text("haiku"), "translator": _walk_text("fable")}

@pytest.mark.parametrize("row", [r["model"] for r in __import__("whatifs.filmmodels", fromlist=["x"]).TABLE])
def test_66_4_each_model_in_turn_ends_for_two_days_the_film_is_made_or_waits_with_at_most_one_card(row, monkeypatch, setting):
    setting("DRIFT_ON", "TRUE"); monkeypatch.setattr(DR, "_answers", lambda role, mid: (True, ""))
    assert row in WALKS, "a new row of the table needs its walk here"
    assert WALKS[row](monkeypatch) in ("made", "waits", "made, or waits for the small proof of the new model (smallproof)")
    assert len(_cards()) <= 1, [(r["kind"], r["text"][:80]) for r in _cards()]

def test_66_4_a_paid_model_on_a_story_film_s_road_without_a_line_in_the_table_turns_this_red(setting):
    from whatifs import costguard as CG, filmmodels as FMD
    for k in ("STORY_ON", "STORY_DIRECT_ON", "STORY_FIRST_CLIP_ON", "SHORT_ANSWERS_ON"): setting(k, "TRUE")
    L = CG.lines("short", fmt="D")
    assert FMD.unlisted(L) == [], "every paid line of a story film stands in the table"
    assert FMD.unlisted(L + [CG._line("new_maker", "a new paid model", 1, 3.0, "visuals", "", None, {"sell:pic_new": 1})]) == ["new_maker"], "and a new one is caught"
    assert {r["model"] for r in FMD.TABLE} >= {"writer", "gem_pro", "gem_flash", "picture maker", "clip makers", "voice", "sounds and music"}


def _row(tag, *cells): return "<tr>\n" + "".join(f"<{tag}>\n{c}\n</{tag}>\n" if c else f"<{tag}></{tag}>\n" for c in cells) + "</tr>\n"
def test_the_page_with_every_cell_on_its_own_line_is_read_too():
    """The form Google's own page had on 26 December 2026 for this reader: a table's tags as text, each cell on its own line; before, no end was ever found and the look of the week was spent."""
    t = "## Models\n<table>\n<thead>\n" + _row("th", "Model", "Release date", "Shutdown date", "Recommended replacement") + "</thead>\n<tbody>\n" + \
        _row("th", "`judgepro-a`", "June 17, 2025", "December 1, 2026", "`judgeflash-a` (Effective December 9, 2026, the endpoint automatically routes API requests to `judgeflash-a`.)") + \
        _row("td", "`judgepro-b`", "February 19, 2026", "No shutdown date announced", "") + "</tbody>\n</table>\n"
    assert DR.ends_of(t, "judgepro-a") == "2026-12-01"
    assert DR.ends_of(t, "judgepro-b") == ""
    assert DR.ends_of(t, "judgeflash-a") == ""

_ANSWERS = DR._answers      # the real one-token question (the fixture below puts a stand-in there)

def test_66_2_a_judge_answered_by_another_model_is_followed_by_its_proven_successor(chain, monkeypatch):
    """Google answers an ended model's id with another model and never says 'not found' (its own page, 26 Dec 2026): the next daily run takes the successor that passed."""
    from whatifs import judgenext as JN, models as M
    with _at(day(5)): JN.run(get=DR._get)
    with _at(day(40)):
        monkeypatch.setattr(DR, "_answers", _ANSWERS); swapped = {"judgepro-a": "judgepro-z"}
        def google(role, *a, **k):
            mid = M.FORCED.ids[role]; M._served(role, mid, swapped.get(mid, mid)); raise M.Truncated("one token")
        monkeypatch.setattr(M, "_gemini", google)
        chain.ids = ["judgepro-a", "judgepro-c", "judgepro-d"]; DR.served("gem_pro", "judgepro-a", "judgepro-z"); DR.advance()
        assert M.model("gem_pro") == "judgepro-c"

def test_66_2_one_strange_answer_moves_no_judge_that_answers_itself_again(chain, monkeypatch):
    from whatifs import models as M
    monkeypatch.setattr(DR, "_answers", _ANSWERS)
    def google(role, *a, **k): M._served(role, M.FORCED.ids[role], M.FORCED.ids[role]); raise M.Truncated("one token")
    monkeypatch.setattr(M, "_gemini", google)
    with _at(day(5)): DR.served("gem_pro", "judgepro-a", "judgepro-z"); DR.advance(); assert M.model("gem_pro") == "judgepro-a"

# ------------------------------------------------------------------ part 5: a stock of four finished films, read as an enemy
from whatifs import shorts2 as SH2, storyshort as STY
TS = dt.datetime(2027, 1, 12, 9, tzinfo=dt.timezone.utc)
def _waiting(k, days, status="UPLOAD_WAITING (one film a day: it goes out on the next)"):
    t = core.iso(TS - dt.timedelta(days=days)); core.store().append("Specials", [{"ts": t, "made": t, "id": f"SHK{k}", "kind": "short", "slate": f"{STY.MARK}k{k}", "status": status, "yt_id": ""}])

@pytest.fixture
def ahead(setting):
    for k, v in (("STORY_ON", "TRUE"), ("PAUSED", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_PER_MONTH", "12"), ("SHORTS_BESIDE_LONG", "12"), ("SPLIT_ON", "FALSE"), ("PUSH_ON", "FALSE"), ("LAST_MONTH_CAP", "13250"), ("STORY_FILMS_AHEAD", "4")): setting(k, v)

def test_66_5_four_dead_films_are_no_stock(ahead):
    from whatifs import release as REL
    most = core.S("LADDER_WINDOW_DAYS", int)
    for k in (1, 2): _waiting(k, most + 3)                                                 # too old to be sent: release.settle sends them no more
    for k in (3, 4):
        _waiting(k, 2); core.store().append(REL.TAB, [{"id": f"SHK{k}", "platform": "youtube", "state": sorted(REL.FINAL)[0]}])      # its YouTube record is closed
    assert SH2.stock(TS) == 0 == len(SH2.on_way(SH2._rows(), TS)), "four films that will never go out do not keep the stock full"
    assert SH2.cadence(TS)[0] is True, "so a film is made"

def test_66_5_a_film_already_in_the_queue_is_stock(ahead):
    for k in (1, 2, 3): _waiting(k, 1)
    _waiting(4, 1, "APPROVED"); assert SH2.stock(TS) == 4 == len(SH2.on_way(SH2._rows(), TS)), "an approved film waits for its day like the others"
    assert SH2.cadence(TS)[0] is False, "four wait: no fifth is made"

def test_66_1_offline_the_page_is_never_read(monkeypatch):
    import requests
    from whatifs import judgenext as JN
    asked = []; monkeypatch.setattr(requests, "get", lambda url, *a, **k: asked.append(url) or (_ for _ in ()).throw(OSError("offline")))
    with _at(_utc(2026, 12, 28, 6)): assert DR.judge_ends({"gem_pro": "judgepro-a"}) == {}
    try: JN.candidates("gem_pro")
    except Exception: pass
    assert asked == [], "fake mode reads no page and no list"

def test_66_2_no_key_no_job_and_a_job_that_did_not_look_is_not_started_every_day(chain, monkeypatch):
    from whatifs import judgejob as JJ
    monkeypatch.delenv("GEMINI_KEY"); assert not JJ.start(day(5)), "without the key Google's list cannot be read"
    monkeypatch.setenv("GEMINI_KEY", "made-up"); assert JJ.start(day(5)) and len(chain.sent) == 1
    for d in range(6, 12): JJ.start(day(d))
    assert len(chain.sent) == 1, "its job never looked: started again only after the look's own gap (a week, the end being near)"
    assert JJ.start(day(12)) and len(chain.sent) == 2
