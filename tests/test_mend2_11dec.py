"""MEND2 (Fable desk e60af892, 11 Dec 2026; NOTES/LIVE_AUDIT/MEND2_BRIEF.md) - Duet's first two reports, decided by the desk: the prompts stop
contradicting themselves (DUET/REPORT_JOB_5.md on duet/table-read) and the research job holds no merge token (DUET/REPORT_JOB_6.md on
duet/first-run). Each test captures the prompt, the pick or the workflow and fails on the old contradiction (red on b570d4f)."""
import json, os, re
import yaml
from whatifs import core, formats as FMT, fakes as FK, shortab as AB
from whatifs.org import shortseat as SEAT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _wf(name):
    return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))


def _script(fmt, premise="What if the Moon left tonight?"):
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n"))


# ------------------------------------------------------------------ M1: Duet job 5's mends (c0547c5, abd4356, 789c14e)
def test_m1_the_writer_of_a_and_b_is_told_the_hook_the_seat_lets_through_and_the_roles_and_fields_the_gate_reads(setting):
    wps = max(60.0, core.S("WPM_ESTIMATE", float)) / 60.0; by = core.S("SHORT_HOOK_BY_S", float)
    hw = SEAT.hook_words()                                                                  # T2 (job 26): the one hook number
    assert SEAT.LEAD_S + hw / wps <= by < SEAT.LEAD_S + (hw + 1) / wps, hw                  # the words told are exactly the words the seat lets through
    a, b = FMT.short_brief("A"), FMT.short_brief("B")
    for br in (a, b):
        assert f"(about {hw} words at the guide's pace)" in br and "the hook shorter" in br and "spoken number in the whole Short" in br
        assert "never in the spoken lines" not in br                                          # the old line that broke a number hook
    assert "appeared on your table" not in a and "asks the premise as ONE plain question" in a
    turn = FMT.SHORTS["B"]["turn"]; assert all(f'"{r}"' in b for r in turn), turn               # the role values short_kept reads, by name
    j = b[b.rindex("JSON"):]
    assert '"series"' in j and '"bar"' in j and '"promise"' not in j and '"verdict"' not in j, j   # B's own fields; no promise or verdict shortab.plan throws away
    ja = a[a.rindex("JSON"):]; assert '"promise"' in ja and '"verdict"' in ja                    # A keeps its promise and verdict


def test_m1_the_one_fix_never_tells_b_to_end_like_a_and_names_the_hook_words(setting):
    sc = _script("B"); sc["beats"][-1]["line"] = "And the night goes on, quiet and dark without the moon."
    fix = " ".join(AB.story_issues(sc, "B"))
    assert "what tomorrow brings" in fix and "unfinished" not in fix and "verdict in two words" not in fix, fix
    two = json.loads(json.dumps(_script("B"))); two["beats"][9]["role"] = "wrong"
    kept = " ".join(FMT.short_kept_issues(two, "B"))
    assert "Keep exactly the format's beats and ending" in kept and "with that ending" not in kept, kept
    long_hook = json.loads(json.dumps(_script("A"))); long_hook["beats"][0]["line"] = "You wake up and the whole Moon has quietly left the sky above your town tonight."
    hk = [x for x in SEAT.script_issues(long_hook, "A") if x.startswith("THE HOOK")]
    assert hk and f"(about {SEAT.hook_words()} words)" in hk[0], hk


def test_m1_the_short_jury_is_asked_only_about_what_it_hears():
    r = FMT.short_rubric()
    assert "eye" not in r and "picture" not in r and "does every line bring something new" in r and "hear the first line again" in r


# ------------------------------------------------------------------ M1 (Duet job 6: 049f189 without the merge token, cb78130, fd04a5b) and M3
def test_m1_an_approve_tap_releases_with_the_meta_page_key_in_all_three_jobs_that_take_it():
    for wf, job in (("dash.yml", "act"), ("whatsapp.yml", "inbound"), ("pipeline.yml", "owner_inbox")):
        assert _wf(wf)["jobs"][job]["env"].get("META_PAGE_KEY") == "${{ secrets.META_PAGE_KEY }}", (wf, job)


