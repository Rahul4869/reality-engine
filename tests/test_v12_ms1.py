"""v12 MS1 (the model scout), U3 patch PK1-PK4 + MS1, row TYPE-MS-A: the provider seam (steward.PROVIDERS) and the discovery / queue (steward.scout_new, called at the
end of discover) with the F12 skip write. Every test passes its own clock (T0 to discover / scout_new) and its own fetch; scout.fal_schema and scout.fal_licence are
planted; governor.line_usd_s is planted. MS_SHIFT_DAYS moves the clock (the self-check). No test reads today's date. The tests of the bake-off, the guard and the weekly
card (TYPE-MS-B) are appended to this file."""
import datetime as dt, json, os
import pytest
from whatifs import core, steward as ST, scout as SC, governor as G, clips as CL

UTC = dt.timezone.utc
SHIFT = dt.timedelta(days=int(os.environ.get("MS_SHIFT_DAYS", "0")))
T0 = dt.datetime(2026, 12, 2, 6, 0, tzinfo=UTC) + SHIFT                  # a Wednesday of ISO week 2026-W49 (+3 days: the Saturday of the same week)
D = dt.timedelta(days=1)
LISTING = "https://fal.ai/explore/image-to-video-apis"
HERO = "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"
NEW = "acme/zeta/image-to-video"
LADDER = json.dumps({"hero": [{"id": HERO, "usd": 0.35}], "living": [{"id": "code-motion", "usd": 0}], "still": [{"id": "fal-ai/flux/schnell", "usd": 0.006}], "premium": [{"id": "fal-ai/flux-pro/v1.1", "usd": 0.08}]})
PROPS_OK = {"prompt": {"type": "string"}, "image_url": {"type": "string"}, "duration": {"type": "integer", "minimum": 5, "maximum": 10}}


@pytest.fixture(autouse=True)
def _ms1(setting, monkeypatch):
    setting("MODEL_LADDERS", LADDER); setting("FAL_HERO_MODEL", HERO); setting("PRICE_KLING_USD", "0.35")
    setting("MODEL_SCOUT_ON", "TRUE"); setting("MODEL_AUTO_UPGRADE_ON", "TRUE")
    monkeypatch.setattr(G, "line_usd_s", lambda: 0.2)                    # the month's line: USD 0.20 a second (a 5 s clip up to USD 1.00)


def _doc(props):
    return {"components": {"schemas": {"Input": {"properties": props}}}}


def _page(mid, usd="0.35"):
    return f"<h1>{mid}</h1> For 5s video your request will cost ${usd}"


class World:
    """The planted outside: a listing of ids, one page / schema / licence per model, every fetch recorded."""
    def __init__(self, monkeypatch, ids=(NEW,), extra=""):
        self.ids = list(ids); self.extra = extra; self.pages = {}; self.props = {}; self.lic = {}; self.fetched = []
        monkeypatch.setattr(SC, "fal_schema", lambda mid: _doc(self.props.get(mid, PROPS_OK)))
        monkeypatch.setattr(SC, "fal_licence", lambda ids: {i: self.lic.get(i, "commercial") for i in ids})

    def listing(self):
        return self.extra + " ".join(f'<a href="/models/{i}">{i}</a> <a href="/models/{i}/api">api</a> <a href="/models/{i}/playground">play</a>' for i in self.ids)

    def fetch(self, url):
        self.fetched.append(url)
        if url == LISTING: return self.listing()
        r = self.pages.get(url.split("/models/", 1)[1], None)
        r = _page(url.split("/models/", 1)[1]) if r is None else r
        if isinstance(r, Exception): raise r
        return r

    def read(self): return [u for u in self.fetched if u != LISTING]


def _cand(): return json.loads(core.S("MODEL_CANDIDATES") or "[]")


def test_ms1_a_new_family_on_the_listing_is_seen(monkeypatch):
    """F9: a listing of links (with every model's /api, /playground and /requests link) and bare text gives the exact ids once each; discover records them."""
    page = ('<a href="/models/fal-ai/veo9/image-to-video">v</a> <a href="/models/fal-ai/veo9/image-to-video/api">a</a> <a href="/models/fal-ai/veo9/image-to-video/playground">p</a> '
            '<a href="https://fal.ai/models/acme/zeta-video/v1/image-to-video/fast">z</a> <a href="/models/fal-ai/veo9/image-to-video/requests">r</a> '
            'text fal-ai/bare-maker/image-to-video and "quoted/maker/image-to-video" <b>fal-ai/veo9/image-to-video</b>')
    want = ["acme/zeta-video/v1/image-to-video/fast", "fal-ai/bare-maker/image-to-video", "fal-ai/veo9/image-to-video", "quoted/maker/image-to-video"]
    assert ST.PROVIDERS["fal"]["ids"](page) == want and ST._fal_ids(page) == want
    w = World(monkeypatch, ids=["fal-ai/veo9/image-to-video", "acme/zeta-video/v1/image-to-video/fast"])
    ST.discover(w.fetch, T0)
    assert ST._scout_log(T0)["found"] == ["acme/zeta-video/v1/image-to-video/fast", "fal-ai/veo9/image-to-video"] and ST._scout_log(T0)["pages"] == 2


