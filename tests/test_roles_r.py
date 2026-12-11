"""ROLES PART R (his item 636): results reach the next video - the results digest through the one doorway (R1), the week's trends and occasions as an
offer to the Short's writer and the occasions to the long showrunner (R2), a Short's drives kept for the learning core (R3), subscribers per 1,000 views
as a second evidence line (R4), research that answers the channel's own questions first (R5) and the optimizer judged by viewers (R6). Each rule is
proven both ways; each cell's old value gives the old bytes."""
import datetime as dt, json
import pytest
from whatifs import core, models as M
from whatifs.core import iso
from whatifs.org import learning as LRN, runner as RUN, wraps as WR, cite as CITE

NOW = dt.datetime(2026, 12, 11, 9, 0, tzinfo=dt.timezone.utc)
def st(): return core.store()

@pytest.fixture(autouse=True)
def _on():
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")
    core.set_setting("RESULTS_DIGEST_CHARS", "800"); core.set_setting("RESULTS_DIGEST_N", "6")
    yield

def _short(i, fmt, line, yt="", ts=None):
    st().append("Specials", [{"ts": iso(ts or NOW - dt.timedelta(days=10 - i)), "id": f"SH{i}", "kind": "short", "format": fmt, "yt_id": yt, "title": f"t{i}",
                              "script": f"{line}\nsecond line {i}\nthird line {i}", "made": iso(NOW), "status": "POSTED"}])

def _reading(yt, views, engaged, watched, subs, pulled=NOW):
    st().append("Analytics", [{"episode_id": yt, "yt_id": yt, "pulled": iso(pulled), "views": views, "engaged_views": engaged, "avg_view_pct": watched, "subs": subs}])

def _three():
    _short(1, "A", "You have eight minutes before the sun goes out.", "y1"); _reading("y1", 1000, 640, 92.0, 3)
    _short(2, "B", "Day one on Mars starts with a crack in the glass.", "y2"); _reading("y2", 2000, 820, 71.5, 1)
    _short(3, "A", "Your phone just became the only clock on Earth.", "y3")                     # public, no number yet

# ------------------------------------------------------------------ R1: the results digest
def test_r1_the_digest_names_each_video_its_numbers_the_best_and_the_worst_and_an_unmeasured_one_as_unmeasured():
    _three()
    text = LRN.results_refresh(st(), NOW)
    assert text.startswith("WHAT OUR LAST VIDEOS DID") and len(text) <= 800
    assert "Short A" in text and "Short B" in text and "You have eight minutes before the sun goes out." in text
    assert "engaged 64%" in text and "watched 92%" in text and "3.0 subscribers per 1,000 views" in text                # 640 / 1000, 3 per 1000 views
    assert "engaged 41%" in text and "0.5 subscribers per 1,000 views" in text                                          # 820 / 2000, 1 per 2000 views
    assert "Your phone just became the only clock on Earth." in text and "not measured yet" in text                  # named as unmeasured, no number
    assert "Best Short" in text and "worst" in text and "23 points apart" in text                                       # 64% against 41%
    row = st().rows(LRN.DIGEST_TAB)[-1]; data = json.loads(row["json"])
    assert row["text"] == text and data["best"]["short"] == "SH1" and data["worst"]["short"] == "SH2" and int(row["measured"]) == 2
    assert LRN.results_refresh(st(), NOW) == text and len(st().rows(LRN.DIGEST_TAB)) == 1                               # the same digest is written once

def test_r1_with_no_real_number_the_digest_says_so_in_one_line():
    assert LRN.results_refresh(st(), NOW) == "WHAT OUR LAST VIDEOS DID: no real number yet - none of our videos is public yet."
    _short(1, "A", "A first line.", "y1")
    t = LRN.results_refresh(st(), NOW)
    assert "\n" not in t and "no real number yet" in t and "1 of our videos is public" in t and "%" not in t

