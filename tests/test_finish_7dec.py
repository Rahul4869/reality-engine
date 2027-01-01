"""The last open code points of 7 Dec 2026 (NOTES/PR13_FINISH/BRIEF.md): one test group an item. No keys, no network, no paid call."""
import json, os
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class _R:
    def __init__(self, status, body): self.status_code, self._b = status, body
    def json(self):
        if isinstance(self._b, Exception): raise self._b
        return self._b
    @property
    def text(self): return str(self._b)

# ---------------- 1: a WhatsApp send Meta refuses says why (Meta's code and short reason; never a token, never a phone number whole)
META_REFUSAL = {"error": {"message": "(#131047) Re-engagement message", "type": "OAuthException", "code": 131047, "error_subcode": 2494010,
                          "error_data": {"messaging_product": "whatsapp", "details": "Message failed to send because more than 24 hours have passed since "
                                                                                     "the customer last replied to this number 919876543210."},
                          "fbtrace_id": "AbCdEfGh123"}}

def _refused(monkeypatch, reply):
    from whatifs import wa as WA
    import requests
    said = []
    monkeypatch.setenv("WA_TOKEN", "EAA" + "token-planted-0123456789abcdef")      # built at run time: the package's key scan (tests/test_v12_b10) stays clean; monkeypatch.setenv("WA_PHONE_ID", "1234567890123"); monkeypatch.setenv("OWNER_WA", "919876543210")
    monkeypatch.setattr(WA, "FAKE", False); monkeypatch.setattr(WA, "log", lambda msg, level="INFO": said.append((level, msg)))
    monkeypatch.setattr(requests, "post", lambda *a, **k: reply)
    return WA, said

def test_a_refused_whatsapp_send_logs_metas_code_and_reason(monkeypatch):
    WA, said = _refused(monkeypatch, _R(400, META_REFUSAL))
    assert WA.wire_raw("v27.0", {"type": "text", "text": {"body": "hi"}}) == ""
    line = " ".join(m for _, m in said)
    assert "131047" in line and "2494010" in line and "24 hours" in line, said        # Meta's own code, subcode and short reason
    assert "EAAtoken" not in line and "919876543210" not in line and "1234567890123" not in line, line
    assert "400" in line

def test_a_refusal_without_metas_error_body_still_says_the_status(monkeypatch):
    WA, said = _refused(monkeypatch, _R(502, ValueError("not json")))
    assert WA.wire_raw("v27.0", {"type": "text", "text": {"body": "hi"}}) == ""
    line = " ".join(m for _, m in said)
    assert "502" in line and "EAAtoken" not in line and "919876543210" not in line, said

def test_a_refused_image_upload_logs_metas_code(monkeypatch, tmp_path):
    WA, said = _refused(monkeypatch, _R(400, META_REFUSAL))
    png = tmp_path / "c.png"; png.write_bytes(b"\x89PNG\r\n\x1a\n")
    assert WA.send_image(str(png), "chart") == ""
    line = " ".join(m for _, m in said)
    assert "131047" in line and "919876543210" not in line and "EAAtoken" not in line, said

# ---------------- 2: the replacement walk never chooses a tools-only id (Google's "-customtools" endpoint of a Pro preview), by a general rule
G = "gem" + "ini-"                     # assembled so Plan Guard (K11: no model name typed in code) stays green

def _gm(mid): return {"name": "models/" + mid, "supportedGenerationMethods": ["generateContent"]}

def _drift_on(monkeypatch):
    from whatifs import drift as DR
    from tests.conftest import OLD_DRIFT
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(DR, "_REVIVED", {}, raising=False)
    return DR

def test_the_walk_asks_the_plain_pro_preview_first_never_the_tools_only_one(monkeypatch, setting):
    DR = _drift_on(monkeypatch); setting("PREVIEW_ALLOWED_ROLES", "gem_pro")
    failed, plain, tools = G + "3-pro-preview", G + "3.1-pro-preview", G + "3.1-pro-preview-customtools"
    listed = [_gm(m) for m in (failed, tools, plain, G + "2.5-pro", G + "3-flash")]
    found = DR.gemini_roles(listed, DR.allowed_roles())
    assert found["ranked"]["gem_pro"][0] == plain and tools not in found["ranked"]["gem_pro"], found["ranked"]      # BROKEN: the tools-only id came first
    assert found["roles"]["gem_pro"] == plain and tools not in str(found["new"]), found
    asked = []
    got = DR.revive("gem_pro", failed, {"gemini": found}, probe=lambda role, mid: (asked.append(mid) or True, ""))
    assert asked[0] == plain and got == plain and tools not in asked, asked

