"""An outside reader's 13 faults of 24 Dec 2026 (NOTES/HELP_DESK/CODEX_HUNT_1_24DEC.md), each seen red here first: one film public twice, a film that is not
ours passed, an order paid twice, a clock that stops without a word. No keys, no network."""
import time_machine
import base64, datetime as dt, json, time
import pytest
from whatifs import core, publish as PUB, publicdoor as DOOR, release as REL
from tests import duet_outage_kit as K
from tests.test_duet_outage_youtube import live, _up, _yt, UPL, SESSION      # noqa: F401 (the fixture)

NOW = dt.datetime(2026, 12, 24, 8, 0, tzinfo=dt.timezone.utc)

def _rows(): return [str(r.get("yt_id")) for r in core.store().rows("Upload_Hashes")]
def _question(kw): return str(kw["headers"].get("Content-Range", "")).startswith("bytes */")
def _alarms(): return [r for r in K.owner_rows() if r.get("kind") == "pipeline_stop"]

# ------------------------------------------------------------------ 1. one film never goes up twice
@pytest.mark.parametrize("code", [500, 503, 429, 401, 403, 400])
def test_an_unclear_answer_about_an_open_upload_never_starts_a_second_one(live, monkeypatch, code):
    """The film was taken, its answer lost; asked how much it has, YouTube says `code`: nobody knows - the same session is asked again, he is told once."""
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(code, {"error": {}}) if _question(kw) else K.cut())); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    assert net.count(UPL, "POST") == 1 and len(_alarms()) == 1 and [x.split(" ")[0] for x in _rows()] == [PUB.UNKNOWN_UP] and SESSION in _rows()[0]

def test_a_session_that_is_gone_after_its_last_byte_left_is_not_taken_for_an_empty_one(live, monkeypatch):
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(404, {}) if _question(kw) else K.cut())); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    assert net.count(UPL, "POST") == 1 and len(_alarms()) == 1

def test_a_film_youtube_refuses_may_be_sent_in_a_new_session(live, monkeypatch):
    """A plain no to the bytes themselves (400): no film was made of them - its row is settled, the next session is a new one."""
    seen = []
    def put(kw): seen.append(1); return K.Resp(400, {"error": {}}) if len(seen) == 1 else K.Resp(200, {"id": "VID1"})
    net = K.install(monkeypatch, _yt(put=put)); K.waits(monkeypatch)
    assert _up(live) == "VID1" and net.count(UPL, "POST") == 2 and sorted(_rows()) == ["", "VID1"]

def test_the_address_of_an_upload_is_on_record_before_its_first_byte(live, monkeypatch):
    saw = []
    def put(kw): saw.append(_rows()); return K.Resp(200, {"id": "VID1"})
    K.install(monkeypatch, _yt(put=put)); assert _up(live) == "VID1"
    assert saw == [[f"{PUB.UNKNOWN_UP} 4096 {SESSION}"]] and _rows() == ["VID1"] and _alarms() == []

def test_no_byte_leaves_while_its_address_cannot_be_written_down(live, monkeypatch):
    real = core.store().append
    monkeypatch.setattr(type(core.store()), "append", lambda self, tab, rows, *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet is down")) if tab == "Upload_Hashes" else real(tab, rows, *a, **k))
    net = K.install(monkeypatch, _yt()); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    assert net.count(SESSION, "PUT") == 0

class Killed(BaseException): """The job is killed in the middle of its upload."""

@pytest.mark.parametrize("has, found", [("all", "VID1"), ("part", "")])
def test_a_killed_upload_is_asked_for_by_the_next_run(live, monkeypatch, has, found):
    def put(kw): raise Killed()
    K.install(monkeypatch, _yt(put=put))
    with pytest.raises(Killed): _up(live)
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"id": "VID1"}) if has == "all" else K.Resp(308, {}, {"Range": "bytes=0-9"})))
    assert PUB.orphan("sha-script-1") == found and net.count(UPL, "POST") == 0 and _rows() == [found]

# ------------------------------------------------------------------ 2. a film found by its title alone is nobody's proof
from tests.test_fm1_one_sender import _an_empty_channel, _ready, _clock, _during, Cut, NONE, ONE      # noqa: F401,E402
from tests.test_v12_release import _row, _recs, _no_faults, _checked_shorts      # noqa: F401,E402
from tests.test_m9_public_door import _door_on      # noqa: F401,E402

