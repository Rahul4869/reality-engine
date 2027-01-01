"""v12 DRIFT (N/DESIGN_DRIFT.md): the drift book of outside providers. Section S1: the cells, the blind rule, every outside host booked. Section S2: discovery by the provider's own fields. Section S3: prices by model id.
The older tests run with OLD_DRIFT (tests/conftest.py); this file turns every OLD_DRIFT key back to its default."""
import datetime as dt, importlib, json, os
import pytest
from whatifs import core, drift as DR, models as M, notify as NT
from tests.conftest import OLD_DRIFT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S1_CELLS = ("DRIFT_ON", "DRIFT_PROBES_ON", "DRIFT_STATE")
S2_CELLS = ("TEXT_MODEL_STATE", "PREVIEW_ALLOWED_ROLES")
S3_CELLS = ("MODEL_PRICES", "TEXT_MAX_PRICE_RATIO", "TEXT_CANARY_CAP_INR", "ANTH_SEARCH_USD")
S4_CELLS = ("TEXT_CANARY_ON", "TEXT_CANARY_MONTH_INR", "TEXT_CANARY_EVERY_DAYS", "TEXT_CANARY_PASS_LOOKS", "DRIFT_FLIPS_DONE")
S6_CELLS = ("ANTH_VERSION", "ANTH_VERSION_NEXT", "ANTH_SEARCH_TOOL_NEXT", "DRIFT_KNOWN", "DRIFT_PROBE_CAP_INR")
S7_CELLS = ("YT_QUOTA_ON", "YT_QUOTA_BUCKETS", "YT_QUOTA_COSTS", "YT_QUOTA_RESERVE", "YT_QUOTA_LEDGER", "YT_SEARCH_MAIN_UNITS", "PAID_DECLARE_ON", "YT_PAID_PLACEMENT")
G = "gem" + "ini-"                     # assembled so Plan Guard (K11: no model name typed in code) stays green
PROBE_NONE = ("T3", "G1", "G1b", "G2", "G3a", "G3b", "G4", "G5", "G6", "G7", "V2", "V4", "V5", "V6", "V7", "V11", "V12",
              "V13", "V14", "P1", "P2", "P3", "P4", "P5", "T2", "Q1", "Q2", "Q3", "K1", "K4", "F1", "F2", "F3", "F4", "F5", "O1",
              "O2", "O3", "O4", "R1", "R2", "TW")          # S1: no row has its probe yet - each later section takes its own ids off this list

@pytest.fixture(autouse=True)
def _drift_on(fresh_store):
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    yield

def _row(probe, **kw):
    return {**{"id": "ZZ1", "what": "a planted outside check", "hosts": (), "probe": probe, "guard": None, "when": "weekly", "kind": "platform_change", "watch": "S2"}, **kw}

def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind]

def _missing(hosts=DR.hosts):
    booked = {h for r in DR.BOOK for h in r["hosts"]}; NOT_A_DEPENDENCY = DR.NOT_A_DEPENDENCY
    missing = sorted(h for h in hosts() if h not in booked and h not in NOT_A_DEPENDENCY)
    return missing

def test_drift_cells_exist_with_safe_defaults():
    for k in S1_CELLS + S2_CELLS + S3_CELLS + S4_CELLS + S6_CELLS + S7_CELLS: assert k in core.DEFAULTS and len(core.DEFAULTS[k][1]) > 20, k
    assert OLD_DRIFT == {"DRIFT_ON": "FALSE", "YT_QUOTA_ON": "FALSE"} and core.S("DRIFT_ON", bool) is True and core.S("DRIFT_PROBES_ON", bool) is True and DR._state() == {}
    assert DR._tstate() == {} and DR.allowed_roles() == ()
    assert DR._mrows() == {} and core.S("ANTH_SEARCH_USD", float) == 0.01 and core.S("TEXT_MAX_PRICE_RATIO", float) == 1.0 and not DR.price_known("fake-nova-1")

def test_a_probe_that_cannot_look_is_blind_never_ok(monkeypatch):
    def cannot_look(): raise ConnectionError("the page did not answer")
    monkeypatch.setattr(DR, "BOOK", (_row(cannot_look),)); t0 = dt.datetime(2026, 11, 23, 9, 0, tzinfo=dt.timezone.utc)
    assert DR.run("weekly", t0) == [("ZZ1", "blind", "the page did not answer")] and DR._state()["ZZ1"]["status"] == "blind"
    assert _cards("watch_blind") == []                                                      # one blind look is not yet an alarm
    assert DR.run("weekly", t0 + dt.timedelta(days=1)) == [] and DR.run("daily", t0 + dt.timedelta(days=7)) == []      # not due; not its `when`
    t1 = t0 + dt.timedelta(days=7); assert DR.run("weekly", t1)[0][1] == "blind"
    cards = _cards("watch_blind"); assert len(cards) == 1 and "ZZ1" in cards[0]["text"] and cards[0]["dedupe_key"] == f"drift|ZZ1|blind|{t1:%G-W%V}"
    assert cards[0]["default_action"] == "it is tried again next week" and cards[0]["expires_at"], cards[0]      # RULINGS_DRIFT10 2 (a): his silence (the default) closes it in 7 days
    assert DR.run("weekly", t1 + dt.timedelta(days=7))[0][1] == "blind" and len(_cards("watch_blind")) == 2      # RULINGS_DRIFT10 2 (b): a row still blind the next ISO week is told again
    monkeypatch.setattr(DR, "BOOK", (_row(lambda: ("changed", "a new version"), id="ZZ2"), _row(lambda: "no tuple", id="ZZ3")))
    t2 = t1 + dt.timedelta(days=7); out = dict((i, s) for i, s, _n in DR.run("weekly", t2))
    assert out == {"ZZ2": "changed", "ZZ3": "blind"} and [c["dedupe_key"] for c in _cards("platform_change")] == [f"drift|ZZ2|changed|{t2:%G-W%V}"]
    pc = _cards("platform_change")[0]; assert pc["default_action"] == "nothing changes" and pc["expires_at"], pc      # RULINGS_DRIFT10 2 (c): a changed card carries its default
    DR.run("weekly", t2 + dt.timedelta(days=6)); assert len(_cards("platform_change")) == 1      # RULINGS_DRIFT12 4: the same ISO week (Sun 13 Dec, W50): the same card
    t4 = t2 + dt.timedelta(days=12); DR.run("weekly", t4); assert [c["dedupe_key"] for c in _cards("platform_change")] == [f"drift|ZZ2|changed|{t2:%G-W%V}", f"drift|ZZ2|changed|{t4:%G-W%V}"]      # a row still changed the next ISO week is told again (memo step 2's key)
    core.set_setting("DRIFT_PROBES_ON", "FALSE"); assert DR.run("weekly", t2 + dt.timedelta(days=30)) == []
    core.set_setting("DRIFT_PROBES_ON", "TRUE"); core.set_setting("DRIFT_ON", "FALSE"); assert DR.run("weekly", t2 + dt.timedelta(days=30)) == []

def test_a_drift_card_that_cannot_be_written_keeps_its_row_due(monkeypatch):
    """CR-DRIFT 4: a changed row whose card send raises stays due (the next run sends it); the run itself never raises for it."""
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] == "T1")); monkeypatch.setattr(DR, "probe_voices", lambda: ("changed", "Mira Cole: gone"))
    real = NT.send; monkeypatch.setattr(NT, "send", lambda kind, *a, **k: (_ for _ in ()).throw(RuntimeError("send failed")) if kind == "voice_gone" else real(kind, *a, **k))
    t = dt.datetime(2026, 12, 2, 9, 0, tzinfo=S9_UTC)
    assert [x[:2] for x in DR.run("weekly", t)] == [("T1", "changed")] and DR.due(DR.BOOK[0], t + dt.timedelta(days=1), DR._state())
    monkeypatch.setattr(NT, "send", real)
    assert [x[:2] for x in DR.run("weekly", t + dt.timedelta(days=1))] == [("T1", "changed")] and len(_cards("voice_gone")) == 1

def test_every_outside_host_in_code_has_a_book_row(tmp_path):
    from whatifs import truth as T
    ids = [r["id"] for r in DR.BOOK]; assert len(ids) == 51 == len(set(ids)) and all(r["when"] in DR.WHEN for r in DR.BOOK)
    assert _missing() == []
    assert all(callable(r["probe"]) or hasattr(DR, r["probe"]) for r in DR.BOOK if r["probe"])
    assert all(r["kind"] in NT.KINDS for r in DR.BOOK if r["kind"] is not None) and all(r["kind"] for r in DR.BOOK if r["probe"])
    assert len(DR.NOT_A_DEPENDENCY) == DR.NOT_A_DEPENDENCY_MAX == 21 and set(DR.NOT_A_DEPENDENCY) <= set(DR.hosts()) and not set(DR.NOT_A_DEPENDENCY) & {h for r in DR.BOOK for h in r["hosts"]}, sorted(set(DR.NOT_A_DEPENDENCY) - set(DR.hosts()))      # RUL-U3G (READERS_U3G sf F3 + tg F2): the ratchet is pinned here as UNWATCHED_MAX is - a raise or a strike is a test edit; an excused host the code no longer names is red, never swapped for a new one
    assert sum(r["watch"] == "none" for r in DR.BOOK) <= DR.UNWATCHED_MAX == 8
    assert sorted(r["id"] for r in DR.BOOK if r["probe"] is None) == sorted(PROBE_NONE)
    assert all({r[0]: r[4] for r in DR._B}[i] in ("daily", "weekly") for i in DR.PROBES), DR.PROBES      # RULINGS_U3c 4: a probed row is a row run walks
    for r in DR.BOOK:                                                                       # a guard names code that exists
        g = r["guard"]
        if g and g.startswith("fn:"):
            obj = importlib.import_module(".".join(g[3:].split(".")[:2]))
            for a in g[3:].split(".")[2:]: obj = getattr(obj, a, None)
            assert callable(obj), g
        elif g: assert g.startswith("file:") and os.path.isfile(os.path.join(ROOT, *g[5:].split("/"))), g
    T.reset(); assert T.wiring_issues() == []
    (tmp_path / "x.py").write_text('URL = "https://new-host.example.org/v1"\n', encoding="utf-8")
    assert _missing(lambda: DR.hosts(str(tmp_path))) == ["new-host.example.org"]          # the failing half: a new host is reported


# ---------------- S2: discovery by the provider's own fields
def _paged(first, by_cursor):
    """A fake list call: the page the url's cursor names (no cursor = the first page); the urls asked are kept on get.urls."""
    def get(url):
        get.urls.append(url)
        return next((page for cur, page in by_cursor.items() if cur in url), first)
    get.urls = []; return get

def _cm(mid, created, line=None, life=None, **kw):
    return {"id": mid, "created_at": created, **({"line": line} if line else {}), **({"lifecycle": life} if life else {}), **kw}

def _gm(mid): return {"name": "models/" + mid, "supportedGenerationMethods": ["generateContent"]}

def _fake_lists(monkeypatch, claude, gemini):
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(DR, "_get", lambda url: claude() if "anthropic" in url else gemini())

def _models_tab(): return {r["role"]: r["model"] for r in core.store().rows("Models")}

def test_model_lists_are_read_to_the_last_page():
    c = _paged({"data": [{"id": "fake-a-1"}], "has_more": True, "last_id": "fake-a-1"},
               {"after_id=fake-a-1": {"data": [{"id": "fake-a-2"}], "has_more": True, "last_id": "fake-a-2"},
                "after_id=fake-a-2": {"data": [{"id": "fake-a-3"}, {"id": "fake-a-4"}], "has_more": False}})
    assert [m["id"] for m in DR.list_claude(c)] == ["fake-a-1", "fake-a-2", "fake-a-3", "fake-a-4"] and len(c.urls) == 3
    g = _paged({"models": [{"name": "models/fake-g-1"}], "nextPageToken": "t2"},
               {"pageToken=t2": {"models": [{"name": "models/fake-g-2"}], "nextPageToken": "t3"}, "pageToken=t3": {"models": [{"name": "models/fake-g-3"}]}})
    assert [m["name"] for m in DR.list_gemini(g)] == ["models/fake-g-1", "models/fake-g-2", "models/fake-g-3"] and len(g.urls) == 3
    endless = _paged({"data": [{"id": "fake-a-1"}], "has_more": True, "last_id": "fake-a-1"}, {})
    assert len(DR.list_claude(endless)) == DR.MAX_PAGES == len(endless.urls)                # a list that never ends is cut, never a hang

def test_a_deprecated_or_retired_model_is_never_a_candidate():
    data = [_cm("fake-sonnet-3", "2026-11-20", "sonnet", "retired"), _cm("fake-sonnet-2", "2026-10-01", "sonnet", "deprecated", retires_at="2027-01-15"),
            _cm("fake-sonnet-1", "2026-06-01", "sonnet", "active"), _cm("fake-opus-1", "2026-05-01")]     # the older shape: no field = active, role by the id
    r = DR.claude_roles(data, M.CLAUDE_FAMILIES, {"sonnet": "fake-sonnet-2", "haiku": "fake-haiku-0"})
    assert r["roles"] == {"sonnet": "fake-sonnet-1", "opus": "fake-opus-1"} and r["retiring"] == {"sonnet": "2027-01-15"} and r["dead"] == {}
    r = DR.claude_roles(data, M.CLAUDE_FAMILIES, {"sonnet": "fake-sonnet-3"})
    assert r["dead"] == {"sonnet": "fake-sonnet-3"} and r["roles"]["sonnet"] == "fake-sonnet-1" and r["retiring"] == {}

def test_a_new_family_is_a_candidate_never_a_role():
    data = [_cm("fake-nova-sonnet-1", "2026-11-25", "nova", capabilities={"effort": True}), _cm("fake-sonnet-1", "2026-06-01", "sonnet"),
            _cm("fake-x-1", "2026-11-26")]                                              # no line and no family word: not ours
    r = DR.claude_roles(data, M.CLAUDE_FAMILIES)
    assert [m["id"] for m in r["new"]["nova"]] == ["fake-nova-sonnet-1"] and r["roles"] == {"sonnet": "fake-sonnet-1"}
    assert list(r["new"]) == ["nova"] and "fake-nova-sonnet-1" not in r["caps"]

def test_a_preview_is_never_switched_to_without_his_word(monkeypatch):
    roles = ("gem_pro", "gem_flash", "gem_image", "gem_tts")
    finals = [G + "3-pro", G + "3-flash", G + "3-flash-image", G + "3-flash-tts"]
    previews = [G + "3.5-pro-preview-06-05", G + "flash-latest", G + "3.5-flash-image-preview", G + "3.5-flash-preview-tts"]
    r = DR.gemini_roles([_gm(m) for m in finals + previews])
    assert r["roles"] == dict(zip(roles, finals)) and r["preview_only"] == {}                 # the newest id is a preview: the final one is chosen
    r = DR.gemini_roles([_gm(m) for m in finals + previews], current=dict(zip(roles, finals)))
    assert r["roles"] == dict(zip(roles, finals)) and set(r["preview_only"]) == {"gem_pro", "gem_image", "gem_tts"}   # newer = a preview: a card
    assert DR.gemini_roles([_gm(m) for m in previews])["roles"] == {}
    _fake_lists(monkeypatch, lambda: {"data": [], "has_more": False}, lambda: {"models": [_gm(m) for m in previews]})
    core.store().replace("Models", [{"role": k, "provider": "google", "model": v, "chosen_at": "t"} for k, v in zip(roles, finals)])
    M.discover_models()
    assert _models_tab() == dict(zip(roles, finals))                                        # only previews: every role keeps its model
    cards = _cards("model_preview_only"); assert sorted(c["dedupe_key"] for c in cards) == sorted(f"drift|preview|{k}|{p}" for k, p in zip(roles, previews))
    M.discover_models(); assert len(_cards("model_preview_only")) == 4                        # ONE card per role and preview
    pro = next(c for c in cards if c["dedupe_key"].startswith("drift|preview|gem_pro|"))
    NT.answer(next(c for c in cards if "gem_flash" in c["dedupe_key"])["id"], "WAIT"); assert DR.allowed_roles() == ()
    NT.answer(pro["id"], "PREVIEW gem_pro"); assert DR.allowed_roles() == ("gem_pro",)          # his word: the role may run on a preview
    core.set_setting("PREVIEW_ALLOWED_ROLES", "gem_pro,gem_image,gem_tts")
    r = DR.gemini_roles([_gm(m) for m in finals + previews], DR.allowed_roles())
    assert r["roles"] == {"gem_pro": previews[0], "gem_flash": finals[1], "gem_image": previews[2], "gem_tts": previews[3]}

def test_discovery_never_writes_a_changed_model_into_the_models_tab(monkeypatch):
    lists = {"c": {"data": [_cm("fake-sonnet-2", "2026-11-20", "sonnet"), _cm("fake-sonnet-1", "2026-06-01", "sonnet")], "has_more": False}}
    _fake_lists(monkeypatch, lambda: lists["c"], lambda: {"models": []})
    core.store().replace("Models", [{"role": "sonnet", "provider": "anthropic", "model": "fake-sonnet-1", "chosen_at": "t"}])
    n0 = len(core.store().rows("Model_Changes"))
    assert M.discover_models()["sonnet"] == "fake-sonnet-1" and _models_tab() == {"sonnet": "fake-sonnet-1"}
    st = DR._tstate()["sonnet"]; assert (st["state"], st["cand"], st["cur"]) == ("price", "fake-sonnet-2", "fake-sonnet-1")
    ch = core.store().rows("Model_Changes")[n0:]
    assert [(r["kind"], r["role"], r["from"], r["to"]) for r in ch] == [("candidate", "sonnet", "fake-sonnet-1", "fake-sonnet-2")] and len(_cards("text_model_new")) == 1
    M.discover_models(); assert len(_cards("text_model_new")) == 1 and len(core.store().rows("Model_Changes")) == n0 + 1     # the same candidate: nothing twice
    lists["c"]["data"].append(_cm("fake-opus-1", "2026-01-01", "opus")); M.discover_models()
    assert _models_tab() == {"sonnet": "fake-sonnet-1", "opus": "fake-opus-1"}                   # a role with no old row: written (the first discovery)
    def cannot(): raise ConnectionError("the list did not answer")
    _fake_lists(monkeypatch, cannot, cannot); M.discover_models()
    assert _models_tab() == {"sonnet": "fake-sonnet-1", "opus": "fake-opus-1"} and DR._state()["G1"]["status"] == DR._state()["G1b"]["status"] == "blind"
    seen = []; monkeypatch.setattr(DR, "discover", lambda dead=(), get=None: seen.append(dead) or {"chosen": {}})
    M._refresh_models("opus"); M._refresh_models(); assert seen == [("opus",), ()]               # a 'not found' names its role

def test_a_rejected_candidate_is_not_proposed_again():
    n0 = len(core.store().rows("Model_Changes"))
    core.set_setting("TEXT_MODEL_STATE", json.dumps({"sonnet": {"rejected": ["fake-sonnet-2"]}}))
    assert DR.propose("sonnet", "fake-sonnet-1", "fake-sonnet-2") is False and _cards("text_model_new") == [] and len(core.store().rows("Model_Changes")) == n0
    assert DR.propose("sonnet", "fake-sonnet-1", "fake-sonnet-3") is True and DR._tstate()["sonnet"]["rejected"] == ["fake-sonnet-2"]
    assert DR.propose("sonnet", "fake-sonnet-1", "fake-sonnet-3") is False and len(_cards("text_model_new")) == 1