def test_m3_the_research_job_reads_github_with_its_own_read_only_token_and_holds_no_merge_token(monkeypatch):
    assert "GH_MERGE_TOKEN" not in open(os.path.join(ROOT, ".github", "workflows", "research.yml"), encoding="utf-8").read()
    job = _wf("research.yml")["jobs"]["run"]; env = job["env"]
    assert job["permissions"] == {"contents": "read"}, job.get("permissions")      # MEND2 ruling h2 (a pin moved BY DESIGN): the code, read - it makes no GitHub call (the M5 test below is the guard)
    assert "GH_ACTIONS_TOKEN" not in env and "GH_TOKEN" not in env and env.get("GH_REPO") == "${{ github.repository }}", env
    assert all(env.get(k) == "${{ secrets.%s }}" % k for k in ("WA_TOKEN", "WA_PHONE_ID", "OWNER_WA"))      # a cap message reaches WhatsApp
    assert int(job["timeout-minutes"]) >= core.S("ORG_BATCH_WAIT_MIN", int) + 10                            # one overhead batch wait fits
    from whatifs import builds as BLD                                                                          # the variable is the one pr_state reads
    for k in ("GH_MERGE_TOKEN", "GH_TOKEN"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GH_ACTIONS_TOKEN", "run-token-read-only")
    assert BLD._h()["Authorization"] == "Bearer run-token-read-only"



# ------------------------------------------------------------------ M2: the seven rulings on what job 5 left open (its section 5)
# The principle: where two lines of a prompt contradict, the line that the seat or a gate JUDGES wins; a format's own rule beats a general one; a
# proven first line beats an archetype.
def _writer_prompts(monkeypatch):
    from whatifs import models as M
    sent, real = [], M.ask_many
    monkeypatch.setattr(M, "ask_many", lambda reqs, *a, **k: (sent.extend(r["prompt"] for r in reqs if r.get("role") == "writer"), real(reqs, *a, **k))[1])
    return sent


def test_m2_1_a_fixed_first_line_stays_first_and_no_cold_open_archetype_is_sent_beside_it(monkeypatch, setting):
    from whatifs import room as ROOM, room2 as R2, manage as MG, models as M, enforce as EN
    from whatifs.sampler import draw as DRAW
    sent = _writer_prompts(monkeypatch)
    d = {}; R2.write({"premise": "What if the Moon vanished?", "promise": {}}, "BRIEF", d, "EPM21A")
    assert len(sent) == 3 and all("COLD-OPEN ARCHETYPE (mandatory" in p for p in sent) and d["hook_archetype"] in d["room_v2"]["drafts"]      # no fixed line: as today
    # JOIN3 P5 (the desk): the REAL brief, as the room builds it (room.first_line_brief inside the writer's brief), so the test fails the day the proven
    # line's own words stop reaching the writer - "FIRST LINE" alone is met by the new prompt's own words
    line = "Something is wrong with the rain."; seen, inner = [], M.ask_many
    monkeypatch.setattr(M, "ask_many", lambda reqs, *a, **k: (seen.extend(r for r in reqs if r.get("role") == "writer"), inner(reqs, *a, **k))[1])
    monkeypatch.setattr(ROOM, "proven_line", lambda spine: line); fixed = []
    def fix(script, wbrief, spine, episode, fmt="long", reserve_s=0.0, ps=None): fixed.append(script); return script, None
    monkeypatch.setattr(EN, "fix_all", fix)          # the last measured fix: its fake stand-in never sees the line (fakes._punch_to_rule); hooks.run_hooks re-places it later
    dr = DRAW("EPM21B", "collective"); MG.setup(); ROOM.run_room(dr, "EPM21B")
    want = f'begin the narration with exactly this line, word for word: "{line}"'
    assert len(seen) == 3 and all(want in str(r["system"]) for r in seen), [str(r["system"])[-300:] for r in seen]      # its own words reach every writer
    assert not [r for r in seen if "ARCHETYPE" in r["prompt"]] and dr["hook_archetype"] == ""                          # no archetype beside it, none recorded
    first = next(x for x in str(fixed[-1]["script"]).splitlines() if re.match(r"\s*\[[A-Z]", x))                     # the first spoken line (beat headings are not said)
    assert len(fixed) == 1 and re.sub(r"^\s*(\[[^\]]*\]\s*)+", "", first).startswith(line), first                     # ... and the room puts it first before the last fix


def test_m2_2_names_and_the_charge_are_asked_for_only_in_the_trial(setting):
    from whatifs import growth as GR
    setting("COLD_OPEN_YOU_ON", "TRUE")
    lines, _ = GR.script_lines("[DIRECTOR] The court of Dr. Grimm opens on the charge.\n[SKEPTIC] Order in the court.", 150.0)
    seen = {}
    for f in ("F1", "F3", "F2", ""):
        with FMT.using(f): seen[f] = " ".join(GR.cold_open_issues(lines))
    assert all("lore before" in v for v in seen.values()), seen
    assert "the charge come after" not in seen["F1"] + seen["F3"] and "names and the charge come after" in seen["F2"] and "names and the charge come after" in seen[""]


def test_m2_3_one_ending_rule_per_format_and_no_second_ask(setting):
    from whatifs.data import CRAFT
    setting("ENDINGS_ON", "TRUE")                                                                    # as shipped
    cta = {"cta": {"like": "Tap like.", "subscribe": "Subscribe for the next one.", "share": "Send it to the friend who..."}, "look": "x"}
    for f, keep in (("F1", {"subscribe"}), ("F3", set()), ("F2", {"like", "subscribe", "share"}), ("", {"like", "subscribe", "share"})):
        with FMT.using(f): b = FMT.asks_only(cta)
        assert set(b["cta"]) == keep and b["look"] == "x" and len(cta["cta"]) == 3, f               # ONE_ASK wins: the writer's bible holds no line of a second ask
    assert not [k for k in ("retention", "writer", "humanize") if "share ask" in CRAFT[k]]      # ONE_ASK / NO_ASK formats were told of a share ask at the end
    s6 = "Each answer opens a stranger question. 5-7 linked questions. Final answer loops to the first."
    s1 = "Ordinary moment, then each beat raises scale or stakes; end on the biggest consequence and one human-sized image."
    for f in ("F1", "F2", "F3"):
        with FMT.using(f):
            assert FMT.story_def(s6) == "Each answer opens a stranger question. 5-7 linked questions." and FMT.story_def(s1) == "Ordinary moment, then each beat raises scale or stakes.", f
    with FMT.using(""): assert FMT.story_def(s6) == s6 and FMT.story_def(s1) == s1             # without a format: the trial as before formats, byte for byte
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read()
    assert 'storydef=FMT.story_def(defs.get(stg["story"], ""))' in src and "bible=_j(FMT.asks_only(bible), 9000)" in src      # the writer's brief: no second ending, no second ask


def test_m2_4_one_humour_number_per_format():
    from whatifs import prompts as P, enforce as EN
    count = re.compile(r"max \d+ spots|~?\d+% (?:dry )?(?:relatable )?wit|\d+% of lines may be wit|at most (?:one|two|three|four|\d+) dry asides?|punchline every \d+ seconds")
    for f in ("F1", "F2", "F3", ""):
        with FMT.using(f):
            found = count.findall(P.WRITER + "\n" + EN.writer_rules("long") + "\n" + FMT.block("writer"))
        assert len(found) == 1, (f, found)                                                         # the one the gate judges (F2, the trial) or the format's own (F1, F3)
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read(); assert "HUMOUR SHARE" not in src


def test_m2_5_the_stale_short_items_are_superseded_by_the_pipeline_and_the_trial_limit_leaves_the_formats_it_does_not_fit(setting):
    from whatifs.org import palace as PAL
    setting("CORE_PIN_ON", "TRUE"); setting("PALACE_STALE_OUT_ON", "TRUE")                     # as shipped: his core and his concept pinned, the ruling on
    out = PAL.maintain(); rows = {r["id"]: r for r in PAL.rows()}
    stale = [PAL.item_id("seed:" + k) for k in PAL.STALE_KEYS]
    born_retired = {PAL.item_id("seed:" + it["seed_key"]) for it in PAL.seed_items()[0] if it.get("status") == "retired"}      # 31 Dec 2026: the old Shorts texts ship retired: never served, nothing to replace
    assert len(stale) == 4 and out["supersede"]["superseded"] == [i for i in stale if i not in born_retired] != [], out.get("supersede")
    assert all(rows[i]["status"] == "retired" and not rows[i]["superseded_by"] for i in stale if i in born_retired)
    for i in out["supersede"]["superseded"]:
        new = rows[rows[i]["superseded_by"]]
        assert rows[i]["status"] == "superseded" and new["status"] == "accepted" and new["supersedes"] == i and new["kind"] == rows[i]["kind"], i
    d14 = PAL.playbook("D14", "writing", record=False)["text"].lower()
    assert "every second is animated" not in d14 and "every second animated" not in d14 and "20 to 35 or 45" not in d14
    d4 = PAL.playbook("D4", "writing", record=False)["text"].lower(); assert "every 15 seconds" not in d4       # ruling 4: no second humour number from the Palace
    concept = PAL.item_id("seed:owner.concept"); assert rows[concept]["status"] == "accepted" and not rows[concept]["superseded_by"]      # his pinned words untouched
    for f, out_ in (("F1", True), ("F3", True), ("F2", False), ("", False)):
        with FMT.using(f):
            assert (concept in PAL.trial_left_out("D4")) is out_ and (concept in PAL.trial_left_out("D6")) is out_, f
    n = len(PAL.rows()); again = PAL.maintain(); assert again["supersede"]["superseded"] == [] and len(PAL.rows()) == n            # once: never twice
    assert PAL.health()["ok"], PAL.health()["problems"]                                            # the Palace stays fit to feed every department
    setting("PALACE_STALE_OUT_ON", "FALSE")
    with FMT.using("F1"): assert PAL.trial_left_out("D4") == set()                                 # the switch puts both back as they were
    from whatifs.org import runner as RUN
    src = open(RUN.__file__, encoding="utf-8").read(); assert "leave_out=CANON.cast_left_out(dept) | PAL.trial_left_out(dept)" in src


def test_m2_6_the_pick_gives_b_only_a_place_or_a_day_and_a_or_b_no_number_hook(setting):
    from whatifs import shorts2 as SH
    for k, v in (("S1", "0"), ("S2", "0"), ("S3", "0"), ("A", "50"), ("B", "50")): setting("SHORT_SHARE_" + k, v)
    hist = ["A"] * 5                                                                                 # B is furthest below its share
    assert FMT.short_pick("SHM26", hist) == "B"                                                      # no premise given: as before
    assert FMT.short_pick("SHM26", hist, premise="What if you spent your first day on Mars?") == "B"
    assert FMT.short_pick("SHM26", hist, premise="What if you lived a week with twice Earth's gravity?") == "B"
    for p in ("What if you fell into a pool of mercury?", "What if your shadow arrived one second late?", "What if the oxygen in your room doubled for a minute?"):
        assert FMT.short_pick("SHM26", hist, premise=p) == "A", p                                    # not a place or a day: B is skipped
    setting("SHORT_FORMAT_FORCE", "B"); assert FMT.short_pick("SHM26", hist, premise="What if you fell into a pool of mercury?") == "B"; setting("SHORT_FORMAT_FORCE", "")
    numbers = {"impossible_number", "countdown"}
    for fmt in ("A", "B"):
        assert not {SH.hook_for(fmt, [], f"SH{i}")["level"] for i in range(30)} & numbers, fmt
        assert not {SH.hook_for(fmt, [{"format": fmt, "hook": "you_pov"}, {"format": fmt, "hook": "verdict_first"}], f"SH{i}")["level"] for i in range(10)} & numbers
    assert {SH.hook_for("S1", [], f"SH{i}")["level"] for i in range(40)} <= set(FMT.SHORT_HOOKS)      # S1 to S3 keep every hook
    # JOIN3 P1 (the desk's ruling): the join's run() draws the format FIRST and the topic after it (COMPANY C1), so the source pin of the mend's run()
    # line is not kept. JOIN4 J4: run() now tells short_pick the premise where it is fixed before the format (an order) - the test below, by behaviour.


def test_m2_6_run_tells_the_pick_a_premise_fixed_before_the_format_and_the_normal_road_is_unchanged(monkeypatch, setting):
    """JOIN4 J4 (the desk's ruling on MEND2 ruling 6): an order carries its premise before the format is drawn - run() hands it to short_pick, so a
    premise with no place and no day never gets B; one with a place or a day may; a forced format wins; B stays when it is the only format with a share.
    Where the premise is written after the format (the normal road: no order) the pick is asked exactly as before. Red on cbff509: B for the mercury order."""
    from whatifs import shorts2 as SH
    class Stop(Exception): pass
    real = FMT.short_pick; picks = []
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(), **k: picks.append((real(ep, hist, **k), k.get("premise", None))) or picks[-1][0])
    monkeypatch.setattr(SH, "history", lambda n=10: [{"id": f"SHH{i}", "format": "A", "hook": "", "script": ""} for i in range(5)])     # B is furthest below its share
    monkeypatch.setattr(SH, "hook_for", lambda *a, **k: (_ for _ in ()).throw(Stop()))                                  # stopped right after the topic: nothing is written or paid
    given = {"p": ""}; monkeypatch.setattr(SH, "_order_premise", lambda q: given["p"])

    def run_with(order_premise, shares=(("S1", "0"), ("S2", "0"), ("S3", "0"), ("A", "50"), ("B", "50"))):
        for k, v in shares: setting("SHORT_SHARE_" + k, v)
        given["p"] = order_premise; picks.clear()
        monkeypatch.setattr(SH, "order_due", lambda now=None: {"video_key": "SHW1", "plan": ""} if order_premise else None)
        try: r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHJ4")
        except Stop: r = "stopped"
        assert len(picks) == 1, picks
        return picks[0], r
    assert run_with("What if you fell into a pool of mercury?") == (("A", "What if you fell into a pool of mercury?"), "stopped")       # no place, no day: B is skipped
    assert run_with("What if you spent your first day on Mars?")[0] == ("B", "What if you spent your first day on Mars?")              # a place or a day: B may
    assert run_with("")[0] == ("B", None)                                                                                             # the normal road: the format first, no premise
    setting("SHORT_FORMAT_FORCE", "B"); assert run_with("What if you fell into a pool of mercury?")[0][0] == "B"; setting("SHORT_FORMAT_FORCE", "")      # a forced format wins
    only_b = (("S1", "0"), ("S2", "0"), ("S3", "0"), ("A", "0"), ("B", "100"))
    assert run_with("What if you fell into a pool of mercury?", only_b)[0][0] == "B"                                                 # B is the only format with a share


