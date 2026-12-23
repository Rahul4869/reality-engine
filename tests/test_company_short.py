"""COMPANY (the desk's list of 11 Dec 2026, NOTES/LIVE_AUDIT/COMPANY_S_BRIEF.md; the owner's item 625: "all the features would work harmoniously ...
like a company working"): every feature's work reaches the step of a Short that needs it. Each test names the line that writes the thing and proves
the next step reads it; each fails when the hand-over is taken out again."""
import json
from whatifs import core, formats as FMT, shorts2 as SH, models as MDL, fakes as FK
from whatifs.core import store

PREMISE = "What if the Moon left tonight?"


def _prompts(monkeypatch):
    """The Short writers' calls as write() sends them (each answered by the offline writer): [(system, prompt)]."""
    seen = []
    def many(jobs, workers=4):
        seen.extend((j["system"], j["prompt"]) for j in jobs)
        return [json.loads(FK.fake_reply("short_script", j["prompt"])) for j in jobs]
    monkeypatch.setattr(MDL, "ask_many", many)
    return seen


def _made(i, fmt="S1", premise="What if rain fell upward?", yt="", day="2026-12-0"):
    store().append("Specials", [{"ts": f"{day}{i}T10:00:00Z", "id": f"SHC{i}", "kind": "short", "format": fmt, "status": "POSTED", "made": f"{day}{i}T10:00:00Z",
                                 "premise": premise, "hook": "you_pov", "yt_id": yt, "script": f"line {i} one two three"}])


# ------------------------------------------------------------------ C2: the writer is told what the company knows
def test_the_writer_is_told_what_viewers_did_with_the_lines_of_the_last_two_shorts(monkeypatch):
    """C2 (a), audit S3: learning.teach_lines (the 7 d memo's lost and held lines, from tab Line_Marks) went only to the memo; the Short's writers now get
    the lines of the last two Shorts that have marks, in a capped block. A Short with no marks adds nothing (no 'not readable' noise)."""
    for i, y in enumerate(("yOLD", "yMID", "yNONE", "yNEW"), 1): _made(i, yt=y)
    store().append("Line_Marks", [{"yt_id": y, "mark": m, "start": s, "end": s + 3, "shot": "kling", "x": x, "rate": "0.01", "text": t}
                                  for y, m, s, x, t in (("yNEW", "lost", 6, 4.0, "the cups crack into pieces"), ("yNEW", "held", 12, 0.5, "your street folds in"),
                                                        ("yMID", "lost", 3, 3.0, "the radio says nobody knows"), ("yOLD", "lost", 9, 5.0, "an old line of an old Short"))])
    seen = _prompts(monkeypatch)
    SH.write({"premise": PREMISE, "origin": "bench"}, "S1", "you_pov", "SHC9", SH.history())
    p = seen[0][1]
    assert "WHAT VIEWERS DID WITH THE LINES OF THE LAST SHORTS" in p and "'the cups crack into pieces'" in p and "'your street folds in'" in p and "'the radio says nobody knows'" in p, p
    assert "an old line of an old Short" not in p and "not readable" not in p                                    # the last TWO Shorts with marks, nothing else
    assert "lost at 0:06-0:09 (a moving clip): 'the cups crack into pieces' - 4.0x its usual loss" in p and all(c.isprintable() for c in p.replace("\n", "")), p
    assert all(q[1] == p.replace("Variant 1 of", f"Variant {k + 1} of") for k, q in enumerate(seen))              # every variant hears the same


def test_the_writer_is_told_why_shorts_are_held_while_the_hold_is_open(monkeypatch):
    """C2 (b), audit S5: the short gate's problem memo (what _gate_memos writes, the memos _gate_settle closes) went to D13/D14 only; while it is open
    the next writers are told what held the Short, and once it is closed they are not."""
    from whatifs.org import memos as MEM
    emit = SH._gate_memos("SHC1")({"failed": [("short_story", "scene(s) 5 do not show the subject 'a tiny moon'")]}, None)
    m = MEM.write(emit[0])
    seen = _prompts(monkeypatch)
    SH.write({"premise": PREMISE, "origin": "bench"}, "A", "you_pov", "SHC9", [])
    assert m["status"] in MEM.LIVE and "WHY RECENT SHORTS WERE HELD" in seen[0][1] and "short_story" in seen[0][1] and "do not show the subject" in seen[0][1], seen[0][1]
    assert "WHY RECENT SHORTS WERE HELD" not in SH._company({"premise": PREMISE}, "SHC9", rs=[dict(x, status="resolved") for x in MEM.rows()])      # a closed hold is not told