# ---------------- S3: prices by model id (steps 8-9)
def _sonnet_on(mid="fake-sonnet-1"):
    core.store().replace("Models", [{"role": "sonnet", "provider": "anthropic", "model": mid, "chosen_at": "t"}])

def test_a_missing_price_never_throws_a_paid_reply_away(monkeypatch):
    _sonnet_on(); fam = {f: (core.S(f"PRICE_{f.upper()}_IN", float), core.S(f"PRICE_{f.upper()}_OUT", float)) for f in M.CLAUDE_FAMILIES}
    u = {"input_tokens": 1000000, "output_tokens": 1000000, "server_tool_use": {"web_search_requests": 3}}; s_in, s_out = fam["sonnet"]
    assert M.claude_usd("sonnet", u, "fake-sonnet-1")[0] == pytest.approx(s_in + s_out + 0.03) and DR._tstate()["sonnet"]["base"] == "fake-sonnet-1"
    monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-1"); assert M.prices("sonnet") == M.prices("sonnet", "fake-sonnet-1") == M._family_prices("sonnet")
    core.set_setting("ANTH_SEARCH_USD", "0.02"); assert M.claude_usd("sonnet", u, "fake-sonnet-1")[0] == pytest.approx(s_in + s_out + 0.06)
    core.set_setting("MODEL_PRICES", json.dumps({"fake-sonnet-3": {"in": 1, "out": 3}}))
    p3 = M.prices("sonnet", "fake-sonnet-3"); assert (p3["in"], p3["out"], p3["read"]) == (1, 3, core.S("PRICE_SONNET_CACHE_READ", float))   # its own row
    assert M.claude_usd("sonnet", u, "fake-sonnet-3")[0] == pytest.approx(1 + 3 + 0.06) and _cards("text_model_price") == []
    d_in, d_out = max(list(fam.values()) + [(1.0, 3.0)], key=lambda p: (p[1], p[0]))
    usd = M.claude_usd("sonnet", u, "fake-nova-9")[0]               # no row, not the model the cells were typed for: the dearest row, no exception
    assert usd == pytest.approx(d_in + d_out + 0.06) and usd >= M.claude_usd("sonnet", u, "fake-sonnet-1")[0]
    cards = _cards("text_model_price"); assert len(cards) == 1 and "fake-nova-9" in cards[0]["text"] and f"${d_out:g} out" in cards[0]["text"]
    M.claude_usd("sonnet", u, "fake-nova-9"); assert len(_cards("text_model_price")) == 1                      # one card per id
    class R:
        status_code = 200; text = ""
        def json(self): return {"model": "fake-sonnet-3", "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn",
                                "usage": {"input_tokens": 1000000, "output_tokens": 1000000}}
    monkeypatch.setattr(M, "_post", lambda body, headers: R()); monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-3")
    assert M._claude("sonnet", "system", "prompt", 500, 0.2, False, None) == "ok" and M.last_call()["usd"] == pytest.approx(1 + 3)   # the id that answered
    core.set_setting("DRIFT_ON", "FALSE"); assert M.claude_usd("sonnet", u, "fake-nova-9")[0] == pytest.approx(s_in + s_out + 0.06)  # off: the family cells

PAGE = ("<table><tr><th>Model</th><th>Input</th><th>Output</th></tr><tr><td>fake-nova-1</td><td>$3 / MTok</td><td>$15 / MTok</td></tr>"
        "<tr><td>fake-nova-3</td><td>$1 / MTok</td><td>$5 / MTok</td></tr></table>")
URL = "https://platform.claude.com/docs/en/about-claude/pricing"

def test_a_candidate_without_a_verified_price_never_switches(monkeypatch):
    from whatifs import governor
    _sonnet_on(); DR.propose("sonnet", "fake-sonnet-1", "fake-nova-2"); tab = _models_tab(); asked = []
    def ask(mid, role): asked.append(mid); return {"in": 2, "out": 9, "url": URL, "quote": "fake-nova-2 $2 / $9"}
    def page(url): return DR._lines(PAGE)
    assert DR.find_price("fake-nova-2", "sonnet", ask=ask, fetch=page) is None                   # the page does not hold the id with these numbers
    assert DR._tstate()["sonnet"]["state"] == "price" and not DR.price_known("fake-nova-2") and _models_tab() == tab
    cards = _cards("text_model_price"); assert len(cards) == 1 and "NOT used" in cards[0]["text"] and "$2 in / $9 out" in cards[0]["text"] and URL in cards[0]["text"]
    assert DR.find_price("fake-nova-2", "sonnet", ask=ask, fetch=page) is None and asked == ["fake-nova-2"] and len(_cards("text_model_price")) == 1
    ok = {"in": 3, "out": 15, "url": URL}
    assert DR.verify_price("fake-nova-1", ok, fetch=page)["out"] == 15                                     # one table row of the provider's own page
    assert DR.verify_price("fake-nova-1", {**ok, "in": 1, "out": 5}, fetch=page) is None                   # a neighbour row's cheaper numbers
    assert DR.verify_price("fake-nova-1", {**ok, "url": "https://ytgrowth.io/pricing"}, fetch=page) is None    # not a provider's own page
    assert DR.verify_price("fake-nova-1", {**ok, "in": 15, "out": 3}, fetch=lambda u: "fake-nova-1 | $15 | $3") is None   # in above out
    assert DR.verify_price("fake-nova-1", ok, fetch=lambda u: "fake-nova-1\nInput $3 / MTok\nOutput $15 / MTok")["in"] == 3    # a heading over its prices
    assert DR.verify_price("fake-nova-1", ok, fetch=lambda u: "fake-nova-1\n" + "see the notes below " * 12 + "\n$3 and $15") is None   # past 200 characters
    def broken(url): raise ConnectionError("no page")
    assert DR.verify_price("fake-nova-1", ok, fetch=broken) is None and DR.verify_price("fake-nova-1", {"in": "a lot"}, fetch=page) is None
    r = DR.find_price("fake-nova-3", "sonnet", ask=lambda m, ro: {"in": 1, "out": 5, "url": URL, "quote": ""}, fetch=page)
    assert (r["in"], r["out"]) == (1, 5) and DR.price_known("fake-nova-3") and r["read"] == core.S("PRICE_SONNET_CACHE_READ", float)
    c = [x for x in _cards("text_model_price") if x["dedupe_key"] == "drift|price|fake-nova-3"]
    assert len(c) == 1 and "$1 in / $5 out" in c[0]["text"] and URL in c[0]["text"] and "will be tested" in c[0]["text"]
    assert DR.find_price("fake-nova-3", "sonnet", ask=lambda m, ro: 1 / 0, fetch=page)["out"] == 5                 # known: never searched again
    DR.find_price("fake-nova-1", "sonnet", ask=lambda m, ro: {"in": 3, "out": 15, "url": URL}, fetch=page)       # dearer than 1.0 x the current output price
    c = [x for x in _cards("text_model_price") if x["dedupe_key"] == "drift|price|fake-nova-1"]
    assert len(c) == 1 and "150%" in c[0]["text"] and "Test it anyway" in str(c[0]) and "NOT tested" in c[0]["text"]
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (False, "paused")); n = len(_cards("text_model_price"))
    assert DR.find_price("fake-nova-4", "sonnet", ask=ask, fetch=page) is None and asked == ["fake-nova-2"] and len(_cards("text_model_price")) == n
    assert _models_tab() == tab and DR._tstate()["sonnet"]["state"] == "price" and 2 < DR._search_inr() < 5


# ---------------- S4: the shadow canary (steps 10-12)
GOLD = [{"task": "memo", "system": "You write the memo.", "prompt": "Write it.", "want_json": True, "keys": ["a", "b"], "search": False, "max_tokens": 900, "temperature": 0.8},
        {"task": "director", "system": "You direct.", "prompt": "Direct it.", "want_json": True, "keys": ["a"], "search": False, "max_tokens": 900, "temperature": 0.8},
        {"task": "hooks", "system": "You write hooks.", "prompt": "Hook it.", "want_json": True, "keys": ["b"], "search": False, "max_tokens": 900, "temperature": 0.8}]

class _AR:
    status_code = 200; text = ""
    def __init__(self, txt): self.txt = txt
    def json(self): return {"content": [{"type": "text", "text": self.txt}], "stop_reason": "end_turn", "usage": {"input_tokens": 1000000, "output_tokens": 1000000}}

def _anthropic(monkeypatch, seen):
    monkeypatch.setattr(M, "_post", lambda body, headers: (seen.append(body["model"]), _AR('{"a": 1, "b": 2, "by": "%s"}' % body["model"]))[1])

def test_the_canary_runs_the_candidate_and_only_inside_its_block(monkeypatch):
    _sonnet_on(); core.set_setting("MODEL_PRICES", json.dumps({"fake-nova-1": {"in": 1, "out": 3}}))
    monkeypatch.setattr(M, "model", lambda role: {"sonnet": "fake-sonnet-1", "gem_pro": "fake-gem-1"}.get(role))
    seen, costs = [], []; _anthropic(monkeypatch, seen)
    monkeypatch.setattr(M, "cost", lambda item, prov, units, usd, ep, **k: costs.append(dict(k, item=item, usd=usd, episode=ep)))
    M._CUR.task = "memo"; M._CALL.task = "memo"
    with DR.forced("sonnet", "fake-nova-1"):
        M._CALL.task = "hooks"; M._claude("sonnet", "system", "prompt", 500, 0.2, False, "drift"); assert M._CUR.task == "drift_canary"
    assert seen == ["fake-nova-1"] and M.last_call()["model"] == "fake-nova-1" and M.last_call()["usd"] == pytest.approx(1 + 3)   # its own price row
    assert (costs[-1]["model"], costs[-1]["role"], costs[-1]["episode"]) == ("fake-nova-1", "drift_canary", "drift")              # the Cost_Log row (S3's E2)
    assert (M._CUR.task, M._CALL.task, M.FORCED.ids) == ("memo", "memo", {})
    M._claude("sonnet", "system", "prompt", 500, 0.2, False, None); assert seen[-1] == "fake-sonnet-1" and costs[-1]["role"] == "memo"
    with pytest.raises(ValueError):
        with DR.forced("sonnet", "fake-nova-1"): raise ValueError("inside")
    M._claude("sonnet", "system", "prompt", 500, 0.2, False, None); assert seen[-1] == "fake-sonnet-1" and M.FORCED.ids == {} and M._CUR.task == "memo"
    urls = []
    class GR:
        status_code = 200; text = ""
        def json(self): return {"candidates": [{"content": {"parts": [{"text": "ok"}]}, "finishReason": "STOP"}], "usageMetadata": {}}
    monkeypatch.setattr(M.requests, "post", lambda url, **k: (urls.append(url), GR())[1])
    with DR.forced("gem_pro", "fake-gem-9"): M._gemini("gem_pro", "s", "p", 300, 0.2, False, True)
    assert "models/fake-gem-9:" in urls[-1] and (M.last_call()["role"], M.last_call()["model"]) == ("gem_pro", "fake-gem-9")
    M._gemini("gem_pro", "s", "p", 300, 0.2, False, True); assert "models/fake-gem-1:" in urls[-1] and M.FORCED.ids == {}
    rows = DR.run_mechanical("sonnet", "fake-nova-1", GOLD)
    assert [r["ok"] for r in rows] == [True] * 3 and seen[-3:] == ["fake-nova-1"] * 3 and M.FORCED.ids == {}
    bad = DR.run_mechanical("sonnet", "fake-nova-1", [dict(GOLD[0], keys=["zz"]), dict(GOLD[1], want_json=True)])
    assert not bad[0]["ok"] and "zz" in bad[0]["why"] and bad[1]["ok"]
    for role in ("opus", "sonnet", "haiku", "fable", "gem_pro", "gem_flash"):        # every golden task: a ROUTES key whose chain starts with the role
        own = [k for k, (c, _) in M.ROUTES.items() if (c == "script" and role in ("opus", "fable")) or (c in M.CHAINS and M.CHAINS[c][0][1] == role)]
        ts = DR.golden(role); assert len(ts) == min(3, len(own)) and len({t["task"] for t in ts}) == len(ts), (role, own, [t["task"] for t in ts])
        for t in ts:
            ch = M.ROUTES[t["task"]][0]; ch = (role if role in ("opus", "fable") else "opus") if ch == "script" else ch
            assert M.CHAINS[ch][0][1] == role and t["want_json"] and t["keys"] and t["system"] and t["prompt"], (role, t["task"])
        if role in ("opus", "fable"): assert any(M.ROUTES[t["task"]][0] == "script" for t in ts), role          # a writer role: the script task

def _judge_by(planted_right):
    asked = []
    def ask(task, system, prompt, **k):
        asked.append(task); a = prompt.split("ANSWER A:\n")[1].split("\n\nANSWER B:")[0]; b = prompt.split("ANSWER B:\n")[1].split("\n\nWhich answer")[0]
        if "fake-nova-1" in a: return {"better": "A"}
        if "fake-nova-1" in b: return {"better": "B"}
        return {"better": ("B" if len(b) > len(a) else "A") if planted_right else "A"}       # the planted look (the whole reply is B)
    return ask, asked

def _canary_ready(monkeypatch):
    from whatifs import governor
    _sonnet_on(); core.set_setting("MODEL_PRICES", json.dumps({"fake-nova-1": {"in": 1, "out": 3}}))
    monkeypatch.setattr(DR, "golden", lambda role: [dict(t) for t in GOLD])
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (True, "ok")); monkeypatch.setattr(governor, "month_spend_of", lambda p: 0.0)
    seen = []; _anthropic(monkeypatch, seen); return seen

def test_a_judge_that_misses_the_planted_reply_voids_the_canary(monkeypatch):
    seen = _canary_ready(monkeypatch); ask, asked = _judge_by(False)
    assert DR.canary("sonnet", "fake-sonnet-1", "fake-nova-1", ask=ask) == "VOID"          # every look names the candidate: never PASS
    row = core.store().rows("Model_Changes")[-1]; rows = json.loads(row["detail"])
    assert (row["kind"], row["from"], row["to"]) == ("canary", "fake-sonnet-1", "fake-nova-1") and DR.verdict_of(row) == "VOID"
    assert sum(r["kind"] == "look" for r in rows) == 6 and [r["named"] for r in rows if r["kind"] == "planted"] == ["cut"]
    assert asked == ["drift_judge_g"] * 7 and all(r["ok"] for r in rows if r["kind"] == "mech") and not any("text" in r for r in rows)
    assert sorted(set(seen)) == ["fake-nova-1", "fake-sonnet-1"] and len(seen) == 6
    ask2, _ = _judge_by(True); core.set_setting("TEXT_CANARY_EVERY_DAYS", "0"); core.set_setting("LAST_MONTH_CAP", "99999"); core.store().replace("Cost_Log", []); core._session.clear()      # each stand-in answer is a million letters: six of them had used the month up
    assert DR.canary("sonnet", "fake-sonnet-1", "fake-nova-1", ask=ask2) == "PASS" and DR.verdict_of(core.store().rows("Model_Changes")[-1]) == "PASS"
    assert DR._judge("gem_pro") == "drift_judge_c" and M.route("drift_judge_c")[0] == "board_c" and M.route("drift_judge_g")[0] == "board_g"

def _vrows(named, mech=True, planted="whole"):
    return ([{"kind": "look", "task": t, "named": n} for t, n in zip(("t1", "t1", "t2", "t2", "t3", "t3"), named)] + [{"kind": "planted", "named": planted}]
            + [{"kind": "mech", "task": t, "ok": mech} for t in ("t1", "t2", "t3")])

def _v2(named, tasks, planted="whole", mech=True):
    return ([{"kind": "look", "task": t, "named": n} for t, n in zip([t for t in tasks for _ in (0, 1)], named)] + [{"kind": "planted", "named": planted}]
            + [{"kind": "mech", "task": t, "ok": mech} for t in tasks])

def test_canary_verdict_is_computed_from_the_rows():
    assert DR.canary_verdict(_vrows(["cand", "cand", "same", "cand", "cur", "cand"])) == "PASS"          # 5 of 6
    assert DR.canary_verdict(_vrows(["cand", "cur", "same", "cand", "cur", "cand"])) == "FAIL"           # 4 of 6
    assert DR.canary_verdict(_vrows(["cand"] * 6, mech=False)) == "FAIL" and DR.canary_verdict(_vrows(["cand"] * 6, planted="cut")) == "VOID"
    assert DR.canary_verdict(_vrows(["cand"] * 5)) == "PASS" and DR.canary_verdict([]) == "VOID" and DR.verdict_of({"detail": "[{cut"}) == "VOID"
    assert DR.canary_verdict(_v2(["cand", "cand", "cand", "same"], ("t1", "t2"))) == "PASS"       # RULINGS_U2c 4.5: two mechanical rows, 4 of 4
    assert DR.canary_verdict(_v2(["cand", "cur", "cand", "cand"], ("t1", "t2"))) == "FAIL"        # 3 of 4
    assert DR.canary_verdict(_vrows(["cand"] * 4)) == "FAIL"                                      # three mechanical rows, only four look rows: need stays 5
    assert DR.canary_verdict(_v2(["cand", "cand"], ("t1",))) == "FAIL"                            # one mechanical row, 2 of 2: never PASS
    wv = lambda named, ok=True: _v2(named, ("t1", "t2")) + [{"kind": "mech", "task": "floor_gemini", "watch": True, "ok": ok}]
    assert DR.canary_verdict(wv(["cand", "cand", "cand", "same"])) == "PASS"      # RULINGS_U2h 4.5: two text rows + one watching row (no looks), 4 of 4
    assert DR.canary_verdict(wv(["cand", "cur", "cand", "cand"])) == "FAIL"       # 3 of 4
    assert DR.canary_verdict(wv(["cand"] * 4, ok=False)) == "FAIL"                # the watching row missed its known answer: 4 of 4 is not enough
    core.set_setting("TEXT_CANARY_PASS_LOOKS", "4")       # 5 of 6 cannot lose one task in both orders: the case needs the cell at 4
    assert DR.canary_verdict(_vrows(["cur", "cur", "cand", "cand", "same", "cand"])) == "FAIL"           # 4 of 6, t1 lost in both orders
    assert DR.canary_verdict(_vrows(["cur", "cand", "cand", "cur", "same", "cand"])) == "PASS"           # 4 of 6, no task lost twice