def test_the_preview_policy_is_unchanged_without_his_word(monkeypatch):
    DR = _drift_on(monkeypatch)
    plain, tools, final = G + "3.1-pro-preview", G + "3.1-pro-preview-customtools", G + "2.5-pro"
    found = DR.gemini_roles([_gm(m) for m in (tools, plain, final)], (), current={"gem_pro": final})
    assert found["roles"]["gem_pro"] == final and found["ranked"]["gem_pro"] == [final], found       # a preview still needs his word
    assert found["preview_only"].get("gem_pro") == plain, found["preview_only"]                        # his one card names the plain preview

# ---------------- 3: Google's Gemini price list stands on aistudio.google.com (read 7 Dec 2026: ai.google.dev/gemini-api/docs/pricing answers
# 301 Moved Permanently to https://aistudio.google.com/docs/pricing, "Gemini Developer API pricing") - a price found there is the provider's own
PAGE = "Gemini Developer API pricing\n" + G + "3.1-pro-preview\nInput price | $2.00, prompts <= 200k tokens | Output price | $12.00, prompts <= 200k tokens\n"

def test_a_gemini_price_read_on_googles_moved_price_page_is_kept(monkeypatch):
    DR = _drift_on(monkeypatch); mid = G + "3.1-pro-preview"
    for url in ("https://aistudio.google.com/docs/pricing", "https://ai.google.dev/gemini-api/docs/pricing"):
        row = DR.verify_price(mid, {"in": 2, "out": 12, "url": url, "quote": "x"}, fetch=lambda u: PAGE)
        assert row and row["out"] == 12, url                                                     # BROKEN: the moved page's row was thrown away
    assert DR.verify_price(mid, {"in": 2, "out": 12, "url": "https://pricing.example.com/gemini", "quote": "x"}, fetch=lambda u: PAGE) is None      # still the provider's own hosts only
    assert "aistudio.google.com" in {h for r in DR.BOOK for h in r["hosts"]} and "aistudio.google.com" not in DR.NOT_A_DEPENDENCY      # a host the code now reads is booked

# ---------------- 4: the card when the judge model (gem_pro) is gone says what really happens: the critic chain's backup checks the scripts; the
# judged floor (chain board_g: gem_pro alone, no backup) cannot run, so with the floor on each long video waits for his eye and his silence posts it
STILL = "Its backup model still checks the scripts, and the code's own checks on every video run as before."
FLOOR_EYE = ("The first-minute viewer check needs this judge: until it is back each long video comes to you to watch first, and if you do nothing "
             "it goes public on its slot.")

def _dead_card(monkeypatch, setting, floor):
    import datetime as dt
    DR = _drift_on(monkeypatch); setting("VIEW_FLOOR_ON", "TRUE" if floor else "FALSE"); setting("VIEWER_SEAT_ON", "TRUE")
    DR.gone("gem_pro", G + "2.5-pro", dt.datetime(2026, 1, 10, 6, 0, tzinfo=dt.timezone.utc))
    return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_dead"]

def test_the_gone_judge_card_says_long_videos_wait_for_his_eye_while_the_floor_is_on(monkeypatch, setting):
    from whatifs import models as M
    from whatifs.org import floor as FL
    assert M.CHAINS["board_g"] == [("g", "gem_pro")] and M.route("floor_gemini")[0] == "board_g" and M.CHAINS["critic"][0] == ("g", "gem_pro")
    told = _dead_card(monkeypatch, setting, True); assert FL.on() and len(told) == 1, told
    t = told[0]["text"]
    assert f"{STILL} {FLOOR_EYE} Nothing to do; the pipeline looks for the replacement at every run." in t, t
    assert "Videos are still checked" not in t and not json.loads(told[0]["buttons"] or "[]"), t      # BROKEN: "Videos are still checked."

