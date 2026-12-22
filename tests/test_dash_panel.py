"""Dashboard redesign (NOTES/DASHBOARD_REDESIGN/BRIEF.md, P2): the phone panel's sections in dash.py (channel, goal, videos, balances, events,
switches), the "I have recharged" tap, the switches the e-mails name, the one e-mail template, the four views and Home's height at a phone's width.
Proven in fake mode; the page is rendered by mission_control/render_check.mjs and, for its height, by a real headless browser."""
import datetime as dt, json, os, re, shutil, subprocess, tempfile, time
import pytest
from whatifs import core, dash as DS, notify as NT, publish as PUB

PAGE = "mission_control/mission_control.html"
VIEWS = ("home", "videos", "money", "more", "growth", "settled")      # JOB 23 Part 2: Growth and Settled join; More stays for the older page (NEEDS_LIST_ON off)
PANEL = ("channel", "goal", "videos", "balances", "events", "switches")

def _page():
    return open(PAGE, encoding="utf-8").read()

def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _day(n):
    return (core.now_utc() - dt.timedelta(days=n)).date().isoformat()

def _render(snap, tmp_path, name):
    """Each view's HTML from render_check (the fake page), as the face tests read it."""
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / f"{name}.json"; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", PAGE, str(p), "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    lines = run.stdout.strip().splitlines()
    assert run.returncode == 0 and lines and lines[0] == "ALL TABS RENDERED", (name, run.stdout[-800:], run.stderr[-400:])
    dumped = json.loads(lines[-1]); assert tuple(dumped) == VIEWS
    return dumped

def _rows(monkeypatch):
    """A channel with four daily readings, one public long video with its 72-hour views, one public Short not read yet, one Short not public,
    the next episode being voiced, two runs and one tap."""
    from whatifs import caretaker as CT
    st = core.store(); now = core.now_utc()
    st.append("Scoreboard", [{"date": _day(d), "subs": str(300 - 2 * d), "hours": str(1000 - 5 * d), "shorts_90": str(50000 - 100 * d), "src": "YouTube Analytics"} for d in (30, 14, 7, 0)])
    st.append("Episodes", [{"episode_id": "EP1", "yt_id": "v1", "slot_et": _iso(now - dt.timedelta(minutes=1)), "status": "LIVE", "title": "Your Phone Weighs 400 Kilos"},
                           {"episode_id": "EP2", "slot_et": _iso(now + dt.timedelta(hours=30)), "status": "VOICING", "title": "Rain That Falls Up"}])
    st.append("Analytics", [{"episode_id": "EP1", "yt_id": "v1", "views": "5200"}])
    st.append("Specials", [{"ts": _iso(now - dt.timedelta(days=1)), "id": "S1", "kind": "short", "title": "A Short That Is Public", "yt_id": "s1", "views_7d": "", "status": "POSTED"},
                           {"ts": _iso(now - dt.timedelta(hours=2)), "id": "S2", "kind": "short", "title": "Glass that bends", "yt_id": ""}])
    st.append("Dash_Acks", [{"ts": _iso(now - dt.timedelta(minutes=2)), "id": "k1", "verb": "PAUSE", "ok": "TRUE", "note": ""}])
    monkeypatch.setattr(CT, "last_runs", lambda: [{"workflow": "tick", "ok": True, "at": _iso(now - dt.timedelta(minutes=10))},
                                                 {"workflow": "learn", "ok": False, "at": _iso(now - dt.timedelta(minutes=5))}])