def test_m2_7_a_forced_pitch_is_not_chosen_and_its_package_speaks_of_its_own_premise():
    from whatifs import prompts as P, room as ROOM
    assert "Choose ONE pitch" in P.SHOWRUNNER and "Choose ONE pitch" not in P.SHOWRUNNER_SET and "The pitch is decided" in P.SHOWRUNNER_SET
    tz = {"premise": "What if rain fell upward for an hour?", "headline": "The Morning the Rain Let Go", "ladder": "SHM27"}
    sp = ROOM.forced_packaging({"premise": tz["premise"], "headline": "Every Pillow Just Left Earth", "title_candidates": ["What If Every Pillow Floated Away?", "The Hour Rain Fell Up"],
                                "promise": {"title": "What If Every Pillow Floated Away?", "thumb_text": "UP"}}, tz)
    assert sp["headline"] == "The Morning the Rain Let Go" and sp["title_candidates"] == ["The Hour Rain Fell Up"] and sp["promise"]["title"] == "The Morning the Rain Let Go"
    kept = ROOM.forced_packaging({"premise": tz["premise"], "headline": "Rain Falls Up", "title_candidates": ["Rain Falls Up"], "promise": {"title": "When Rain Falls Up"}}, tz)
    assert kept["headline"] == "Rain Falls Up" and kept["promise"]["title"] == "When Rain Falls Up"   # the showrunner's own words for THIS premise stay
    src = open(ROOM.__file__, encoding="utf-8").read()
    assert "P.SHOWRUNNER_SET if tz and tz.get(\"ladder\") else P.SHOWRUNNER" in src and "spine = forced_packaging(spine, tz)" in src