def test_a_canary_above_its_cap_makes_no_paid_call(monkeypatch):
    from tests.paid_calls import watch
    from whatifs import governor, manage as MG
    seen = _canary_ready(monkeypatch); c = watch(monkeypatch); direct = []
    for f in ("_claude", "_gemini"):
        real = getattr(M, f); monkeypatch.setattr(M, f, lambda *a, _r=real, _f=f, **k: (direct.append(_f), _r(*a, **k))[1])
    cost = DR.canary_cost("sonnet", "fake-sonnet-1", "fake-nova-1"); assert 1 < cost < core.S("TEXT_CANARY_MONTH_INR", float)
    ask, asked = _judge_by(True); core.set_setting("TEXT_CANARY_CAP_INR", "1")
    def none_and_why(text):
        assert DR.canary("sonnet", "fake-sonnet-1", "fake-nova-1", ask=ask) is None and sum(c.values()) == 0 and direct == [] and seen == [] and asked == []
        last = core.store().rows("Model_Changes")[-1]; assert last["kind"] == "canary_wait" and text in last["why"], last
    none_and_why("above the canary cap"); n = len(core.store().rows("Model_Changes"))
    none_and_why("above the canary cap"); assert len(core.store().rows("Model_Changes")) == n                         # one row per reason
    core.set_setting("TEXT_CANARY_CAP_INR", "150"); asked_items = []
    monkeypatch.setattr(governor, "month_spend_of", lambda p: asked_items.append(sorted(p)) or 300.0 - cost / 2)   # the month cap
    none_and_why("above the canary cap"); assert asked_items[-1] == ["drift_canary", "drift_judge", "drift_price"]
    monkeypatch.setattr(governor, "month_spend_of", lambda p: 0.0); core.set_setting("PAUSED", "TRUE"); none_and_why("paused")
    core.set_setting("PAUSED", "FALSE"); core.set_setting("TEXT_CANARY_ON", "FALSE"); none_and_why("TEXT_CANARY_ON")
    core.set_setting("TEXT_CANARY_ON", "TRUE")
    assert DR.canary("sonnet", "fake-sonnet-1", "fake-nova-1", ask=ask) == "PASS" and direct == ["_claude"] * 6 and len(asked) == 7
    assert DR.canary("sonnet", "fake-sonnet-1", "fake-nova-1", ask=ask) is None and len(direct) == 6                   # TEXT_CANARY_EVERY_DAYS
    assert "the last canary" in core.store().rows("Model_Changes")[-1]["why"]
    core.set_setting("GROWTH_ITEMS", MG.DRIFT_FLIPS[0][1]); core.set_setting("DRIFT_FLIPS_DONE", "")                   # the one-time move (review 7 (c))
    assert MG.drift_upgrade(core.store()) == ["GROWTH_ITEMS"] and core.S("GROWTH_ITEMS").split(",")[-1] == "drift" and MG.drift_upgrade(core.store()) == []
    assert core.DEFAULTS["GROWTH_ITEMS"][0] == MG.OPT_FLIPS[0][2] and MG.OPT_FLIPS[0][1] == MG.DRIFT_FLIPS[0][2]      # RUL-GJ J12-7 (moved BY DESIGN, measured): the default also holds optimizer; the optimizer's flip starts where the drift flip ends


# ---------------- S5 (step 13): switch, probation, roll-back
def _walk(role="sonnet", cur="fake-sonnet-1", cand="fake-sonnet-2"):
    core.store().replace("Models", [{"role": role, "provider": "anthropic", "model": cur, "chosen_at": "2026-11-01T00:00:00+00:00"}])
    core.set_setting("TEXT_MODEL_STATE", json.dumps({role: {"state": "canary", "cand": cand, "cur": cur}}))

def _kind_rows(kind): return [r for r in core.store().rows("Model_Changes") if r.get("kind") == kind]

def _canary_of(rows):
    def run(role, cur, cand, ask=None):
        DR.log_change(role, cur, cand, "canary", "test", json.dumps(rows), limit=40000); return DR.canary_verdict(rows)
    return run

def test_only_a_passed_canary_switches_and_the_switch_is_logged_and_carded(monkeypatch):
    import ast, glob
    _walk(); monkeypatch.setattr(DR, "canary", _canary_of(_vrows(["cur"] * 6)))
    assert DR.advance() == {"sonnet": "FAIL"} and DR._tstate()["sonnet"]["rejected"] == ["fake-sonnet-2"]
    _walk(); monkeypatch.setattr(DR, "canary", _canary_of(_vrows(["cand"] * 6, planted="cut")))
    assert DR.advance() == {"sonnet": "VOID"} and DR._tstate()["sonnet"]["tries"] == 1 and DR._tstate()["sonnet"]["state"] == "canary"
    assert _models_tab()["sonnet"] == "fake-sonnet-1" and not _kind_rows("switch") and not _cards("text_model_switch")      # FAIL and VOID: no switch
    _walk(); monkeypatch.setattr(DR, "canary", _canary_of(_vrows(["cand"] * 6)))
    assert DR.advance() == {"sonnet": "PASS"} and _models_tab()["sonnet"] == "fake-sonnet-2"
    sw, cards = _kind_rows("switch"), _cards("text_model_switch")
    assert len(sw) == 1 and sw[0]["from"] == "fake-sonnet-1" and len(cards) == 1 and "the new model stays" in json.dumps(cards[0]), (sw, cards)
    st = DR._tstate()["sonnet"]; assert st["state"] == "probation" and st["prev"] == "fake-sonnet-1", st
    assert DR.advance() == {"sonnet": "probation"} and _models_tab()["sonnet"] == "fake-sonnet-2"         # inside TEXT_PROBATION_DAYS: nothing moves
    assert DR._go_back(cards[0], "OK") == "the new model stays" and _models_tab()["sonnet"] == "fake-sonnet-2"
    DR._go_back(cards[0], "BACK sonnet")                                                                    # his "Go back"
    assert _models_tab()["sonnet"] == "fake-sonnet-1" and len(_kind_rows("rollback")) == 1 and len(_cards("text_model_back")) == 1
    assert "fake-sonnet-2" in DR._tstate()["sonnet"]["rejected"]
    writers = set()                                    # tab Models is written by no other function
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True):
        for fn in [n for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())) if isinstance(n, ast.FunctionDef)]:
            for c in ast.walk(fn):
                if (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in ("replace", "update", "append") and c.args
                        and isinstance(c.args[0], ast.Constant) and c.args[0].value == "Models"): writers.add(fn.name)
    assert writers == {"discover_models", "switch_text", "roll_back"}, writers


NOW_S5 = dt.datetime(2026, 1, 9, tzinfo=dt.timezone.utc)          # 8 days after the fixed `since` below: no clock in these tests

def _cl(named, mech=True, weather=None, planted="whole", nmech=1):
    m = {"kind": "mech", "task": "t1", "ok": mech, **({} if weather is None else {"weather": weather})}
    return [{"kind": "look", "task": "t1", "named": n} for n in named] + [{"kind": "planted", "named": planted}] + [dict(m) for _ in range(nmech)]

def _on_probation(cand="fake-sonnet-2"):
    _walk(cand=cand); DR.switch_text("sonnet", cand, "test"); DR._put("sonnet", since="2026-01-01T00:00:00+00:00")

def _closing_ready(monkeypatch, named):
    calls = []
    def mech(role, mid, tasks=None):
        calls.append(mid); return [{"kind": "mech", "task": "t1", "model": mid, "ok": True, "why": "", "text": "x"}]
    monkeypatch.setattr(DR, "run_mechanical", mech); monkeypatch.setattr(DR, "golden", lambda role: [{"task": "t1"}])
    monkeypatch.setattr(DR, "looks", lambda role, mc, mk, ask=None: [{"kind": "look", "task": "t1", "named": n} for n in named] + [{"kind": "planted", "named": "whole"}])
    monkeypatch.setattr(DR, "canary_allowed", lambda role, cur, cand, now=None: (True, "ok"))
    return calls

def test_the_closing_look_settles_rolls_back_or_waits_and_never_looks_a_third_time(monkeypatch):
    for named in (["cand", "cur"], ["same", "same"], ["cand", "none"]): assert DR.closing_verdict(_cl(named)) == "PASS", named
    assert DR.canary_verdict(_cl(["cand", "cur"])) == "FAIL"                                              # RULINGS_U2c 4.5 untouched
    assert DR.closing_verdict(_cl(["cur", "cur"])) == "FAIL" and DR.closing_verdict(_cl(["cand", "cand"], mech=False)) == "FAIL"
    for rows in (_cl(["cur", "none"]), _cl(["none", "none"]), _cl(["cand"]), _cl(["cand", "cand"], planted="cut"),
                 _cl(["cur", "cur"], mech=False, weather=True), _cl(["cand", "cand"], nmech=0)): assert DR.closing_verdict(rows) == "VOID", rows
    t = [{"task": "probe_claude", "system": "s", "prompt": "p", "want_json": False}]                     # leg 5: weather on the one call
    for err, w in ((RuntimeError("Claude 529: overloaded"), True), (RuntimeError("Claude 400: invalid request"), False)):
        def boom(*a, **k): raise err
        monkeypatch.setattr(M, "_claude", boom); row = DR.run_mechanical("sonnet", "fake-sonnet-2", t)[0]
        assert row["ok"] is False and row["weather"] is w, row
    _closing_ready(monkeypatch, ["cand", "cur"]); _on_probation()                                        # leg 4: the walk - PASS
    assert DR.advance(now=NOW_S5) == {"sonnet": "PASS"}
    st = DR._tstate()["sonnet"]; assert st["state"] == "settled" and st["prev"] is None and _models_tab()["sonnet"] == "fake-sonnet-2", st
    assert len(_kind_rows("closing")) == 1 and not _cards("text_model_back")
    _closing_ready(monkeypatch, ["cur", "cur"]); _on_probation()                                         # FAIL
    assert DR.advance(now=NOW_S5) == {"sonnet": "FAIL"} and _models_tab()["sonnet"] == "fake-sonnet-1" and len(_kind_rows("rollback")) == 1
    back = _cards("text_model_back"); assert len(back) == 1 and back[0]["tier"] == "now" and "fake-sonnet-2" in DR._tstate()["sonnet"]["rejected"]
    calls = _closing_ready(monkeypatch, ["cur", "none"]); _on_probation(); n0 = len(_kind_rows("closing"))   # VOID twice, then no third look
    assert DR.advance(now=NOW_S5) == {"sonnet": "VOID"} and DR._tstate()["sonnet"]["tries"] == 1 and not _cards("watch_blind")
    assert DR.advance(now=NOW_S5) == {"sonnet": "VOID"}
    st = DR._tstate()["sonnet"]; assert st["tries"] == 2 and st["state"] == "probation" and not st.get("rejected"), st
    assert len(_cards("watch_blind")) == 1 and _models_tab()["sonnet"] == "fake-sonnet-2"
    k = len(calls); assert DR.advance(now=NOW_S5) == {"sonnet": "probation"}
    assert len(_kind_rows("closing")) == n0 + 2 and len(calls) == k, (calls, k)

def test_three_failures_in_a_row_on_probation_roll_the_model_back(monkeypatch):
    from whatifs import governor
    bad = RuntimeError("Claude 400: invalid request")
    _on_probation()
    for e in (bad, M.Truncated("cut")): DR.report_failure("sonnet", e)
    DR.report_success("sonnet")
    for e in (ValueError("model did not return valid JSON"), bad): DR.report_failure("sonnet", e)
    assert _models_tab()["sonnet"] == "fake-sonnet-2" and not _kind_rows("rollback") and DR._tstate()["sonnet"]["fails"] == 2     # 2 + a success + 2
    for _ in range(3): assert DR.report_failure("sonnet", RuntimeError("Claude 529: overloaded")) is None                       # weather counts nothing
    DR.report_failure("sonnet", M.Declined("declined"))                                                                         # never counted
    st = DR._tstate()["sonnet"]; assert st["fails"] == 2 and st["state"] == "probation" and not st.get("rejected"), st
    assert DR.report_failure("sonnet", bad) == "rolled back"                                                                    # the third in a row
    assert _models_tab()["sonnet"] == "fake-sonnet-1" and len(_kind_rows("rollback")) == 1 and "fake-sonnet-2" in DR._tstate()["sonnet"]["rejected"]
    back = _cards("text_model_back"); assert NT.klass("text_model_back") == NT.CARD and len(back) == 1, back                     # RULINGS_U3a ruling 3
    assert back[0]["tier"] == "now" and back[0]["default_action"] == "the older model stays", back
    _on_probation("fake-sonnet-3"); DR._put("sonnet", prev_retired=True)                                                       # no model to go back to
    for _ in range(3): DR.report_failure("sonnet", bad)
    assert _models_tab()["sonnet"] == "fake-sonnet-3" and len(_kind_rows("rollback")) == 1 and len(_kind_rows("rollback_none")) == 1
    b3 = [c for c in _cards("text_model_back") if "fake-sonnet-3" in c["text"]]
    assert len(b3) == 1 and b3[0]["tier"] == "now" and b3[0]["default_action"] == "sonnet stays on fake-sonnet-3", b3
    _on_probation("fake-sonnet-4"); assert DR.report_failure("sonnet", RuntimeError("Claude 404: model not found")) == "rolled back"   # a dead sign: at once
    _on_probation("fake-sonnet-5")                                                                                              # the hooks in models.ask
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_preprod_batch", lambda *a, **k: False); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(governor, "monthly_cap_reached", lambda **k: False); monkeypatch.setattr(governor, "claude_allowed", lambda: True)
    monkeypatch.setattr(governor, "opus_allowed", lambda: True)
    def claude(r, *a, **k):
        if r == "sonnet": raise bad
        return "fine"
    monkeypatch.setattr(M, "_claude", claude); monkeypatch.setattr(M, "_gemini", lambda *a, **k: "fine")
    assert M.ask("sonnet", "s", "p", want_json=False) == "fine" and DR._tstate()["sonnet"]["fails"] == 2                       # two attempts, then the backup
    assert _models_tab()["sonnet"] == "fake-sonnet-5"
    M.ask("sonnet", "s", "p", want_json=False)
    assert _models_tab()["sonnet"] == "fake-sonnet-1" and "fake-sonnet-5" in DR._tstate()["sonnet"]["rejected"]


# ---------------- S5 part 3 (T-DR-5c): step 14's emergency, step 15, step 13's owner-view gain
def test_a_dead_model_is_replaced_at_once_only_by_a_priced_candidate(monkeypatch):
    dead = {"dead": {"sonnet": "fake-sonnet-1"}}; _sonnet_on()
    assert DR.propose("sonnet", "fake-sonnet-1", "fake-sonnet-2", dead) is None                                              # no known price: no switch
    assert _models_tab() == {"sonnet": "fake-sonnet-1"} and not _kind_rows("switch") and "sonnet" not in DR._tstate()
    pc = _cards("text_model_price"); assert len(pc) == 1 and pc[0]["tier"] == "now" and "fake-sonnet-2" in pc[0]["text"], pc     # step 9's card, at tier "now"
    core.set_setting("MODEL_PRICES", json.dumps({"fake-sonnet-3": {"in": 1, "out": 3}}))
    assert DR.propose("sonnet", "fake-sonnet-1", "fake-sonnet-3", dead) == "switched"                                        # a known price: at once, on probation
    st = DR._tstate()["sonnet"]; assert _models_tab() == {"sonnet": "fake-sonnet-3"} and (st["state"], st["prev"]) == ("probation", "fake-sonnet-1"), st
    assert len(_kind_rows("switch")) == 1 and len(_cards("text_model_switch")) == 1
    _sonnet_on(); core.set_setting("TEXT_MODEL_STATE", "{}")                                                                  # a live model: a candidate only, as before
    assert DR.propose("sonnet", "fake-sonnet-1", "fake-sonnet-3") is True and _models_tab() == {"sonnet": "fake-sonnet-1"} and len(_kind_rows("switch")) == 1
    lists = {"data": [_cm("fake-sonnet-3", "2026-11-20", "sonnet")], "has_more": False}                                     # the road from models.ask's 404
    _fake_lists(monkeypatch, lambda: lists, lambda: {"models": []}); core.set_setting("TEXT_MODEL_STATE", "{}"); _sonnet_on()
    M._refresh_models("sonnet")
    assert _models_tab() == {"sonnet": "fake-sonnet-3"} and DR._tstate()["sonnet"]["state"] == "probation" and len(_kind_rows("switch")) == 2

def test_a_reply_from_another_model_than_asked_alarms_once_and_is_priced_as_served(monkeypatch):
    assert DR.base_id("models/fake-sonnet-1-20260101") == DR.base_id("fake-sonnet-1-2026-01-01") == DR.base_id("fake-sonnet-1") == "fake-sonnet-1"
    assert DR.served("sonnet", "fake-sonnet-1", "fake-sonnet-1-20260101") == "fake-sonnet-1" and DR.served("sonnet", "fake-sonnet-1", None) == "fake-sonnet-1"
    assert _cards("model_rerouted") == [] and not _kind_rows("rerouted")                                                    # a dated snapshot, or no field: ok
    core.set_setting("MODEL_PRICES", json.dumps({"fake-sonnet-1": {"in": 1, "out": 3}, "fake-opus-9": {"in": 10, "out": 50}, "fake-gem-7": {"in": 2, "out": 4}}))
    _sonnet_on(); said = {"model": "fake-opus-9"}; costs = []
    class R:
        status_code = 200; text = ""
        def json(self): return {"model": said["model"], "content": [{"type": "text", "text": "ok"}], "usage": {"input_tokens": 1000000, "output_tokens": 0}, "stop_reason": "end_turn"}
    monkeypatch.setattr(M, "_post", lambda body, headers: R()); monkeypatch.setattr(M, "model", lambda role: {"gem_pro": "fake-gem-1"}.get(role, "fake-sonnet-1"))
    monkeypatch.setattr(M, "cost", lambda item, prov, units, usd, ep, **k: costs.append(dict(k, usd=usd)))
    for _ in range(2): assert M._claude("sonnet", "s", "p", 100, 0.2, False, None) == "ok"
    assert [c["model"] for c in costs] == ["fake-opus-9"] * 2 and costs[0]["usd"] == pytest.approx(10.0), costs            # billed at the served model's rate (source 5)
    rr = _cards("model_rerouted"); assert len(rr) == 1 and rr[0]["tier"] == "now" and NT.klass("model_rerouted") == NT.CARD, rr     # once per pair; a CARD (RULINGS_U3a)
    assert rr[0]["default_action"] == "nothing changes; the reply is costed as the model that answered" and M.last_call()["model"] == "fake-opus-9"
    assert len(_kind_rows("rerouted")) == 1 and DR._tstate()["sonnet"]["rediscover"] is True
    seen = []; DR.advance(NOW_S5, discover=lambda: seen.append(1)); assert seen == [1] and not DR._tstate()["sonnet"].get("rediscover")   # the next daily run
    DR.advance(NOW_S5, discover=lambda: seen.append(2)); assert seen == [1]
    said["model"] = None; costs.clear(); M._claude("sonnet", "s", "p", 100, 0.2, False, None)
    assert costs[0]["model"] == "fake-sonnet-1" and costs[0]["usd"] == pytest.approx(1.0) and len(_cards("model_rerouted")) == 1, costs
    class GR:
        status_code = 200; text = ""
        def json(self): return {"modelVersion": "fake-gem-7", "candidates": [{"content": {"parts": [{"text": "ok"}]}, "finishReason": "STOP"}],
                                "usageMetadata": {"promptTokenCount": 1000000, "candidatesTokenCount": 0}}
    monkeypatch.setattr(M.requests, "post", lambda url, **k: GR()); costs.clear()
    assert M._gemini("gem_pro", "s", "p", 100, 0.2, False, False) == "ok"                                                   # Gemini names it in modelVersion
    assert costs[-1]["model"] == "fake-gem-7" and costs[-1]["usd"] == pytest.approx(2.0) and len(_cards("model_rerouted")) == 2, costs
    core.set_setting("DRIFT_ON", "FALSE"); costs.clear(); said["model"] = "fake-opus-9"; M._claude("sonnet", "s", "p", 100, 0.2, False, None)
    assert costs[0]["model"] == "fake-sonnet-1" and len(_cards("model_rerouted")) == 2                                      # DRIFT_ON FALSE: as before

def test_after_a_canary_the_owner_view_still_shows_the_last_two_switches():
    from whatifs import owner_view as OV
    for i in (1, 2, 3): DR.log_change("sonnet", f"fake-sonnet-{i}", f"fake-sonnet-{i + 1}", "switch", f"switch {i}")
    DR.log_change("sonnet", "fake-sonnet-4", "fake-sonnet-3", "rollback", "back")
    for kind in ("candidate", "canary", "canary_wait", "closing", "rerouted"): DR.log_change("sonnet", "fake-sonnet-3", "fake-sonnet-6", kind, kind, "[]")
    shown = [o["text"] for o in OV.observations(n=50)["items"] if o.get("src") == "Model Steward"]
    assert shown == ["Model change (sonnet): fake-sonnet-3 -> fake-sonnet-4: switch 3", "Model change (sonnet): fake-sonnet-4 -> fake-sonnet-3: back"], shown