def test_ms1_a_known_family_or_table_model_is_not_scouted(monkeypatch):
    """A ladder model, a table model and a model of a known family (the family path's own) are never read by the scout; a model of an unknown maker is."""
    ladder_id = "wan/v2.6/image-to-video/flash"; table_id = "minimax/h3/image-to-video"; family_id = "fal-ai/kling-video/v1/pro/image-to-video"
    assert table_id in {r["id"] for r in CL.table()}
    w = World(monkeypatch, ids=[ladder_id, table_id, family_id, NEW])
    core.set_setting("MODEL_LADDERS", json.dumps({**json.loads(LADDER), "hero": [{"id": HERO, "usd": 0.35}, {"id": ladder_id, "usd": 0.25}]}))
    assert ST.discover(w.fetch, T0) == []
    assert w.read() == [f"https://fal.ai/models/{NEW}"], w.read()
    assert [x["id"] for x in ST._scout_log(T0)["queued"]] == [NEW] and ST._scout_log(T0)["skipped"] == []


CASES = [
    ("good", {}, None),
    ("licence_research", {"lic": "research"}, "licence"),
    ("no_price", {"page": "<h1>{mid}</h1> contact sales"}, "no price"),
    ("no_start_picture", {"props": {"prompt": {"type": "string"}, "duration": {"type": "integer", "minimum": 5, "maximum": 10}}}, "start picture"),
    ("start_only_end_image_url", {"props": {**PROPS_OK, "image_url": None, "end_image_url": {"type": "string"}}}, "start picture"),
    ("longest_clip_4_s", {"props": {**PROPS_OK, "duration": {"type": "integer", "minimum": 2, "maximum": 4}}}, "under 5 seconds"),
    ("video_start_model", {"props": {"prompt": {"type": "string"}, "video_url": {"type": "string"}, "duration": {"type": "integer", "minimum": 5, "maximum": 10}}}, "start picture"),
    ("over_the_months_line", {"line": 0.01}, "month's line"),
    ("over_the_price_ratio", {"usd": "0.49"}, "price rule"),
    ("page_says_deprecated", {"page": "<h1>{mid}</h1> This endpoint is deprecated. For 5s video your request will cost $0.35"}, "fal lists it as"),
    ("empty_shell_page", {"page": "<html><body></body></html>"}, "page not read"),
]


@pytest.mark.parametrize("name,plan,why", CASES, ids=[c[0] for c in CASES])
def test_ms1_only_a_licensed_priced_fitting_affordable_model_is_queued(monkeypatch, name, plan, why):
    """The queue holds a model only when it is licensed commercial, priced, takes a start picture, is long enough for a scene, is inside the month's line and the price
    rule; every other model is skipped with its first reason and nothing is queued."""
    w = World(monkeypatch); mid = NEW
    if "lic" in plan: w.lic[mid] = plan["lic"]
    if "page" in plan: w.pages[mid] = plan["page"].replace("{mid}", mid)
    if "usd" in plan: w.pages[mid] = _page(mid, plan["usd"])
    if "props" in plan: w.props[mid] = {k: v for k, v in plan["props"].items() if v is not None}
    if "line" in plan: monkeypatch.setattr(G, "line_usd_s", lambda: plan["line"])
    ST.discover(w.fetch, T0); rec = ST._scout_log(T0)
    if why is None:
        assert [x["id"] for x in _cand()] == [mid] and _cand()[0]["scout"] is True and _cand()[0]["usd"] == 0.35 and rec["skipped"] == [], (_cand(), rec)
        row = _cand()[0]["row"]; assert row["lic"] == "commercial" and row["usd_s"] == {"-": 0.07} and row["start"] == "image_url" and CL.issues(row) == []
        assert set(row) - set(CL.table()[-1]) <= {"status"}, "a key no CLIP_MODELS row has"
        assert [q["id"] for q in rec["queued"]] == [mid]
    else:
        assert _cand() == [] and rec["queued"] == [] and len(rec["skipped"]) == 1, (_cand(), rec)
        assert rec["skipped"][0]["id"] == mid and why in rec["skipped"][0]["why"], rec["skipped"]