def test_a_film_found_by_its_title_never_gets_our_files_fingerprint(monkeypatch, setting):
    """The run died and left no address behind; a film with this title stands on the channel. It is kept, never sent again and never made public: which file it is, nobody knows."""
    setting("ANTI_MYTH_ON", "TRUE"); n = _ready(monkeypatch, setting, "SHCX1"); real = PUB._ledger_done
    def killed(*a, **k): raise Cut()
    monkeypatch.setattr(PUB, "_ledger_done", killed); from whatifs import specials as SP
    with pytest.raises(Cut): SP.approve("SHCX1")
    monkeypatch.setattr(PUB, "_ledger_done", real)
    for r in core.store().rows("Upload_Hashes"): core.store().update("Upload_Hashes", "yt_id", r["yt_id"], {"yt_id": "", "file_sha": "", "script_sha": ""})
    REL.settle(_clock(monkeypatch, 361)); y = _recs("SHCX1")["youtube"]
    assert n["youtube"] == 1 and y["native_id"] == "FAKE_SHCX1.mp4" and DOOR.sent_digest("SHCX1", y["native_id"]) == ""
    ok, why = DOOR.may_go_public("SHCX1", "R4", None, "short", NOW, vid=y["native_id"]); assert not ok and "another cut" in why
    assert [r["file_sha"] for r in core.store().rows("Upload_Hashes") if r["yt_id"] == y["native_id"]] == [""]
    assert len([r for r in K.owner_rows() if r.get("kind") == "ledger_miss"]) == 1

# ------------------------------------------------------------------ 3. a long film's pass is for the very video that goes public
@pytest.mark.parametrize("road", ["approve", "after a pause", "HD"])
def test_every_road_of_a_long_film_names_its_video_to_the_door(monkeypatch, setting, road):
    from whatifs import contract as CT, manage as MG, hdgate as HG
    asked = []; monkeypatch.setattr(DOOR, "may_go_public", lambda fid, r, path=None, kind="short", now=None, vid="": asked.append((fid, vid)) or (False, "no"))
    slot = core.iso(core.now_utc() + dt.timedelta(minutes=50)); core.store().append("Episodes", [{"episode_id": "EPCX3", "yt_id": "vidCX3", "slot_et": slot, "title": "T", "status": {"approve": "AWAITING_APPROVAL", "after a pause": "HELD", "HD": "SCHEDULED"}[road]}])
    if road == "approve": CT.approve("EPCX3")
    elif road == "after a pause": monkeypatch.setattr(MG, "_held_young", lambda h, st: h); MG.resume_held()
    else:
        setting("HD_GATE_ON", "TRUE"); monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "private", "hd": False}); monkeypatch.setattr(HG, "window", lambda *a, **k: None)
        monkeypatch.setattr(HG, "long_step", lambda *a, **k: ("push", core.now_utc())); HG.long_tick(core.now_utc())
    assert asked == [("EPCX3", "vidCX3")]

def test_a_row_that_names_no_video_vouches_for_none_that_is_named(setting):
    DOOR.record("EPCX4", "pass", {"marks": [5]}, "dig1", "j1"); DOOR.record_sent("EPCX4", "dig1"); setting("GROWTH_MAX_LONG_PER_MONTH", "9")
    assert DOOR.may_go_public("EPCX4", "R6", None, "long", NOW, vid="v9") == (False, DOOR.may_go_public("EPCX4", "R6", None, "long", NOW, vid="v9")[1]) and DOOR.sent_digest("EPCX4", "v9") == ""
    DOOR.record_sent("EPCX4", "dig1", "v9"); assert DOOR.sent_digest("EPCX4", "v9") == "dig1"

# ------------------------------------------------------------------ 4. ONE RULE for every seller: a paid order whose answer never came may be billed
import requests
from urllib3.exceptions import MaxRetryError, NewConnectionError, ProtocolError, ReadTimeoutError
from whatifs import eleven as EL, media as MD, models as M, tts_gemini as TG
RX = requests.exceptions
LOST = [RX.ReadTimeout("no answer"), RX.ConnectionError(ProtocolError("Connection aborted.")), RX.ConnectionError(MaxRetryError(None, "/", ReadTimeoutError(None, "/", "read"))), RX.ChunkedEncodingError("cut")]
NEVER = [RX.ConnectTimeout("no connection"), RX.ConnectionError(MaxRetryError(None, "/", NewConnectionError(None, "refused")))]
def _fails(e):
    def f(*a, **k): raise e
    return f

@pytest.mark.parametrize("e, lost", [(e, True) for e in LOST] + [(e, False) for e in (*NEVER, RX.HTTPError("503"), RuntimeError("fal submit 422"), ValueError("no json"))])
def test_the_one_rule_when_an_order_may_be_billed(e, lost): assert core.lost(e) is lost

