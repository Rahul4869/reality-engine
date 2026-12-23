"""TOOLS 2 (22 Dec 2026): every outside tool the Shorts live on has a row in the watch book and a free look that tells "gone" from "could not look".
Fake mode, no key, no network: every answer is planted."""
import ast, importlib, json, os, re, sys
import pytest
from whatifs import core, drift as DR, eleven as EL, governor as G, makers as MK, samplekinds as SK, toolwatch as TW
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V4 = EL.TTS["v4"]


def _cards(prefix=""): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(prefix)]

def asks(table, default=(200, {})):
    """A planted internet: the first key of `table` that stands in the address answers; asked = every address asked."""
    def ask(url, params=None, headers=None):
        ask.asked.append((url, params)); return next((v for k, v in table.items() if k in url), default)
    ask.asked = []; return ask

def _model(mid, status="active", retires=None, voices=("George", "Rachel")):
    return {"endpoint_id": mid, "metadata": {"status": status}, "retires_at": retires, "replacement": None,
            "openapi": {"components": {"schemas": {"ElevenInput": {"properties": {"voice": {"type": "string", "examples": list(voices), "default": "Rachel"}}}}}}}


# ------------------------------------------------------------------ the list and the code are held together
# every package the code imports -> its row of the book; links his own browser opens (the sign-in by hand, a chat link) that no job calls
PACKAGES = {k: "R2" for k in ("requests", "numpy", "cv2", "PIL", "soundfile", "cryptography", "torch", "transformers", "kokoro", "huggingface_hub", "skia", "yaml")}      # yaml: tools/livesim.py, the test life
NOT_CALLED = ("localhost", "wa.me", "accounts.google.com",
              "ai.studio", "i.ytimg.com", "v3.fal.media", "x.invalid")      # the last four: words of the test life's made-up internet (tools/livesim_world.py), which opens no line

def _hosts_outside(root):
    """The hosts of the workflows, the tools and the dashboard's own page (drift.hosts reads whatifs/ only)."""
    out = set()
    for sub, ends in ((".github", (".yml", ".yaml")), ("tools", (".py",)), ("mission_control", (".js", ".html"))):
        for dp, _, fs in os.walk(os.path.join(root, sub)):
            for f in fs:
                if f.endswith(ends) and not f.startswith("test_"):
                    with open(os.path.join(dp, f), encoding="utf-8") as fh: out.update(DR._HOST.findall(fh.read()))
    return out

def test_no_row_is_watched_by_nobody():
    """R1 and R2 are built on desk/safechange-22dec; every other row has a watch, and each of the tools' rows has a live look."""
    assert [r["id"] for r in DR.BOOK if r["watch"] == "none"] == [] and DR.UNWATCHED_MAX == 0      # R1 and R2, the machine and the packages, got theirs in SAFECHANGE 4: joined on 23 Dec 2026
    have = {r["id"]: r for r in DR.BOOK}
    for i in ("V7", "V11", "V12", "V13", "O1", "O3", "E1", "E2", "M1", "M2", "D1"): assert callable(have[i]["probe"]) and have[i]["when"] in ("daily", "weekly"), i
    assert {i for i, r in have.items() if r["when"] == "daily" and r["probe"]} == {"V10", "E1", "M2"}, "once a day only where a silent death would cost films: the store, the voice, the money"

def test_an_address_outside_the_code_folder_needs_a_row_too(tmp_path):
    """The workflows, the tools and the dashboard's own page call hosts that drift.hosts never read: each is a row of the book or a link that is only shown."""
    book = {h for r in DR.BOOK for h in r["hosts"]} | set(DR.NOT_A_DEPENDENCY) | set(NOT_CALLED)
    got = _hosts_outside(ROOT); assert {"download.pytorch.org", "github.com", "fonts.googleapis.com", "api.github.com"} <= got
    assert sorted(got - book) == []
    (tmp_path / ".github" / "workflows").mkdir(parents=True); (tmp_path / ".github" / "workflows" / "x.yml").write_text("run: curl https://new-host.example.org/a\n", encoding="utf-8")
    assert _hosts_outside(str(tmp_path)) - book == {"new-host.example.org"}      # the failing half