def test_the_writer_is_told_his_notebook_the_techniques_that_fit_and_the_premises_demand(monkeypatch):
    """C2 (c), audit S8: his notebook and the technique cards that fit the premise reached only the long video's room, and pick_topic dropped the
    bench row's demand evidence; all three now reach the Short's writers, each capped, the whole block at most SH.COMPANY_MAX characters."""
    store().append("Craft_Notebook", [{"added": "2026-12-01", "note": "Open on the thing itself, never on a room", "priority": "5", "active": "TRUE"}])
    store().append("Technique_Library", [{"ts": "2026-12-01", "video_id": "v1", "hook_device": "a moon falling toward the lens", "first_3s_visual": "x", "status": "active",
                                          "applies_when": "moon, sun | shorts"},
                                         {"ts": "2026-12-01", "video_id": "v2", "hook_device": "a volcano card", "status": "active", "applies_when": "volcano | shorts"}])
    store().append("Premise_Bench", [{"bench_id": "BX1", "added": core.iso(), "status": "READY", "premise": PREMISE, "family": "F09_space", "combined": "8",
                                      "src": "outlier", "demand_json": json.dumps({"video_id": "abc", "multiple": 4.2})}])
    topic = SH.pick_topic(None)
    assert topic["premise"] == PREMISE and topic["demand"]["multiple"] == 4.2, topic                                 # pick_topic keeps the row's demand
    seen = _prompts(monkeypatch)
    SH.write(topic, "S1", "you_pov", "SHC9", [])
    p = seen[0][1]
    assert "Open on the thing itself" in p and "a moon falling toward the lens" in p and "a volcano card" not in p and "4.2 times" in p, p
    assert len(SH._company(topic, "SHC9")) <= SH.COMPANY_MAX
    store().append("Craft_Notebook", [{"added": "2026-12-01", "note": "x" * 3000, "priority": "9", "active": "TRUE"}])
    assert len(SH._company(topic, "SHC9")) <= SH.COMPANY_MAX                                                          # a long notebook never bloats the prompt


def test_the_weekly_technique_search_also_reads_short_videos_and_keeps_demand_to_the_long_ones(monkeypatch, setting):
    """C2 (d), audit S8: the weekly search asked YouTube for medium videos only. It now also reads TECHNIQUE_MAX_VIDEOS // 2 short ones (one more search),
    marks them, and both reach the one extraction call; only the long ones are ranked into Demand_Signals (the bench's demand), as before."""
    from whatifs import craft as CR
    calls = []
    def yt(path, params):
        calls.append((path, dict(params)))
        if path == "search": return {"items": [{"id": {"videoId": f"{params['videoDuration']}{k}"}} for k in range(params["maxResults"])]}
        if path == "videos": return {"items": [{"id": i, "snippet": {"title": f"t {i}", "channelTitle": "c", "description": "d", "channelId": "UCx", "publishedAt": "2026-12-01T00:00:00Z"},
                                               "statistics": {"viewCount": "900000"}} for i in params["id"].split(",")]}
        return {"items": []}
    monkeypatch.setattr(CR, "FAKE", False); monkeypatch.setattr(CR, "_yt", yt); monkeypatch.setattr(CR, "channel_median", lambda cid, n=15: 1000.0)
    n = core.S("TECHNIQUE_MAX_VIDEOS", int)
    vids = CR.fetch_videos()
    searches = [p for path, p in calls if path == "search"]
    assert [(s["videoDuration"], s["maxResults"]) for s in searches] == [("medium", n), ("short", n // 2)], searches
    assert sum(1 for v in vids if v.get("form") == "short") == n // 2 and sum(1 for v in vids if v.get("form") != "short") == n
    sent = []
    monkeypatch.setattr(CR, "fetch_videos", lambda n=None: [dict(v) for v in vids])
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **k: (sent.append(system), {"observations": [{"video_id": "short0", "hook_device": "h"}]})[1])
    assert CR.research_techniques() == 1 and '"form": "short"' in sent[0] and "medium0" in sent[0]
    dem = {r["video_id"] for r in store().rows("Demand_Signals")}
    assert dem and not any(d.startswith("short") for d in dem), dem


# ------------------------------------------------------------------ C1: the format first, then a topic that fits it; B is a numbered series
def _bench(*rows):
    store().append("Premise_Bench", [{"bench_id": f"BF{i}", "added": core.iso(), "status": "READY", "premise": p, "family": fam, "combined": str(sc), "src": "original"}
                                     for i, (p, fam, sc) in enumerate(rows)])


PLACE = "What if you woke up on the far side of the Moon?"          # family F07_places: a place to live a day in (B)
THING = "What if a grain of sand weighed as much as a mountain?"    # family F03_scale: a thing that arrives in your world (A)


def test_run_draws_the_format_first_and_hands_it_to_the_topic_pick(monkeypatch):
    """C1 (audit S2, S-a): run() picked the topic and only then drew the format, blind to it (shorts2.py:830). The format is drawn first and pick_topic
    reads it. Here the pick finds nothing, so nothing is paid."""
    got = []
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(): "B")
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: got.append(fmt))
    r = SH.run(force=True, publish=False, now=core.now_utc())
    assert (r["ok"], r["skipped"]) == (False, "no topic") and got == ["B"], (r, got)      # FOREVER 5: the answer also says why