@pytest.mark.parametrize("e", LOST[:2])
def test_a_picture_and_a_clip_whose_order_got_no_answer_are_booked_and_not_ordered_again(monkeypatch, tmp_path, e):
    from whatifs import steward as STW
    from PIL import Image
    K.real(monkeypatch, MD); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setenv("FAL_KEY", "k-test"); net = K.install(monkeypatch, _fails(e)); K.waits(monkeypatch)
    monkeypatch.setattr(STW, "report_failure", lambda role, mid, err: "another/model")
    with pytest.raises(MD.FalUnsettled): MD.still("a quiet harbour", str(tmp_path / "a.jpg"), "EPL1", seed="s")
    p = str(tmp_path / "b.jpg"); Image.new("RGB", (720, 1280)).save(p)
    with pytest.raises(MD.FalUnsettled): MD.animate("https://x/y.jpg", p, "it moves", str(tmp_path / "c.mp4"), "EPL1", hero=True)
    rows = K.cost_rows("fal"); assert len(net.calls) == 2 and [r["basis"] for r in rows] == ["unsettled"] * 2 and all(float(r["inr"]) > 0 for r in rows)

def test_an_order_that_never_left_costs_nothing_and_the_next_model_may_make_it(monkeypatch, tmp_path):
    K.real(monkeypatch, MD); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setenv("FAL_KEY", "k-test"); K.install(monkeypatch, _fails(NEVER[1])); K.waits(monkeypatch)
    with pytest.raises(RX.ConnectionError): MD.still("a quiet harbour", str(tmp_path / "a.jpg"), "EPL2", seed="s")
    assert K.cost_rows("fal") == []

@pytest.mark.parametrize("e", LOST[:2])
def test_an_elevenlabs_line_whose_order_got_no_answer_is_booked_in_full_and_ordered_once(monkeypatch, setting, e):
    K.real(monkeypatch, MD, EL); monkeypatch.setenv("FAL_KEY", "k-test"); setting("ELEVEN_MAX_RETRIES", "3"); setting("TTS_CACHE_ON", "FALSE"); monkeypatch.setattr(EL, "door", lambda *a, **k: (True, "")); monkeypatch.setattr(EL, "resolve", lambda v, *a, **k: v)
    net = K.install(monkeypatch, _fails(e)); K.waits(monkeypatch)
    with pytest.raises(EL.ElevenFailed): EL.speak("You wake up in the sky.", "Darian", EL.TTS["v4"], 7, "EPL3", only=True)
    rows = K.cost_rows("fal"); assert net.count("fal.run", "POST") == 1 and len(rows) == 1 and float(rows[0]["inr"]) == pytest.approx(23 / 1000 * EL.usd_1k(EL.TTS["v4"]) * core.S("USD_INR", float), abs=0.011)

@pytest.mark.parametrize("e", LOST[:2])
def test_a_google_line_whose_order_got_no_answer_is_booked_with_its_sound_and_ordered_once(monkeypatch, setting, e):
    monkeypatch.setattr(TG, "FAKE", False); monkeypatch.setattr(TG, "_pace", lambda: None); monkeypatch.setattr(TG, "tts_model", lambda: "fake-tts"); setting("TTS_MAX_RETRIES", "3")
    net = K.install(monkeypatch, _fails(e)); K.waits(monkeypatch); words = " ".join(["slowly"] * 200)
    with pytest.raises(TG.TTSFailed): TG.synth([("A", words, "")], {"A": "Kore"}, episode="EPL4")
    rows = K.cost_rows("google"); spoken_s = 200 / 2.5
    assert len(net.calls) == 1 and len(rows) == 1 and float(rows[0]["inr"]) >= spoken_s * TG.TOK_PER_SEC * TG.price_out("fake-tts") / 1e6 * core.S("USD_INR", float)

@pytest.fixture
def brain(monkeypatch):
    K.real(monkeypatch, M); known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}; monkeypatch.setattr(M, "_models", known); monkeypatch.setattr(M, "discover_models", lambda **k: known)
    monkeypatch.setenv("ANTHROPIC_KEY", "k-test"); monkeypatch.setenv("GEMINI_KEY", "k-test"); core.set_setting("BATCH_ON", "FALSE"); return known