def test_ms1_reads_at_most_the_weekly_pages(monkeypatch):
    """R1: 8 new models, a cap of 5 pages an ISO week: 5 pages read, 3 'not read yet'; a second discover the same ISO week reads 0; the next ISO week reads the rest."""
    ids = [f"acme/m{i}/image-to-video" for i in range(8)]; w = World(monkeypatch, ids=ids)
    ST.discover(w.fetch, T0); rec = ST._scout_log(T0)
    assert len(w.read()) == 5 and rec["pages"] == 5 and rec["unread"] == 3 and len(rec["found"]) == 8, rec
    ST.discover(w.fetch, T0 + D); rec = ST._scout_log(T0)
    assert len(w.read()) == 5 and rec["pages"] == 5 and rec["unread"] == 3, rec                  # the same ISO week: 0 more
    ST.discover(w.fetch, T0 + 7 * D); rec = ST._scout_log(T0 + 7 * D)
    assert len(w.read()) == 8 and rec["pages"] == 3 and rec["unread"] == 0 and rec["week"] != ST._scout_log(T0)["week"], rec


def test_ms1_a_page_is_not_read_again_for_28_days(monkeypatch):
    """A page read is read again only after 28 days."""
    w = World(monkeypatch)
    ST.discover(w.fetch, T0); assert len(w.read()) == 1
    ST.discover(w.fetch, T0 + 27 * D); assert len(w.read()) == 1
    ST.discover(w.fetch, T0 + 28 * D); assert len(w.read()) == 2


def test_ms1_a_skipped_model_is_never_read_again(monkeypatch):
    """F12: his SKIPMODEL answer writes 'skip' for the model; no later week reads its page; it leaves the queue."""
    w = World(monkeypatch)
    ST.discover(w.fetch, T0); assert len(w.read()) == 1 and [c["id"] for c in _cand()] == [NEW]
    assert ST._answer({}, f"SKIPMODEL {NEW}") == f"{NEW} will not be tested"
    assert json.loads(core.S("MODEL_SCOUT_SEEN"))[NEW] == "skip" and _cand() == []
    for weeks in (1, 5, 40): ST.discover(w.fetch, T0 + 7 * weeks * D)
    assert len(w.read()) == 1 and _cand() == []


def test_ms1_switch_off_is_the_old_discover(monkeypatch):
    """MODEL_SCOUT_ON FALSE: only the listing is fetched, nothing is queued or recorded, the return is the same; ON: the page is read and the return is still the same."""
    w = World(monkeypatch); core.set_setting("MODEL_SCOUT_ON", "FALSE")
    assert ST.discover(w.fetch, T0) == [] and w.fetched == [LISTING]
    assert _cand() == [] and core.S("MODEL_SCOUT_LOG") == "" and core.S("MODEL_SCOUT_SEEN") == ""
    core.set_setting("MODEL_SCOUT_ON", "TRUE")
    assert ST.discover(w.fetch, T0) == [] and len(w.read()) == 1 and [c["id"] for c in _cand()] == [NEW]


def test_ms1_a_page_that_cannot_be_read_is_skipped_and_the_rest_go_on(monkeypatch):
    """A page that raises is skipped 'page not read'; the other model is checked and queued."""
    bad, good = "acme/a-bad/image-to-video", "acme/b-good/image-to-video"; w = World(monkeypatch, ids=[bad, good]); w.pages[bad] = ConnectionError("fal is down")
    ST.discover(w.fetch, T0); rec = ST._scout_log(T0)
    assert rec["skipped"] == [{"id": bad, "why": "page not read"}] and [q["id"] for q in rec["queued"]] == [good] and [c["id"] for c in _cand()] == [good], rec


def _once_raises(monkeypatch, mod, name):
    real = getattr(mod, name); n = []
    def f(*a, **k):
        if not n: n.append(1); raise RuntimeError("planted")
        return real(*a, **k)
    monkeypatch.setattr(mod, name, f)