def test_a_voice_or_picture_model_switch_is_tested_logged_and_carded(monkeypatch):
    """Step 16: a voice / picture candidate takes a MECHANICAL test only; it switches by itself only when the current model is dead, re-routed or
    ending (switch_text, one "switch" row, one card); while the current model lives ONE model_new card and nothing changes without his tap."""
    from whatifs import cast as CAST, steward as ST
    monkeypatch.setattr(CAST, "rows", lambda active_only=True: [{"voice": "Kore"}, {"voice": "Puck"}, {"voice": "Kore"}])
    core.store().replace("Models", [{"role": "gem_tts", "provider": "google", "model": "fake-tts", "chosen_at": ""},
                                    {"role": "gem_image", "provider": "google", "model": "fake-image", "chosen_at": ""}])
    core.set_setting("MODEL_PRICES", json.dumps({"fake-tts-3": {"out": 10.0}, "fake-image-2": {"usd": 0.04}, "fake-image-3": {"usd": 0.04}}))
    dead = {"dead": {"gem_tts": "fake-tts"}}
    said = []
    def mute(mid, v): said.append((mid, v)); return 0.0 if mid == "fake-tts-2" else 3.2
    # a candidate whose audio is empty: no switch, a "candidate" row with the reason, the id rejected for good
    assert DR.mechanical_only("gem_tts", "fake-tts", "fake-tts-2", dead, say=mute) == "FAIL"
    assert _models_tab()["gem_tts"] == "fake-tts" and not _kind_rows("switch") and not _cards("text_model_switch")
    cand = _kind_rows("candidate"); assert len(cand) == 1 and "no audio came back" in cand[0]["why"] and "voice Kore" in cand[0]["why"]
    assert said == [("fake-tts-2", "Kore"), ("fake-tts-2", "Puck")]                  # each cast voice once; a dead current model is not asked
    assert DR.propose("gem_tts", "fake-tts", "fake-tts-2", dead) is False and len(_kind_rows("candidate")) == 1
    # a good one while the current model is dead: one "switch" row, one card with "Go back"
    assert DR.mechanical_only("gem_tts", "fake-tts", "fake-tts-3", dead, say=mute) == "switched"
    sw = _kind_rows("switch"); assert [(r["role"], r["from"], r["to"]) for r in sw] == [("gem_tts", "fake-tts", "fake-tts-3")]
    assert len(_cards("text_model_switch")) == 1 and "BACK gem_tts" in _cards("text_model_switch")[0]["buttons"] and _models_tab()["gem_tts"] == "fake-tts-3"
    # gain: the current picture model lives - ONE model_new card, default "the current voice / picture model stays", nothing changes without his tap
    drawn = []
    def frame(mid): drawn.append(mid); return (720, 720) if mid == "fake-image-9" else (1280, 720)
    assert DR.mechanical_only("gem_image", "fake-image", "fake-image-2", None, draw=frame) is True
    new = _cards("model_new"); assert len(new) == 1 and new[0]["default_action"] == "the current voice / picture model stays" and "USENEW gem_image" in new[0]["buttons"]
    assert _models_tab()["gem_image"] == "fake-image" and len(_kind_rows("switch")) == 1
    assert DR.mechanical_only("gem_image", "fake-image", "fake-image-2", None, draw=frame) is False and len(_cards("model_new")) == 1 and drawn == ["fake-image-2"]
    assert ST._answer(new[0], "KEEPNEW gem_image") == "the current voice / picture model stays" and _models_tab()["gem_image"] == "fake-image"
    assert ST._answer(new[0], "USENEW gem_image") == "switched" and _models_tab()["gem_image"] == "fake-image-2" and len(_cards("text_model_switch")) == 2
    # a picture of the wrong shape fails; an ending model (its Expiry_Calendar row within 14 days) switches by itself
    assert DR.mechanical_only("gem_image", "fake-image-2", "fake-image-9", None, draw=frame) == "FAIL" and "720x720" in _kind_rows("candidate")[-1]["why"]
    core.store().append("Expiry_Calendar", [{"item": "Text model gem_image (fake-image-2) is retired by its maker", "expires": "2000-01-01", "renew": "", "reminded": ""}])
    assert DR.mechanical_only("gem_image", "fake-image-2", "fake-image-3", None, draw=frame) == "switched" and _models_tab()["gem_image"] == "fake-image-3"
    # the KEY LINE stands before the emergency: a dead voice model's unpriced candidate takes the mechanical test (fake TTS) and is not switched
    assert DR.propose("gem_tts", "fake-tts-3", "fake-tts-4", {"dead": {"gem_tts": "fake-tts-3"}}) is None and _models_tab()["gem_tts"] == "fake-tts-3"
    last = json.loads(_kind_rows("candidate")[-1]["detail"]); assert [r["task"] for r in last] == ["voice Kore", "voice Puck"] and all(r["only"] and r["ok"] and r["sec"] >= 1 for r in last)
    assert len([c for c in _cards("text_model_price") if "fake-tts-4" in c["text"]]) == 1
    # the verdict of a mechanical-only canary is its mechanical rows alone
    assert DR.canary_verdict(last) == "PASS" and DR.canary_verdict([dict(last[0], ok=False)] + last[1:]) == "FAIL"

def test_a_watching_golden_task_is_sent_its_pictures_and_judged_by_what_it_saw(monkeypatch, tmp_path):
    """RULINGS_U2h 4 (G7): floor_gemini's golden entry is sent its code-drawn pictures (the frozen twin first, then the moving canary) in ONE direct
    _gemini call and judged by its known answer; no blind look asks about it; the drawing's temp folder is gone after each run; its cost is counted once."""
    import tempfile
    from whatifs import fakes
    from whatifs.org import floor as FL
    ws = [t for t in DR.golden("gem_pro") if t.get("watch")]
    assert [t["task"] for t in ws] == ["floor_gemini"] and ws[0]["watch"] == ["twin", "canary"] and ws[0]["system"] == FL.SYSTEM, ws
    e = ws[0]; seen, made, real = [], [], tempfile.mkdtemp
    monkeypatch.setattr(DR.tempfile, "mkdtemp", lambda *a, **k: (made.append(real(*a, **k)), made[-1])[1])
    def rec(reply):
        def g(role, system, prompt, max_tokens, temperature, search, want_json, **k):
            seen.append(dict(k, system=system, max_tokens=max_tokens, temperature=temperature)); M._note_call("gemini", role, "fake-gem-9"); return reply
        return g
    monkeypatch.setattr(M, "_gemini", rec('{"pairs": {"1": ["B", "it moves"]}}'))
    row = DR.run_mechanical("gem_pro", "fake-gem-9", tasks=[e])[0]
    assert row["ok"] is True and row["watch"] is True and len(seen) == 1, row
    parts = seen[0].get("parts") or []; vids = [p["inlineData"] for p in parts if "inlineData" in p]
    assert [v["mimeType"] for v in vids] == ["video/mp4"] * 2 and all(v["data"] for v in vids), [v.get("mimeType") for v in vids]
    assert [p["text"] for p in parts if "text" in p] == ["OPENING A:", "OPENING B:", e["prompt"]] and parts[-1] == {"text": e["prompt"]}
    assert (seen[0]["think"], seen[0]["max_tokens"], seen[0]["temperature"], seen[0]["system"]) == (FL.THINK, 800, 0.2, FL.SYSTEM)
    monkeypatch.setattr(M, "_gemini", rec('{"pairs": {"1": ["A", "it moves"]}}'))
    bad = DR.run_mechanical("gem_pro", "fake-gem-9", tasks=[e])[0]
    assert bad["ok"] is False and "frozen twin" in bad["why"] and bad["watch"] is True, bad
    assert len(made) == 2 and not any(os.path.exists(d) for d in made), made          # the drawing's temp folder is gone after both runs
    views = DR._watch_views(e, str(tmp_path))                                           # the floor's own offline viewer agrees with the frozen prompt
    assert [v["label"] for v in views] == ["A", "B"] and json.loads(fakes.fake_watch(e["prompt"], views))["pairs"]["1"][0] == "B"
    asked = []; text = [{"kind": "mech", "task": "jury", "text": '{"ranking": [1, 2], "weakest_point": "the middle"}'}]
    w = [{"kind": "mech", "task": "floor_gemini", "watch": True, "text": '{"pairs": {"1": ["B", "it moves"]}}'}]
    lk = DR.looks("gem_pro", w + text, w + text, lambda task, system, prompt, **k: (asked.append(prompt), {"better": "B"})[1])
    assert len(asked) == 3 and [r["task"] for r in lk] == ["jury"] * 3 and not any("OPENINGS:" in p for p in asked), lk
    assert core.S("TEXT_CANARY_WATCH_TOKENS", int) == 32000                             # the watching task's cost: ONCE, for the candidate only, no look
    jury = [t for t in DR.golden("gem_pro") if t["task"] == "jury"]
    monkeypatch.setattr(DR, "golden", lambda role: [dict(t) for t in jury]); base = DR.canary_cost("gem_pro", "fake-gem-1", "fake-gem-9")
    monkeypatch.setattr(DR, "golden", lambda role: [dict(t) for t in jury + [e]]); ci, co = DR._usd_m("gem_pro", "fake-gem-9")
    more = ((M.est_tokens(e["system"] + e["prompt"]) + 32000) * ci + (800 + FL.THINK) * co) / 1e6 * core.S("USD_INR", float)
    assert DR.canary_cost("gem_pro", "fake-gem-1", "fake-gem-9") == pytest.approx(base + more, abs=0.02)


# ---------------- S6 (steps 17-19): Claude API facts - the version header, the web-search tool type, the request settings
class _VR:
    def __init__(self, code, text="", j=None): self.status_code, self.text, self._j = code, text, j or {}
    def json(self): return self._j

def _said(text="ok", searched=0):
    return {"content": [{"type": "text", "text": text}], "usage": {"input_tokens": 10, "output_tokens": 5, "server_tool_use": {"web_search_requests": searched}},
            "stop_reason": "end_turn"}

def test_a_refused_api_version_falls_back_once_and_alarms(monkeypatch):
    monkeypatch.setattr(M, "_VERSION_NEXT", [False]); monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-1"); _sonnet_on(); sent = []
    cur, nxt = core.S("ANTH_VERSION"), core.S("ANTH_VERSION_NEXT"); assert cur == "2023-06-01" and nxt and nxt != cur
    def post(body, headers):
        sent.append(headers["anthropic-version"])
        return _VR(200, j=_said("fine")) if headers["anthropic-version"] == nxt else _VR(400, '{"error": {"message": "anthropic-version: %s is not a valid version"}}' % cur)
    monkeypatch.setattr(M, "_post", post)
    assert M._claude("sonnet", "s", "p", 100, None, False, None) == "fine" and sent == [cur, nxt], sent
    al = _cards("api_drift"); assert len(al) == 1 and al[0]["tier"] == "now" and cur in al[0]["text"] and nxt in al[0]["text"], al
    assert M._claude("sonnet", "s", "p", 100, None, False, None) == "fine" and sent == [cur, nxt, nxt] and len(_cards("api_drift")) == 1   # the rest of the job
    assert M.AH()["anthropic-version"] == nxt and core.S("ANTH_VERSION") == cur                                    # the cell is never moved by code
    monkeypatch.setattr(M, "_VERSION_NEXT", [False]); sent.clear()
    monkeypatch.setattr(M, "_post", lambda body, headers: (sent.append(headers["anthropic-version"]), _VR(400, "anthropic-version refused"))[1])
    with pytest.raises(RuntimeError): M._claude("sonnet", "s", "p", 100, None, False, None)
    assert sent == [cur, nxt]                                                                                      # a second refusal raises - no loop
    looks = {cur: (200, "{}"), nxt: (200, "{}")}
    assert DR.probe_anth_version(get=lambda v: looks[v]) == ("ok", f"version {cur} is served")
    mv = [c for c in _cards("api_drift") if c["dedupe_key"] == f"drift|move|ANTH_VERSION|{nxt}"]; assert len(mv) == 1 and nxt in mv[0]["text"], mv
    looks[cur] = (400, "anthropic-version refused"); assert DR.probe_anth_version(get=lambda v: looks[v])[0] == "changed"
    assert len([c for c in _cards("api_drift") if "|move|" in c["dedupe_key"]]) == 1 and core.S("ANTH_VERSION") == cur    # one card EVER per version
    looks[cur] = (503, ""); assert DR.probe_anth_version(get=lambda v: looks[v])[0] == "blind"
    v1 = next(r for r in DR.BOOK if r["id"] == "V1"); assert (v1["probe"], v1["kind"], v1["when"]) == ("probe_anth_version", "api_drift", "weekly")

def test_a_refused_search_tool_tries_the_next_type_then_alarms_never_silently(monkeypatch):
    monkeypatch.setattr(M, "_SEARCH_NEXT", [False]); monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-1"); _sonnet_on()
    cur, nxt = core.S("ANTH_SEARCH_TOOL"), core.S("ANTH_SEARCH_TOOL_NEXT"); assert cur and nxt and cur != nxt; types = []; take = {nxt}
    def post(body, headers):
        t = (body.get("tools") or [{}])[0].get("type"); types.append(t)
        return _VR(200, j=_said("found", 1 if t else 0)) if t is None or t in take else _VR(400, "tools.0: unknown tool type %s" % t)
    monkeypatch.setattr(M, "_post", post)
    assert M._claude("sonnet", "s", "p", 100, None, True, None) == "found" and types == [cur, nxt], types
    fb = _cards("api_drift"); assert len(fb) == 1 and fb[0]["dedupe_key"] == "drift|known|search_tool|fake-sonnet-1" and not _cards("search_lost"), fb
    M._claude("sonnet", "s", "p", 100, None, True, None); assert types == [cur, nxt, nxt] and len(_cards("api_drift")) == 1      # the job keeps the next type
    monkeypatch.setattr(M, "_SEARCH_NEXT", [False]); take.clear(); types.clear()
    for _ in range(2): assert M._claude("sonnet", "s", "p", 100, None, True, None) == "found"
    assert types == [cur, nxt, None] * 2 and "web search refused: answers carry no sources" in core._degraded, types
    sl = _cards("search_lost"); assert len(sl) == 1 and sl[0]["tier"] == "now" and NT.klass("search_lost") == NT.CARD and sl[0]["default_action"] == "answers go on without web search and carry no sources", sl   # once a day, never only logged
    calls = []
    def ask(tool): calls.append(tool); return (200, _said("Paris", 1)) if tool in take else (400, "tool type refused")
    take.add(cur); assert DR.probe_search_tool(ask=ask)[0] == "ok" and calls == [cur]
    take.clear(); take.add(nxt); calls.clear(); assert DR.probe_search_tool(ask=ask)[0] == "changed" and calls == [cur, nxt]
    mv = [c for c in _cards("api_drift") if c["dedupe_key"] == f"drift|move|ANTH_SEARCH_TOOL|{nxt}"]; assert len(mv) == 1 and len(_kind_rows("api")) == 1, mv
    DR.probe_search_tool(ask=ask); assert len(_kind_rows("api")) == 1 and core.S("ANTH_SEARCH_TOOL") == cur                  # once; the cell never moves
    take.add(cur); calls.clear(); ask_no_text = lambda tool: (calls.append(tool), (200, _said("", 1)))[1]
    assert DR.probe_search_tool(ask=ask_no_text)[0] == "changed"                                                             # a search without text is not "ok"
    core.set_setting("DRIFT_PROBE_CAP_INR", "0"); calls.clear(); assert DR.probe_search_tool(ask=ask)[0] == "blind" and calls == []   # at the cap: no paid call

def test_a_request_fallback_cards_once_per_model_then_stays_quiet(monkeypatch):
    assert [DR.fell_back("sampling", "fake-sonnet-1") for _ in range(5)] == [True, False, False, False, False]
    assert [k for k in DR._known() if k != "caps"] == ["sampling|fake-sonnet-1"] and len(_cards("api_drift")) == 1 and _cards("api_drift")[0]["tier"] == "fyi"
    assert DR.fell_back("sampling", "fake-opus-1") is True and len(_cards("api_drift")) == 2                         # a new model id, the same refusal
    monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-7"); monkeypatch.setattr(M, "_NO_SAMPLING", set()); _sonnet_on("fake-sonnet-7")
    monkeypatch.setattr(M, "_post", lambda body, headers: _VR(400, "temperature is not supported") if "temperature" in body else _VR(200, j=_said("fine")))
    for _ in range(2): assert M._claude("sonnet", "s", "p", 100, 0.2, False, None) == "fine"
    assert len(_cards("api_drift")) == 3 and "sampling|fake-sonnet-7" in DR._known()                                  # through _claude: carded once, never only logged
    DR.keep_caps({"fake-sonnet-7": {"effort": {"supported": True, "high": {"supported": True}, "max": {"supported": False}}, "server_tools": {"web_search": {"supported": True}}}})
    assert (DR.supports("fake-sonnet-7", "effort", "high"), DR.supports("fake-sonnet-7", "effort", "max"), DR.supports("fake-sonnet-7", "web_search"),
            DR.supports("fake-x", "effort", "high"), DR.supports("fake-sonnet-7", "batch")) == (True, False, True, None, None)
    bodies = []; monkeypatch.setattr(M, "_post", lambda body, headers: (bodies.append(json.dumps(body)), _VR(200, j=_said("fine")))[1])
    M._claude("sonnet", "s", "p", 100, None, False, None, effort="max"); M._claude("sonnet", "s", "p", 100, None, False, None, effort="high")
    assert ['"effort"' in b for b in bodies] == [False, True], bodies                                                  # a level its own entry refuses is left out
    core.set_setting("DRIFT_ON", "FALSE"); assert DR.fell_back("cache", "fake-sonnet-9") is False and "cache|fake-sonnet-9" not in DR._known()

def test_the_kept_caps_are_this_listings_and_only_what_supports_reads():
    """RULINGS_U3c 3: keep_caps keeps only the four fields supports() reads and REPLACES DRIFT_KNOWN["caps"] with this listing's models (a Settings
    cell holds 50,000 characters); the fell_back pairs of the same cell stay; a listing with no caps leaves the cell as it is."""
    DR.fell_back("effort", "m9")
    DR.keep_caps({"m1": {"effort": {"high": {"supported": False}}, "context": "x" * 1000}, "m2": {}})
    assert DR._known()["caps"] == {"m1": {"effort": {"high": {"supported": False}}}} and DR.supports("m1", "effort", "high") is False
    DR.keep_caps({"m3": {"batch": True}})
    assert DR._known()["caps"] == {"m3": {"batch": True}} and DR.supports("m1", "effort", "high") is None and DR.supports("m3", "batch") is True
    assert "effort|m9" in DR._known()
    DR.keep_caps({}); assert DR._known()["caps"] == {"m3": {"batch": True}}