GEM_OK = K.Resp(200, {"candidates": [{"content": {"parts": [{"text": '{"ok": 1}'}]}}], "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20}})

@pytest.mark.parametrize("e", LOST[:2])
def test_a_text_order_without_an_answer_is_booked_in_full_and_never_sent_again(brain, monkeypatch, e):
    """The model whose answer was lost is not asked the same thing again in this call: the next one of the chain answers."""
    sent = []
    def net(method, url, kw):
        if "anthropic" in url: sent.append(kw["json"]); raise e
        return GEM_OK
    K.install(monkeypatch, net); K.waits(monkeypatch)
    assert M.ask("opus", "You are a test.", "Say ok.", want_json=True, max_tokens=200, episode="EPL5") == {"ok": 1}
    assert len({b["model"] for b in sent}) == len(sent) >= 2
    rows = K.cost_rows("anthropic"); assert len(rows) == len(sent)
    for b, r in zip(sent, rows): assert float(r["inr"]) == pytest.approx(M.claude_usd(r["item"][7:], {"input_tokens": 0, "output_tokens": b["max_tokens"]}, b["model"])[0] * core.S("USD_INR", float), abs=0.5)

def test_a_look_at_pictures_without_an_answer_is_not_asked_of_the_same_model_again(brain, monkeypatch):
    net = K.install(monkeypatch, _fails(LOST[1])); K.waits(monkeypatch)
    assert M.ask_vision("s", "q", [("image/png", "AAAA")], episode="EPL6") is None
    urls = [c[1] for c in net.calls]; assert len(urls) == len(set(urls)) == 2 and len(K.cost_rows("google")) == 2

# ------------------------------------------------------------------ 5. a batch that is paid is never bought a second time
@pytest.fixture
def batch(monkeypatch):
    """Anthropic's batches at a stand-in: `w` says what each question is answered with; the direct call is counted."""
    from whatifs import governor as G
    K.real(monkeypatch, M); monkeypatch.setenv("ANTHROPIC_KEY", "k-test"); monkeypatch.setattr(M, "model", lambda role, *a, **k: "claude-test-1")
    for f, v in (("claude_allowed", True), ("monthly_cap_reached", False), ("opus_allowed", True)): monkeypatch.setattr(G, f, lambda *a, _v=v, **k: _v)
    msg = {"content": [{"type": "text", "text": "THE ANSWER"}], "stop_reason": "end_turn", "usage": {"input_tokens": 1000, "output_tokens": 500}}
    w = {"made": 0, "direct": 0, "create": None, "state": "ended", "result": {"type": "succeeded", "message": msg}, "results": None}
    def net(method, url, kw):
        if url.endswith("/cancel"): return K.Resp(200, {})
        if method == "POST" and url.endswith("messages/batches"): w["made"] += 1; return w["create"]() if w["create"] else K.Resp(200, {"id": f"b{w['made']}"})
        if "results.example" in url: return w["results"]() if w["results"] else K.Resp(200, json.dumps({"custom_id": "r1", "result": w["result"]}))
        if "messages/batches/" in url: return w["state"]() if callable(w["state"]) else K.Resp(200, {"processing_status": w["state"], "results_url": "https://results.example/out"})
        raise AssertionError(url)
    K.install(monkeypatch, net); K.waits(monkeypatch, clock=True)
    monkeypatch.setattr(M, "ask", lambda *a, **k: w.__setitem__("direct", w["direct"] + 1) or "DIRECT")
    w["ask"] = lambda p="p", **k: M.ask_batch("brief", "s", p, want_json=False, force=True, episode="EPB5", **{"max_wait_min": 2, **k}); w["rows"] = lambda: K.cost_rows("anthropic"); return w

def test_a_batch_a_killed_run_left_is_read_by_the_next_one(batch):
    def killed(): raise Killed()
    batch["state"] = killed
    with pytest.raises(Killed): batch["ask"]()
    batch["state"] = "ended"
    assert batch["ask"]() == "THE ANSWER" and batch["made"] == 1 and batch["direct"] == 0 and [r["basis"] for r in batch["rows"]()] == ["measured_batch"]
    batch["ask"](); assert batch["made"] == 2                      # used once: the next question is a new one

def test_a_batch_that_never_ends_is_waited_for_and_not_bought_directly(batch):
    batch["state"] = "in_progress"
    with pytest.raises(M.BatchOpen): batch["ask"]()
    assert batch["direct"] == 0 and [r["basis"] for r in batch["rows"]()] == ["batch_unread"] and float(batch["rows"]()[0]["inr"]) > 0
    batch["state"] = "ended"; assert batch["ask"]() == "THE ANSWER" and batch["made"] == 1 and batch["direct"] == 0
    rows = batch["rows"](); most, real = float(rows[0]["inr"]), M.claude_usd("sonnet", {"input_tokens": 1000, "output_tokens": 500}, "claude-test-1")[0] * core.S("PRICE_BATCH_DISCOUNT", float) * core.S("USD_INR", float)
    assert sum(float(r["inr"]) for r in rows) == pytest.approx(max(most, real), abs=0.02)      # booked once, at the most it can cost

def test_an_answer_that_cannot_be_fetched_is_not_bought_again(batch):
    batch["results"] = K.cut
    with pytest.raises(M.BatchOpen): batch["ask"]()
    batch["results"] = None; assert batch["ask"]() == "THE ANSWER" and batch["made"] == 1 and batch["direct"] == 0

def test_a_batch_order_whose_answer_was_lost_is_booked_and_not_bought_directly(batch):
    batch["create"] = K.cut
    with pytest.raises(M.BatchOpen): batch["ask"]()
    assert batch["direct"] == 0 and [r["basis"] for r in batch["rows"]()] == ["batch_unread"]

@pytest.mark.parametrize("what", ["refused", "cancelled", "errored"])
def test_a_clear_no_goes_the_normal_way(batch, what):
    if what == "refused": batch["create"] = lambda: K.Resp(400, {"error": {}})
    else: batch["result"] = {"type": what}
    assert batch["ask"]() == "DIRECT" and batch["rows"]() == []
    batch["create"] = None; batch["ask"](); assert batch["made"] == 2      # nothing is left open

def test_a_batch_nobody_asks_for_again_still_reaches_the_books(batch):
    def killed(): raise Killed()
    batch["state"] = killed
    with pytest.raises(Killed): batch["ask"]("first words")
    old = core.iso(core.now_utc() - dt.timedelta(hours=25)); core.store().update("Text_Batches", "batch_id", "b1", {"ts": old}); batch["state"] = "ended"
    assert batch["ask"]("other words") == "THE ANSWER" and batch["made"] == 2 and len(batch["rows"]()) == 2

# ------------------------------------------------------------------ 8. a restarted trial knows what its voice cost
def test_a_broken_trial_counts_its_voice_when_it_starts_again(monkeypatch, setting):
    from whatifs import governor as G
    core.store().append("Specials", [{"id": "SH1", "slate": "story:shoes"}]); monkeypatch.setattr(G, "trial_row", lambda r, *a: True)
    fresh = G.trial_starts(); G._TRIAL.clear()
    core.cost("eleven_tts", "fal", 500, 0.2, "SH1|short"); core.cost("image", "fal", 1, 0.1, "SH1"); core.cost("image", "fal", 1, 0.1, "SH10"); core.flush_costs(); core.refresh_spend()
    assert fresh - G.trial_starts() == pytest.approx(0.3 * core.S("USD_INR", float), abs=0.05)
    assert G._paid_for({"SH1"}) == pytest.approx(0.3 * core.S("USD_INR", float), abs=0.05)

# ------------------------------------------------------------------ 11. a clock that stops is told, by the other one
from whatifs import caretaker as CT, dash as DS, notify as NT, builds as BLD, manage as MG
class _KV:
    def __init__(s, **v): s.v = {"wd_status": json.dumps(v)} if v else {}; s.puts = []
    def get(s, key): return s.v.get(key)
    def put(s, key, data, ctype=""): s.puts.append(key); s.v[key] = data; return 200
def _stopped(): return [r for r in NT.open_rows() if r.get("kind") == "pipeline_stop"]
def _ago(h): return core.iso(core.now_utc() - dt.timedelta(hours=h))

def test_an_outside_clock_that_stands_still_is_told_once_and_the_card_leaves(monkeypatch):
    kv = _KV(at=_ago(0.2), seen="runs"); monkeypatch.setattr(DS, "_kv", lambda: kv); CT.clock_check(); assert _stopped() == []
    kv.v["wd_status"] = json.dumps({"at": _ago(2), "seen": "runs"}); CT.clock_check(); CT.clock_check(); card, = _stopped()
    assert "outside clock" in card["text"] and "Cloudflare" in card["text"] and "wd_status" not in card["text"]
    kv.v["wd_status"] = json.dumps({"at": _ago(0.1), "seen": "runs"}); CT.clock_check(); assert _stopped() == []

def test_the_outside_clock_holds_a_finished_letter_for_both_cases_and_nobody_can_read_it(monkeypatch, setting):
    import base64
    from email import message_from_bytes
    key = base64.b64encode(bytes(range(32))).decode()
    for k, v in {"WA_RELAY_KEY": key, "WA_PHONE_ID": "1", "WA_TOKEN": "wa-secret-1", "OWNER_WA": "2", "G_CLIENT_ID": "cid", "G_CLIENT_KEY": "ckey-secret", "G_REFRESH_MAIL": "rt-secret-1"}.items(): monkeypatch.setenv(k, v)
    setting("OPERATOR_EMAIL", "him@example.com"); kv = _KV(at=_ago(0.1), seen="runs"); monkeypatch.setattr(DS, "_kv", lambda: kv)
    CT.clock_check(); CT.clock_check(); assert kv.puts == ["wd_letter"]                        # written once, not at every tick
    kept = kv.v["wd_letter"]; assert "secret" not in kept and "him@" not in kept
    l = DS.decrypt(json.loads(kept), key); assert l["wa"]["url"].startswith("https://graph.facebook.com/") and l["mail"]["form"]["grant_type"].startswith("refresh")
    for why, word in (("refused", "GitHub"), ("silent", "3 hours")):
        body = l[why]["wa"]; assert body["to"] == "2" and body["type"] == "template" and word in json.dumps(body)
        m = message_from_bytes(base64.urlsafe_b64decode(l[why]["raw"])); assert m["To"] == "him@example.com" and word in m.get_payload(0).get_payload(decode=True).decode()
    monkeypatch.setenv("WA_TOKEN", "wa-secret-2"); CT.clock_check(); assert len(kv.puts) == 2          # a new key: a new letter

def test_a_letter_needs_only_one_road(monkeypatch, setting):
    monkeypatch.setenv("WA_RELAY_KEY", "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="); setting("OPERATOR_EMAIL", "him@example.com")
    for k in ("WA_TOKEN", "WA_PHONE_ID"): monkeypatch.delenv(k, raising=False)
    for k in ("G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH_MAIL"): monkeypatch.setenv(k, "x" * 9)
    kv = _KV(at=_ago(0.1), seen="runs"); monkeypatch.setattr(DS, "_kv", lambda: kv); CT.clock_check()
    l = DS.decrypt(json.loads(kv.v["wd_letter"])); assert not l.get("wa") and l["silent"]["raw"]

def test_the_letter_never_holds_a_key_that_opens_his_channel_or_his_sheet(monkeypatch, setting):
    """Help desk 4, 24 Dec 2026: the outside account could start jobs; with the main Google key in the letter, whoever gets into it would own the channel and the Sheet. The mail road has a key that sends mail and does nothing else."""
    relay = base64.b64encode(bytes(range(32))).decode(); setting("OPERATOR_EMAIL", "him@example.com"); wide = {"G_REFRESH": "main-1", "G_REFRESH_YT": "channel-2", "G_REFRESH_DRIVE": "drive-3"}
    for k, v in {"WA_RELAY_KEY": relay, "WA_PHONE_ID": "1", "WA_TOKEN": "wa-1", "OWNER_WA": "2", "G_CLIENT_ID": "cid", "G_CLIENT_KEY": "ck", **wide}.items(): monkeypatch.setenv(k, v)
    monkeypatch.delenv("G_REFRESH_MAIL", raising=False); kv = _KV(at=_ago(0.1), seen="runs"); monkeypatch.setattr(DS, "_kv", lambda: kv); CT.clock_check(); l = DS.decrypt(json.loads(kv.v["wd_letter"]))
    assert l["wa"] and not l.get("mail") and not any(v in json.dumps(l) for v in wide.values())
    monkeypatch.setenv("G_REFRESH_MAIL", "mail-4"); CT.clock_check(); l = DS.decrypt(json.loads(kv.v["wd_letter"]))      # the key is there now: a new letter
    assert "mail-4" in json.dumps(l["mail"]) and not any(v in json.dumps(l) for v in wide.values())
    for k in ("WA_TOKEN", "WA_PHONE_ID", "G_REFRESH_MAIL"): monkeypatch.delenv(k)
    kv = _KV(at=_ago(0.1), seen="runs"); core.set_setting("CLOCK_LETTER_SHA", ""); monkeypatch.setattr(DS, "_kv", lambda: kv); CT.clock_check(); assert kv.puts == []      # no road at all: no letter

def test_the_clock_is_read_at_every_tick_in_a_pause_too(monkeypatch, setting):
    n = []; monkeypatch.setattr(CT, "clock_check", lambda: n.append(1)); setting("PAUSED", "TRUE"); MG.tick(); assert len(n) == 1
    setting("PAUSED", "FALSE"); setting("EXPIRY_CHECK_DAY", core.now_utc().strftime("%Y-%m-%d")); MG.tick(); assert len(n) == 2

# ------------------------------------------------------------------ 12. a start GitHub never answered
def test_a_start_that_got_no_answer_is_told_at_the_second_and_closes_when_one_is_taken(monkeypatch):
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "o/r"); state = {"down": True}
    K.install(monkeypatch, lambda m, u, kw: K.cut() if state["down"] else K.Resp(204))
    assert BLD.dispatch("special.yml", {"kind": "short"}) is False and _stopped() == []                  # one dropped line is no fault
    for _ in range(4): assert BLD.dispatch("special.yml", {"kind": "short"}) is False
    card, = _stopped(); assert "Shorts" in card["text"] and "did not answer" in card["text"]
    state["down"] = False; assert BLD.dispatch("special.yml", {"kind": "short"}) is True and _stopped() == []
    state["down"] = True; BLD.dispatch("special.yml", {"kind": "short"}); assert _stopped() == []             # counted anew

# ------------------------------------------------------------------ 6. an order leaves only when its highest price still fits
from whatifs import governor as G, sellers as SL, samplekinds as SK, storypics as SP, filmjudge as FJ
RATE = lambda: core.S("USD_INR", float)
@pytest.fixture
def purse(monkeypatch):
    """The month with this much left (rupees); what is booked in the test goes off it."""
    def left(inr): was = core.month_spend(); monkeypatch.setattr(G, "remaining_inr", lambda: inr - (core.month_spend() - was)); monkeypatch.setattr(G, "production_room_inr", lambda: G.remaining_inr())
    return left

@pytest.mark.parametrize("day, share", [("2026-12-31T08:00:00Z", 0.5), ("2027-01-01T08:00:00Z", 0.95)])      # Google's prices step on 1 January 2027: the cheaper model's order doubles, Opus does not
def test_a_text_order_that_could_cross_the_month_does_not_leave_and_a_cheaper_model_that_fits_answers(brain, monkeypatch, purse, day, share):
    with time_machine.travel(day, tick=True): _cheaper_model_answers(monkeypatch, purse, share)


def _cheaper_model_answers(monkeypatch, purse, share):
    net = K.install(monkeypatch, lambda m, u, kw: GEM_OK); K.waits(monkeypatch); dear = M.claude_usd("opus", {"input_tokens": 0, "output_tokens": 12000}, "m-opus")[0] * RATE(); purse(dear * share)
    monkeypatch.setattr(G, "opus_allowed", lambda: True)
    assert M.ask("opus", "You are a test.", "Say ok.", want_json=True, max_tokens=12000, episode="EPM1") == {"ok": 1} and not net.count("anthropic") and net.count("google")
    net.calls.clear(); purse(0.02)
    with pytest.raises(RuntimeError, match="budget cap"): M.ask("opus", "You are a test.", "Say ok.", want_json=True, max_tokens=12000, episode="EPM1")
    assert net.calls == []

def test_a_picture_a_line_and_a_seller_ask_the_same_question(monkeypatch, setting, purse, tmp_path):
    K.real(monkeypatch, MD, EL, SL); monkeypatch.setattr(TG, "FAKE", False); monkeypatch.setattr(TG, "_pace", lambda: None); monkeypatch.setattr(TG, "tts_model", lambda: "fake-tts")
    for k in ("FAL_KEY", "GEMINI_KEY"): monkeypatch.setenv(k, "k-test")
    monkeypatch.setattr(G, "_left_ok", lambda p: True); net = K.install(monkeypatch, _fails(LOST[0])); K.waits(monkeypatch); purse(0.2); setting("TTS_CACHE_ON", "FALSE"); monkeypatch.setattr(EL, "door", lambda *a, **k: (True, ""))
    for go in (lambda: MD.still("a quiet harbour", str(tmp_path / "a.jpg"), "EPM2", seed="s"), lambda: EL.speak("You wake up in the sky and the whole town looks up at you. " * 5, "Darian", EL.TTS["v4"], 7, "EPM2", only=True),
               lambda: TG.synth([("A", " ".join(["slowly"] * 200), "")], {"A": "Kore"}, episode="EPM2"), lambda: SL.buy("clip_heygen_768_5s", "he turns", "EPM2", str(tmp_path / "c.mp4"), start=(b"x", "image/png"))):
        with pytest.raises(Exception): go()
    assert net.calls == [] and K.cost_rows() == []

def test_orders_that_are_out_at_the_same_time_are_counted_together(purse):
    purse(50)
    with G.holding(30):
        assert G.fits(19) and not G.fits(21)
        with pytest.raises(G.NoRoom), G.holding(21): pass
    assert G.fits(50) and not G.fits(50.1)

def test_a_films_own_ceiling_is_asked_too(monkeypatch, setting, purse):
    purse(9000); setting("STORY_FILM_MAX_INR", "450"); G.film_starts(); core.cost("image", "fal", 1, 440 / RATE(), "SHM3")
    try: assert G.fits(9) and not G.fits(11)
    finally: G.film_over()

# ------------------------------------------------------------------ 7. the looks at the finished film always have their room
def test_a_look_that_could_cross_the_trials_limit_does_not_leave(brain, monkeypatch, tmp_path, purse):
    monkeypatch.setattr(FJ, "FAKE", False); net = K.install(monkeypatch, lambda m, u, kw: GEM_OK); K.waits(monkeypatch); purse(9000); f = tmp_path / "film.mp4"; f.write_bytes(b"x" * 99)
    pin, pout, _pro = M._gem_prices("gem_pro", "m-gem_pro"); one = (M._gem_in_most(FJ.SYSTEM, FJ.QUESTION, images=[("video/mp4", "")]) * pin + (FJ.ANSWER_TOK + FJ.THINK_TOK) * pout) / 1e6 * RATE(); assert FJ._look_inr() < one <= FJ.dearest_inr()
    monkeypatch.setattr(G, "trial_most", lambda: 600.0); G._TRIAL.update({"from": core.month_spend() - 600 + one - 1, "after": 0.0}); assert G.trial_left_inr() > 0
    assert FJ.look(str(f), episode="SHM4") is None and net.calls == [] and FJ._VOID["why"] == "cap"
    G._TRIAL["from"] += 2; FJ.look(str(f), episode="SHM4"); assert len(net.calls) == 1

def test_the_makers_leave_room_for_the_dearest_look(monkeypatch, setting):
    from whatifs import costguard as CG
    mean = sum(float(x["inr"]) for x in CG.lines("short", fmt="D") if x["key"] in G.TRIAL_AFTER); setting("STORY_FILM_MAX_INR", "450"); G.film_starts()
    try: assert FJ.dearest_inr() > FJ._look_inr() and G._TRIAL["after"] == pytest.approx(mean + FJ.dearest_inr() - FJ._look_inr(), abs=0.01)
    finally: G.film_over()

# ------------------------------------------------------------------ 9. a film's allowance is held at the highest price; a lost answer is not ordered again
def _maker(monkeypatch, tmp_path, most, real, lost=()):
    bought = []
    def call(kind, text, **k):
        bought.append(text); return {"state": "unsettled", "why": "no answer", "usd": 0} if text in lost else {"state": "paid", "data": b"x", "usd": real}
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SK, "call", call); monkeypatch.setattr(SL, "door", lambda kind: (True, "")); m = SP.StandIn("SHM5", str(tmp_path)); st = {"id": "x"}
    monkeypatch.setattr(SP.ST, "pictures", lambda s: list(range(1, 9))); monkeypatch.setattr(SP.ST, "filmed", lambda s: []); SP._FILM.clear(); SP._counted([m], st, "SHM5"); SP._count("SHM5").update(asked=True, most=most); return m, bought