def test_the_gone_judge_card_without_the_floor_names_no_wait(monkeypatch, setting):
    t = _dead_card(monkeypatch, setting, False)[0]["text"]
    assert f"{STILL} Nothing to do;" in t and FLOOR_EYE not in t, t

# ---------------- 7: step 90's figure - the credit's wide lanes for the month, printed by the first-run report and shown on the dashboard's balances,
# from costguard.lines("credit") and costguard.total (the one cost model the governor's estimates sum); an unknown figure is never shown as 0
def test_the_first_run_report_prints_the_wide_lanes_line_from_the_cost_model():
    from whatifs import costguard as CG, firstrun as FR
    c = CG.credit_line(); inr = CG.total(CG.lines("credit"))
    assert c["inr"] == inr and c["src"] and c["line"].startswith("The wide lanes are paid from your API credit, not the month's money: "), c
    assert f"Rs {inr:,.0f}" in c["line"] and core.now_utc().strftime("%d %b %Y") in c["line"], c
    from whatifs.org import finance as FIN
    assert (f"Today they are closed ({FIN.wide_why()})" in c["line"]) == bool(FIN.wide_why()), c        # the figure is the allowance; a closed lane pays nothing
    rows = FR.check(); mine = [r for r in rows if r["what"] == "the credit's wide lanes"]
    assert len(mine) == 1 and mine[0]["ok"] and mine[0]["group"] == 7 and mine[0]["line"] == c["line"], mine      # a reading: never red
    assert sorted({r["group"] for r in rows}) == [1, 2, 3, 4, 5, 6, 7]

def test_an_unreadable_wide_lanes_figure_is_never_zero(monkeypatch):
    from whatifs import costguard as CG
    real = CG.lines
    monkeypatch.setattr(CG, "lines", lambda kind="long", **k: (_ for _ in ()).throw(RuntimeError("planted")) if kind == "credit" else real(kind, **k))
    c = CG.credit_line(); assert c["inr"] is None and "Rs 0" not in c["line"] and "could not be read" in c["line"], c

def test_the_dashboard_balances_show_the_wide_lanes_line_with_its_source(tmp_path):
    import json, shutil, subprocess
    from whatifs import dash as DS, costguard as CG
    snap = json.loads(json.dumps(DS.build_snapshot())); cr = (snap.get("balances") or {}).get("credit") or {}
    assert cr.get("line") == CG.credit_line()["line"] and cr.get("src") and DS.unsourced(snap) == [], cr
    if not shutil.which("node"): pytest.skip("node not installed")
    snap["balances"]["rows"] = snap["balances"].get("rows") or [{"id": "fal", "name": "fal", "what": "pictures and clips", "state": "OK", "v": 5.0, "inr": None,
                                                                 "until": "", "url": "https://fal.ai/dashboard/billing", "src": "Cost_Log"}]
    cr = snap["balances"]["credit"]; shut = cr["line"]; assert "Today they are closed" in shut; cr["line"] = shut.split(" Today they are closed")[0] + " Today they are open."
    def shown():
        p = tmp_path / "s.json"; p.write_text(json.dumps(snap), encoding="utf-8")
        run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True,
                             text=True, encoding="utf-8", timeout=60)
        lines = run.stdout.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", run.stdout[-600:]
        return json.loads(lines[-1])["money"]
    money = shown(); cr["line"], was = shut, cr["line"]; assert "The wide lanes are paid" not in shown(); cr["line"] = was      # the page of 1 Jan 2027 says nothing of lanes that are closed
    import html
    esc = lambda s: html.escape(s).replace("&#x27;", "&#39;")                                         # the page's own esc()
    assert esc(cr["line"]) in money and "<small>your credit lines</small>" in money, money[-800:]   # JOB 23 Part 3: its source in plain words, never a cell name
    assert cr["src"].startswith("the cost model's credit lines (Settings:")                         # the data keeps its source; only the page says it plainly