# ---------------- each section is built from its rows
def test_each_section_of_the_panel_is_built_from_its_rows(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("JUDGE_FROM", "2026-01-01T00:00:00Z"); _rows(monkeypatch)
    snap = DS.build_snapshot()
    tiles = {t["id"]: t for t in snap["channel"]["tiles"]}
    assert list(tiles) == ["subs", "hours", "best"] and "views_series" not in snap["channel"]      # R-A: no tile for a number the pipeline does not read
    assert (tiles["subs"]["v"], tiles["subs"]["change_7d"], tiles["hours"]["v"], tiles["hours"]["change_7d"]) == (300, 14.0, 1000.0, 35.0)
    assert (tiles["best"]["v"], tiles["best"]["title"]) == (5200.0, "Your Phone Weighs 400 Kilos")
    assert snap["channel"]["series"]["points"] == [[_day(14), 272], [_day(7), 286], [_day(0), 300]]                   # 28 days: the reading of day 30 is out
    goal = snap["goal"]
    assert [b["id"] for b in goal["bars"]] == ["subs", "hours", "shorts"] and [b["v"] for b in goal["bars"]] == [300, 1000.0, 50000]
    assert all(b["of"] > 0 and b["src"] == "Scoreboard" for b in goal["bars"]) and goal["income"] == {"inr": 0, "src": "Revenue_Log", "earning": False}
    v = snap["videos"]
    assert v["next"]["episode"] == "EP2" and [s["name"] for s in v["next"]["steps"]] == list(DS._STEPS)
    assert [s["state"] for s in v["next"]["steps"]] == ["done", "now", "", "", "", ""]                                      # VOICING: written, now voiced
    assert [(r["id"], r["kind"], r["views"], r["verdict"]) for r in v["recent"]] == [("EP1", "long", 5200.0, "Too early"), ("S1", "short", None, "Waiting")]      # item 1073: EP1 is a minute old
    assert "Glass that bends" not in json.dumps(snap)                                                                       # a Short not public is not shown
    assert set(v["month"]) == {"long", "shorts", "src"} and all(isinstance(v["month"][k][n], int) for k in ("long", "shorts") for n in ("done", "plan"))
    assert [r["id"] for r in snap["balances"]["rows"]] == ["fal", "google", "claude", "github"]
    assert [e["text"] for e in snap["events"]["rows"]] == ["You tapped Pause: done.", "The daily learning had an error. It is tried again at its next run.",
                                                           "The regular check ran fine."]      # FACE2 T6 (moved): the tick is not half-hourly on GitHub
    assert snap["switches"] == {"affiliate_block": False, "auto_reload": False, "upload_lock": True, "skip_below_bar": False, "character_theater": False, "clip_sound": False}      # TOOLS S1: his clip-sound switch (off in the older tests: tests/conftest.py)

def test_the_word_never_stands_on_his_other_videos():
    """Moved by his item 1073 (22 Dec 2026): it was "against his own usual" - Strong, Good, Usual, Below; the niche's lines alone now (tests/test_tiny_numbers.py)."""
    o = lambda judged, views, newest: {"judged": judged, "views": views, "newest": newest}
    assert DS._verdict("short", o("untested", None, None)) == "Waiting" and DS._verdict("short", o("untested", None, 700)) == "Too early" and DS._verdict("short", o("old", 90000, 90000)) == ""
    assert [DS._verdict("short", o(*x)) for x in (("untested", 6, 6), ("tested", 900, 900), ("passed", 1500, 19999), ("tested", 950, 20000))] == ["Not tested yet", "Tested", "Passed the first test", "Hit"]
    assert DS._verdict("long", o("tested", 90000, 90000)) == "Tested"

def test_a_section_that_fails_says_so_and_the_snapshot_still_builds(monkeypatch, setting):
    _rows(monkeypatch)
    def boom(*a): raise RuntimeError("planted")
    monkeypatch.setattr(DS, "_channel", boom); monkeypatch.setattr(DS, "_balance_rows", boom)
    snap = DS.build_snapshot()
    assert snap["channel"] == {"empty": "Not available right now."} and snap["goal"]["bars"] and snap["videos"]["next"]
    assert snap["balances"]["rows"] == [] and snap["balances"]["reminder"] is None

def test_the_page_renders_with_any_section_missing_or_empty(monkeypatch, setting, tmp_path):
    """BRIEF (HONESTY): the page must render from a snapshot that lacks ANY section."""
    _rows(monkeypatch); base = json.loads(json.dumps(DS.build_snapshot()))
    for k in PANEL:
        for name, val in (("gone", None), ("empty", {"empty": "Not available right now (RuntimeError)."}), ("null", "null")):
            s = json.loads(json.dumps(base))
            if name == "gone": s.pop(k)
            else: s[k] = None if val == "null" else val
            _render(s, tmp_path, f"{k}_{name}")
    s = {k: v for k, v in base.items() if k not in PANEL}; d = _render(s, tmp_path, "none")
    assert "No channel numbers yet" in d["videos"]

# ---------------- honesty: no invented number; every number keeps its source
def test_a_channel_with_no_reading_says_no_data_yet_never_zero(monkeypatch, setting, tmp_path):
    from whatifs import caretaker as CT
    monkeypatch.setattr(CT, "last_runs", lambda: [])
    snap = json.loads(json.dumps(DS.build_snapshot()))
    tiles = {t["id"]: t for t in snap["channel"]["tiles"]}
    assert [tiles[k]["v"] for k in ("subs", "hours", "best")] == [None, None, None] and snap["goal"]["bars"] == []
    assert snap["channel"]["series"]["points"] == [] and snap["videos"]["recent"] == []
    d = _render(snap, tmp_path, "nodata")
    home = d["home"]; chan = home[home.index('data-anchor="channel"'):].split('<div class="blk', 1)[0]                     # the Channel tile, to the end of the tiles
    assert chan.count("no data yet") == 1 and '<b class="gbig" style="font-size:20px">0' not in chan                     # the subscribers line (a number the pipeline reads)
    assert "Views, 28 days" not in chan                                                                                     # R-A: nothing in the views' place
    assert "No data yet: it comes with the first daily reading." in d["home"]                                               # the goal tile
    assert "Views, last 28 days" not in d["videos"] and "Comes with the first daily reading" in d["videos"]

def test_the_views_tile_and_daily_line_are_drawn_only_when_the_snapshot_carries_them(tmp_path):
    """R-A (6 Dec): the same pattern as a row's `thumb` - drawn when carried; absent, or carried without its number, nothing in its place."""
    pts = [[_day(27 - i), 1000 + 40 * i] for i in range(28)]
    tile = {"id": "views_28", "label": "Views, last 28 days", "v": 48200, "change_7d": 6300, "unit": "", "src": "YouTube Analytics"}
    subs = {"id": "subs", "label": "Subscribers", "v": 214, "change_7d": 12, "unit": "", "src": "Scoreboard"}
    with_ = {"channel": {"name": "Your channel", "tiles": [tile, subs], "views_series": {"label": "Views a day, last 28 days", "src": "YouTube Analytics", "points": pts}}}
    d = _render(with_, tmp_path, "views_on")
    assert "Views, 28 days" in d["home"] and "48,200" in d["home"]
    assert "Views, last 28 days" in d["videos"] and "48,200" in d["videos"] and "Views a day, last 28 days" in d["videos"]
    assert d["videos"].count('class="spark"') == d["videos"].count("<h2>Channel</h2>") >= 1                                 # one line per Channel block: the views'
    for name, chan in (("views_none", {"tiles": [dict(tile, v=None), subs]}), ("views_absent", {"tiles": [subs]})):
        d = _render({"channel": dict(chan, name="Your channel")}, tmp_path, name)
        assert "Views" not in d["home"] and "Views" not in d["videos"] and "no data yet" not in d["videos"]

def test_the_sample_snapshot_carries_its_28_day_views():
    assert re.search(r'\{ id: "views_28", label: "Views, last 28 days", v: 48200, change_7d: 6300, unit: "", src: "YouTube Analytics" \}', open("mission_control/sample.js", encoding="utf-8").read())      # G2: the sample is a file of its own

def test_no_later_row_anywhere_on_the_page():
    """R-B (6 Dec): a control is shown when it works - no "Later" rows, no Monthly Sleep Session row."""
    page = _page()
    assert ">Later<" not in page and "Monthly Sleep Session" not in page and "Test & Compare reminder" not in page and "later release" not in page

def test_every_number_of_the_panel_has_its_source(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); _rows(monkeypatch)
    assert DS.unsourced(DS.panel({"acks": []})) == []
    assert DS.unsourced({"channel": {"tiles": [{"id": "x", "v": 5, "src": ""}]}}) == [{"id": "x", "v": 5, "src": ""}]          # planted
    real = DS._channel
    def planted():
        c = real(); c["tiles"].append({"id": "planted", "label": "Planted", "v": 7}); return c
    monkeypatch.setattr(DS, "_channel", planted); logged = []
    monkeypatch.setattr(DS, "log", lambda m, lv="INFO", *a, **k: logged.append((lv, m)))
    snap = DS.build_snapshot()
    assert "planted" not in [t["id"] for t in snap["channel"]["tiles"]] and any(lv == "ERROR" and "without a source" in m for lv, m in logged)

def test_no_secret_or_unreleased_text_reaches_the_panel(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); _rows(monkeypatch); key = "fal-PLANTED-0123456789abcdef"; monkeypatch.setenv("FAL_KEY", key)
    core.store().append("Episodes", [{"episode_id": "EP3", "slot_et": _iso(core.now_utc() + dt.timedelta(hours=2)), "status": "PLANNING", "title": f"A title with {key}"}])
    snap = DS.build_snapshot(); text = json.dumps({k: snap[k] for k in PANEL})
    assert key not in text and "***" in snap["videos"]["next"]["title"] and "Glass that bends" not in text
    page = _page()
    assert not re.search(r"sk-ant-|AIza[0-9A-Za-z_-]{20}|ghp_[0-9A-Za-z]{20}|-----BEGIN|fal-[0-9a-f]{8}|api[_-]?key\s*[:=]\s*[\"'][^\"']", page)
    assert not re.search(r"<script[^>]+src=|<link[^>]+href=\"https?:|@import|fetch\(\"https?:", page)                     # no outside request (CSP: inline only)

# ---------------- balances: rows, states and the reminder at their thresholds
def _bal(monkeypatch, fal=(5.0, 30.0), claude=(20.0, 40.0), gem=None, gh=None):
    from whatifs import governor as G, machine_time as MT, manage as MG
    from whatifs.org import finance as FIN
    b = {"fal": fal, "anthropic": claude}
    for c, v in (("FAL_FUNDED_USD", "10"), ("ANTHROPIC_FUNDED_USD", "25")):
        if not DS._fund_told(c): core.set_setting(c, v)                                    # FACE2 F13 (setup moved): his Sheet holds the two funded cells; absent, the tile says the amount is not told (test_face2 F13)
    monkeypatch.setattr(G, "_balance",lambda p: b[p][0]); monkeypatch.setattr(G, "runway_days", lambda p: b[p][1])
    monkeypatch.setattr(G, "gemini_left_usd", lambda: gem); monkeypatch.setattr(MG, "_pace_days", lambda p, left: None if left is None else 20.0)
    monkeypatch.setattr(FIN, "lane", lambda *a, **k: False)
    read = {"used": 4.0, "limit": 12.0, "left": 8.0, "wall": None, "renew": "", "fresh": True, "line": "", "tag": "", "src": "GitHub's billing count"}
    monkeypatch.setattr(MT, "reading", lambda *a, **k: dict(read, **(gh or {})))
    out = DS._balances()
    return {r["id"]: r for r in out["rows"]}, out

def test_each_balance_row_reads_its_state_at_its_threshold(monkeypatch, setting):
    today = DS._ist_today(); fx = core.S("USD_INR", float)
    rows, out = _bal(monkeypatch)
    assert {k: r["state"] for k, r in rows.items()} == {"fal": "OK", "google": "UNTRACKED", "claude": "OK", "github": "OK"}
    assert rows["fal"]["until"] == (today + dt.timedelta(days=30)).isoformat() and rows["fal"]["inr"] == round(5.0 * fx) and rows["github"]["inr"] is None
    assert rows["google"]["v"] is None and rows["google"]["until"] == "" and out["reminder"] is None
    assert out["next"] == f"The first to run out is fal, about {DS._dword(rows['fal']['until'])}."
    warn = core.S("REFILL_WARN_DAYS", int)
    assert _bal(monkeypatch, fal=(5.0, warn + 1))[0]["fal"]["state"] == "OK" and _bal(monkeypatch, fal=(5.0, warn))[0]["fal"]["state"] == "LOW"
    assert _bal(monkeypatch, fal=(0.0, 0.0))[0]["fal"]["state"] == "EMPTY"
    low = core.S("GEMINI_LOW_USD", float); setting("GEMINI_FUNDED_USD", "10")
    assert [_bal(monkeypatch, gem=g)[0]["google"]["state"] for g in (low + 1, low - 0.5, 0.0)] == ["OK", "LOW", "EMPTY"]
    assert [_bal(monkeypatch, gh=g)[0]["github"]["state"] for g in ({"reserve": 5.0}, {"left": 3.0, "reserve": 5.0}, {"left": 0.0}, {"tag": "Held", "reserve": 5.0})] \
        == ["OK", "LOW", "EMPTY", "OK"]      # JOB 23: the word is what is left NOW (under the clock's share: LOW; nothing: EMPTY); an older "held" message no longer keeps it EMPTY
    gh = _bal(monkeypatch, gh={"fresh": False})[0]["github"]; assert (gh["state"], gh["v"]) == ("UNTRACKED", None)
    gh = _bal(monkeypatch, gh={"tag": "Low", "wall": today + dt.timedelta(days=9)})[0]["github"]
    assert gh["until"] == (today + dt.timedelta(days=9)).isoformat() and f"the limit is reached on {DS._dword(gh['until'])}" in gh["note"]
    setting("FAL_FUNDED_USD", "0"); r = _bal(monkeypatch)[0]["fal"]; assert (r["state"], r["v"], r["src"]) == ("UNTRACKED", None, "not counted: no recharge recorded yet")
    setting("FAL_FUNDED_USD", "10"); setting("AUTO_RELOAD_ON", "TRUE")
    r = _bal(monkeypatch, fal=(5.0, 3.0))[0]["fal"]; assert (r["state"], r["auto"]) == ("OK", True)                    # automatic recharge: never low while money is left
    assert _bal(monkeypatch, fal=(0.0, 0.0))[0]["fal"]["state"] == "EMPTY"

def test_the_reminder_names_the_first_to_run_out_and_its_date(monkeypatch, setting):
    today = DS._ist_today()
    rows, out = _bal(monkeypatch, fal=(2.0, 9.0))
    by = DS._dword((today + dt.timedelta(days=9)).isoformat())
    assert out["reminder"] == {"id": "fal", "state": "LOW", "by": (today + dt.timedelta(days=9)).isoformat(), "text": f"fal (pictures and clips) runs out first: recharge by {by}."}
    assert out["next"] == ""
    _rows_, out = _bal(monkeypatch, fal=(2.0, 9.0), claude=(0.0, 0.0))
    assert out["reminder"]["id"] == "claude" and out["reminder"]["text"] == "Claude (writing and checking) has run out."     # run out comes first

def test_the_top_up_mail_says_the_fact_and_the_date_with_one_button_a_service(monkeypatch, setting):
    from whatifs import governor as G, manage as MG
    mails = []
    monkeypatch.setattr(PUB, "email", lambda subject, html, *a, **k: (mails.append((str(subject), str(html))), True)[1])
    setting("RECHARGE_ADVICE_ON", "FALSE"); setting("AUTO_RELOAD_ON", "FALSE")
    setting("FAL_FUNDED_USD", "10"); setting("ANTHROPIC_FUNDED_USD", "25")                                                 # MONEY SCREEN C2 (setup moved): the mail speaks as his page's row does, and an amount not told has no "9 days"
    days = {"fal": 9.0, "anthropic": 30.0}; monkeypatch.setattr(G, "runway_days", lambda p: days[p]); monkeypatch.setattr(G, "gemini_left_usd", lambda: None)
    MG.money_check(); top = [h for s, h in mails if s == "Top-up reminder"]
    assert len(top) == 1, mails
    by = lambda n: (core.now_utc() + dt.timedelta(hours=5, minutes=30, days=n)).strftime("%d %b").lstrip("0")
    assert f"<p data-head='1'>fal runs out in about 9 days - recharge by {by(9)}</p>" in top[0]
    assert re.findall(r"<a data-b='1' href='([^']+)'>([^<]+)</a>", top[0]) == [(DS.recharge_urls()["fal"], "Recharge fal")]
    subject = PUB.email_mime("me@example.com", "Top-up reminder", top[0])["Subject"]
    assert subject == f"[Reality Engine] Needs you: fal runs out in about 9 days - recharge by {by(9)}"
    mails.clear(); days["anthropic"] = 4.0; setting("FAL_FUNDED_USD", "10")
    monkeypatch.setattr(NT, "_india_day", lambda *a, **k: "another-day")                                                   # a new day: the dedupe key is new
    MG.money_check(); top = [h for s, h in mails if s == "Top-up reminder"]
    assert f"Claude runs out in about 4 days - recharge by {by(4)}; fal by {by(9)}" in top[0]                                # the most urgent first
    body = PUB.email_html("Top-up reminder", top[0])
    first, second = re.findall(r"<td style='background:(#[0-9A-F]{6});border:2px solid #[0-9A-F]{6};border-radius:8px'><a href='([^']+)'", body)
    assert first == ("#8A5300", DS.recharge_urls()["claude"]) and second == ("#FFFFFF", DS.recharge_urls()["fal"])            # filled, then outlined

# ---------------- recharge links: https, from the one table
def test_every_recharge_link_is_https_and_comes_from_the_table(monkeypatch, setting):
    assert all(v[2].startswith("https://") for v in DS.RECHARGE.values()) and DS.recharge_urls() == {k: v[2] for k, v in DS.RECHARGE.items()}
    setting("RECHARGE_URLS", "fal=https://fal.example/billing, github=http://plain.example, nope=https://x.example, claude=javascript:alert(1)")
    u = DS.recharge_urls()
    assert u["fal"] == "https://fal.example/billing" and u["github"] == DS.RECHARGE["github"][2] and u["claude"] == DS.RECHARGE["claude"][2] and "nope" not in u
    rows, _out = _bal(monkeypatch)
    assert {k: r["url"] for k, r in rows.items()} == u
    assert "RECHARGE_URLS" in core.DEFAULTS

def test_the_page_draws_a_recharge_link_only_when_it_is_https(monkeypatch, setting, tmp_path):
    rows, out = _bal(monkeypatch, fal=(2.0, 9.0))
    snap = json.loads(json.dumps(DS.build_snapshot())); snap["balances"] = json.loads(json.dumps(out))
    money = _render(snap, tmp_path, "links")["money"]
    assert f'href="{DS.RECHARGE["fal"][2]}" target="_blank" rel="noopener">Recharge' in money
    for b in snap["balances"]["rows"]: b["url"] = "javascript:alert(1)"
    d = _render(snap, tmp_path, "badlinks")
    assert "javascript:" not in d["money"] + d["home"]

# ---------------- the taps: "I have recharged" and the switches the e-mails name
def test_i_have_recharged_adds_the_amount_to_its_cell(monkeypatch, setting):
    setting("FAL_FUNDED_USD", "10")
    assert DS.route("FUNDED|fal|25.00") == (True, "fal: USD 25.00 counted") and core.S("FAL_FUNDED_USD", float) == 25.0      # REVIEW1 A2: the balance fal's page shows (nothing spent: the cell is it; was 10 + 25)
    for bad in ("FUNDED|fal|0.5", "FUNDED|fal|1001", "FUNDED|fal|abc", "FUNDED|nope|5"):
        assert DS.route(bad)[0] is False, bad
    assert core.S("FAL_FUNDED_USD", float) == 25.0
    setting("GEMINI_FUNDED_USD", "0"); monkeypatch.setattr(core, "lifetime_spend_usd", lambda p: 4.5 if p == "google" else 0.0)
    assert DS.route("FUNDED|google|10")[0] and core.S("GEMINI_FUNDED_USD", float) == 14.5                                    # not counted yet: what was spent is the start
    worker = open("mission_control/worker.js", encoding="utf-8").read()
    verb = re.search(r"if \(!/(.+?)/\.test\(verb\)\)", worker).group(1)                                                    # the Worker's own rule for a tap (unchanged)
    assert re.fullmatch(verb, "FUNDED|fal|25.00") and re.fullmatch(verb, "FUNDED|github|3") and not re.fullmatch(verb, "FUNDED|fal|25 00")

def test_machine_time_raise_adds_to_the_limit(setting):
    setting("MACHINE_LIMIT_USD", "12")
    assert DS.route("FUNDED|github|3")[0] and core.S("MACHINE_LIMIT_USD", float) == 15.0

def test_the_switches_the_mails_name_are_on_the_page_and_tap_their_cells(setting):
    from whatifs import launch as LA
    page = _page()
    for key, title, cell, src in (("upload_lock", "Upload lock", "UPLOAD_LOCK", "whatifs/launch.py"), ("skip_below_bar", "Skip a slot below the bar", "SKIP_IF_BELOW_BAR", "whatifs/premise.py"),
                                  ("character_theater", "Characters on screen", "CHARACTER_THEATER_ON", "whatifs/sheets.py"), ("auto_reload", "Automatic recharge", "AUTO_RELOAD_ON", None)):
        assert DS.SETTINGS_MAP[key][0] == cell and cell in core.DEFAULTS and key not in DS.LATER
        assert f'data-toggle="{key}"' in page or f'tg("{key}", "{title}"' in page, key
        if src: assert f'\\"{title}\\" in your dashboard (More, Controls)' in open(src, encoding="utf-8").read(), src
    assert DS.route("SET|upload_lock|false") == (True, "UPLOAD_LOCK = off") and LA.lock_state() == "off"
    assert DS.route("SET|upload_lock|true") == (True, "UPLOAD_LOCK = on") and LA.lock_state() == "on"
    assert DS.route("SET|skip_below_bar|true")[0] and core.S("SKIP_IF_BELOW_BAR", bool) is True
    assert DS.route("SET|character_theater|on")[0] and core.S("CHARACTER_THEATER_ON", bool) is True
    assert DS.route("SET|auto_reload|true")[0] and core.S("AUTO_RELOAD_ON", bool) is True
    sw = DS.build_snapshot()["switches"]; assert sw["character_theater"] and sw["auto_reload"] and sw["skip_below_bar"] and sw["upload_lock"]

# ---------------- the page: size, four views
def test_the_page_stays_under_150000_bytes():
    assert len(_page().encode("utf-8")) < 150_000

def test_the_page_has_four_views_kept_in_the_address():
    page = _page()
    assert re.findall(r'<section class="part view[^"]*" id="([a-z]+)"', page) == list(VIEWS)
    assert re.findall(r'<button data-tab="([a-z]+)"', page) == list(VIEWS)
    assert "history.pushState" in page and 'addEventListener("hashchange"' in page and 'addEventListener("popstate"' in page
    assert '["home", "videos", "money", "more"]' in open("mission_control/render_check.mjs", encoding="utf-8").read()

# ---------------- the one e-mail template
def test_the_mail_template_shows_no_log_shapes_and_says_india_time():
    html = ("<p>The upload failed. Traceback (most recent call last): File x.py, line 3 ValueError: boom</p>"
            "<p>It stopped at 2026-12-06T10:00:00Z.</p><script>alert(1)</script>")
    body = PUB.email_html("Upload failed", html)
    assert "Traceback" not in body and "ValueError: " not in body and "<script" not in body and "2026-12-06T10:00" not in body
    assert "Sun 6 Dec, 3:30 pm" in body and "UTC" not in body and "#B3261E" in body and ">Act now<" in body
    assert "Sent by your pipeline from your own Gmail account." in body and "@media" not in body
    assert PUB.email_mime("me@example.com", "Upload failed", html)["Subject"] == "[Reality Engine] Act now: Upload failed"
    assert PUB.email_mime("me@example.com", "URGENT: uploads stopped", "<p>x</p>")["Subject"] == "[Reality Engine] URGENT: uploads stopped"
    assert PUB.email_mime("me@example.com", "Weekly numbers", "<p>x</p>")["Subject"] == "[Reality Engine] No action needed: Weekly numbers"

def test_a_card_mail_has_its_first_answer_as_its_one_button(monkeypatch, setting):
    monkeypatch.setenv("GH_REPO", "owner/repo")
    row = {"id": "A1", "text": "Pick the clip model", "buttons": json.dumps([["Pick A", "PICK A"], ["Pick B", "PICK B"]]), "default_action": "PICK A",
           "expires_at": "2026-12-07T10:00:00Z"}
    raw = NT._email_body(row)
    assert "<p data-answers='1'><a href='https://github.com/owner/repo/issues/new?title=ACT" in raw and "&nbsp;|&nbsp;" not in raw
    assert "If you do nothing: &ldquo;Pick A&rdquo; is chosen for you (by Mon 7 Dec, 3:30 pm).</i>" in raw      # JOIN3 P3 (his item 638): his time, short and human (was "(at 2026-12-07 10:00 UTC)", which the mail turned into India time)
    body = PUB.email_html("Pick the clip model", raw)
    assert len(re.findall(r"<td style='background:#[0-9A-F]{6};border:2px", body)) == 1 and ">Pick A</a></td>" in body
    assert "Other answers: <a href='https://github.com/owner/repo/issues/new?title=ACT" in body and "(by Mon 7 Dec, 3:30 pm)" in body and "UTC" not in body      # JOIN3 P3: the card writes his time itself (was the mail's "Mon 7 Dec, 3:30 PM India time")
    assert ">Needs you<" in body                                                                                             # an answer link always asks

def test_the_mail_numbers_become_at_most_three_tiles():
    html = "".join(f"<p><b data-n='n{i}'>{i}</b></p>" for i in range(5))
    body = PUB.email_html("Weekly numbers", html)
    assert [m for m in re.findall(r"<div style='font-size:12px;color:#525D6B'>(n\d)</div>", body)] == ["n0", "n1", "n2"]

# ---------------- Home's height at a phone's width, in a real browser (the sample snapshot)
CDP_JS = r"""
const [port, url, width, views] = process.argv.slice(2);
const pg = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === "page");
const ws = new WebSocket(pg.webSocketDebuggerUrl);
await new Promise((ok, no) => { ws.addEventListener("open", ok, { once: true }); ws.addEventListener("error", no, { once: true }); });
let id = 0; const waits = {};
ws.addEventListener("message", ev => { const m = JSON.parse(ev.data); if (m.id && waits[m.id]) { waits[m.id](m); delete waits[m.id]; } });
const call = (method, params = {}) => new Promise(r => { const i = ++id; waits[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
await call("Emulation.setDeviceMetricsOverride", { width: Number(width), height: 844, deviceScaleFactor: 1, mobile: true });
await call("Page.enable");
const out = {};
// JOB 23 Part 4: what his phone shows in the view - every tap under 44 px high, every title under 15 px, every line under 13 px (text inside a chart
// drawing aside), and for Home where the first "Needs you" row ends against the top of the bottom bar.
const LOOK = `(v) => { const root = document.querySelector("#" + v), bad = [];
  for (const b of root.querySelectorAll("button, a.btn, summary, select, input")) { const r = b.getBoundingClientRect(); if (r.width && r.height && r.height < 43.5) bad.push("tap " + Math.round(r.height) + " " + (b.textContent || b.className).trim().slice(0, 40)); }
  for (const e of root.querySelectorAll("*")) {
    if (e.closest("svg") || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = e.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const fs = parseFloat(getComputedStyle(e).fontSize), title = /^H[1-4]$/.test(e.tagName) || e.tagName === "SUMMARY";
    if (fs < (title ? 15 : 13) - 0.01) bad.push((title ? "title " : "line ") + fs + " " + e.textContent.trim().slice(0, 40)); }
  for (const e of root.querySelectorAll(".vrow p, .prow .pt")) { const r = e.getBoundingClientRect(); if (r.width && r.width < 100) bad.push("title squeezed to " + Math.round(r.width) + " " + e.textContent.trim().slice(0, 40)); }      // item 1073: beside "Passed the first test"
  const row = root.querySelector(".nd-row"), nav = document.querySelector("nav.tabs");
  return { bad: bad.slice(0, 20), row: row ? Math.round(row.getBoundingClientRect().bottom) : null, bar: nav ? Math.round(nav.getBoundingClientRect().top) : null }; }`;
for (const v of views.split(",")) {
  await call("Page.navigate", { url: "about:blank" });                // a fresh load each view: the page opens on the view its address names
  await new Promise(r => setTimeout(r, 150));
  await call("Page.navigate", { url: url + "#" + v });
  let got = "";
  for (let i = 0; i < 100 && !got; i++) {
    await new Promise(r => setTimeout(r, 200));
    const r = await call("Runtime.evaluate", { returnByValue: true, expression:
      `document.querySelector("#${v}.view.on") && document.querySelector("#${v}").innerHTML.length > 200 ? JSON.stringify([document.documentElement.scrollHeight, document.documentElement.scrollWidth, document.documentElement.clientWidth, (${LOOK})("${v}")]) : ""` });
    got = (r.result && r.result.result && r.result.result.value) || "";
  }
  out[v] = got ? JSON.parse(got) : null;
}
console.log(JSON.stringify(out));
const bw = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl);
await new Promise(r => bw.addEventListener("open", r, { once: true })); bw.send(JSON.stringify({ id: 1, method: "Browser.close" }));
setTimeout(() => process.exit(0), 300);
"""

def _browser():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(n): return shutil.which(n)
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if os.path.exists(p): return p
    return None

def _measure(tmp_path, width, views):
    exe = _browser()
    if not exe or not shutil.which("node"): pytest.skip("no headless Chrome or Edge, or no node")
    prof = tmp_path / tempfile.mkdtemp(prefix=f"prof{width}_", dir=tmp_path); js = tmp_path / "cdp.mjs"; js.write_text(CDP_JS, encoding="utf-8")   # a fresh profile each call: an earlier browser's DevToolsActivePort (a dead port) is never read
    page = tmp_path / "page.html"; shutil.copy(PAGE, page); shutil.copy("mission_control/sample.js", tmp_path / "sample.js")      # file:// = the sample snapshot (DEMO), the file beside the page
    proc = subprocess.Popen([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={prof}", "--remote-debugging-port=0", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port_file = prof / "DevToolsActivePort"
        for _ in range(150):
            if port_file.exists() and port_file.read_text().strip(): break
            time.sleep(0.2)
        port = port_file.read_text().split()[0]
        run = subprocess.run(["node", str(js), port, page.resolve().as_uri(), str(width), ",".join(views)], capture_output=True, text=True, timeout=120)
        return json.loads(run.stdout.strip().splitlines()[0])
    finally:
        try: proc.wait(timeout=15)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=15)

SHOWN = ("home", "videos", "money", "growth", "settled")      # JOB 23: the five views the sample snapshot (it carries the one list) offers; More is the older page's

def test_home_stays_within_its_height_at_390_and_no_view_scrolls_sideways_at_360(tmp_path):
    """BRIEF / the desk's P1 verdict: Home about two screens, under 1,700 px at 390 wide with the sample snapshot; no sideways scroll at 360 px.
    JOB 23 Part 4, at 360 and at 390: no view scrolls sideways; every tap at least 44 px high, every title at least 15 px, every line at least 13 px;
    the first "Needs you" row ends above the bottom bar on the first screen (844 px high)."""
    h = _measure(tmp_path, 390, ["home"])["home"]
    assert h and h[0] <= 1700 and h[1] <= h[2], h
    for width in (360, 390):
        got = _measure(tmp_path, width, list(SHOWN))
        assert all(got[v] and got[v][1] <= got[v][2] for v in SHOWN), (width, got)
        assert all(got[v][3]["bad"] == [] for v in SHOWN), (width, {v: got[v][3]["bad"] for v in SHOWN})
        top = got["home"][3]
        assert top["row"] and top["bar"] and top["row"] <= top["bar"], (width, top)