def test_m2_7_the_offline_writer_speaks_of_a_forced_pitch_and_the_probe_still_catches_a_title_of_another_subject(setting):
    """JOIN4 J1 (the desk's ruling: ruling 7 stays; the offline stand-in is mended). Ruling 7 gives a forced pitch the Short's headline; the stand-in
    writer narrated as for any pitch (and, asked to fix the opening, of a floating pillow), so the stand-in readers took the first long video after the
    trial for another video (contract:viewer_probe; the rehearsal RED on cbff509, id EP202612111441). A writer handed a forced pitch begins on the Short's
    line and says its title in the first 30 s; and the line-up still fails a title of another subject than the narration (the probe is not blinded)."""
    from whatifs import ladder as LAD
    from whatifs.org import layman as LAY
    for k, v in (("LADDER_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("OWNER_NEXT_PREMISE", ""), ("LAYMAN_ON", "TRUE"), ("LAYMAN_PROBE_ON", "TRUE")): setting(k, v)
    title, line = "What If a Tiny Rain Appeared on Your Table?", "A tiny rain landed on your table."
    free = json.loads(FK.fake_reply("writer", "Write the narration."))["script"]                     # no forced pitch: the stand-in as before
    core.store().append(LAD.TAB, [{"id": "SHJ41", "premise": "What if rain fell upward for an hour?", "title": title, "state": "PROMOTED", "hook_line": line}])
    assert LAD.pitch()["ladder"] == "SHJ41"
    forced = json.loads(FK.fake_reply("writer", "Write the narration."))["script"]
    spoken = [re.sub(r"^\s*(\[[^\]]*\]\s*)+", "", x) for x in forced.splitlines() if x.strip() and not x.startswith(("## BEAT", "[pause"))]
    assert spoken[:2] == [line, title] and forced.replace(f"[DIRECTOR] [tension] {line}\n[DIRECTOR] [tension] {title}\n", "") == free, spoken[:3]      # only the opening is new
    fix = json.loads(FK.fake_reply("writer", "MANDATORY FIX (RETENTION FIX): cold open: ...\nNARRATION:\n" + forced + "\nRewrite the full narration."))["script"]
    assert "pillow" not in fix.lower() and [x for x in fix.splitlines() if x.strip() and not x.startswith("## BEAT")][0].endswith(line), fix[:300]
    assert LAY.probe("S-J41", title, None, forced, "EPJ41")["status"] == "pass"                       # its own title: both stand-in readers pick it
    other = LAY.probe("S-J41", "What If Every Pillow Floated Away At Once?", None, forced, "EPJ41")    # a title of another subject than the narration ...
    assert other["status"] == "fail" and ("could not tell" in other["why"] or "another video" in other["why"]), other      # ... is still caught offline


# ------------------------------------------------------------------ M5 (his item 638): the research job never attempts what it cannot do
# Its one command, `python -m whatifs.cli research`, is a D2 run (runner.work). Read 11 Dec: no road from it reaches builds.merge_pr, dispatch,
# close_pr or request_build. Its EXECUTE step hands only D2's tickets to the engine (a ticket has exactly one addressee: memos.write), and a code
# ticket of D2 is refused by _plan_build before any start ("a code change is built by Operations"); the merge lives only in the tick's pass
# (execute.reconcile -> _verify_build), his tap (builds.tap) and a card's default (notify.tick -> expire_defaults). Nothing was built for M5:
# this test fails the day such a call is made from the research entry point.
_NEW_TEST = {"filename": "tests/test_pause.py", "status": "added", "additions": 30, "deletions": 0, "patch": "+import pytest" + chr(10) + "+def test_a_missing_pause_fails(): pass" + chr(10)}
_BUILD = {"spec": "Add a check that measures the silence before each punchline and fails the final gate when it is under the bar.", "files": ["whatifs/contract.py"],
          "tests_to_add": ["a test that fails when the pause before a punchline is missing"], "acceptance": "the new check is in the matrix and green"}


def _code_ticket(to, subject):
    from whatifs.org import memos as MEM
    return MEM.write({"type": "ticket", "from_dept": "C", "to_depts": [to], "subject": subject,
                      "body": {"lever_class": "E", "target": "code:pause-check", "value": dict(_BUILD), "acceptance_test": "the next video passes its check with the new value",
                               "rollback": "put the earlier value back"}, "done_when": "the change is verified by later evidence or rolled back"})


def test_m5_the_research_job_has_no_road_to_a_merge_or_a_build_start_and_the_tick_merges_on_its_pass(monkeypatch, setting):
    import datetime as dt, sys
    import requests
    from whatifs import builds as BLD, cli, notify as NT, research as RS
    from whatifs.org import execute as EXE, memos as MEM
    calls, net, pr = [], [], {}
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": calls.append(("dispatch", wf)) or True)
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": (calls.append(("merge", str(n))), pr.setdefault(str(n), {}).update(merged=True, merge_sha="abc123def4567"))[0] or (True, f"merged #{n}"))
    monkeypatch.setattr(BLD, "close_pr", lambda n: calls.append(("close", str(n))) or True)
    monkeypatch.setattr(BLD, "pr_state", lambda n: dict({"checks": "pending", "merged": False, "head": "h1", "state": "open", "merge_sha": "", "cross": False}, **pr.get(str(n), {})))
    monkeypatch.setattr(BLD, "pr_files", lambda n: [dict(_NEW_TEST)]); monkeypatch.setattr(BLD, "commit_state", lambda sha: "pending")
    def _no_net(self, method, url, *a, **k):
        net.append((str(method).upper(), str(url))); raise requests.ConnectionError("no network in this test")
    monkeypatch.setattr(requests.Session, "request", _no_net)                                 # a raw call to GitHub (or anywhere) is caught too
    for k in ("GH_MERGE_TOKEN", "GH_ACTIONS_TOKEN", "GH_TOKEN"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GH_REPO", "owner/repo"); monkeypatch.setenv("GH_MERGE_TOKEN", "merge-token-of-the-tick"); setting("AUTO_MERGE_TWEAKS_ON", "TRUE")
    t1 = _code_ticket("D12", "Add a sound check for the pause before a punchline"); EXE.apply(MEM.get(t1["id"]))      # the tick's D12 run started a build
    BLD.build_ready("41", "feature", "", EXE._get(t1["id"], core.store())["request_id"]); pr["41"] = {"checks": "green"}      # its pull request: open, every check green, inside the scope
    aid = BLD.build_ready("42", "tweak"); core.store().update("Owner_Actions", "id", aid, {"expires_at": core.iso(core.now_utc() - dt.timedelta(hours=1))})      # a tweak's card past its auto-merge time (DASH1 L: by an hour - a running pipeline's card; one 48 hours late is one the pause left, which never merges by itself)
    t2 = _code_ticket("D2", "Add a sound check for the breath before a reveal")                 # a code ticket in D2's own inbox
    st = core.store(); row1, led1, cards, n = dict(EXE._get(t1["id"], st)), [r for r in st.rows("Lever_Changes") if r["ticket_id"] == t1["id"]], st.rows("Owner_Actions"), len(calls)
    assert row1["state"] == "pr_open" and calls == [("dispatch", "claude-build.yml")]
    monkeypatch.delenv("GH_MERGE_TOKEN"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "run-token-read-only")      # research.yml: its own read-only token, no merge token
    monkeypatch.setattr(RS, "main", lambda: {}); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "research"]); cli.main()
    st = core.store()
    assert calls[n:] == [] and not [c for c in net if "github" in c[1]], (calls[n:], net)      # no merge, no start, no close - not even a GitHub read
    assert EXE._get(t1["id"], st) == row1 and [r for r in st.rows("Lever_Changes") if r["ticket_id"] == t1["id"]] == led1      # the tick's row: exactly as it was
    assert st.rows("Owner_Actions") == cards                                                    # nothing reaches him: no card, no WhatsApp line, no panel line
    r2 = EXE._get(t2["id"], st); assert r2["state"] == "refused" and "a code change is built by Operations" in r2["note"] and not r2["request_id"]      # the road was walked, and ends before GitHub
    monkeypatch.delenv("GH_ACTIONS_TOKEN"); monkeypatch.setenv("GH_MERGE_TOKEN", "merge-token-of-the-tick")      # the tick, with the merge token
    T = core.now_utc(); EXE.engine_tick(now=T); EXE.engine_tick(now=T + dt.timedelta(hours=1)); NT.expire_defaults()
    assert [c for c in calls if c[0] == "merge"] == [("merge", "41"), ("merge", "42")] and EXE._get(t1["id"], core.store())["state"] == "merged"      # each merged once, by the tick
    assert "merge_failed" not in [r["action"] for r in core.store().rows("Lever_Changes") if r["ticket_id"] == t1["id"]]