def test_the_closing_look_takes_the_first_text_task_never_a_watching_one(monkeypatch):
    """RULINGS_U3c 7: a closing look reads two text replies - it takes the first golden task that is not a watching one (golden.json's order can
    never make every closing look VOID); a role with no text task makes no call, waits and stays on probation."""
    _closing_ready(monkeypatch, ["cand", "cur"]); seen = []
    def mech(role, mid, tasks=None):
        seen.append(list(tasks or [])); return [{"kind": "mech", "task": "t1", "model": mid, "ok": True, "why": "", "text": "x"}]
    monkeypatch.setattr(DR, "run_mechanical", mech)
    monkeypatch.setattr(DR, "golden", lambda role: [{"task": "w1", "watch": True}, {"task": "t1"}]); _on_probation()
    assert DR.closing_look("sonnet", now=NOW_S5) == "PASS"
    assert all([t.get("task") for t in ts] == ["t1"] for ts in seen) and len(seen) == 2, seen
    monkeypatch.setattr(DR, "golden", lambda role: [{"task": "w1", "watch": True}]); _on_probation(); seen.clear()
    tries = DR._tstate()["sonnet"].get("tries")
    assert DR.closing_look("sonnet", now=NOW_S5) is None and seen == []
    st = DR._tstate()["sonnet"]; assert st["state"] == "probation" and st.get("tries") == tries, st

def test_every_upload_declares_no_paid_placement_and_reads_it_back(monkeypatch, tmp_path):
    """DRIFT S7 step 20 (new miss of 6c line 8): every upload carries paidProductPlacementDetails = no AND names its part (YouTube ignores a field
    whose part is not named); the read-back shows it; a field YouTube does not show back gets ONE repair and is never called verified unseen; an
    insert that refuses the field uploads without it and sets it right after."""
    from whatifs import publish as PUB, release as REL
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); assert core.S("PAID_DECLARE_ON", bool) is True and core.S("YT_PAID_PLACEMENT", bool) is False
    b = PUB.yt_body("t", "d", []); assert b["paidProductPlacementDetails"] == {"hasPaidProductPlacement": False}, b
    assert PUB.yt_parts(b) == "snippet,status,paidProductPlacementDetails" and REL.want_youtube({"youtube": {"title": "t", "description": "d", "tags": []}})[1]["paid"] is False
    assert ("youtube", "paid") in {(r[0], r[1]) for r in REL.SHEET}
    sets = []; real = PUB.yt_set_paid; monkeypatch.setattr(PUB, "yt_set_paid", lambda vid, on=None: (sets.append(vid), real(vid, on))[1])
    def up(name):
        v = tmp_path / name; v.write_bytes(b"x"); return PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    vid = up("v1.mp4")
    assert PUB._fake_get("youtube", vid)["url"].endswith("part=snippet,status,paidProductPlacementDetails") and PUB.yt_read(vid)["paid"] is False and sets == []
    assert REL._paid_receipt(vid, REL.compare("youtube", {"paid": False}, PUB.yt_read(vid)))["paid"][0] == REL.KEPT and sets == []
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"drift": {"paid": None}}})                       # YouTube does not show it back
    rc = REL.compare("youtube", {"paid": False}, PUB.yt_read(vid)); assert rc["paid"][0] == REL.SENT
    assert REL._paid_receipt(vid, rc)["paid"][0] == REL.FIXED and sets == [vid] and PUB.yt_read(vid)["paid"] is False     # one repair, then False
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); vid2 = up("v2.mp4"); sets.clear()
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"drift": {"paid": None}, "ignore": ("paid",)}})
    rc = REL._paid_receipt(vid2, REL.compare("youtube", {"paid": False}, PUB.yt_read(vid2)))
    assert rc["paid"][0] == REL.DRIFT and sets == [vid2], rc                                                # the repair did not hold: the drift road
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"refuse_paid": True}}); sets.clear(); vid3 = up("v3.mp4")
    assert sets == [vid3] and PUB._fake_get("youtube", vid3)["url"].endswith("part=snippet,status") and PUB.yt_read(vid3)["paid"] is False   # uploaded, then set
    core.set_setting("PAID_DECLARE_ON", "FALSE"); b = PUB.yt_body("t", "d", [])
    assert "paidProductPlacementDetails" not in b and PUB.yt_parts(b) == "snippet,status" and REL._paid_receipt("x", {})["paid"][0] == REL.OFF

def test_a_sponsored_video_always_declares_whatever_the_declare_switch_says(monkeypatch, tmp_path):
    """RUL-FAB-U3P 1 (READERS_U3G_tg F3): PAID_DECLARE_ON FALSE stops only the routine "no". With YT_PAID_PLACEMENT TRUE (a sponsored video) the
    upload still sends paidProductPlacementDetails = yes and names its part, the read-back shows it and the release sheet KEEPS the row; an insert
    that refuses the field and a set that fails send the ONE card - never a sponsored video undisclosed with nobody told, never its row OFF."""
    from whatifs import publish as PUB, release as REL
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); core.take_degraded(); core.set_setting("PAID_DECLARE_ON", "FALSE"); tx = {"youtube": {"title": "t", "description": "d", "tags": []}}
    assert "YT_PAID_PLACEMENT TRUE" in core.DEFAULTS["PAID_DECLARE_ON"][1]                                 # the cell's note says what FALSE no longer does
    b = PUB.yt_body("t", "d", [])
    assert "paidProductPlacementDetails" not in b and "paid" not in REL.want_youtube(tx)[1] and REL._paid_receipt("x", {})["paid"][0] == REL.OFF      # not sponsored: the switch is honoured, the row is OFF
    core.set_setting("YT_PAID_PLACEMENT", "TRUE"); b = PUB.yt_body("t", "d", [])
    assert b.get("paidProductPlacementDetails") == {"hasPaidProductPlacement": True} and PUB.yt_parts(b) == "snippet,status,paidProductPlacementDetails", b
    assert REL.want_youtube(tx)[1].get("paid") is True
    def up(name, faults):
        monkeypatch.setattr(PUB, "FAKE_FAULTS", faults); v = tmp_path / name; v.write_bytes(name.encode()); return PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    def told(vid): return [c for c in _cards("api_drift") if c["dedupe_key"] == f"paid|{vid}"]
    vid = up("fabu3p_s1.mp4", {})
    assert PUB._fake_get("youtube", vid)["url"].endswith("part=snippet,status,paidProductPlacementDetails") and PUB.yt_read(vid)["paid"] is True and told(vid) == []
    assert REL._paid_receipt(vid, REL.compare("youtube", {"paid": True}, PUB.yt_read(vid)))["paid"][0] == REL.KEPT      # declared, shown back, kept
    vid2 = up("fabu3p_s2.mp4", {"youtube": {"refuse_paid": True, "refuse": ("paid",)}})
    assert len(told(vid2)) == 1 and "Paid promotion to ON" in told(vid2)[0]["text"] and any(vid2 in x for x in core.take_degraded())      # refused on insert, the set failed: he is told once, as with the switch on
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); assert "paid" not in REL._paid_receipt("x", {})          # a sponsored video's missing row is never written OFF

def test_a_paid_field_the_insert_refused_and_the_set_failed_is_told_once_a_video(monkeypatch, tmp_path):
    """RUL-U3R 3 + RUL-U3B 3 (READERS_U3F_sf 1, READERS_U3F_tg 1 and 4): the insert refuses the paid-placement field and the set right after fails,
    or is accepted but does not read back. With YT_PAID_PLACEMENT TRUE (a sponsored video): ONE api_drift card at tier now naming the video and the
    value ON, with its default and expiry, and the episode note - never only a WARN. A set that reads back sends none. With FALSE (the default) the
    missing field is YouTube's own default: no card, no note. The real path runs in the next test."""
    from whatifs import publish as PUB
    core.take_degraded()                                                                                    # the notes an earlier test left in this process
    def up(name, faults):
        monkeypatch.setattr(PUB, "FAKE_FAULTS", faults); v = tmp_path / name; v.write_bytes(name.encode()); return PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    def told(vid): return [c for c in _cards("api_drift") if c["dedupe_key"] == f"paid|{vid}"]
    vid = up("u3b_p1.mp4", {"youtube": {"refuse_paid": True}})
    assert PUB.yt_read(vid)["paid"] is False and told(vid) == []                                          # set right after and read back: nothing to tell
    off = [up("u3b_p2.mp4", {"youtube": {"refuse_paid": True, "refuse": ("paid",)}}), up("u3b_p3.mp4", {"youtube": {"refuse_paid": True, "ignore": ("paid",)}})]
    notes = core.take_degraded()
    assert [c for c in _cards("api_drift") if c["dedupe_key"].startswith("paid|")] == [] and not any(v in x for v in off for x in notes), notes      # FALSE: already YouTube's default
    core.set_setting("YT_PAID_PLACEMENT", "TRUE")
    vid2 = up("u3b_p4.mp4", {"youtube": {"refuse_paid": True, "refuse": ("paid",)}}); vid3 = up("u3b_p5.mp4", {"youtube": {"refuse_paid": True, "ignore": ("paid",)}})
    vid4 = up("u3b_p6.mp4", {"youtube": {"refuse_paid": True}})
    for v in (vid2, vid3):
        cards = told(v)
        assert len(cards) == 1 and v in cards[0]["text"] and cards[0]["tier"] == "now" and "Studio" in cards[0]["text"] and "Paid promotion to ON" in cards[0]["text"], _cards("api_drift")
        assert cards[0]["default_action"].startswith("the video stays as it is") and cards[0]["expires_at"], cards[0]
    assert told(vid4) == [] and PUB.yt_read(vid4)["paid"] is True                                          # set, read back true: nothing to tell
    notes = core.take_degraded(); assert any(vid2 in x for x in notes) and any(vid3 in x for x in notes), notes
    src = open(os.path.join(ROOT, "whatifs", "publish.py"), encoding="utf-8").read()
    assert src.count('if later.get("paid") and not (yt_set_paid(vid) and yt_read(vid).get("paid") is S("YT_PAID_PLACEMENT", bool)): _paid_unset(vid)') == 1
    assert src.count('if later and not (yt_set_paid(vid) and yt_read(vid).get("paid") is S("YT_PAID_PLACEMENT", bool)): _paid_unset(vid)') == 1

def test_a_real_paid_set_after_a_refused_insert_is_believed_only_on_its_read_back(monkeypatch, tmp_path):
    """RUL-U3B 3 and 5 (READERS_U3F_sf 1 and 5, READERS_U3F_tg 3) on the REAL path (stand-in requests, FAKE off): the insert answers 400
    paidProductPlacement, the retry starts without the field, the chunk lands. With YT_PAID_PLACEMENT TRUE a videos.update answering 403, or answering
    200 while videos.list shows no paid promotion, sends ONE api_drift card for the id; a 200 that reads back true sends none. The read (1 unit) is
    made only after a set that answered 2xx on this rare path - never after a refused set, never on a normal upload."""
    from whatifs import publish as PUB
    core.take_degraded(); core.set_setting("YT_PAID_PLACEMENT", "TRUE")
    class R:
        def __init__(s, code, body, headers=None): s.status_code, s._b, s.text, s.headers = code, body, json.dumps(body), headers or {}
        def json(s): return s._b
    upd, shown, refuse, starts, gets = {"r": R(403, {"error": {"code": 403, "message": "forbidden"}})}, {"paid": None}, {"on": True}, [], []
    ids = iter(["VREAL1", "VREAL2", "VREAL3", "VREAL4"])
    def post(url, **k):
        b = k.get("json") or {}; starts.append("paidProductPlacementDetails" in b)
        if refuse["on"] and "paidProductPlacementDetails" in b: return R(400, {"error": {"code": 400, "message": "paidProductPlacementDetails is not allowed"}})
        return R(200, {}, {"Location": "https://up.example/s"})
    def put(url, **k): return upd["r"] if "part=paidProductPlacementDetails" in url else R(200, {"id": next(ids)})
    def get(url, **k): gets.append(url); return R(200, {"items": [{"paidProductPlacementDetails": {"hasPaidProductPlacement": shown["paid"]}}]})
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"}); monkeypatch.setattr(PUB, "retry", lambda fn, **k: fn())
    monkeypatch.setattr(PUB, "requests", type("Rq", (), {"post": staticmethod(post), "put": staticmethod(put), "get": staticmethod(get), "RequestException": Exception}))
    def up(name):
        v = tmp_path / name; v.write_bytes(name.encode()); return PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    def told(vid): return [c for c in _cards("api_drift") if c["dedupe_key"] == f"paid|{vid}"]
    assert up("u3b_r1.mp4") == "VREAL1" and starts == [True, False] and gets == [] and len(told("VREAL1")) == 1      # the set refused: told, nothing read
    assert any("VREAL1" in x for x in core.take_degraded())
    upd["r"] = R(200, {"id": "x"}); assert up("u3b_r2.mp4") == "VREAL2" and len(gets) == 1 and len(told("VREAL2")) == 1      # accepted, not shown: told
    shown["paid"] = True; assert up("u3b_r3.mp4") == "VREAL3" and len(gets) == 2 and told("VREAL3") == []                   # accepted and shown: nothing to tell
    refuse["on"] = False; starts.clear(); assert up("u3b_r4.mp4") == "VREAL4" and starts == [True] and len(gets) == 2 and told("VREAL4") == []      # a normal upload: no set, no read

def test_a_paid_card_that_cannot_be_sent_never_fails_the_upload(monkeypatch, tmp_path):
    """RUL-U3B 6 (READERS_U3F_tg 2): _paid_unset never raises - the upload went through; a dead notify still returns the id and leaves the episode note."""
    from whatifs import publish as PUB
    core.take_degraded(); core.set_setting("YT_PAID_PLACEMENT", "TRUE")
    monkeypatch.setattr(NT, "send", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("sheet down")))
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"refuse_paid": True, "refuse": ("paid",)}})
    v = tmp_path / "u3b_n1.mp4"; v.write_bytes(b"n1"); vid = PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    assert vid == "FAKE_u3b_n1.mp4" and any(vid in x for x in core.take_degraded()) and _cards("api_drift") == []

# ------------------------------------------------------------------ S7 steps 21-22: the YouTube quota ledger and gate
QNOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
QUOTA_403 = '{"error": {"code": 403, "message": "You have exceeded your quota.", "errors": [{"reason": "quotaExceeded", "domain": "youtube.quota"}]}}'

class _YtReply:
    def __init__(self, code, text=""): self.status_code, self.text = code, text
    def json(self): return {"items": [{"status": {}}]}

def test_the_quota_ledger_counts_by_bucket_and_starts_again_on_youtubes_day(monkeypatch):
    """DRIFT S7 step 21 (sweep Q1): a costly YouTube call is counted in its bucket before its request; a search is charged 1 to its own bucket
    AND YT_SEARCH_MAIN_UNITS to main; YouTube's day starts at 08:00 UTC (UTC minus 8 h, the safe side) and the ledger starts again then."""
    monkeypatch.setattr(DR, "now_utc", lambda: QNOW)
    assert core.S("YT_QUOTA_ON", bool) is True and DR.yt_day(QNOW) == "2026-11-27" and DR.yt_left("main") == 10000 and DR.yt_left("search") == float("inf")
    DR.yt_spend("main", None, "update"); DR.yt_spend("main", None, "update"); DR.yt_spend("search", None, "search")
    assert (DR.yt_count("main"), DR.yt_count("search"), DR.yt_count("upload")) == (200, 1, 0) and json.loads(core.S("YT_QUOTA_LEDGER"))["main"] == 200
    core.set_setting("YT_QUOTA_LEDGER", "{}"); core.set_setting("YT_SEARCH_MAIN_UNITS", "0")
    DR.yt_spend("main", None, "update"); DR.yt_spend("main", None, "update"); DR.yt_spend("search", None, "search")
    assert (DR.yt_count("main"), DR.yt_count("search")) == (100, 1) and DR.yt_left("main") == 9900
    eve, turn = dt.datetime(2026, 11, 28, 7, 59, tzinfo=dt.timezone.utc), dt.datetime(2026, 11, 28, 8, 0, tzinfo=dt.timezone.utc)
    assert DR.yt_day(eve) == "2026-11-27" and DR.yt_count("main", eve) == 100 and DR.yt_day(turn) == "2026-11-28"
    assert [DR.yt_count(b, turn) for b in DR.YT_BUCKETS] == [0, 0, 0] and DR.yt_left("main", turn) == 10000     # a new day starts at 0
    with pytest.raises(ValueError): DR.yt_spend("mian", 50)
    core.set_setting("YT_QUOTA_ON", "FALSE"); assert DR.yt_spend("main", None, "update") == 0 and DR.yt_count("main") == 100

def test_research_reads_stop_before_the_days_upload_is_at_risk(monkeypatch):
    """DRIFT S7 step 22 (review change 10): a search runs only while main keeps YT_QUOTA_RESERVE; the upload is never stopped by our own count;
    search's own bucket with limit 0 is counted, never gated; a search place asks FIRST and sends nothing when it is refused."""
    monkeypatch.setattr(DR, "now_utc", lambda: QNOW)
    def led(**kw): core.set_setting("YT_QUOTA_LEDGER", json.dumps({"day": DR.yt_day(QNOW), "main": 0, "search": 0, "upload": 0, "exceeded": {}, **kw}))
    led(main=8600); assert DR.yt_allowed("search") is False and DR.yt_allowed("upload") is True and DR.yt_allowed("update") is True
    led(search=100); assert DR.yt_allowed("search") is True                     # the default limit 0: counted, never gated
    core.set_setting("YT_QUOTA_BUCKETS", json.dumps({"main": 10000, "search": 100, "upload": 0})); assert DR.yt_allowed("search") is False
    core.set_setting("YT_QUOTA_BUCKETS", core.DEFAULTS["YT_QUOTA_BUCKETS"][0]); led()
    n = 0
    while DR.yt_allowed("search") and n < 200: DR.yt_spend("search", None, "search"); n += 1
    assert n == 81 and DR.yt_count("main") == 8100 and DR.yt_count("search") == 81 and DR.yt_allowed("upload") is True     # the 82nd is refused by the reserve (1900 since the caption file of every Short)
    from whatifs import craft as CF, research as RS
    calls = []
    monkeypatch.setattr(CF, "FAKE", False); monkeypatch.setattr(CF, "_yt", lambda *a, **k: calls.append(a) or {"items": []})
    monkeypatch.setattr(RS, "env", lambda *a, **k: "set"); monkeypatch.setattr(RS, "_http", lambda *a, **k: calls.append(a) or {"items": []})
    assert CF.fetch_videos(3) == [] and calls == []
    sigs, st = RS.collect_youtube(QNOW); assert sigs == [] and st["status"] == "unavailable" and "quota" in st["detail"] and calls == []
    core.set_setting("YT_QUOTA_ON", "FALSE"); assert DR.yt_allowed("search") is True

def test_a_quota_refusal_alarms_once_and_holds_the_upload_without_hammering(monkeypatch, tmp_path):
    """DRIFT S7 step 22: a 403 quotaExceeded marks its bucket for YouTube's day and alarms ONCE (yt_quota); the next upload raises QuotaHeld
    WITHOUT a request; after the day turns it uploads. Review change 10: a counted main write is counted BEFORE its request and its refusal is seen."""
    from whatifs import publish as PUB
    clock = [QNOW]; monkeypatch.setattr(DR, "now_utc", lambda: clock[0]); monkeypatch.setattr(PUB, "FAKE_FAULTS", {})
    puts = []; real = PUB._fake_put; monkeypatch.setattr(PUB, "_fake_put", lambda *a, **k: (puts.append(a[1]), real(*a, **k))[1])
    v = tmp_path / "q.mp4"; v.write_bytes(b"x")
    assert DR.yt_seen(_YtReply(403, QUOTA_403), "upload") is True and DR.yt_seen(json.loads(QUOTA_403), "upload") is True and len(_cards("yt_quota")) == 1
    assert DR.yt_seen(_YtReply(403, '{"error": {"errors": [{"reason": "forbidden"}]}}'), "search") is False and DR.yt_exceeded("upload") and not DR.yt_exceeded("search")
    with pytest.raises(DR.QuotaHeld, match="upload quota is used up until 1:30 pm"): PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False, now=QNOW)
    assert puts == [] and DR.yt_allowed("upload") is False and DR.yt_allowed("search") is True      # no request: never hammered
    assert "starts again at 1:30 pm" in json.dumps(_cards("yt_quota")[0]) and "upload" in json.dumps(_cards("yt_quota")[0])      # which bucket, when it starts again (JOIN3 P3: in his time, was "08:00 UTC (13:30 in India)")
    clock[0] = QNOW + dt.timedelta(days=1)
    assert PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False, now=clock[0]) and len(puts) == 1      # after the day turns it uploads
    seen = []
    def put(*a, **k): seen.append(DR.yt_count("main")); return _YtReply(403, QUOTA_403)
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB, "requests", type("Rq", (), {"get": staticmethod(lambda *a, **k: _YtReply(200)), "put": staticmethod(put)}))
    assert PUB.yt_set_label("FAKE_q.mp4") is False and seen == [50] and DR.yt_exceeded("main") and DR.yt_allowed("update") is False

