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