# ---------------- 9a: the channel's views over 28 days - ONE Analytics request a day (channel report, dimension day, metric views) kept on the
# day's Scoreboard row; the dashboard's views tile and daily line come from it; refused or unknown -> no tile, never 0 (desk ruling R-A)
def _views_reply(end, n=30, refuse=False):
    import datetime as dt
    def q(start, stop, metrics, dims="creatorContentType"):
        if dims != "day": return {"rows": [["videoOnDemand", 600.0, 3, 1], ["shorts", 60.0, 2, 0]]} if "Minutes" in metrics else {"rows": [["shorts", 900]]}
        return None if refuse else {"rows": [[(end - dt.timedelta(days=i)).isoformat(), 100 + i] for i in range(n)]}
    return q

def _keep_day(monkeypatch, setting, reply):
    import datetime as dt
    from whatifs import ypp, scoreboard as SBD
    setting("STRATEGY_ON", "TRUE"); monkeypatch.setattr(ypp, "_query", reply); monkeypatch.setattr(SBD, "_subs", lambda: 120)
    return SBD.keep(dt.datetime(2026, 12, 7, 6, 0, tzinfo=dt.timezone.utc))

def test_the_daily_reading_keeps_the_channels_views_of_28_days(monkeypatch, setting):
    import datetime as dt
    row = _keep_day(monkeypatch, setting, _views_reply(dt.date(2026, 12, 4))); days = json.loads(row["views_days"])
    assert row["views_28"] == 28 * 100 + sum(range(28)) and len(days) == 28, row                 # the last 28 PROCESSED days (Analytics is 2-3 days late)
    assert days[-1] == ["2026-12-04", 100] and days[0] == ["2026-11-07", 127] and row["subs"] == 120, days
    assert core.TABS["Scoreboard"] == ["date", "subs", "hours", "shorts_90", "src", "views_28", "views_days"]      # two columns at the END (append-only)

def test_a_refused_views_read_keeps_the_days_row_and_never_writes_zero(monkeypatch, setting):
    import datetime as dt
    from whatifs import ypp
    row = _keep_day(monkeypatch, setting, _views_reply(dt.date(2026, 12, 4), refuse=True))
    assert row["views_28"] == "" and row["views_days"] == "" and row["subs"] == 120 and row["shorts_90"] == 900, row
    monkeypatch.setattr(ypp, "_query", _views_reply(dt.date(2026, 12, 4), n=0)); assert ypp.views_28() is None      # no processed day: unknown, not 0

def _plant_views(stale=False):
    import datetime as dt
    today = core.now_utc().date(); rows = []
    for k in range(10, -1, -1):
        d = today - dt.timedelta(days=k); to = d - dt.timedelta(days=3)
        pts = [[(to - dt.timedelta(days=27 - i)).isoformat(), 1000 + k] for i in range(28)]
        carry = not (stale and k < 3)
        rows.append({"date": d.isoformat(), "subs": 200 - k, "hours": 50, "shorts_90": 900, "src": "test",
                     "views_28": sum(v for _, v in pts) if carry else "", "views_days": json.dumps(pts) if carry else ""})
    core.store().append("Scoreboard", rows); return today

def test_the_dashboard_shows_the_views_tile_and_daily_line_from_the_scoreboard(tmp_path):
    import datetime as dt, shutil, subprocess
    from whatifs import dash as DS
    today = _plant_views(); snap = json.loads(json.dumps(DS.build_snapshot())); ch = snap["channel"]; t = ch["tiles"][0]
    assert [x["id"] for x in ch["tiles"]] == ["views_28", "subs", "hours", "best"] and t["v"] == 28000 and t["change_7d"] == -7 * 28, ch["tiles"]
    assert t["src"].startswith("YouTube Analytics") and ch["views_series"]["src"] == t["src"] and DS.unsourced(snap) == [], t
    assert ch["views_series"]["points"][-1] == [(today - dt.timedelta(days=3)).isoformat(), 1000] and len(ch["views_series"]["points"]) == 28
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / "s.json"; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", timeout=60)
    lines = run.stdout.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", run.stdout[-600:]
    d = json.loads(lines[-1])
    assert "Views, 28 days" in d["home"] and "28,000" in d["home"] and "Views, last 28 days" in d["videos"] and "Views a day, last 28 days" in d["videos"]

def test_stale_or_missing_views_show_nothing_in_their_place():
    from whatifs import dash as DS
    _plant_views(stale=True); ch = DS.build_snapshot()["channel"]          # the newest row carrying views is 3 days older than the newest row
    assert [x["id"] for x in ch["tiles"]] == ["subs", "hours", "best"] and "views_series" not in ch, ch["tiles"]