def test_the_topic_fits_the_format_by_its_bench_family_else_the_top_premise_is_kept_and_said(monkeypatch):
    """C1: for A and for a new B series, the best unused premise that FITS the format - the bench row's family tells it (formats.SHORTS "fits"); a row
    whose family tells nothing keeps its place; when nothing fits, the top premise is kept and the log says so. S1-S3 pick as before."""
    _bench((PLACE, "F07_places", 9), (THING, "F03_scale", 8), ("What if a stranger asked you this?", "", 7))
    assert SH.pick_topic(None, None, "B")["premise"] == PLACE and SH.pick_topic(None, None, "A")["premise"] == THING
    assert SH.pick_topic()["premise"] == PLACE and SH.pick_topic(None, None, "S1")["premise"] == PLACE                    # no format, or one with no fit: the bench order
    said = []; monkeypatch.setattr(SH, "log", lambda msg, *a, **k: said.append(msg))
    store().update("Premise_Bench", "bench_id", "BF1", {"status": "USED"}); store().update("Premise_Bench", "bench_id", "BF2", {"status": "USED"})
    assert SH.pick_topic(None, None, "A")["premise"] == PLACE and any("fits format A" in m and "top premise" in m for m in said), said
    assert all(f in __import__("whatifs.data", fromlist=["x"]).FAMILIES for k in ("A", "B") for f in FMT.SHORTS[k]["fits"])


def test_t5_a_next_day_of_a_b_series_only_when_the_day_before_earned_it_at_its_48_hour_reading(monkeypatch, setting):
    """C1 (audit S2) + THIRD PR T5 (C-d, the desk's ruling): B's last line promises tomorrow; a next "Day n" of the same premise (shortab.day_of) is made
    only when the day before EARNED it at its 48-hour reading - the winner line already in the code (breakout.short_winner: SHORTS_BREAKOUT_X times the
    median of the other standalone Shorts at 48 hours, or SHORTS_WINNER_MIN_VIEWS while fewer than BREAKOUT_MIN_HISTORY of them). Otherwise (no reading
    yet, a 24-hour reading only, a reading above the usual but under the line) the next B Short is a new topic's Day 1. Up to SHORT_SERIES_DAYS_MAX
    parts. The writer is told the day and what yesterday promised. (Moved BY DESIGN: before T5 a part with no reading, or read above the usual, went on.)"""
    from whatifs import shortab as AB
    assert core.DEFAULTS["SHORT_SERIES_DAYS_MAX"][0] == "3" and "no benchmark" in core.DEFAULTS["SHORT_SERIES_DAYS_MAX"][1]
    _bench((PLACE, "F07_places", 9))
    store().append("Specials", [{"ts": "2026-12-01T10:00:00Z", "id": "SHB1", "kind": "short", "format": "B", "status": "POSTED", "made": "2026-12-01T10:00:00Z",
                                 "premise": PREMISE, "hook": "you_pov", "yt_id": "yB1", "script": "Your moon is gone this morning.\nAnd tomorrow, the sea will rise even higher."}])
    assert SH.pick_topic(None, None, "B")["premise"] == PLACE                                                                     # no reading yet: a new topic's Day 1
    store().append("Ladder", [{"id": k, "premise": "x", "state": "READ"} for k in ("SHB1", "SHO1", "SHO2", "SHO3")])
    store().append("Monitor48", [{"yt_id": y, "video_key": k, "kind": "short", "v24": v, "v48": v} for y, k, v in (("yo1", "SHO1", "900"), ("yo2", "SHO2", "1500"), ("yo3", "SHO3", "1200"))])
    store().append("Monitor48", [{"yt_id": "yB1", "video_key": "SHB1", "kind": "short", "v24": "5000", "v48": ""}])
    assert SH.pick_topic(None, None, "B")["premise"] == PLACE                                                                     # a 24-hour reading only: the 48-hour one decides
    store().update("Monitor48", "yt_id", "yB1", {"v48": "3000"}); assert SH.pick_topic(None, None, "B")["premise"] == PLACE       # above the usual 1,200 (of films YouTube tested), under 3 x 1,200: not earned
    store().update("Monitor48", "yt_id", "yB1", {"v48": "3600"}); t = SH.pick_topic(None, None, "B")                             # 3 x the usual: earned
    assert (t["premise"], t["series"], t["series_of"]) == (PREMISE, 2, "SHB1") and "sea will rise even higher" in t["yesterday"], t      # Day 2 of the same premise
    assert SH.pick_topic(None, None, "A")["premise"] == PLACE                                                                     # an A Short never continues a series
    seen = _prompts(monkeypatch)
    SH.write(t, "B", "you_pov", "SHC9", SH.history())
    assert "SERIES DAY: 2" in seen[0][1] and "YESTERDAY (DAY 1) ENDED ON: 'And tomorrow, the sea will rise even higher.'" in seen[0][1], seen[0][1]
    setting("BREAKOUT_MIN_HISTORY", "5"); assert SH.pick_topic(None, None, "B")["premise"] == PLACE                               # too few to compare: the line is 10,000 views
    store().update("Monitor48", "yt_id", "yB1", {"v48": "12000"}); assert SH.pick_topic(None, None, "B")["series"] == 2
    setting("BREAKOUT_MIN_HISTORY", "3")
    for i in (2, 3): store().append("Specials", [{"ts": f"2026-12-0{i + 2}T10:00:00Z", "id": f"SHB{i}", "kind": "short", "format": "B", "status": "POSTED", "made": f"2026-12-0{i + 2}T10:00:00Z",
                                                  "premise": PREMISE, "hook": "you_pov", "yt_id": f"yB{i}", "script": "x"}])
    store().append("Monitor48", [{"yt_id": "yB3", "video_key": "SHB3", "kind": "short", "v24": "", "v48": "5000"}]); store().append("Ladder", [{"id": "SHB3", "premise": "x", "state": "READ"}])
    assert AB.day_of(PREMISE) == 4 and SH.pick_topic(None, None, "B")["premise"] == PLACE                                          # three parts made: a new series starts
    setting("SHORT_SERIES_DAYS_MAX", "5"); t = SH.pick_topic(None, None, "B"); assert (t["series"], t["series_of"]) == (4, "SHB3"), t      # the cell decides; part 3 earned it
    store().update("Monitor48", "yt_id", "yB3", {"v48": "100"}); assert SH.pick_topic(None, None, "B")["premise"] == PLACE        # part 3 read under the line: a new topic's Day 1