def test_a_films_pictures_never_cost_more_than_its_allowance(monkeypatch, tmp_path):
    dear = SL.usd("pic_google"); most = 13 * 0.0503 * RATE(); m, bought = _maker(monkeypatch, tmp_path, most, dear)
    for _ in range(4): m.pictures(SP._count("SHM5")["st"], [(k, f"shot {k}") for k in range(1, 9)], {})
    booked = sum(float(r["inr"]) for r in K.cost_rows()); assert 8 <= len(bought) and booked <= most + 0.05

def test_what_a_picture_really_cost_goes_off_the_allowance(monkeypatch, tmp_path):
    m, bought = _maker(monkeypatch, tmp_path, 10 * 0.0503 * RATE(), 0.0336)
    for _ in range(4): m.pictures(SP._count("SHM5")["st"], [(k, f"shot {k}") for k in range(1, 9)], {})
    assert len(bought) >= 13 and SP._count("SHM5")["spent"] == pytest.approx(len(bought) * 0.0336 * RATE(), abs=0.2)

def test_a_picture_whose_answer_was_lost_is_not_ordered_again_for_this_film(monkeypatch, tmp_path):
    m, bought = _maker(monkeypatch, tmp_path, 9000, 0.0336, lost={"shot 3"})
    for _ in range(3): got = m.pictures(SP._count("SHM5")["st"], [(k, f"shot {k}") for k in (3, 4)], {}); assert set(got) == {4}
    assert bought.count("shot 3") == 1 and bought.count("shot 4") == 3