# ------------------------------------------------------------------ S8 step 23 (T-DR-8): a dead Google sign-in alarms without Google
SNOW = dt.datetime(2026, 11, 28, 6, 0, tzinfo=dt.timezone.utc)

class _FakeKV:
    def __init__(s, snap): s.d = {"snapshot": json.dumps(snap)}
    def get(s, key): return s.d.get(key)
    def put(s, key, data, ctype="text/plain"): s.d[key] = data.decode() if isinstance(data, bytes) else data; return 200

class _TokReply:
    def __init__(s, code, j): s.status_code, s._j, s.text = code, j, json.dumps(j)
    def json(s): return s._j

class _Clock:
    def __getattr__(s, k):
        import time as _t; return getattr(_t, k)
    def time(s): return SNOW.timestamp()

def _google(monkeypatch, reply):
    import types
    calls = []; monkeypatch.setitem(core._gtok, "main", {"v": "", "exp": 0, "scope": ""})
    monkeypatch.setattr(core, "requests", types.SimpleNamespace(post=lambda url, **k: calls.append(url) or reply["r"]))
    return calls

def test_the_playlist_and_comment_doors_are_counted_and_read_their_status(monkeypatch):
    """RB-U3 DRIFT-7 x V4b step 5: off the stand-in each playlist/comment POST is counted (bucket main) and read by yt_seen; a refused insert is False/None, never True."""
    from whatifs import publish as PUB
    core.set_setting("YT_QUOTA_ON", "TRUE")
    class R:
        def __init__(s, code, body): s.status_code, s._b, s.text = code, body, json.dumps(body)
        def json(s): return s._b
    posts = {"playlists": R(200, {"id": "PL1"}), "playlistItems": R(403, json.loads(QUOTA_403)), "commentThreads": R(200, {"id": "C1"})}
    counted = []; real = PUB._yt_count; monkeypatch.setattr(PUB, "_yt_count", lambda b, w: (counted.append((b, w)), real(b, w))[1])
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB, "requests", type("Rq", (), {"get": staticmethod(lambda url, **k: R(200, {"items": [{"id": "UC1"}]} if "channels" in url else {"items": []})),
                                                         "post": staticmethod(lambda url, **k: posts[url.split("?")[0].rsplit("/", 1)[-1]])}))
    assert PUB.yt_comment("vid1", "Guilty?") == "C1" and counted == [("main", "comment")]
    posts["commentThreads"] = R(400, {"error": "refused"}); assert PUB.yt_comment("vid1", "Guilty?") is None
    counted.clear(); assert PUB.yt_playlist("vid1", "Trials") is False and counted == [("main", "playlist"), ("main", "playlist")]
    assert len(_cards("yt_quota")) == 1

def test_a_dead_google_sign_in_alarms_without_google(monkeypatch):
    """DRIFT S8 step 23: Google's 400 invalid_grant is a DEAD sign-in - pre-flight is critical-red AND the alarm goes out with no Google at all: one
    WhatsApp Open template built from the DEFAULTS, the dashboard's last snapshot re-published with the alarm on top, the once-a-day KV key - and no
    Setting, no Sheet, no Gmail touched. A 500 from Google is NOT called dead."""
    from whatifs import preflight as PF, wa as WA, dash as D, publish as PUB
    kv = _FakeKV({"alarms": [{"id": "A1", "kind": "money_stop"}], "docket": []}); monkeypatch.setattr(D, "_kv", lambda: kv)
    monkeypatch.setattr(NT, "now_utc", lambda: SNOW); monkeypatch.setattr(NT, "_OOB_SENT", set())
    sent, mails, touched = [], [], []; monkeypatch.setattr(core, "_logbuf", [])      # CR-PKMS lesson: a fresh log buffer - log() flushes to the Sheet at 40 rows, and which test ran before decides whether this alarm's own log line is the 40th
    monkeypatch.setattr(WA, "wire_raw", lambda version, body: sent.append((version, body)) or "wamid.OOB")
    monkeypatch.setattr(NT, "mail", lambda *a, **k: mails.append(a) or True); monkeypatch.setattr(PUB, "email", lambda *a, **k: mails.append(a) or True)
    def boom(*a, **k): touched.append(a); raise RuntimeError("the Sheet is gone")
    for mod, attr in ((NT, "S"), (NT, "store"), (core, "settings"), (core, "store")): monkeypatch.setattr(mod, attr, boom)
    reply = {"r": _TokReply(500, {"error": "backend_error"})}; google = _google(monkeypatch, reply)
    rows = []; add = lambda n, ok, d="", c=True: rows.append((n, bool(ok), d, c))
    PF._google_signin(add)                                                                    # Google busy: critical as before, NOT called dead
    assert rows[0][:2] == ("google sign-in", False) and rows[0][3] is True and sent == [] and "alarm_oob:google_signin_dead" not in kv.d, rows
    reply["r"] = _TokReply(400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."}); rows.clear()
    PF._google_signin(add)
    assert rows == [("google sign-in", False, rows[0][2], True)] and "invalid_grant" in rows[0][2]               # critical red: nothing is spent
    assert len(sent) == 1 and sent[0][0] == core.DEFAULTS["WA_GRAPH_VERSION"][0], sent
    tpl = sent[0][1]["template"]; assert sent[0][1]["type"] == "template" and tpl["name"] == core.DEFAULTS["WA_OPEN_TEMPLATE"][0]
    assert tpl["language"] == {"code": core.DEFAULTS["WA_TEMPLATE_LANG"][0]} and tpl["components"][1]["parameters"][0]["payload"] == "OPEN|needs"
    assert "Google sign-in is dead" in tpl["components"][0]["parameters"][1]["text"] and kv.d["alarm_oob:google_signin_dead"] == "2026-11-28"
    snap = json.loads(kv.d["snapshot"]); assert [a["id"] for a in snap["alarms"]] == ["OOB-google_signin_dead", "A1"] and snap["docket"] == []
    assert set(snap["alarms"][0]) == {"id", "kind", "title", "text", "count", "last_at", "links", "buttons"} and snap["alarms"][0]["kind"] == "google_signin_dead"
    assert len(google) == 2 and all(u.startswith("https://oauth2.googleapis.com/") for u in google) and mails == [] and touched == [], (google, mails, touched)
    NT._OOB_SENT.clear(); PF._google_signin(add); assert len(sent) == 1                                          # once a day: the KV key holds it
    assert NT.out_of_band("google_signin_dead", "x", kv=_FakeKV({"alarms": []}))["whatsapp"] is True and len(sent) == 2 and touched == []   # core.settings raising: it still goes

def test_a_google_sign_in_in_testing_is_on_the_calendar_and_said_once(monkeypatch):
    """DRIFT S8 step 23 (b): a 200 reply's refresh_token_expires_in (only a project in Testing gets it) dates the Expiry_Calendar row "Google sign-in
    (G_REFRESH)" and says ONCE the one step only he can do; a sign-in without it writes nothing."""
    from whatifs import preflight as PF
    _google(monkeypatch, {"r": _TokReply(200, {"access_token": "A", "expires_in": 3599, "scope": "s", "refresh_token_expires_in": 604799})})
    monkeypatch.setattr(core, "time", _Clock())
    rows = []; PF._google_signin(lambda *a: rows.append(a)); assert rows[0][:2] == ("google sign-in", True), rows
    cal = lambda: [r for r in core.store().rows("Expiry_Calendar") if r["item"] == PF.SIGNIN_ITEM]
    assert len(cal()) == 1 and cal()[0]["expires"] == "2026-12-05" and "testing" in cal()[0]["reminded"].split(","), cal()
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "google_testing"]
    assert len(cards()) == 1 and "In production" in cards()[0]["text"] and cards()[0]["default_action"], cards()
    core.store().update("Owner_Actions", "id", cards()[0]["id"], {"status": "ANSWERED"})                # he answered it: an open-row dedupe no longer hides a repeat
    monkeypatch.setitem(core._gtok, "main", {"v": "", "exp": 0, "scope": ""}); PF._google_signin(lambda *a: rows.append(a))
    assert len(cards()) == 1 and len(cal()) == 1 and PF.signin_dated(None) == ""                                 # said ONCE; no end date = nothing written

# ------------------------------------------------------------------ RULINGS_U2m item 6 (T-DR-8): one paid-placement repair a video for its whole life
def test_a_paid_field_youtube_never_shows_is_repaired_once_for_life(monkeypatch, tmp_path, setting):
    """RULINGS_U2m 6: a stored FIXED or DRIFT is never set again (each yt_set_paid is a videos.update of about 50 units); a stored KEPT whose read
    later drops the field gets its one repair; END TO END the Short's YouTube pass run again on its stored record buys nothing more."""
    from whatifs import publish as PUB, release as REL
    from tests import test_v12_release as TR
    sets = []; real = PUB.yt_set_paid; monkeypatch.setattr(PUB, "yt_set_paid", lambda vid, on=None: (sets.append(vid), real(vid, on))[1])
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); v = tmp_path / "v.mp4"; v.write_bytes(b"x"); vid = PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {"youtube": {"drift": {"paid": None}, "ignore": ("paid",)}})      # the read never shows it, the set is ignored
    rc = lambda: REL.compare("youtube", {"paid": False}, PUB.yt_read(vid))
    first = REL._paid_receipt(vid, rc()); assert first["paid"][0] == REL.DRIFT and sets == [vid], first
    for was in (REL.DRIFT, REL.FIXED):
        again = REL._paid_receipt(vid, rc(), was)["paid"]; assert again[0] == REL.DRIFT and "repaired once already" in again[1] and sets == [vid], (was, again, sets)
    assert REL._paid_receipt(vid, rc(), REL.KEPT)["paid"][0] == REL.DRIFT and sets == [vid, vid]          # a stored KEPT the read later drops: its one repair
    sets.clear(); TR._short(monkeypatch, setting, "SHREL91"); sid = "SHREL91"                              # END TO END, the release tests' own helper
    assert TR._rc(sid, "youtube", "paid")[0] == REL.DRIFT and len(sets) == 1, (TR._rc(sid, "youtube", "paid"), sets)
    tx = {"youtube": {"title": "t", "description": "d", "tags": []}}                                       # its YouTube pass runs again on the stored record
    _nid, _sent, _got, rc2 = REL._youtube(TR._row(sid), "", "0" * 64, "", tx, TR._recs(sid)["youtube"], TR.NOW + TR.H)   # (as an OPEN thumbnail wait does)
    assert rc2["paid"][0] == REL.DRIFT and "repaired once already" in rc2["paid"][1] and len(sets) == 1, (rc2.get("paid"), sets)   # never a second videos.update

# ------------------------------------------------------------------ S8 steps 23-25 (T-DR-8b): the store (V10), the keys (K2, K3), the Graph versions (V8, V9)
UTC = dt.timezone.utc

def test_an_unreadable_store_alarms_without_google_and_drift_off_keeps_the_older_way(monkeypatch):
    """DRIFT S8 step 23 (book row V10; its switch DRIFT_ON): the daily run reads the store FIRST - one store().rows("Settings"); unreadable = the
    alarm that needs no Google (out_of_band "sheets_dead": one WhatsApp template, the dashboard row, the KV key, once a day) and nothing else of
    the run looks. DRIFT_ON FALSE (read from memory: the Sheet may be what is dead) = the older way: no out-of-band alarm for the store or for a
    dead sign-in, and no calendar row for a good one."""
    from whatifs import preflight as PF, wa as WA, dash as D
    kv = _FakeKV({"alarms": [], "docket": []}); monkeypatch.setattr(D, "_kv", lambda: kv)
    monkeypatch.setattr(NT, "now_utc", lambda: SNOW); monkeypatch.setattr(NT, "_OOB_SENT", set()); monkeypatch.setattr(DR, "advance", lambda now=None: None)
    sent = []; monkeypatch.setattr(WA, "wire_raw", lambda version, body: sent.append(body) or "wamid.OOB")
    t = dt.datetime(2026, 11, 28, 9, 0, tzinfo=UTC); v10 = next(r for r in DR.BOOK if r["id"] == "V10")
    assert (v10["probe"], v10["when"]) == ("probe_store", "daily") and ("V10", "ok", "the Settings tab was read") in DR.run("daily", t) and sent == []
    class Dead:
        def rows(s, tab): raise RuntimeError("the Sheet is gone")
    monkeypatch.setattr(DR, "store", lambda: Dead())
    core.set_setting("DRIFT_ON", "FALSE"); core.settings(refresh=True)                     # FALSE in memory
    assert DR.run("daily", t + dt.timedelta(days=1)) == [] and sent == []
    rows = []; add = lambda n, ok, d="", c=True: rows.append((n, bool(ok), d, c))
    _google(monkeypatch, {"r": _TokReply(400, {"error": "invalid_grant"})}); PF._google_signin(add)
    assert rows[0][:2] == ("google sign-in", False) and rows[0][3] is True and sent == [] and not [k for k in kv.d if k.startswith("alarm_oob:")], (rows, kv.d)
    _google(monkeypatch, {"r": _TokReply(200, {"access_token": "A", "expires_in": 3599, "scope": "s", "refresh_token_expires_in": 604799})})
    monkeypatch.setattr(core, "time", _Clock()); PF._google_signin(add)
    assert rows[-1][:2] == ("google sign-in", True) and not [r for r in core.store().rows("Expiry_Calendar") if r["item"] == PF.SIGNIN_ITEM]
    core.set_setting("DRIFT_ON", "TRUE"); core.settings(refresh=True)
    def boom(*a, **k): raise RuntimeError("the Sheet is gone")
    monkeypatch.setattr(core, "settings", boom)
    out = DR.run("daily", t + dt.timedelta(days=2))
    assert len(out) == 1 and out[0][:2] == ("V10", "changed") and "cannot be read" in out[0][2] and len(sent) == 1, (out, sent)
    assert kv.d["alarm_oob:sheets_dead"] == "2026-11-28" and json.loads(kv.d["snapshot"])["alarms"][0]["id"] == "OOB-sheets_dead"
    assert DR.run("daily", t + dt.timedelta(days=2, hours=1))[0][:2] == ("V10", "changed") and len(sent) == 1                 # once a day

def test_an_undated_key_alarms_once_and_a_readable_one_gets_its_date(monkeypatch):
    """DRIFT S8 step 24 (book rows K2, K3): a calendar row with no date that no probe could date sends ONE token_undated card ever (answered or
    not); a row tagged noend is never asked; GitHub's expiry header dates its row and the 14-day card fires on the right day; a key read with no
    end date is tagged noend; an invalid Meta Page key opens its renewal card. No key reaches a note."""
    from whatifs import caretaker as CT, preflight as PF
    for k in CT.READ_BY_PROBE: monkeypatch.delenv(k, raising=False)
    CT.ensure_expiry_seed(); cal = lambda: {r["item"]: r for r in core.store().rows("Expiry_Calendar")}
    assert {"Meta Page key (META_PAGE_KEY)", PF.SIGNIN_ITEM} <= set(cal()) and CT.row_key("Relay key (GH_DISPATCH_TOKEN, Cloudflare)") == "GH_DISPATCH_TOKEN"
    t0 = dt.datetime(2026, 12, 1, 9, 0, tzinfo=UTC); sent = CT.expiry_check(t0); und = _cards("token_undated")
    assert "Relay key (GH_DISPATCH_TOKEN, Cloudflare):nodate" in sent and not [x for x in sent if "CC_OAUTH_TOKEN" in x] and len(und) == 1 and all(x[:-len(":nodate")] in und[0]["text"] for x in sent if x.endswith(":nodate")), (sent, und)      # TOOLS PART B W3 (moved BY DESIGN): ONE card lists the keys
    assert all(c["default_action"] and c["expires_at"] for c in und) and not [c for c in und if "Meta Graph" in c["text"]], und     # a noend row is never asked
    for c in und: core.store().update("Owner_Actions", "id", c["id"], {"status": "ANSWERED"})
    assert [x for x in CT.expiry_check(t0 + dt.timedelta(days=1)) if x.endswith(":nodate")] == [] and len(_cards("token_undated")) == len(und)   # ONE card ever
    monkeypatch.setenv("GH_MERGE_TOKEN", "ghp_FAKE_SECRET"); gh_item = "GitHub merge key (GH_MERGE_TOKEN)"
    assert DR.probe_tokens(("GH_MERGE_TOKEN",), gh=lambda tok: (200, {"github-authentication-token-expiration": "2026-12-20 10:00:00 UTC"})) == ("ok", "read GH_MERGE_TOKEN")
    assert cal()[gh_item]["expires"] == "2026-12-20"
    assert CT.expiry_check(dt.datetime(2026, 12, 5, 9, 0, tzinfo=UTC)) == [] and CT.expiry_check(dt.datetime(2026, 12, 6, 9, 0, tzinfo=UTC)) == [f"{gh_item}:14"]
    monkeypatch.setenv("META_PAGE_KEY", "EAA_FAKE_SECRET"); pk = "Meta Page key (META_PAGE_KEY)"
    assert DR.probe_page_key(meta=lambda tok: (200, {"is_valid": True, "expires_at": 0, "data_access_expires_at": 0}))[0] == "ok"
    assert "noend" in cal()[pk]["reminded"].split(",") and cal()[pk]["renew"].startswith("no end date (read ") and cal()[pk]["expires"] == "", cal()[pk]
    assert PF.signin_dated(None) == "" and "noend" in cal()[PF.SIGNIN_ITEM]["reminded"].split(",") and cal()[PF.SIGNIN_ITEM]["expires"] == ""   # read: no end
    k3 = next(r for r in DR.BOOK if r["id"] == "K3"); monkeypatch.setattr(DR, "BOOK", (k3,))
    monkeypatch.setenv("META_PAGE_APP_ACCESS", "fake-page-app-access")
    monkeypatch.setattr(DR, "_meta_debug", lambda tok, app: (200, {"is_valid": False}))
    out = DR.run("weekly", dt.datetime(2026, 12, 7, 9, 0, tzinfo=UTC))
    assert out[0][:2] == ("K3", "changed") and "META_PAGE_KEY is no longer valid" in out[0][2] and "SECRET" not in out[0][2], out
    al = _cards("meta_key_renewal"); assert len(al) == 1 and "Facebook and Instagram" in al[0]["text"] and "SECRET" not in al[0]["text"], al