def test_r1_the_digest_keeps_to_its_cell_and_the_newest_videos_and_0_writes_nothing():
    for i in range(1, 9):
        _short(i, "A", f"Line number {i} of a long run of Shorts that all say something different.", f"y{i}"); _reading(f"y{i}", 1000 + i, 500 + 10 * i, 80.0, i)
    core.set_setting("RESULTS_DIGEST_CHARS", "500")
    t = LRN.results_refresh(st(), NOW)
    assert len(t) <= 500 and '- Short A: "Line number 8' in t and '- Short A: "Line number 1 ' not in t and "Best Short" in t      # the oldest goes first when it does not fit
    assert 1 <= t.count("\n- Short A:") < 8
    core.set_setting("RESULTS_DIGEST_CHARS", "0")
    n = len(st().rows(LRN.DIGEST_TAB))
    assert LRN.results_refresh(st(), NOW) == "" and LRN.results_text() == "" and len(st().rows(LRN.DIGEST_TAB)) == n

def _spy_run(dept, trig, task, ep):
    seen = {}
    def tap(t, system, prompt): seen[t] = str(system); return system
    M.ASK_TAPS.append(tap)
    try:
        fk = {"short_writer": "short_script"}.get(task, task)
        RUN.work(dept, trig, ep, lambda b: M.ask(task, f"{task.upper()} RULES", "Do it.", fake_key=fk, episode=ep), measure=lambda o: {"made": 1})
    finally: M.ASK_TAPS.remove(tap)
    return seen.get(task, "")

def test_r1_the_digest_reaches_the_four_creative_runs_through_the_one_doorway_and_nothing_else():
    _three(); text = LRN.results_refresh(st(), NOW)
    for dept, trig, task in (("D4", "write", "writer"), ("D5", "package", "packager"), ("D6", "plan", "director"), ("D14", "write", "short_writer")):
        ep = f"EPR{dept}"; sysm = _spy_run(dept, trig, task, ep)
        assert "KNOWLEDGE PALACE" in sysm and text in sysm and sysm.index("KNOWLEDGE PALACE") < sysm.index(text), dept      # inside the playbook block, after the Palace's lines
        load = CITE._receipt(CITE._latest(st().rows("Sessions"), dept, trig, ep), "LOAD")
        assert load["results"] == LRN.results_hash(text), dept                                  # the receipt names what the run was given
    jury = {}
    def tap(t, system, prompt): jury[t] = str(system); return system
    M.ASK_TAPS.append(tap)
    try: RUN.work("D4", "write", "EPRJ", lambda b: M.ask("jury", "JUDGE RULES", "[A]\n[B]", fake_key="jury"), measure=WR.m_room)
    finally: M.ASK_TAPS.remove(tap)
    assert text not in jury["jury"]                                                                                         # never a blind judge

def test_r1_cell_0_gives_the_old_prompt_byte_for_byte():
    _three(); LRN.results_refresh(st(), NOW)
    on = _spy_run("D14", "write", "short_writer", "EPR1")
    core.set_setting("RESULTS_DIGEST_CHARS", "0")
    off = _spy_run("D14", "write", "short_writer", "EPR2")
    assert "WHAT OUR LAST VIDEOS DID" in on and "WHAT OUR LAST VIDEOS DID" not in off
    assert off == on.replace("\n" + st().rows(LRN.DIGEST_TAB)[-1]["text"], "")
    load = CITE._receipt(CITE._latest(st().rows("Sessions"), "D14", "write", "EPR2"), "LOAD")
    assert "results" not in load

def test_r1_the_real_learning_job_refreshes_the_digest():
    from whatifs import manage as MG
    _three(); MG.learn()
    rows = st().rows(LRN.DIGEST_TAB)
    assert len(rows) == 1 and "You have eight minutes before the sun goes out." in rows[0]["text"] and "engaged 64%" in rows[0]["text"]
    core.set_setting("RESULTS_DIGEST_CHARS", "0"); MG.learn()
    assert len(st().rows(LRN.DIGEST_TAB)) == 1