# ------------------------------------------------------------------ 10. a paid order is in the books before anything else happens
def test_a_paid_order_is_written_at_once_and_small_change_waits_until_it_is_a_rupee(monkeypatch):
    monkeypatch.setattr(core, "_last_cost_flush", [__import__("time").time() + 999]); have = lambda: len(core.store().rows("Cost_Log")); n = have()
    core.cost("image", "fal", 1, 3 / RATE(), "EPM6"); assert have() == n + 1
    for _ in range(3): core.cost("gemini_flash", "google", 1, 0.3 / RATE(), "EPM6")
    assert have() == n + 1; core.cost("gemini_flash", "google", 1, 0.3 / RATE(), "EPM6"); assert have() == n + 5


# ------------------------------------------------------------------ beside the faults: the end date of the channel's own key
def test_the_end_of_the_channels_own_key_is_written_and_warned_like_the_main_ones(monkeypatch, setting):
    """preflight read an end date from the main key only: the key that opens the new channel could die after seven days with nobody told before."""
    from whatifs import preflight as PF
    setting("DRIFT_ON", "TRUE"); monkeypatch.setenv("G_REFRESH_YT", "x"); end = {"main": None, "yt": time.time() + 6 * 86400}
    monkeypatch.setattr(core, "google_access", lambda kind="main": core._gtok[kind].update({"v": "A", "exp": time.time() + 3000, **({"rt_exp": end[kind]} if end[kind] else {})}) or "A")
    for k in ("main", "yt"): monkeypatch.setitem(core._gtok, k, {"v": "", "exp": 0, "scope": ""})
    PF._google_signin(lambda *a: None); cal = {r["item"]: r for r in core.store().rows("Expiry_Calendar")}; day = dt.datetime.fromtimestamp(end["yt"], dt.timezone.utc).strftime("%Y-%m-%d")
    assert cal[PF.YT_ITEM]["expires"] == day and "testing" in cal[PF.YT_ITEM]["reminded"].split(",") and "G_REFRESH_YT" in PF.YT_ITEM
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "google_testing"]; assert len(cards) == 1 and "YouTube" in cards[0]["text"]
    end["yt"] = None; core._gtok["yt"].pop("rt_exp"); PF._google_signin(lambda *a: None); row = next(r for r in core.store().rows("Expiry_Calendar") if r["item"] == PF.YT_ITEM); assert "noend" in row["reminded"].split(",")      # a new key without an end