def test_ms1_a_check_that_raises_skips_only_that_model(monkeypatch):
    """F16: a check that raises (usd_s, line_usd_s, _price_ok) skips that model ('check failed'), the next model is checked and queued; a pages cell that does not parse
    ('x', empty) or is negative ('-3') reads 0 pages and the model waits ('not read yet')."""
    for i, (mod, name) in enumerate([(CL, "usd_s"), (G, "line_usd_s"), (ST, "_price_ok")]):
        a, b = f"acme/a{i}/image-to-video", f"acme/b{i}/image-to-video"; w = World(monkeypatch, ids=[a, b]); _once_raises(monkeypatch, mod, name)
        now = T0 + 7 * i * D; ST.discover(w.fetch, now); rec = ST._scout_log(now)
        assert rec["skipped"] == [{"id": a, "why": "check failed"}] and [q["id"] for q in rec["queued"]] == [b], (name, rec)
    for i, cell in enumerate(["x", "-3", ""]):
        w = World(monkeypatch, ids=[f"acme/c{i}/image-to-video"]); core.set_setting("MODEL_SCOUT_PAGES_WEEK", cell)
        now = T0 + 7 * (10 + i) * D; ST.discover(w.fetch, now); rec = ST._scout_log(now)
        assert w.fetched == [LISTING] and rec["pages"] == 0 and rec["unread"] == 1 and rec["skipped"] == [], (cell, rec)


def test_ms1_the_family_path_still_goes_through_the_provider_entry(monkeypatch):
    """The family path reads its listing and its model pages through PROVIDERS['fal'] (same URLs as before); a model of a newer known family is queued by it, not by the scout."""
    assert ST.PROVIDERS["fal"]["listing"] == LISTING and ST.PROVIDERS["fal"]["page"].format(id="a/b") == "https://fal.ai/models/a/b"
    monkeypatch.setitem(ST.PROVIDERS["fal"], "listing", "https://example.test/list"); monkeypatch.setitem(ST.PROVIDERS["fal"], "page", "https://example.test/m/{id}")
    newer = "fal-ai/kling-video/v2.7/pro/image-to-video"; seen = []
    def fetch(url): seen.append(url); return f'<a href="/models/{newer}">k</a>' if url.endswith("/list") else "For 5s video your request will cost $0.35"
    monkeypatch.setattr(SC, "fal_licence", lambda ids: {i: "commercial" for i in ids})      # AF-L4: fal's listing states the new model's licence (offline the stand-in reads a table row a new model does not have)
    assert ST.discover(fetch, T0) == [newer]
    assert seen == ["https://example.test/list", f"https://example.test/m/{newer}"], seen
    assert [c["id"] for c in _cand()] == [newer] and "scout" not in _cand()[0] and ST._scout_log(T0)["found"] == []


def test_ms1_fake_mode_without_a_fetch_reads_nothing():
    """In fake mode the weekly watch without a fetch reads nothing (no live service): the scout leaves its cells empty."""
    assert ST.FAKE and ST.watch() == {} and ST.watch(now=T0) == {}
    assert core.S("MODEL_SCOUT_LOG") == "" and core.S("MODEL_SCOUT_SEEN") == "" and core.S("MODEL_CANDIDATES") == ""


# ---------------------------------------------------------------------------------------------------------------- TYPE-MS-B: the paid test, the seat, the weekly card
import inspect
from whatifs import notify as NT, bakeoff as BK

WIN = NEW
NEW2 = "acme/eta/image-to-video"
RANKED = "acme/ranked/image-to-video"


def _queue(monkeypatch, ids, pages=None):
    """The scout reads a planted listing at T0: the models it passes are queued in MODEL_CANDIDATES (scout: True, with their row)."""
    w = World(monkeypatch, ids=ids); w.pages.update(pages or {}); ST.discover(w.fetch, T0); return w


def _judge(monkeypatch, cur=6.0, new=7.6):
    """The bake-off is planted (it costs money): every call is recorded and answers the two scores."""
    calls = []
    def fake(cur_id, cur_usd, new_id, new_usd): calls.append((cur_id, cur_usd, new_id, new_usd)); return {"ok": True, "cur_score": cur, "new_score": new}
    monkeypatch.setattr(BK, "judge_pair", fake); return calls


def _row(mid, usd_s=0.07, **kw):
    r = {"id": mid, "name": mid.split("/")[1], "usd_s": {"-": usd_s}, "min_s": 5, "max_s": 10, "dur": "int", "start": "image_url", "shape": "inferred", "ci": 0,
         "lic": "commercial", "status": "active", "page": f"https://fal.ai/models/{mid}", "read": "2026-12-01"}
    r.update(kw); return r


def _seat(setting, monkeypatch, win_row=None, days=3, why="tested better (7.6 vs 6.0)"):
    """The winner of a paid test sits in the hero seat: the table holds a ranked model and the winner's row (no rank yet), the newest hero row of Model_Changes is
    `days` old and says `why`, and the steward's clock is T0."""
    rows = [_row(RANKED, 0.05, elo=1200, ci=10), win_row or _row(WIN)]
    setting("CLIP_MODELS", json.dumps(rows)); setting("CLIP_VALUE_ON", "TRUE"); setting("FAL_HERO_MODEL", WIN); setting("PRICE_KLING_USD", "0.35")
    core.store().append("Model_Changes", [{"ts": core.iso(T0 - days * D), "role": "hero", "from": HERO, "to": WIN, "why": why}])
    monkeypatch.setattr(ST, "now_utc", lambda: T0)
    return rows