def test_t5_ws5_every_short_is_its_own_story_against_the_last_ten_of_its_own_format_too(monkeypatch):
    """THIRD PR T5 (WS5, policy row 9: the format is the series frame, never the storyline): the likeness gate (formats.short_kept_report, its
    three-word phrases and its opener) compares a Short with the last ten Shorts of any format AND the last ten of its OWN format - SH.history keeps
    the last ten of any format first (the rotation reads its first two), then older Shorts of a format while it holds fewer than ten of it. Before T5 a
    B Short eleven Shorts back was never compared. The writers' instruction of every scenes format fixes its frame (beats, labels, the turn), never the
    events: two premises get the same format brief and only the premise names what happens."""
    def short(fmt, premise):
        return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n"))
    b0 = short("B", PREMISE)
    store().append("Specials", [{"ts": "2026-11-01T10:00:00Z", "id": "SHOLDB", "kind": "short", "format": "B", "status": "POSTED", "made": "2026-11-01T10:00:00Z",
                                 "premise": PREMISE, "hook": "you_pov", "script": FMT.short_text(b0)}])
    for i in range(10):
        store().append("Specials", [{"ts": f"2026-11-1{i}T10:00:00Z", "id": f"SHA{i}", "kind": "short", "format": "A", "status": "POSTED", "made": f"2026-11-1{i}T10:00:00Z",
                                     "premise": f"What if thing {i} arrived?", "hook": "you_pov", "script": f"Your kettle {i} sings a song nobody wrote number {i}."}])
    h = SH.history()
    assert [r["id"] for r in h[:10]] == [f"SHA{i}" for i in range(9, -1, -1)] and [r["id"] for r in h[10:]] == ["SHOLDB"], [r["id"] for r in h]
    again = FMT.short_kept_report(b0, "B", "", h)
    assert "SHOLDB" in again["alike"] and any("reads like Short SHOLDB" in p or "same three words as Short SHOLDB" in p for p in again["problems"]), again
    assert "SHOLDB" not in FMT.short_kept_report(b0, "B", "", h[:10])["alike"]                                   # the last ten of any format alone: never compared
    assert "SHOLDB" not in FMT.short_kept_report(short("A", PREMISE), "A", "", h)["alike"]                       # another format's old Short: the last ten of any format only
    for f in ("A", "B", "C"):
        one, two = FMT.short_brief(f, "you_pov", []), FMT.short_brief(f, "you_pov", [])
        assert one == two and PREMISE not in one and FMT.SHORT_BRIEF[f] in one, f                                # the frame only: the premise is the prompt's, never the brief's