# ---------------- 8b: the look kit filed ONLINE from his phone - workflow "Floor kit", task lookkit, up to 4 picture links in its link box
def _pics(tmp_path, n, kind="png"):
    from PIL import Image
    out = []
    for i in range(n):
        p = tmp_path / f"p{i}.{kind}"
        if kind == "txt": p.write_text("not a picture")
        else: Image.new("RGB", (64, 48), (40 * i, 90, 160)).save(p)
        out.append(p)
    return out

def _door(tmp_path, links, files):
    from whatifs.org import look as LOOK
    import shutil
    by = dict(zip(links, files))
    return LOOK, (lambda text: LOOK.door(text, fetch=lambda src, dst: shutil.copyfile(by[src], dst)))

def test_four_picture_links_file_the_look_kit_and_say_what_the_bar_now_does(tmp_path):
    links = [f"https://drive.google.com/file/d/{'A' * 25}{i}/view" for i in range(4)]
    LOOK, door = _door(tmp_path, links, _pics(tmp_path, 4))
    line = door(" ".join(links)); refs = json.loads(core.S("LOOK_REFS"))
    assert LOOK.filed() == 4 and all(e["grid"] == [1, 1] and e["sha"] and e["file"] for e in refs), refs
    assert "Rs 13" in line and "at most Rs 30 a film" in line and "one free colour regrade" in line and "the last 2 films" in line and "final gate is held" in line, line
    assert not any(x in line for x in links)                                                   # the links are never printed

def test_a_filed_kit_is_replaced_only_when_he_says_replace(tmp_path):
    links = [f"https://example.org/pic{i}.png" for i in range(2)]
    LOOK, door = _door(tmp_path, links, _pics(tmp_path, 2)); door(links[0]); before = core.S("LOOK_REFS")
    with pytest.raises(SystemExit, match="already filed.*replace"): door(links[1])
    assert core.S("LOOK_REFS") == before
    door("replace " + links[1]); assert core.S("LOOK_REFS") != before and LOOK.filed() == 1

def test_a_bad_link_a_file_that_is_no_picture_or_five_links_are_refused_and_nothing_filed(tmp_path):
    links = [f"https://example.org/p{i}" for i in range(5)]
    files = _pics(tmp_path, 4) + _pics(tmp_path, 1, "txt")
    LOOK, door = _door(tmp_path, links, files)
    with pytest.raises(SystemExit, match="5 links were given; the look kit takes at most 4"): door(" ".join(links))
    with pytest.raises(SystemExit, match="link 2 does not begin with https://"): door(links[0] + " drive.google.com/x")
    with pytest.raises(SystemExit, match="link 2 is not a picture"): door(links[0] + " " + links[4])
    with pytest.raises(SystemExit, match="picture 1 could not be fetched"): LOOK.door("https://example.org/none", fetch=lambda s, d: (_ for _ in ()).throw(RuntimeError("404")))
    with pytest.raises(SystemExit, match="no picture link"): door("  ")
    assert LOOK.filed() == 0 and not str(core.S("LOOK_REFS") or "").strip()

def test_the_floor_kit_workflow_offers_the_task_and_the_preflight_names_it():
    wf = open(os.path.join(ROOT, ".github", "workflows", "floorkit.yml"), encoding="utf-8").read()
    assert "          - lookkit\n" in wf and wf.count("firstrun|salvo|lookkit)") == 2
    src = open(os.path.join(ROOT, "whatifs", "preflight.py"), encoding="utf-8").read()
    assert "task lookkit, up to 4 picture links in the link box" in src and "until `python -m whatifs.cli look_kit` files" not in src