def _hero_changes(): return [r for r in core.store().rows("Model_Changes") if r.get("role") == "hero"]


def _cards(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_new"]


def test_ms1_the_test_never_costs_more_than_the_cap(setting):
    """BAKEOFF_CAP_INR (Rs 400) caps a scouted test as it caps every test: a model whose two scenes would cost more is refused before any clip is bought, and the week's record says why."""
    setting("MODEL_CANDIDATES", json.dumps([{"id": NEW, "usd": 2.0, "found": core.iso(T0), "scout": True, "row": _row(NEW, 0.4)}]))
    assert (0.35 + 2.0) * len(BK.SCENES) * core.S("USD_INR", float) + 2 > core.S("BAKEOFF_CAP_INR", float)
    res = ST.test_candidates(T0)
    assert res == {"ok": False, "why": "above BAKEOFF_CAP_INR"} and json.loads(core.S("MODEL_PLANNED") or "{}") == {} and CL.row(NEW) is None
    t = ST._scout_log(T0)["tested"]; assert t["id"] == NEW and t["new_score"] is None and t["why"] == "above BAKEOFF_CAP_INR", t
    setting("BAKEOFF_CAP_INR", "10")                                                       # the cap is the owner's cell: a Rs 10 cap refuses even an ordinary price
    assert BK.judge_pair(HERO, 0.35, NEW, 0.35) == {"ok": False, "why": "above BAKEOFF_CAP_INR"}


def test_ms1_one_test_a_week(monkeypatch, setting):
    """F11: two scouted models queued; the Sunday block runs on every learn run of the day, so test_candidates is called again and again - ONE test a ISO week; the next
    week the next model; a family candidate (no 'scout') is not held by it."""
    _queue(monkeypatch, [NEW, NEW2]); calls = _judge(monkeypatch, 7.0, 7.1)               # under the margin: nothing is planned
    assert len(_cand()) == 2
    ST.test_candidates(T0)
    assert len(calls) == 1 and ST._scout_log(T0)["tested_week"] == "2026-W49" and len(_cand()) == 1
    assert ST.test_candidates(T0 + D) is None and len(calls) == 1 and len(_cand()) == 1, calls                 # the same ISO week: no second test, the model waits in the queue
    ST.test_candidates(T0 + 7 * D)
    assert len(calls) == 2 and _cand() == [] and ST._scout_log(T0 + 7 * D)["tested_week"] == "2026-W50"        # the next ISO week
    setting("MODEL_CANDIDATES", json.dumps([{"id": "fam/v9/image-to-video", "usd": 0.3}, {"id": "fam/v10/image-to-video", "usd": 0.3}]))
    ST.test_candidates(T0 + 7 * D); ST.test_candidates(T0 + 7 * D)
    assert len(calls) == 4 and _cand() == [], calls                                       # a family candidate is tested whatever the week's record says


def test_ms1_a_winner_by_the_margin_is_planned_with_the_notice_days_and_joins_the_table(monkeypatch):
    """A scouted model that beats the model in use by MODEL_UPGRADE_MARGIN is planned for today + MODEL_UPGRADE_NOTICE_DAYS (the Keep / Switch now card), its row joins the table once,
    and the week's record holds both scores, both prices and the date."""
    _queue(monkeypatch, [NEW]); calls = _judge(monkeypatch, 6.0, 7.6); row = _cand()[0]["row"]
    assert NEW not in {r["id"] for r in CL.table()}
    res = ST.test_candidates(T0); on = (T0.date() + dt.timedelta(days=core.S("MODEL_UPGRADE_NOTICE_DAYS", int))).isoformat()
    assert res["ok"] and calls == [(HERO, 0.35, NEW, 0.35)] and _cand() == []
    plan = json.loads(core.S("MODEL_PLANNED")); assert plan["hero"]["to"] == NEW and plan["hero"]["on"] == on and plan["hero"]["why"] == "tested better (7.6 vs 6.0)", plan
    assert CL.row(NEW) == row and CL.issues(CL.row(NEW)) == [] and [r["id"] for r in CL.table()].count(NEW) == 1
    assert CL.add_row(row) is False and [r["id"] for r in CL.table()].count(NEW) == 1                          # the table never holds a model twice
    assert any(r["kind"] == "model_upgrade" and f"Switching on {on}" in r["text"] for r in core.store().rows("Owner_Actions"))
    t = ST._scout_log(T0)["tested"]
    assert (t["id"], t["usd"], t["cur_usd"], t["cur_score"], t["new_score"], t["adopted"]) == (NEW, 0.35, 0.35, 6.0, 7.6, on), t
    assert ST.apply_planned(dt.datetime.fromisoformat(on + "T06:00:00+00:00")) == ["hero"] and core.S("FAL_HERO_MODEL") == NEW and _hero_changes()[-1]["why"].startswith("tested better")


def test_ms1_under_the_margin_nothing_changes(monkeypatch):
    """A scouted model that does not beat the model in use by the margin changes nothing: no plan, no table row, no switch; the record says 'not adopted'."""
    _queue(monkeypatch, [NEW]); _judge(monkeypatch, 7.0, 7.3)
    ST.test_candidates(T0)
    assert json.loads(core.S("MODEL_PLANNED") or "{}") == {} and CL.row(NEW) is None and _cand() == [] and core.S("FAL_HERO_MODEL") == HERO
    t = ST._scout_log(T0)["tested"]; assert (t["new_score"], t["cur_score"], t["adopted"]) == (7.3, 7.0, ""), t
    assert not any(r["kind"] == "model_upgrade" for r in core.store().rows("Owner_Actions"))
    ST.scout_card(T0); assert "- not adopted." in _cards()[0]["text"], _cards()[0]["text"]


def test_ms1_a_test_winner_is_not_switched_back_by_the_weekly_pick(setting, monkeypatch):
    """F10: the winner of a paid test has no rank yet; the weekly pick (clips.review) would put a ranked model into its seat the very week it won - the guard holds it, and the
    price cell is not pulled to the price of the pick."""
    rows = _seat(setting, monkeypatch)
    assert CL.pick(rows, 0.2)["row"]["id"] == RANKED and ST.won_paid_test(WIN, rows) is True               # the pick WOULD move; the guard holds
    out = CL.review()
    assert out["pick"] == RANKED and core.S("FAL_HERO_MODEL") == WIN and len(_hero_changes()) == 1, out
    assert core.S("PRICE_KLING_USD", float) == 0.35


def test_ms1_a_ranked_winner_is_ruled_by_the_pick_again(setting, monkeypatch):
    """Once the ranking knows the winner (it has an elo) the guard lets go: the weekly pick rules and moves a better ranked model into the seat."""
    setting("ONE_CHANGE_ON", "FALSE")      # moved by design (SAFECHANGE 2): the winner is on trial itself, and the next change waits for that (tests/test_safechange_book.py)
    rows = _seat(setting, monkeypatch, win_row=_row(WIN, 0.07, elo=1000, ci=10))
    assert ST.won_paid_test(WIN, rows) is False
    CL.review()
    assert core.S("FAL_HERO_MODEL") == RANKED and _hero_changes()[-1]["why"].startswith("picked by value")


def test_ms1_a_test_winner_is_held_at_most_56_days_or_until_stale(setting, monkeypatch):
    """F10, bounded: held through day 56 and not on day 57; not when its listed price moved (stale); not when its price is over the month's line; not when the newest hero row is
    not its own 'tested better'; a check that raises is False."""
    setting("ONE_CHANGE_ON", "FALSE")      # moved by design (SAFECHANGE 2), as above
    rows = _seat(setting, monkeypatch, days=56)
    assert ST.TEST_HOLD_DAYS == 56 and ST.won_paid_test(WIN, rows, T0) is True
    assert ST.won_paid_test(WIN, rows, T0 + D) is False                                                       # day 57: the pick rules
    stale = [rows[0], {**rows[1], "stale": "fal's listing moved its base price"}]
    assert ST.won_paid_test(WIN, stale, T0) is False
    monkeypatch.setattr(G, "line_usd_s", lambda: 0.05); assert ST.won_paid_test(WIN, rows, T0) is False      # USD 0.07 a second is over the line
    monkeypatch.setattr(G, "line_usd_s", lambda: 0.2); assert ST.won_paid_test(WIN, rows, T0) is True
    assert ST.won_paid_test(RANKED, rows, T0) is False and ST.won_paid_test(WIN, "not a table", T0) is False
    core.store().append("Model_Changes", [{"ts": core.iso(T0), "role": "hero", "from": WIN, "to": WIN, "why": "picked by value: x"}])
    assert ST.won_paid_test(WIN, rows, T0) is False                                                           # the newest hero row is not a paid test's
    monkeypatch.setattr(ST, "now_utc", lambda: T0 + D)                                                        # the weekly review on day 57 moves the seat
    core.store().append("Model_Changes", [{"ts": core.iso(T0 - 56 * D), "role": "hero", "from": HERO, "to": WIN, "why": "tested better (7.6 vs 6.0)"}])
    CL.review(); assert core.S("FAL_HERO_MODEL") == RANKED


def test_ms1_a_dead_winner_is_still_replaced(setting, monkeypatch):
    """A winner that stops (fal says deprecated) is replaced at once by the failover path, and the weekly pick replaces a dead one too - the guard never holds a dead model."""
    rows = _seat(setting, monkeypatch)
    assert ST.won_paid_test(WIN, rows, T0) is True
    assert ST.report_failure("hero", WIN, "fal submit 410: this endpoint is deprecated") == RANKED
    assert core.S("FAL_HERO_MODEL") == RANKED and ST.health()[WIN]["status"] == "dead"
    setting("FAL_HERO_MODEL", WIN); core.store().append("Model_Changes", [{"ts": core.iso(T0), "role": "hero", "from": HERO, "to": WIN, "why": "tested better (7.6 vs 6.0)"}])
    assert ST.won_paid_test(WIN, rows, T0) is False
    CL.review(); assert core.S("FAL_HERO_MODEL") == RANKED


def test_ms1_paused_tests_nothing_but_the_card_still_tells(monkeypatch, setting):
    """The weekly block tests only when not PAUSED (money) but the card costs nothing: scout_card is called in its own try OUTSIDE `if not paused()`, and tells while PAUSED."""
    from whatifs import manage as MG
    lines = inspect.getsource(MG.learn).splitlines()
    i = next(k for k, l in enumerate(lines) if "STWD.test_candidates()" in l); j = next(k for k, l in enumerate(lines) if "STWD.scout_card(" in l)
    ind = lambda s: len(s) - len(s.lstrip())
    assert lines[i].lstrip().startswith("if not paused():") and j == i + 1 and ind(lines[j]) == ind(lines[i]) and lines[j].lstrip().startswith("try:") and lines[j + 1].lstrip().startswith("except"), lines[i:j + 2]
    setting("PAUSED", "TRUE"); assert MG.paused() is True
    _queue(monkeypatch, [NEW]); calls = _judge(monkeypatch)
    assert ST.scout_card(T0) and len(_cards()) == 1 and calls == []                                             # it told, and nothing was tested


def test_ms1_one_card_a_week_in_rupees_per_clip(monkeypatch, setting):
    """One card a week (kind model_new, key scout|<ISO week>): the fixed text, prices in rupees = usd x USD_INR for a 5-second clip, a Skip button per model still queued (at most 3);
    a second call the same week adds no row."""
    setting("USD_INR", "80"); ids = [f"acme/m{i}/image-to-video" for i in range(6)]
    _queue(monkeypatch, ids, pages={ids[0]: _page(ids[0], "0.30"), ids[4]: "<html><body></body></html>"})        # 5 pages read: m0-m3 queued, m4 an empty shell, m5 not read yet
    names = {c["id"]: c["row"]["name"] for c in _cand()}; _judge(monkeypatch, 6.0, 7.6); ST.test_candidates(T0)
    on = (T0.date() + dt.timedelta(days=core.S("MODEL_UPGRADE_NOTICE_DAYS", int))).isoformat(); why = ST._scout_log(T0)["skipped"][0]["why"]
    cid = ST.scout_card(T0); cards = _cards()
    assert len(cards) == 1 and cards[0]["id"] == cid and cards[0]["dedupe_key"] == "scout|2026-W49" and cards[0]["tier"] == "week" and cards[0]["default_action"] == "nothing changes"
    assert cards[0]["text"] == (f"Model scout this week: found 6 new image-to-video model(s). Tested: {names[ids[0]]} Rs 24 a clip scored 7.6 vs 6.0 for the current model (Rs 28 a clip) - "
                                f"adopted on {on}. Skipped: {ids[4]} ({why}). Not read yet: 1."), cards[0]["text"]
    assert json.loads(cards[0]["buttons"]) == [[f"Skip {names[i]}", f"SKIPMODEL {i}"] for i in ids[1:4]]            # the tested model is no longer queued; at most 3 buttons
    assert ST.scout_card(T0 + D) == cid and len(_cards()) == 1                                                 # a second call the same week adds no row


def test_ms1_nothing_found_no_card(monkeypatch):
    """A week that found nothing (and tested nothing) sends no card; a week that only skipped something sends one with a plain OK."""
    assert ST.scout_card(T0) is None
    _queue(monkeypatch, [HERO])                                                                                 # only a model the build already uses is listed
    assert ST.scout_card(T0) is None and _cards() == []
    w = World(monkeypatch, ids=[NEW]); w.lic[NEW] = "research"; ST.discover(w.fetch, T0 + D)
    assert ST.scout_card(T0 + D) and len(_cards()) == 1 and json.loads(_cards()[0]["buttons"]) == [["OK", "OK"]] and "Skipped: " + NEW in _cards()[0]["text"]


def test_ms1_a_skip_button_on_the_card_keeps_the_model_out_for_good(monkeypatch):
    """F12 end to end: the Skip button's answer removes the model from the queue and the scout never reads its page again."""
    w = _queue(monkeypatch, [NEW, NEW2]); cid = ST.scout_card(T0); ST.register()
    btn = [b for b in json.loads(_cards()[0]["buttons"]) if b[1] == f"SKIPMODEL {NEW}"]; assert len(btn) == 1 and btn[0][0].startswith("Skip ")
    assert "will not be tested" in NT.answer(cid, btn[0][1])
    assert [c["id"] for c in _cand()] == [NEW2] and ST._scout_seen()[NEW] == "skip"
    before = len(w.read()); ST.discover(w.fetch, T0 + 70 * D)
    assert not [u for u in w.read()[before:] if u.endswith(NEW)], w.read()


# ------------------------------------------------------------------ CR-PKMS (scratch): reader TG 8, 9, 11 and SF 3, 4, 8, 9
def test_cr_tg8_automatic_tests_off_queues_nothing(monkeypatch, setting):
    setting("MODEL_AUTO_UPGRADE_ON", "FALSE"); w = World(monkeypatch); ST.discover(w.fetch, T0)
    assert _cand() == [] and ST._scout_log(T0)["skipped"] == [{"id": NEW, "why": "automatic tests are off"}]


def test_cr_tg9_the_model_in_use_is_never_scouted(monkeypatch, setting):
    setting("FAL_HERO_MODEL", NEW); w = World(monkeypatch); ST.discover(w.fetch, T0)
    assert w.read() == [] and _cand() == []


def test_cr_tg11_a_refused_test_is_on_the_card(setting):
    setting("MODEL_CANDIDATES", json.dumps([{"id": NEW, "usd": 2.0, "found": core.iso(T0), "scout": True, "row": _row(NEW, 0.4)}]))
    ST.test_candidates(T0); ST.scout_card(T0)
    assert "- not run: above BAKEOFF_CAP_INR." in _cards()[0]["text"], _cards()


def test_cr_sf3_an_empty_listing_is_told_not_silent(monkeypatch):
    w = World(monkeypatch, ids=()); ST.discover(w.fetch, T0)
    assert ST._scout_log(T0).get("listing") == "unread" and ST.scout_card(T0) and "fal's model list could not be read this week." in _cards()[0]["text"], _cards()


def test_cr_sf4_a_page_not_read_is_tried_again_next_week(monkeypatch):
    w = World(monkeypatch); w.pages[NEW] = RuntimeError("fal 503"); ST.discover(w.fetch, T0)
    assert NEW not in ST._scout_seen() and _cand() == []
    w.pages.pop(NEW); ST.discover(w.fetch, T0 + 7 * D)
    assert [c["id"] for c in _cand()] == [NEW]


def test_cr_sf8_a_held_winner_keeps_its_own_price_and_is_said(setting, monkeypatch):
    rows = _seat(setting, monkeypatch); setting("PRICE_KLING_USD", "0.5")
    out = CL.review()
    assert core.S("FAL_HERO_MODEL") == WIN and out.get("held") == WIN and abs(core.S("PRICE_KLING_USD", float) - CL.usd(CL.row(WIN), CL.SCENE_S)) < 1e-9, out


def test_cr_sf9_a_failed_test_is_recorded_and_never_raises(setting, monkeypatch):
    setting("MODEL_CANDIDATES", json.dumps([{"id": NEW, "usd": 0.35, "found": core.iso(T0), "scout": True, "row": _row(NEW, 0.07)}]))
    def boom(*a, **k): raise RuntimeError("fal 503")
    monkeypatch.setattr(BK, "judge_pair", boom)
    res = ST.test_candidates(T0); t = ST._scout_log(T0)["tested"]
    assert res["ok"] is False and t["id"] == NEW and t["new_score"] is None and t["why"].startswith("the test failed"), (res, t)
    assert _cand() == [] and ST.test_candidates(T0) is None