def _imports(root):
    std, out = set(sys.stdlib_module_names), {}
    for sub in ("whatifs", "tools"):
        for dp, _, fs in os.walk(os.path.join(root, sub)):
            for f in fs:
                if not f.endswith(".py"): continue
                with open(os.path.join(dp, f), encoding="utf-8") as fh: tree = ast.parse(fh.read())
                for n in ast.walk(tree):
                    for m in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module and not n.level else []:
                        m = m.split(".")[0]
                        if m not in std and m not in ("whatifs", "tools"): out.setdefault(m, f)
    return out

def test_a_package_the_code_imports_has_a_row(tmp_path):
    ids = {r["id"] for r in DR.BOOK}; assert set(PACKAGES.values()) <= ids
    assert {m: f for m, f in _imports(ROOT).items() if m not in PACKAGES} == {}
    (tmp_path / "whatifs").mkdir(); (tmp_path / "whatifs" / "x.py").write_text("import brand_new_sdk\n", encoding="utf-8")
    assert [m for m in _imports(str(tmp_path)) if m not in PACKAGES] == ["brand_new_sdk"]      # the failing half

def test_every_maker_and_every_download_is_read_from_the_code_itself():
    """No second list to forget: the makers' look asks every kind of the sellers' table, the actions' look every `uses:` of the workflows, and the two fonts
    are asked at the address the workflows fetch them from."""
    ids = {k["model"] for k in SK.KINDS.values() if k["ext"] in ("png", "mp4")}
    ask = asks({"api.fal.ai": (200, {"models": [_model(m) for m in ids]}), "generativelanguage": (200, {"name": "x"})}); assert TW.probe_makers(ask)[0] == "ok"
    said = json.dumps(ask.asked); assert all(m in said for m in ids), ids
    src = "".join(open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8").read() for f in os.listdir(os.path.join(ROOT, ".github", "workflows")))
    assert TW.actions(ROOT) == {m for m in re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@(\S+)", src)}
    for u in TW.DOWNLOADS:
        if u.startswith("https://github.com/google/fonts"): assert u in src, u


# ------------------------------------------------------------------ E1: George
@pytest.mark.parametrize("name", ["Darian", "Sawyer", "Eldrin"])
def test_a_lasting_voice_is_never_called_lost_because_the_list_does_not_name_it(setting, name):
    """The join of 23 Dec 2026: his voice since 22 Dec is asked by its id (eleven.LASTING) and stands on no list of fal: looked up by its name it would be "gone" every
    day and not one Short would start. Only its model can be gone."""
    setting("SHORT_VOICE_D", f"voice_el_v4|{name}"); ok = asks({"api.fal.ai": (200, {"models": [_model(V4)]})})
    assert TW.george(ok)[0] == "there" and TW.probe_george(ok)[0] == "ok"
    assert TW.george(asks({"api.fal.ai": (404, {})}))[0] == "gone"

def test_an_old_voice_that_left_the_list_stops_no_short_while_another_of_his_three_can_speak(setting, monkeypatch):
    """His ear, item 1057: a refused voice's place is taken by the next of the three - by the seller's own answer, at the Short (eleven.speak)."""
    setting("SHORT_VOICE_D", "voice_el_v4|George"); left = asks({"api.fal.ai": (200, {"models": [_model(V4, voices=("Rachel", "Adam"))]})})
    s, n = TW.george(left); assert s == "there" and "George" in n and "Darian" in n, n
    monkeypatch.setattr(EL, "SHORT_PICKS", ()); assert TW.george(left)[0] == "left"

def test_the_voice_is_looked_at_every_day_and_told_apart(monkeypatch):
    ok = asks({"api.fal.ai": (200, {"models": [_model(V4)]})}); assert TW.probe_george(ok)[0] == "ok"
    gone = TW.probe_george(asks({"api.fal.ai": (404, {"error": {"type": "not_found"}})})); assert gone[0] == "changed" and V4 in gone[1] and "no other voice" in gone[1]
    assert TW.probe_george(asks({"api.fal.ai": (200, {"models": [_model(V4, "deprecated")]})}))[0] == "changed"
    core.set_setting("SHORT_VOICE_D", "voice_el_v4|George"); monkeypatch.setattr(EL, "SHORT_PICKS", ())      # a voice asked by its name, and nobody left to take its place
    left = TW.probe_george(asks({"api.fal.ai": (200, {"models": [_model(V4, voices=("Rachel", "Adam"))]})})); assert left[0] == "changed" and "George" in left[1]
    soon = TW.probe_george(asks({"api.fal.ai": (200, {"models": [_model(V4, retires="2027-03-01T00:00:00Z")]})})); assert soon[0] == "changed" and "2027-03-01" in soon[1]
    for a in ((500, "x"), (429, {}), (200, {"other": 1}), (200, {"models": [dict(_model(V4), openapi={})]})): assert TW.probe_george(asks({"api.fal.ai": a}))[0] == "blind", a

def test_the_card_of_a_lost_voice_says_the_cause_and_the_one_thing_to_do(monkeypatch, setting):
    setting("DRIFT_ON", "TRUE"); setting("DRIFT_PROBES_ON", "TRUE")
    monkeypatch.setattr(DR, "BOOK", tuple(dict(r, probe=lambda: TW.probe_george(asks({"api.fal.ai": (404, {})}))) for r in DR.BOOK if r["id"] == "E1"))
    DR.run("daily"); c, = _cards("drift|E1|"); assert c["kind"] == "voice_gone" and "Open Claude, paste this message" in c["text"] and "never" in c["default_action"], c

def test_a_newer_voice_version_on_the_list_is_no_alarm():
    """v4 is taken off, v5 stands on the list: the next Short tests it with one line in George's voice (eleven.prove_new) - nothing for him to do."""
    def ask(url, params=None, headers=None): return (200, {"models": [_model("elevenlabs/tts/eleven-v5"), _model("elevenlabs/tts/eleven-v5-turbo")]}) if ("q", "elevenlabs") in params else (404, {})
    s, n = TW.probe_george(ask); assert s == "ok" and "eleven-v5 is listed" in n


# ------------------------------------------------------------------ E2, M1: the sounds and the makers
def test_a_lost_sound_model_is_said_and_costs_no_film():
    ids = [EL.SFX, EL.MUSIC, core.S("FAL_CLIP_SOUND_MODEL")]
    assert TW.probe_sounds(asks({"api.fal.ai": (200, {"models": [_model(m) for m in ids]})}))[0] == "ok"
    def one(url, params=None, headers=None):      # measured 22 Dec 2026: ONE unknown id and fal answers 404 for the whole question
        want = [v for k, v in params if k == "endpoint_id"]
        return (404, {"error": {"type": "not_found"}}) if EL.MUSIC in want else (200, {"models": [_model(m) for m in want]})
    s, note = TW.probe_sounds(one); assert s == "changed" and EL.MUSIC in note and EL.SFX not in note and "made by code" in note
    assert TW.probe_sounds(asks({"api.fal.ai": (503, "")}))[0] == "blind"

def test_a_stand_in_that_died_is_known_before_it_is_needed():
    """Every maker of the table is asked, not only the one in use: a dead stand-in is never chosen, and he hears of it only when a job has none left."""
    turbo, h3 = SK.KINDS["clip_h3turbo_768_3s"]["model"], SK.KINDS["clip_h3max_768_3s"]["model"]
    def world(dead, google=200):
        def ask(url, params=None, headers=None):
            if "generativelanguage" in url: return google, {}
            want = [v for k, v in params if k == "endpoint_id"]
            return (404, {}) if dead & set(want) else (200, {"models": [_model(m) for m in want]})
        return ask
    s, note = TW.probe_makers(world({turbo})); assert s == "ok" and turbo in note and MK.is_gone("clip_h3turbo_768_3s") and MK.next_kind("clip", "clip_heygen_768_5s") != "clip_h3turbo_768_3s"
    assert _cards("maker|") == [], "a stand-in nobody uses: written down, no message"
    s, note = TW.probe_makers(world({turbo, h3}, google=404)); assert s == "changed" and "moving clips" in note and "Open Claude, paste this message" in note
    assert TW.probe_makers(asks({}, (500, "")))[0] == "blind"


# ------------------------------------------------------------------ M2: fal's money
def _bill(usd, cur="USD"): return asks({"account/billing": (200, {"username": "x", "credits": {"current_balance": usd, "currency": cur}})})

def test_fals_own_balance_sets_the_count_straight_and_an_empty_one_is_one_card():
    core.set_setting("FAL_FUNDED_USD", "10"); core.cost("image", "fal", 1, 2.0, "SHX1"); core.flush_costs()
    assert TW.probe_fal_money(_bill(31.4))[0] == "ok" and abs(G._balance("fal") - 31.4) < 0.02, "he topped up on fal's page and told nobody: the count follows, no Short waits for a number"
    assert TW.probe_fal_money(_bill(0.1))[0] == "ok" and abs(G._balance("fal") - 0.1) < 0.02 and G._left_ok("fal") is False
    TW.probe_fal_money(_bill(0.1)); c, = _cards("recharge|fal"); assert "fal.ai/dashboard/billing" in c["text"]
    assert "username" not in json.dumps(DR._state()) and TW.probe_fal_money(_bill(5, "EUR"))[0] == "blind"

@pytest.mark.parametrize("code", [401, 403])
def test_a_key_that_may_not_see_the_balance_keeps_our_own_count(code):
    core.set_setting("FAL_FUNDED_USD", "10"); s, note = TW.probe_fal_money(asks({"account/billing": (code, {"error": {}}), "models/pricing": (200, {"prices": []})}))
    assert s == "ok" and "our own count" in note and core.S("FAL_FUNDED_USD") == "10" and _cards("recharge|") == []
    assert TW.probe_fal_money(asks({"account/billing": (500, "")}))[0] == "blind" and TW.probe_fal_money(asks({"account/billing": (200, {"username": "x"})}))[0] == "blind"


def test_a_dead_fal_key_is_no_missing_right(monkeypatch, setting):
    """Both answer 401 on the balance; the price list takes every living key (measured 22 Dec 2026: no key = 401 on both)."""
    monkeypatch.setenv("FAL_KEY", "k"); dead = asks({"account/billing": (401, {}), "models/pricing": (401, {})})
    s, note = TW.probe_fal_money(dead); assert s == "changed" and "FAL_KEY" in note and "Open Claude, paste this message" in note
    assert TW.probe_fal_money(asks({"account/billing": (401, {}), "models/pricing": (500, "")}))[0] == "blind"
    setting("DRIFT_ON", "TRUE"); setting("DRIFT_PROBES_ON", "TRUE"); monkeypatch.setattr(DR, "BOOK", tuple(dict(r, probe=lambda: TW.probe_fal_money(dead)) for r in DR.BOOK if r["id"] == "M2"))
    DR.run("daily"); c, = _cards("drift|M2|"); assert c["tier"] == "now" and "no Short is made" in c["default_action"], c


# ------------------------------------------------------------------ V7, V11, V12, V13, O1, D1
def test_youtubes_numbers_are_asked_as_the_learner_asks_them():
    from whatifs import brain as BR, reach as RE
    names = BR.SHORT_METRICS.split(","); heads = [{"name": n} for n in ["day"] + names]
    good = {"youtubeanalytics": (200, {"columnHeaders": heads, "rows": []}), "youtubereporting": (200, {"reportTypes": [{"id": RE.REPORT}]})}
    ask = asks(good); assert TW.probe_yt_numbers(ask)[0] == "ok" and BR.SHORT_METRICS in json.dumps(ask.asked)
    s, n = TW.probe_yt_numbers(asks(dict(good, youtubeanalytics=(400, {"error": {"message": "Unknown identifier (engagedViews) given in field parameters.metrics."}})))); assert s == "changed" and "engagedViews" in n
    assert TW.probe_yt_numbers(asks(dict(good, youtubeanalytics=(200, {"columnHeaders": heads[:3]}))))[0] == "changed"
    s, n = TW.probe_yt_numbers(asks(dict(good, youtubereporting=(200, {"reportTypes": [{"id": RE.REPORT, "deprecateTime": "2027-02-01T00:00:00Z"}]})))); assert s == "changed" and "2027-02-01" in n
    assert TW.probe_yt_numbers(asks(dict(good, youtubereporting=(200, {"reportTypes": [{"id": "other"}]}))))[0] == "changed"
    assert TW.probe_yt_numbers(asks({"youtube": (503, "")}))[0] == "blind" and TW.probe_yt_numbers(asks(dict(good, youtubeanalytics=(410, ""))))[0] == "changed"

def test_drive_gmail_and_trends():
    d = {"drive/v3/about": (200, {"storageQuota": {"limit": "100"}}), "drive.usercontent": (404, "<html>")}; assert TW.probe_drive(asks(d))[0] == "ok"
    assert TW.probe_drive(asks(dict(d, **{"drive/v3/about": (404, "")})))[0] == "changed" and TW.probe_drive(asks(dict(d, **{"drive.usercontent": (410, "")})))[0] == "changed"
    assert TW.probe_drive(asks(dict(d, **{"drive/v3/about": (401, "")})))[0] == "blind" and TW.probe_drive(asks(dict(d, **{"drive.usercontent": (502, "")})))[0] == "blind"
    def doc(**m): return {"resources": {"users": {"resources": {"messages": {"methods": m}}}}}
    send = {"path": "gmail/v1/users/{userId}/messages/send", "httpMethod": "POST"}
    assert TW.probe_gmail(asks({"gmail": (200, doc(send=send))}))[0] == "ok" and TW.probe_gmail(asks({"gmail": (200, doc())}))[0] == "changed"
    assert TW.probe_gmail(asks({"gmail": (200, doc(send=dict(send, deprecated=True)))}))[0] == "changed" and TW.probe_gmail(asks({"gmail": (404, "")}))[0] == "changed" and TW.probe_gmail(asks({"gmail": (500, "")}))[0] == "blind"
    rss = "<rss>" + "<item><title>a</title><ht:approx_traffic>200+</ht:approx_traffic></item>" * 5 + "</rss>"
    assert TW.probe_trends(asks({"trends": (200, rss)}))[0] == "ok" and TW.probe_trends(asks({"trends": (200, "<html>hello</html>")}))[0] == "changed" and TW.probe_trends(asks({"trends": (429, "")}))[0] == "blind"

def test_github_version_and_its_actions():
    acts = sorted(TW.actions(ROOT)); assert len(acts) >= 7
    def world(versions=("2022-11-28", "2026-03-10"), missing="", newest=0, code=200):
        def ask(url, params=None, headers=None):
            if url.endswith("/versions"): return code, list(versions)
            who = re.search(r"repos/([\w.-]+/[\w.-]+)/", url).group(1); refs = [r for a, r in acts if a == who]
            if who == missing: return 404, {}
            top = [f"v{int(r.lstrip('v').split('.')[0]) + newest}" for r in refs]
            return 200, [{"ref": f"refs/tags/{t}"} for t in refs + top + ["v1.2.3"]]
        return ask
    assert TW.probe_github(world())[0] == "ok" and TW.probe_github(world(newest=1))[0] == "ok" and _cards("tools|action|") == []
    s, n = TW.probe_github(world(versions=("2026-03-10",))); assert s == "changed" and "2022-11-28" in n
    s, n = TW.probe_github(world(missing="actions/cache")); assert s == "changed" and "actions/cache" in n
    assert TW.probe_github(world(code=503))[0] == "blind"
    for _ in range(2): assert TW.probe_github(world(newest=2))[0] == "ok"
    c = _cards("tools|action|"); assert len(c) == 1 and "actions/checkout" in c[0]["text"] and "Open Claude, paste this message" in c[0]["text"], "one card for all of them, once, never every week"

def test_the_downloads_of_every_start():
    assert TW.probe_downloads(lambda u: 200)[0] == "ok"
    s, n = TW.probe_downloads(lambda u: 404 if "Anton" in u else 200); assert s == "changed" and "Anton" in n and "Inter" not in n
    assert TW.probe_downloads(lambda u: 503)[0] == "blind" and TW.probe_downloads(lambda u: 503 if "pypi" in u else 200)[0] == "ok", "one host busy is no alarm"


# ------------------------------------------------------------------ O3: the dollar and WhatsApp's price
def _rate(a, b=None): return asks({"frankfurter": (200, {"rates": {"INR": a}}) if a else (500, ""), "er-api": (200, {"rates": {"INR": b if b is not None else a}}) if (b if b is not None else a) else (500, "")})

def test_a_dearer_dollar_is_counted_from_that_day_and_never_a_cheaper_one(setting):
    setting("USD_INR", "117"); assert TW.probe_rate(_rate(92.4))[0] == "ok" and core.S("USD_INR") == "117" and _cards("rate|") == []
    assert TW.probe_rate(_rate(80))[0] == "ok" and core.S("USD_INR") == "117", "never lowered by itself: a cheaper dollar only leaves room"
    s, n = TW.probe_rate(_rate(101.0)); assert s == "ok" and abs(core.S("USD_INR", float) - 101 * 1.0413 * 1.18) < 0.11 and "101" in n
    TW.probe_rate(_rate(101.0)); c, = _cards("rate|"); assert "Nothing for you to do" in c["text"] and "101" in c["text"]

def test_one_odd_rate_moves_nothing(setting):
    setting("USD_INR", "117"); assert TW.probe_rate(_rate(101, 92))[0] == "blind" and TW.probe_rate(_rate(101, 0))[0] == "blind" and TW.probe_rate(_rate(0, 0))[0] == "blind"
    assert TW.probe_rate(_rate(900))[0] == "blind" and core.S("USD_INR") == "117" and TW.probe_rate(_rate(92, 0))[0] == "ok"

def test_whatsapps_real_price_is_read_from_his_own_account(monkeypatch, setting):
    setting("PRICE_WA_UTILITY_INR", "1.0"); setting("USD_INR", "117"); monkeypatch.setenv("WA_TOKEN", "t"); monkeypatch.setenv("WA_WABA_ID", "1")
    def wa(cost, cur="INR"): return {"currency": cur, "pricing_analytics": {"data": [{"data_points": [{"pricing_category": "UTILITY", "volume": 10, "cost": cost}, {"pricing_category": "SERVICE", "volume": 5, "cost": 0}]}]}}
    def world(code, body): return asks({"frankfurter": (200, {"rates": {"INR": 92}}), "er-api": (200, {"rates": {"INR": 92}}), "graph.facebook.com": (code, body)})
    assert TW.probe_rate(world(200, wa(1.2)))[0] == "ok" and core.S("PRICE_WA_UTILITY_INR") == "1.0"
    TW.probe_rate(world(200, wa(0.2, "USD"))); assert abs(core.S("PRICE_WA_UTILITY_INR", float) - 2.34) < 0.02 and core.S("PRICE_WA_SERVICE_INR", float) == 0.14
    core.set_setting("PRICE_WA_UTILITY_INR", "0.14"); TW.probe_rate(world(200, wa(1.15))); assert core.S("PRICE_WA_UTILITY_INR") == "0.14"      # Meta's Rs 0.115 and the tax: what the cell says since group 2 (joined 23 Dec 2026)
    TW.probe_rate(world(200, wa(1.5))); assert core.S("PRICE_WA_UTILITY_INR", float) == 0.18                                     # Rs 0.15 at Meta = 0.177 with the tax, as the cell counts
    core.set_setting("PRICE_WA_UTILITY_INR", "1.0"); s, n = TW.probe_rate(world(400, {"error": {}})); assert s == "ok" and "WhatsApp" in n and core.S("PRICE_WA_UTILITY_INR") == "1.0"


# ------------------------------------------------------------------ nothing is looked at offline, nothing of his is told
def test_the_looks_never_ask_live_in_a_rehearsal_and_carry_no_name():
    with pytest.raises(RuntimeError, match="no live look"): TW._ask("https://api.fal.ai/v1/models")
    with pytest.raises(RuntimeError, match="no live look"): TW._head("https://github.com")
    src = open(os.path.join(ROOT, "whatifs", "toolwatch.py"), encoding="utf-8").read(); assert "username" not in src.replace("never its username", "")


# ------------------------------------------------------------------ one unknown model never hides the others (measured 22 Dec 2026)
def _fal_as_it_is(monkeypatch, dead):
    """fal's own behaviour: ONE unknown id and the whole question is answered 404."""
    from whatifs import scout as SC
    class NotFound(RuntimeError): response = type("Answer", (), {"status_code": 404})()
    def get(url, params=None, headers=None):
        want = [v for k, v in params if k == "endpoint_id"]
        if set(want) & set(dead): raise NotFound("Endpoint(s) not found")
        return {"prices": [{"endpoint_id": i, "unit_price": 0.1, "unit": "second"} for i in want]} if url.endswith("/pricing") else {"models": [dict(_model(i), license_type="commercial") for i in want]}
    monkeypatch.setattr(SC, "FAKE", False); monkeypatch.setattr(SC, "_get", get); return SC

def test_a_model_taken_off_fal_is_missing_and_the_others_are_still_read(monkeypatch):
    SC = _fal_as_it_is(monkeypatch, {"x/dead"}); ids = ["x/a", "x/dead", "x/b"]
    assert SC.fal_status(ids) == {"x/a": "active", "x/dead": "missing", "x/b": "active"}
    assert SC.fal_licence(ids) == {"x/a": "commercial", "x/b": "commercial"} and sorted(SC.fal_prices(ids)) == ["x/a", "x/b"]

def test_a_maker_taken_off_fal_is_seen_before_the_script_is_paid(monkeypatch):
    m = SK.KINDS["clip_heygen_768_5s"]["model"]; _fal_as_it_is(monkeypatch, {m}); monkeypatch.setattr(MK, "FAKE", False); monkeypatch.setattr(MK, "_page", lambda mid: False if mid == m else True)
    monkeypatch.setattr(MK, "_google", lambda mid: True)
    assert MK.there("clip_heygen_768_5s") is False and MK.look() == ["clip_heygen_768_5s"]


@pytest.mark.parametrize("row,note,words", [
    ("E1", lambda TW: TW._lost_words("fal, its seller, no longer offers it"), "Open Claude"),
    ("M2", lambda TW: TW.DEAD_KEY, "make a new one with you"),
    ("V13", lambda TW: TW.probe_github(asks({"/versions": (200, ["2022-11-28", "2026-03-10"]), "matching-refs": (404, {})}))[1], "every run that uses it stops")])
def test_a_tool_whose_loss_stops_the_shorts_really_asks_him(setting, row, note, words):
    """The join of 23 Dec 2026: the one rule for what may ask him (CARDS) knows voice_gone and api_drift as things the pipeline settles itself. Where only his hand ends
    the standstill the card must stand under "Needs you" - else the Shorts wait and nobody says so."""
    from whatifs import notify as NT
    setting("CARDS_RULE_ON", "TRUE"); TW.tell(row, note(TW)); c = [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith(f"drift|{row}|")]
    assert len(c) == 1 and words in c[0]["text"], c
    assert NT.asks_him(c[0]) and NT.reason(c[0]) in (NT.STOPPED, NT.ONLY_HE), NT.reason(c[0])

def test_a_tool_the_code_replaces_by_itself_asks_him_nothing(setting):
    from whatifs import notify as NT
    setting("CARDS_RULE_ON", "TRUE"); TW.tell("E2", "x: no longer sold on fal. That sound is made by code from now on; no Short waits. " + TW.TO_DO.format(what="put its successor in"))
    c = [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith("drift|E2|")]; assert len(c) == 1 and not NT.asks_him(c[0])