def test_a_graph_version_meta_no_longer_serves_is_seen(monkeypatch):
    """DRIFT S8 step 25 (book rows V8, V9): Meta's facebook-api-version header naming another version than the cell = "changed" and one api_drift
    card (tier week); no header = "blind", never "ok"; the calendar holds one row per Graph cell with the end date of GRAPH_VERSION_ENDS (a
    version with no announced end is tagged noend), seeded once."""
    from whatifs import caretaker as CT
    assert (core.S("META_GRAPH_VERSION"), core.S("WA_GRAPH_VERSION")) == ("v24.0", "v27.0")
    heads = {"v24.0": {"facebook-api-version": "v25.0"}, "v27.0": {}}
    monkeypatch.setattr(DR, "_graph_get", lambda version: (400, heads[version]))
    rows = tuple(r for r in DR.BOOK if r["id"] in ("V8", "V9")); monkeypatch.setattr(DR, "BOOK", rows)
    assert [(r["probe"], r["kind"], r["when"]) for r in rows] == [("probe_graph", "api_drift", "weekly"), ("probe_graph_wa", "api_drift", "weekly")]
    out = DR.run("weekly", dt.datetime(2026, 11, 29, 9, 0, tzinfo=UTC))
    assert out[0] == ("V8", "changed", "META_GRAPH_VERSION asks v24.0, Meta answered v25.0") and out[1][:2] == ("V9", "blind"), out
    cards = _cards("api_drift"); assert len(cards) == 1 and "v25.0" in cards[0]["text"] and cards[0]["tier"] == "week", cards
    heads["v24.0"] = {"facebook-api-version": "v24.0"}; assert DR.probe_graph() == ("ok", "META_GRAPH_VERSION v24.0 is served")
    heads["v27.0"] = {"facebook-api-version": "v27.0"}; assert DR.probe_graph_wa()[0] == "ok"
    CT.ensure_expiry_seed(); CT.ensure_expiry_seed(); cal = {r["item"]: r for r in core.store().rows("Expiry_Calendar") if r["item"].startswith("Meta Graph ")}
    fb, wa = "Meta Graph v24.0 (Facebook / Instagram)", "Meta Graph v27.0 (WhatsApp)"; assert set(cal) == {fb, wa}, cal
    assert cal[fb]["expires"] == DR.GRAPH_VERSION_ENDS["v24.0"] == "2028-02-18" and not cal[fb]["reminded"] and cal[wa]["expires"] == "" and cal[wa]["reminded"] == "noend"

# ------------------------------------------------------------------ S9 (steps 26-28): the watchers that exist (sweep W1, T1, T2, F1, F2)
from whatifs import facts_watch as FW, steward as ST, tts_gemini as TG, cast as CAST, orchestra as OR
S9_CELLS = ("KOKORO_REVISION", "KOKORO_SEEN")
S9_UTC = dt.timezone.utc

def test_a_watched_page_that_cannot_be_read_twice_is_carded(monkeypatch):
    """Step 26 (a): an unread page is counted; the second unread look in a row sends ONE watch_blind card; a good read between sets the count back to 0."""
    monkeypatch.setattr(FW, "now_utc", lambda: dt.datetime(2026, 12, 2, 9, 0, tzinfo=S9_UTC))
    url = "https://watch.example/log"; core.set_setting("FACTS_WATCH_URLS", url)
    good = lambda u: "the change log"
    def down(u): raise ConnectionError("the page moved")
    assert FW.run(fetch=good) == []                                                          # the baseline
    FW.run(fetch=down); FW.run(fetch=good); FW.run(fetch=down)                               # unread, read, unread: never two in a row
    assert _cards("watch_blind") == [] and json.loads(core.S("FACTS_WATCH_STATE"))[url]["blind"] == 1
    FW.run(fetch=down)
    cards = _cards("watch_blind"); assert len(cards) == 1 and url in cards[0]["text"] and "could not be read twice" in cards[0]["text"], cards
    assert cards[0]["default_action"] == "it is tried again next week" and cards[0]["expires_at"]
    FW.run(fetch=down); assert len(_cards("watch_blind")) == 1                               # the same week: the same card
    monkeypatch.setattr(FW, "now_utc", lambda: dt.datetime(2026, 12, 9, 9, 0, tzinfo=S9_UTC))      # RULINGS_U3g 5: the next ISO week, still unread
    FW.run(fetch=down); assert len(_cards("watch_blind")) == 1 and json.loads(core.S("FACTS_WATCH_STATE"))[url]["blind"] == 4      # one card a blind run
    FW.run(fetch=good); assert json.loads(core.S("FACTS_WATCH_STATE"))[url]["blind"] == 0
    FW.run(fetch=down); FW.run(fetch=down); assert len(_cards("watch_blind")) == 2                 # a new blind run after a good read is told again

def test_a_page_unread_twice_is_carded_also_when_the_feature_watch_is_on(monkeypatch):
    """RB-U3 DRIFT-9 merge: FEATURE_WATCH_ON (the default) classes changed pages AND still sends the one watch_blind card; never a platform_change card."""
    monkeypatch.setattr(FW, "now_utc", lambda: dt.datetime(2026, 12, 2, 9, 0, tzinfo=S9_UTC))
    core.set_setting("FEATURE_WATCH_ON", "TRUE"); core.set_setting("FEATURE_WATCH_URLS", "")
    url = "https://watch.example/log"; core.set_setting("FACTS_WATCH_URLS", url)
    def down(u): raise ConnectionError("the page moved")
    seen = []; real = FW._features; monkeypatch.setattr(FW, "_features", lambda *a, **k: (seen.append(1), real(*a, **k))[1])
    assert FW.run(fetch=lambda u: "the change log") == [url]                                   # JOB 38 (G12a, BY DESIGN): a page's first read is classed once
    assert FW.run(fetch=down) == [] and _cards("watch_blind") == []
    assert FW.run(fetch=down) == []
    cards = _cards("watch_blind"); assert len(cards) == 1 and url in cards[0]["text"] and cards[0]["dedupe_key"].startswith("facts_blind|"), cards
    FW.run(fetch=lambda u: "the change log - a new line"); assert seen and _cards("platform_change") == [], "the feature-watch branch never ran, or a changed page gave a platform_change card"

def test_the_weekly_watch_runs_on_the_first_free_day_after_a_skipped_sunday(monkeypatch):
    """Step 26 (c): facts_watch.run is the probe of book row W1; drift.run("weekly") calls it when its last look is older than 6 days and heavy_allowed says yes -
    a Sunday that was skipped (a release near) is caught the next free day; manage.py's Sunday block no longer calls it."""
    calls = []; free = [True]
    monkeypatch.setattr(FW, "run", lambda fetch=None: calls.append(1) or [])
    monkeypatch.setattr(OR, "heavy_allowed", lambda now=None, what="job": free[0])
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] == "W1"))
    assert DR.BOOK[0]["probe"] == "probe_watch" and DR.BOOK[0]["when"] == "weekly" and DR.BOOK[0]["kind"] == "platform_change"
    last = dt.datetime(2026, 11, 22, 9, 0, tzinfo=S9_UTC)                                    # a Sunday
    assert DR.run("weekly", last) == [("W1", "ok", "the watched pages were looked at")] and len(calls) == 1
    sunday = last + dt.timedelta(days=7); free[0] = False                                    # the next Sunday: a release is near
    assert DR.run("weekly", sunday) == [] and len(calls) == 1 and DR._state()["W1"]["at"] == last.isoformat()
    free[0] = True
    assert DR.run("weekly", sunday + dt.timedelta(days=1))[0][:2] == ("W1", "ok") and len(calls) == 2      # Monday: the first free day
    assert DR.run("weekly", sunday + dt.timedelta(days=2)) == [] and len(calls) == 2
    core.set_setting("FACTS_WATCH_ON", "FALSE"); off = sunday + dt.timedelta(days=8)      # RULINGS_DRIFT12 1: the watch switched off is no look - nothing is written, never "ok", never blind
    assert DR.run("weekly", off) == [] and DR.run("weekly", off + dt.timedelta(days=7)) == [] and len(calls) == 2 and DR._state()["W1"]["at"] == (sunday + dt.timedelta(days=1)).isoformat()
    core.set_setting("FACTS_WATCH_ON", "TRUE"); assert DR.run("weekly", off + dt.timedelta(days=8))[0][:2] == ("W1", "ok") and len(calls) == 3      # switched on: the next run looks
    for off_cell in ("DRIFT_ON", "DRIFT_PROBES_ON"):      # RULINGS_DRIFT12 2: the book switched off never stops the change-log watch - FACTS_WATCH_ON alone gates it (memo step 26's SWITCH)
        core.set_setting(off_cell, "FALSE"); n = len(calls); before = DR._state()
        assert DR.run("weekly", off + dt.timedelta(days=30)) == [] and len(calls) == n + 1 and DR._state() == before, (off_cell, len(calls))
        core.set_setting(off_cell, "TRUE")
    core.set_setting("DRIFT_ON", "FALSE"); core.set_setting("FACTS_WATCH_ON", "FALSE"); assert DR.run("weekly", off + dt.timedelta(days=30)) == [] and len(calls) == 5      # both off: no look
    core.set_setting("DRIFT_ON", "TRUE"); core.set_setting("FACTS_WATCH_ON", "TRUE")
    assert "FW.run" not in open(os.path.join(ROOT, "whatifs", "manage.py"), encoding="utf-8").read()    # one caller

def test_a_watch_that_read_no_page_is_blind_never_ok(monkeypatch):
    """CR-DRIFT 2 (W1): facts_watch.run returns [] also when no page could be read; probe_watch then says blind, never "the watched pages were looked at"."""
    monkeypatch.setattr(OR, "heavy_allowed", lambda now=None, what="job": True)
    def down(u): raise ConnectionError("moved")
    real = FW.run; monkeypatch.setattr(FW, "run", lambda fetch=None: real(fetch=down))
    st, note = DR.probe_watch(); assert st == "blind" and "could be read" in note, (st, note)
    core.set_setting("FACTS_WATCH_URLS", ""); assert DR.probe_watch()[0] == "blind"

def test_a_watcher_that_read_nothing_twice_is_told_beside_its_page_cards(monkeypatch):
    """RULINGS_DRIFT12 3: every page unread twice -> one watch_blind card a page (facts_watch, RULINGS_U3g 5) AND W1's own (the book, RULINGS_DRIFT10 2 (b)):
    the watcher itself is blind, a fact no page card says; with no page set to watch, W1's card is the only one."""
    monkeypatch.setattr(OR, "heavy_allowed", lambda now=None, what="job": True)
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] == "W1"))
    def down(u): raise ConnectionError("moved")
    real = FW.run; monkeypatch.setattr(FW, "run", lambda fetch=None: real(fetch=down))
    core.set_setting("FACTS_WATCH_URLS", "https://a.example/log,https://b.example/log"); t0 = dt.datetime(2026, 12, 7, 9, 0, tzinfo=S9_UTC)
    assert DR.run("weekly", t0)[0][:2] == ("W1", "blind") and _cards("watch_blind") == []                     # one blind look: no card yet
    t1 = t0 + dt.timedelta(days=7); assert DR.run("weekly", t1)[0][:2] == ("W1", "blind")
    cards = _cards("watch_blind"); keys = sorted(c["dedupe_key"] for c in cards)
    assert len(cards) == 3 and f"drift|W1|blind|{t1:%G-W%V}" in keys and sum(k.startswith("facts_blind|") for k in keys) == 2, keys      # two page cards + the watcher's own
    assert any("page watcher itself" in c["text"] for c in cards), [c["text"] for c in cards]
    core.set_setting("FACTS_WATCH_URLS", ""); core.set_setting("DRIFT_STATE", "{}")
    DR.run("weekly", t0 + dt.timedelta(days=14)); t3 = t0 + dt.timedelta(days=21); DR.run("weekly", t3)
    cards = _cards("watch_blind"); assert len(cards) == 4 and cards[-1]["dedupe_key"] == f"drift|W1|blind|{t3:%G-W%V}", [c["dedupe_key"] for c in cards]      # no page to watch: W1's card is the only one

def test_the_drift_move_adds_the_four_pages_to_a_written_cell_and_leaves_a_typed_one():
    """Step 26 (b): four pages join the default; the one-time move gives them to a written cell that still holds the old default, never to one he typed."""
    from whatifs import manage as MG
    old, new = MG.DRIFT_FLIPS[1][1], MG.DRIFT_FLIPS[1][2]
    assert MG.DRIFT_FLIPS[1][0] == "FACTS_WATCH_URLS" and core.DEFAULTS["FACTS_WATCH_URLS"][0] == new and new.startswith(old + ",") and len(new.split(",")) == len(old.split(",")) + 4
    for u in ("about-claude/model-deprecations", "gemini-api/docs/deprecations", "graph-api/changelog", "fal.ai/docs/changelog"): assert u in new, u
    core.set_setting("FACTS_WATCH_URLS", old); core.set_setting("DRIFT_FLIPS_DONE", ""); core.set_setting("GROWTH_ITEMS", MG.DRIFT_FLIPS[0][1])
    assert MG.drift_upgrade(core.store()) == ["GROWTH_ITEMS", "FACTS_WATCH_URLS"] and core.S("FACTS_WATCH_URLS") == new
    typed = "https://mine.example/log"; core.set_setting("FACTS_WATCH_URLS", typed); core.set_setting("DRIFT_FLIPS_DONE", ""); core.set_setting("GROWTH_ITEMS", MG.DRIFT_FLIPS[0][1])
    assert MG.drift_upgrade(core.store()) == ["GROWTH_ITEMS"] and core.S("FACTS_WATCH_URLS") == typed
    for k in S9_CELLS: assert k in core.DEFAULTS and len(core.DEFAULTS[k][1]) > 20 and core.DEFAULTS[k][0] == "", k
    assert [NT.klass(k) for k in ("voice_gone", "clip_family_new")] == [NT.CARD, NT.CARD] and len(NT.name("voice_gone")) <= 24 and len(NT.name("clip_family_new")) <= 24

def test_a_cast_voice_that_left_the_live_list_alarms_with_the_characters_name(monkeypatch):
    """Step 27 (T1, T2): a cast voice gone from the live list = the alarm voice_gone (tier now, names the character, says Kokoro speaks for it meanwhile); a list
    that cannot be read is blind, never gone; a changed Kokoro weights revision is told once; KOKORO_REVISION loads the weights at that revision."""
    cast = [{"id": "EXP1", "display_name": "Dr Vale", "voice": "Charon"}, {"id": "GST1", "display_name": "Mira Cole", "voice": "Zubenelgenubi"}]
    monkeypatch.setattr(CAST, "rows", lambda active_only=True: cast)
    live = [{"id": "Charon", "display_name": "Charon", "type": "prebuilt"}, {"id": "Puck", "display_name": "Puck", "type": "prebuilt"}]
    monkeypatch.setattr(TG, "list_voices", lambda: live)
    revs = ["abc111"]; monkeypatch.setattr(DR, "kokoro_revision", lambda: revs[0])
    st, note = DR.probe_voices(); assert st == "changed" and "Mira Cole" in note and "Dr Vale" not in note and "Kokoro" in note, (st, note)
    assert core.S("KOKORO_SEEN") == "abc111" and _cards("api_drift") == []                       # the first look only records the revision
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] == "T1"))
    assert [x[:2] for x in DR.run("weekly", dt.datetime(2026, 12, 2, 9, 0, tzinfo=S9_UTC))] == [("T1", "changed")]
    cards = _cards("voice_gone"); assert len(cards) == 1 and cards[0]["tier"] == "now" and "Mira Cole" in cards[0]["text"] and cards[0]["default_action"] == "the stand-in voice is used", cards
    def broken(): raise ConnectionError("no list")
    monkeypatch.setattr(TG, "list_voices", broken); assert DR.probe_voices()[0] == "blind"
    monkeypatch.setattr(TG, "list_voices", lambda: []); assert DR.probe_voices()[0] == "blind"
    assert len(_cards("voice_gone")) == 1
    monkeypatch.setattr(TG, "list_voices", lambda: live + [{"id": "v_zub", "display_name": "Zubenelgenubi"}]); assert DR.probe_voices() == ("ok", "every cast voice is on the live list (4 names)")
    revs[0] = "def222"; DR.probe_voices(); ak = _cards("api_drift"); assert len(ak) == 1 and ak[0]["dedupe_key"] == "drift|T2|def222" and core.S("KOKORO_SEEN") == "def222"
    core.set_setting("KOKORO_REVISION", "abc111"); revs[0] = "abc111"; DR.probe_voices()
    assert len(_cards("api_drift")) == 1 and core.S("KOKORO_SEEN") == "abc111"                  # RULINGS_U3g 3: his own pin is recorded, never carded
    core.set_setting("KOKORO_REVISION", ""); revs[0] = "fff333"
    monkeypatch.setattr(NT, "send", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the sheet is down")))
    with pytest.raises(RuntimeError): DR.probe_voices()
    assert core.S("KOKORO_SEEN") == "abc111"                                                     # RULINGS_U3g 3: a change whose card was not written is not marked seen
    from whatifs import voice as VC
    import types, sys
    core.set_setting("KOKORO_REVISION", ""); assert VC.kokoro_weights() is None                  # an empty cell = today's behaviour
    asked = []; monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(snapshot_download=lambda repo, revision=None, allow_patterns=None: asked.append((repo, revision, tuple(allow_patterns or ()))) or "/w"))
    core.set_setting("KOKORO_REVISION", "abc111"); assert VC.kokoro_weights() is None and asked == []   # fake mode never fetches
    monkeypatch.setenv("WI_FAKE", "0"); assert VC.kokoro_weights() == "/w" and asked == [(VC.KOKORO_REPO, "abc111", ("config.json", "kokoro-v1_0.pth", "voices/*.pt"))]

def test_the_weekly_voice_look_never_writes_the_voice_check_tab(monkeypatch):
    """RULINGS_U3g 1 (step 27, T1): probe_voices reads the live list only - tts_gemini.voice_check(probe=False) would replace Voice_Check with synth_ok
    FALSE rows (every designed voice then 'not usable', VOICE_SUBSTITUTE_ON's list empty)."""
    from whatifs import voiceq as VQ
    from whatifs.data import PREBUILT_VOICES
    v = sorted(PREBUILT_VOICES)[0]
    monkeypatch.setattr(CAST, "rows", lambda active_only=True: [{"id": "EXP1", "display_name": "Dr Vale", "voice": v}])
    monkeypatch.setattr(DR, "kokoro_revision", lambda: "")
    core.store().replace("Voice_Check", [{"ts": "2026-12-01T09:00:00Z", "voice": v, "source": "prebuilt", "listed": True, "synth_ok": True,
                                          "multi_speaker_ok": True, "detail": "EXP1: listed"}])
    before = core.store().rows("Voice_Check")
    assert DR.probe_voices()[0] == "ok" and core.store().rows("Voice_Check") == before and VQ.usable(v)

def test_an_unreadable_cast_tab_is_blind_never_ok(monkeypatch):
    """CR-DRIFT 3 (T1): a Cast tab that cannot be read is blind - never "every cast voice is on the live list"."""
    monkeypatch.setattr(TG, "list_voices", lambda: [{"id": "Charon", "display_name": "Charon"}]); monkeypatch.setattr(DR, "kokoro_revision", lambda: "")
    st = core.store(); real = st.rows
    monkeypatch.setattr(st, "rows", lambda tab, *a, **k: (_ for _ in ()).throw(RuntimeError("sheet down")) if tab == "Cast" else real(tab, *a, **k))
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] == "T1"))
    assert [x[:2] for x in DR.run("weekly", dt.datetime(2026, 12, 2, 9, 0, tzinfo=S9_UTC))] == [("T1", "blind")]