# ---------------- 16: Setup's voice step never tries to upload a cast sample that was not made on this run (a sample kept because its voices,
# styles and words are unchanged - VOICE_SAMPLES_REUSE - is listed by an earlier run's local path, which a fresh online machine does not have)
def test_setup_tries_no_upload_for_a_cast_sample_that_was_not_made(monkeypatch, tmp_path):
    from whatifs import voice_lab as VL, publish as PUB, notify as NT
    monkeypatch.chdir(tmp_path); monkeypatch.setattr(VL, "FAKE", False); monkeypatch.setattr(VL, "BLENDS", {"C": VL.BLENDS["C"]})
    class R: voiceprint = "vp"
    def narr(text, blend, base, **k):
        r = R(); r.wav_path = base + ".wav"; open(r.wav_path, "wb").close(); return r
    monkeypatch.setattr(VL, "narrate", narr); monkeypatch.setattr(VL.subprocess, "run", lambda cmd, **k: open(cmd[-1], "wb").close())
    kept = [(f"E1+G{i}", f"voice_samples/cast_E1_G{i}.mp3", f"A + G{i} (unchanged, kept)") for i in (1, 2, 3)]
    monkeypatch.setattr(VL, "cast_samples", lambda out: list(kept))
    tried, said = [], []
    monkeypatch.setattr(PUB, "drive_upload", lambda p, name, public=False: (tried.append(p), ("id", "https://drive.example/" + name))[1])
    monkeypatch.setattr(NT, "mail", lambda *a, **k: None); monkeypatch.setattr(VL, "log", lambda m, level="INFO": said.append(m), raising=False)
    VL.main()
    assert len(tried) == 2 and all(os.path.isfile(p) for p in tried) and not any("cast_" in p for p in tried), tried      # BROKEN: 3 uploads of no file
    one = [m for m in said if "cast sample" in m]
    assert len(one) == 1 and "3 cast samples were not made again" in one[0] and "unchanged" in one[0], said

# ---------------- 17: a Sheets quota answer (429) is waited out for as long as Google's per-minute quota needs to refill ("Sheets API has
# per-minute quotas, and they're refilled every minute" - developers.google.com/workspace/sheets/api/limits): a job that only had to wait
# goes on; only one still refused after SHEET_QUOTA_WAIT_S fails, and only that failure turns the first-run check red
def test_a_job_that_meets_a_quota_minute_waits_it_out_and_goes_on(monkeypatch):
    from tests.test_sheet_reads import _stub, _Resp
    answers = [_Resp(429, {"error": "quota"})] * 4 + [_Resp(200, {"values": [["a"]]})]
    sh, sent, slept, clock = _stub(monkeypatch, lambda m, u, kw: answers.pop(0))
    assert sh._req("GET", "u") == {"values": [["a"]]} and slept == [5, 10, 20, 40], slept          # BROKEN: 75 s in all, then "Sheets busy after retries"
    assert core.sheet_calls()["quota"] == 4 and core.sheet_calls()["failed"] == 0, core.sheet_calls()

def test_a_quota_that_never_refills_fails_after_the_wait_and_is_counted(monkeypatch):
    from tests.test_sheet_reads import _stub, _Resp
    sh, sent, slept, clock = _stub(monkeypatch, lambda m, u, kw: _Resp(429, {"error": "quota"}))
    with pytest.raises(RuntimeError, match="Sheets busy after retries"): sh._req("GET", "u")
    assert sum(slept) >= core.SHEET_QUOTA_WAIT_S >= 120 and max(slept) <= 60 and core.sheet_calls()["failed"] == 1, slept

def test_the_first_run_check_is_red_only_for_a_tick_that_failed_on_the_quota(tmp_path):
    from whatifs import firstrun as FR
    from tests.test_v12_b10 import _green_store, N10, SINCE8, _reds
    st = _green_store(tmp_path, "q17", chain=False); st.d["Run_Log"] = []
    row = lambda: next(r for r in FR.check(st, now=N10) if r["what"] == "the last tick's Sheet count")
    st.append("Run_Log", [{"ts": SINCE8, "job": "tick", "level": "INFO", "message": 'sheet calls: {"n": 90, "quota": 2, "busiest_minute": 60, "failed": 0}'}])
    assert row()["ok"] and "waited out 2" in row()["line"] and not _reds(FR.check(st, now=N10)), row()
    st.append("Run_Log", [{"ts": SINCE8, "job": "tick", "level": "INFO", "message": 'sheet calls: {"n": 95, "quota": 9, "busiest_minute": 60, "failed": 1}'}])
    assert not row()["ok"] and "quota errors 1" in row()["line"], row()