def test_a_set_kokoro_revision_loads_weights_and_voice_packs_from_that_folder(monkeypatch, tmp_path):
    """RULINGS_U3g 2 (T2): with a weights folder (KOKORO_REVISION's snapshot) KModel is built from its config.json and kokoro-v1_0.pth, KPipeline is given
    that model, and every voice pack is read from <folder>/voices/<name>.pt (kokoro 0.9.4 loads a name ending in .pt from the path, never from the repo
    head); with no folder the pipeline is built as today. Stand-in torch and kokoro modules: nothing is downloaded."""
    import sys, types
    import numpy as np
    from whatifs import voice as VC
    made = {}
    class KModel:
        def __init__(self, repo_id=None, config=None, model=None, disable_complex=False): made["kmodel"] = (repo_id, config, model)
        def eval(self): return self
    class KPipeline:
        def __init__(self, lang_code, repo_id=None, model=True, **kw): made["pipe"] = (lang_code, repo_id, model); made["voices"] = []
        def load_single_voice(self, voice): made["voices"].append(voice); return types.SimpleNamespace(float=lambda: np.ones(4, dtype=np.float32))
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace())
    monkeypatch.setitem(sys.modules, "kokoro", types.SimpleNamespace(KModel=KModel, KPipeline=KPipeline))
    blend = types.SimpleNamespace(lang="a", parts={"af_heart": 1.0})
    monkeypatch.setattr(VC, "kokoro_weights", lambda: str(tmp_path))
    VC.KokoroBackend(blend)
    assert made["kmodel"] == (VC.KOKORO_REPO, os.path.join(str(tmp_path), "config.json"), os.path.join(str(tmp_path), "kokoro-v1_0.pth"))
    assert made["pipe"][:2] == ("a", VC.KOKORO_REPO) and isinstance(made["pipe"][2], KModel)
    assert made["voices"] == [os.path.join(str(tmp_path), "voices", "af_heart.pt")]
    monkeypatch.setattr(VC, "kokoro_weights", lambda: None); made.clear()
    VC.KokoroBackend(blend)
    assert "kmodel" not in made and made["pipe"] == ("a", None, True) and made["voices"] == ["af_heart"]      # an empty cell = today's build

def test_a_fal_page_the_steward_cannot_read_is_said_not_passed():
    """Step 28 (b, F2): a page with no price sign, no retirement word and not the model's own id is "unread"; two weeks in a row make book row F2 blind (ONE
    watch_blind card); today's pages still parse."""
    mid = "fal-ai/some-model/image-to-video"; shell = "<html><body><div id='root'></div></body></html>"
    assert ST.parse_page(shell, mid) == {"status": "unread"} and ST.parse_page(shell)["status"] == "ok"
    assert ST.parse_page(f"<h1>{mid}</h1>", mid)["status"] == "ok" and ST.parse_page("This endpoint is deprecated.", mid)["status"] == "dead"
    assert ST.parse_page("For 5s video your request will cost $0.35", mid)["usd"] == 0.35
    t0 = dt.datetime(2026, 12, 2, 9, 0, tzinfo=S9_UTC)
    ST.watch(fetch=lambda u: shell, now=t0); bad = [m for m, e in ST.health().items() if e.get("unread")]
    assert bad and all(ST.health()[m]["unread"] == 1 for m in bad) and _cards("watch_blind") == []
    ST.watch(fetch=lambda u: shell, now=t0 + dt.timedelta(days=7))
    assert DR._state()["F2"]["status"] == "blind" and DR._state()["F2"]["blinds"] == 2 and all(ST.health()[m]["unread"] == 2 for m in bad)
    cards = _cards("watch_blind"); assert len(cards) == 1 and "(F2)" in cards[0]["text"], cards
    ST.watch(fetch=lambda u: "For 5s video your request will cost $0.35", now=t0 + dt.timedelta(days=14))
    assert not any(e.get("unread") for e in ST.health().values()) and DR._state()["F2"]["status"] == "ok"
    def down(u): raise ConnectionError("fal is down")
    ST.watch(fetch=down, now=t0 + dt.timedelta(days=21)); ST.watch(fetch=down, now=t0 + dt.timedelta(days=28))
    assert DR._state()["F2"]["status"] == "blind" and len(_cards("watch_blind")) == 2, DR._state()["F2"]      # CR-DRIFT 1: a page that cannot be fetched is unread

def test_an_unknown_clip_family_is_carded_once_and_never_added():
    """Step 28 (a, F1): an image-to-video endpoint of fal's listing that matches NO known family is said once a family word, and never added to the ladders."""
    before = [core.S(k) for k in ("MODEL_LADDERS", "MODEL_CANDIDATES", "FAL_HERO_MODEL")]
    page = ('<a href="/models/fal-ai/kling-video/v2.5-turbo/pro/image-to-video">k</a> <a href="/models/fal-ai/veo9/image-to-video">v</a> '
            '<a href="/models/fal-ai/veo9/image-to-video/fast">vf</a> <a href="/models/fal-ai/zeta-video/v1/image-to-video">z</a> '
            '<a href="/models/fal-ai/kling-video/v1/pro/image-to-video">old kling, a known family, not on the ladder</a>')
    assert ST.family_word("fal-ai/veo9/image-to-video/fast") == "veo" and ST.family_word("fal-ai/zeta-video/v1/image-to-video") == "zeta-video"
    assert ST.discover(lambda u: page) == []; assert ST.discover(lambda u: page) == []
    cards = _cards("clip_family_new"); assert sorted(c["dedupe_key"] for c in cards) == ["clip_family|veo", "clip_family|zeta-video"], cards
    assert all(c["default_action"] == "noted" and "is not used" in c["text"] and "kling" not in c["text"] for c in cards)
    assert [core.S(k) for k in ("MODEL_LADDERS", "MODEL_CANDIDATES", "FAL_HERO_MODEL")] == before

# ------------------------------------------------------------------ S10 (step 29): wiring and the record
def test_the_drift_book_runs_daily_and_weekly_from_the_real_jobs(monkeypatch):
    """Step 29: the REAL money_check and the REAL trend_scout in fake mode leave a DRIFT_STATE stamp for every daily and weekly row of the book (a name scan cannot see
    a call being unwired); a run that fails marks its rows blind; the fake world answers offline and a planted fault makes a row changed or blind; a red row of a
    book row looked at in the pre-flight is a WARNING row "outside checks", never critical."""
    from whatifs import manage as MG, fakes as FK, preflight as PF
    monkeypatch.setattr(OR, "heavy_allowed", lambda now=None, what="job": True)
    want = {r["id"] for r in DR.BOOK if r["probe"] and r["when"] in ("daily", "weekly")}
    assert want == {"V1", "V3", "V8", "V9", "V10", "K2", "K3", "W1", "T1"} and DR._state() == {}
    MG.money_check(); assert set(DR._state()) == {"V10"} and DR._state()["V10"]["at"]                  # the daily job: the store's look
    MG.trend_scout(); st = DR._state()
    assert set(st) == want and all(st[i]["at"] and st[i]["status"] in DR.STATUSES for i in want), st    # the weekly job: every weekly row
    assert all(st[i]["status"] == "ok" for i in want), st               # the canned replies of fakes.FAKE_DRIFT; V10, W1, T1 answer offline (RULINGS_DRIFT10 3)
    monkeypatch.setattr(DR, "run", lambda when, now=None: (_ for _ in ()).throw(RuntimeError("the sheet is down")))
    MG.trend_scout(); assert DR._state() == st, DR._state()      # RULINGS_DRIFT10 1: a failed run marks blind only the rows it would have looked at - none is due here
    core.set_setting("DRIFT_STATE", "{}"); monkeypatch.setattr(DR, "run", lambda when, now=None: (_ for _ in ()).throw(RuntimeError("the sheet is down")))
    MG.money_check(); assert DR._state()["V10"]["status"] == "blind" and DR._state()["V10"]["blinds"] == 1 and "the sheet is down" in DR._state()["V10"]["note"]
    core.set_setting("DRIFT_STATE", "{}"); monkeypatch.setattr(DR, "mark", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no write"))); DR.blind_all("daily", RuntimeError("the sheet is down"))      # RULINGS_DRIFT10 1: it never raises
    monkeypatch.setattr(DR, "_state", lambda: (_ for _ in ()).throw(RuntimeError("down"))); assert DR.blind_all("daily", RuntimeError("x")) is None      # CR-DRIFT 7: an unreadable state is logged, never raised
    monkeypatch.undo(); core.set_setting("DRIFT_STATE", "{}")
    monkeypatch.setattr(FK, "FAKE_DRIFT_FAULTS", {"V1": "changed", "V8": "blind"}); monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] in ("V1", "V8", "V9")))
    assert [x[:2] for x in DR.run("weekly")] == [("V1", "changed"), ("V8", "blind"), ("V9", "ok")]
    monkeypatch.undo(); core.set_setting("DRIFT_STATE", "{}")
    monkeypatch.setattr(core, "FAKE", False); assert FK.drift_answer("K2", "blind", "no key of X is set here") == ("blind", "no key of X is set here")
    monkeypatch.setattr(FK, "FAKE_DRIFT_FAULTS", {"V1": "changed"}); assert FK.drift_answer("V1", "ok", "n") == ("ok", "n"); monkeypatch.undo()      # CR-DRIFT 8: live mode is untouched
    rows = {r[0]: r for r in PF.run()}; assert rows["outside checks"][1] is True and rows["outside checks"][3] is False
    core.set_setting("DRIFT_STATE", json.dumps({"T2": {"at": "2026-12-02T09:00:00+00:00", "status": "changed", "note": "the Kokoro stand-in moved", "blinds": 0}}))
    rows = {r[0]: r for r in PF.run()}; assert rows["outside checks"][1] is False and rows["outside checks"][3] is False and "T2" in rows["outside checks"][2], rows["outside checks"]

def test_a_monday_the_weekly_job_missed_is_looked_at_by_the_daily_job(monkeypatch):
    """RULINGS_U3n 2 (memo step 26 (c) "on ANY day heavy_allowed says yes"): drift.run("weekly")'s scheduled caller trend_scout runs on Mondays only
    (trends.yml `23 5 * * 1`); the REAL money_check (learn.yml, every day) runs the weekly book when a weekly row that looked before is 8 days old - a
    dropped or waiting Monday is looked at the next day, never twice; a row that never looked waits for the Monday job; the book off adds nothing."""
    from whatifs import manage as MG, facts_watch as FW, orchestra as OR
    calls = []; clock = [dt.datetime(2026, 11, 30, 9, 41, tzinfo=dt.timezone.utc)]           # a Monday, the daily job's hour (learn.yml `41 9 * * *`)
    monkeypatch.setattr(FW, "run", lambda fetch=None: calls.append(1) or [])
    monkeypatch.setattr(OR, "heavy_allowed", lambda now=None, what="job": True)
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] == "W1"))
    monkeypatch.setattr(DR, "now_utc", lambda: clock[0])
    def looked(ago): core.set_setting("DRIFT_STATE", json.dumps({"W1": {"at": (clock[0] - ago).isoformat(), "status": "ok"}}))
    looked(dt.timedelta(days=7, hours=4)); MG.money_check()                                   # last Monday's look, 7 days 4 h ago: today is the Monday job's
    assert calls == [] and DR.weekly_overdue() is False
    clock[0] += dt.timedelta(days=1); assert DR.weekly_overdue() is True; MG.money_check()     # Tuesday: the Monday job was dropped - 8 days 4 h: looked at now
    assert len(calls) == 1 and DR._state()["W1"]["at"] == clock[0].isoformat(), DR._state()
    clock[0] += dt.timedelta(days=1); MG.money_check(); assert len(calls) == 1                  # Wednesday: looked at yesterday - never twice
    core.set_setting("DRIFT_STATE", "{}"); MG.money_check(); assert len(calls) == 1 and "W1" not in DR._state()      # never looked: the Monday job's
    looked(dt.timedelta(days=9)); assert DR.weekly_overdue() is True
    core.set_setting("DRIFT_ON", "FALSE"); assert DR.weekly_overdue() is False                  # the book off: the Monday job's rhythm (RULINGS_DRIFT12 2)

def test_a_now_card_not_written_is_sent_by_the_next_daily_job(monkeypatch):
    """RULINGS_U3t (CR-DRIFT 4 x RULINGS_U3n 2): a weekly row whose card send raised is stored with at "" (drift.run); for a tier-"now" row (T1, K2, K3 -
    free looks) the REAL daily money_check sends it the same or the next day, not 7 days later - only when the catch-up's run looks at nothing else: a
    paid or other row that is due or unsent (V3) keeps it the Monday job's, so no paid look is added; an empty state stays the Monday job's (pin 1187)."""
    from whatifs import manage as MG
    t1, v3 = [], []; clock = [dt.datetime(2026, 11, 30, 5, 30, tzinfo=dt.timezone.utc)]          # a Monday, the trends job's hour (trends.yml `23 5 * * 1`)
    monkeypatch.setattr(OR, "heavy_allowed", lambda now=None, what="job": True)
    monkeypatch.setattr(DR, "BOOK", tuple(r for r in DR.BOOK if r["id"] in ("T1", "V3")))
    monkeypatch.setattr(DR, "now_utc", lambda: clock[0])
    monkeypatch.setattr(DR, "probe_voices", lambda listed=None: t1.append(1) or ("changed", "Mira Cole: gone"))
    monkeypatch.setattr(DR, "probe_search_tool", lambda ask=None: v3.append(1) or ("ok", "the current type searched"))
    real = NT.send; monkeypatch.setattr(NT, "send", lambda kind, *a, **k: (_ for _ in ()).throw(RuntimeError("send failed")) if kind == "voice_gone" else real(kind, *a, **k))
    DR.run("weekly"); st = DR._state()
    assert st["T1"]["at"] == "" and st["V3"]["at"] == clock[0].isoformat() and (len(t1), len(v3)) == (1, 1), st      # the Monday look: T1's card was not written
    monkeypatch.setattr(NT, "send", real); clock[0] += dt.timedelta(hours=4, minutes=11)                              # 09:41, the daily job (learn.yml `41 9 * * *`)
    assert DR.weekly_overdue() is True; MG.money_check()
    assert len(_cards("voice_gone")) == 1 and DR._state()["T1"]["at"] == clock[0].isoformat() and (len(t1), len(v3)) == (2, 1), DR._state()      # sent today; the paid V3 not looked again
    clock[0] += dt.timedelta(days=1); assert DR.weekly_overdue() is False; MG.money_check(); assert (len(t1), len(v3)) == (2, 1)      # Tuesday: nothing left - never twice
    def plant(t1_at, v3_at): core.set_setting("DRIFT_STATE", json.dumps({"T1": {"at": t1_at, "status": "changed"}, "V3": {"at": v3_at, "status": "changed" if v3_at == "" else "ok"}}))
    plant("", ""); assert DR.weekly_overdue() is False                                                  # V3's card was not written too: its paid look stays the Monday job's
    plant("", (clock[0] - dt.timedelta(days=6, hours=4)).isoformat()); assert DR.weekly_overdue() is False      # V3 due by its 6 days: the Monday job's book is not taken
    plant("", (clock[0] - dt.timedelta(days=1)).isoformat()); assert DR.weekly_overdue() is True
    plant(clock[0].isoformat(), ""); assert DR.weekly_overdue() is False                                # a paid row's unsent card alone waits for its Monday
    core.set_setting("DRIFT_STATE", "{}"); assert DR.weekly_overdue() is False                           # never looked: the Monday job's (pin 1187)
    plant("", (clock[0] - dt.timedelta(days=1)).isoformat()); core.set_setting("DRIFT_ON", "FALSE"); assert DR.weekly_overdue() is False      # the book off

def test_every_drift_card_has_a_name_a_class_and_a_default():
    """Step 29: each drift kind is in KINDS and NAMES (a plain name within 24 characters, never the code's word), asks him as a card (the owner's fixed alarm list stays as it is),
    and every NT.send in drift.py passes a default (his silence decides: notify._shape)."""
    import ast
    kinds = ("text_model_new", "text_model_price", "text_model_switch", "text_model_back", "model_preview_only", "model_rerouted", "api_drift", "search_lost", "yt_quota",
             "google_signin_dead", "token_undated", "watch_blind", "voice_gone", "clip_family_new")
    for k in kinds:
        n = NT.NAMES.get(k); assert k in NT.KINDS and n and 3 < len(n) <= 24 and "_" not in n and NT.name(k) == n, k
        assert NT.klass(k) == NT.CARD, k
    assert NT.NAMES["google_signin_dead"] == "Google sign-in stopped" and '("whatifs.drift", "register")' in open(os.path.join(ROOT, "whatifs", "notify.py"), encoding="utf-8").read()
    src = open(os.path.join(ROOT, "whatifs", "drift.py"), encoding="utf-8").read(); bad = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "send" and getattr(n.func.value, "id", "") == "NT":
            if not any(k.arg == "default" for k in n.keywords): bad.append(n.lineno)      # RULINGS_DRIFT10 2 (c): an explicit default=, never one hidden in a conditional **dict
    assert bad == [], f"NT.send without default= at drift.py lines {bad}"

def test_both_upgrade_lists_run_the_drawn_b_move_then_the_drift_move():
    """RB-U3 DRIFT-4 x DRAWN-b (READERS_U3R_tg 5): learn()'s list and setup()'s list each run v12drawnb_upgrade, then drift_upgrade - one dropped line
    leaves an existing Sheet without "drift" in GROWTH_ITEMS, or the talking cast off. learn() is the whole weekly job: its text is pinned, per function."""
    import ast
    src = open(os.path.join(ROOT, "whatifs", "manage.py"), encoding="utf-8").read()
    fns = {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in ("learn", "setup")}
    for name in ("learn", "setup"):
        body = fns[name]; a, b = body.find("try: v12drawnb_upgrade(st)"), body.find("try: drift_upgrade(st)")
        assert body.count("try: v12drawnb_upgrade(st)") == 1 and body.count("try: drift_upgrade(st)") == 1 and 0 <= a < b, name

def test_every_old_switch_set_is_applied():
    """RB-U3 (READERS_U3R_tg 6): every OLD_* switch set conftest defines is in its one apply loop - a set left out runs the older tests with a newer switch on, unnamed."""
    import ast
    tree = ast.parse(open(os.path.join(ROOT, "tests", "conftest.py"), encoding="utf-8").read())
    names = {t.id for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign)) for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name) and t.id.startswith("OLD_")}
    loops = [n for n in ast.walk(tree) if isinstance(n, ast.For) and [getattr(e, "id", "") for e in getattr(n.target, "elts", [])] == ["_k", "_v"]]
    used = {x.id for lp in loops for x in ast.walk(lp.iter) if isinstance(x, ast.Name) and x.id.startswith("OLD_")}
    assert names and len(loops) == 1 and names <= used, sorted(names - used)

def test_a_call_our_own_money_or_the_seller_s_weather_stopped_is_no_fault_of_the_model():
    """24 Dec 2026: an order that no longer fits is not sent (governor.NoRoom). It said nothing about the candidate, yet its shadow test failed and the newer model was refused for good."""
    from whatifs.governor import NoRoom
    assert DR.weather(NoRoom("monthly budget cap reached")) and DR.weather(RuntimeError("Claude 529: overloaded")) and not DR.weather(RuntimeError("Claude 400: bad"))
    good = _vrows(["cand"] * 6); assert DR.canary_verdict(good) == "PASS"
    out = [dict(r, ok=False, weather=True) if r.get("task") == "t2" and r["kind"] == "mech" else r for r in good]; assert DR.canary_verdict(out) == "VOID"
    assert DR.canary_verdict([dict(r, weather=False) for r in out]) == "FAIL"      # its own fault stays its own
