"""TOOLS 3 (22 Dec 2026): what happens when a tool of the Shorts is gone, busy, broken, empty or dearer: a second road where one exists, else the Short waits
with nothing (more) paid and he gets ONE card with the one thing to do. Fake mode, no key, no network: every answer is planted."""
import datetime as dt, json, os
import pytest
from whatifs import core, eleven as EL, governor as G, looks as LK, makers as MK, notify as NT, samplekinds as SK, sellers as SL, shorts2 as SH, silence as SIL, steward as STW, toolwatch as TW
from tests.test_s1d_clips import _d_run
from tests.test_forever_makers import R, _png, _rows, sellers, HEY, TURBO, SCHNELL
T0 = dt.datetime(2027, 2, 3, 6, 0, tzinfo=dt.timezone.utc)
EMPTY = '{"detail": "User is locked. Reason: Exhausted balance. Top up your balance at fal.ai/dashboard/billing."}'      # fal's own words (JOB 19)

def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind]
def _never(*a, **k): raise AssertionError("nothing of the Short may be started")
def _row(ep): return next((r for r in core.store().rows("Specials") if r.get("id") == ep), None)
@pytest.fixture(autouse=True)
def _bench(setting, monkeypatch):
    """A running pipeline: a topic on the bench, form D the Short that is made, fal's key set (its value is never sent: every answer is planted)."""
    core.store().append("Premise_Bench", [{"bench_id": "B1", "added": core.iso(), "premise": "the Moon left tonight", "status": "READY", "src": "owner"}])
    setting("SHORT_SHARE_D", "100"); monkeypatch.setenv("FAL_KEY", "k")

def _start(monkeypatch, tmp_path, setting, ep="SHT3A", now=T0, stop=True):
    """The start of a form-D Short; with stop, a paid step would fail the test."""
    _d_run(monkeypatch, tmp_path, setting)
    if stop:
        for fn in ("write", "voice", "make"): monkeypatch.setattr(SH, fn, _never)
    return SH.run(force=True, publish=False, now=now, episode_id=ep)


# ------------------------------------------------------------------ fal: money at zero, a dead key
def _http(code, body): return type("H", (), {"post": staticmethod(lambda *a, **k: R(code, body))})

@pytest.mark.parametrize("code,body,word", [(403, EMPTY, "balance is too low"), (402, "", "balance is too low"), (401, '{"detail": "Invalid API key"}', "takes the key"), (403, '{"detail": "forbidden"}', "takes the key"), (422, '{"detail": "x"}', "(422)")])
def test_fals_refusal_says_whether_it_is_the_money_or_the_key(monkeypatch, code, body, word):
    monkeypatch.setenv("FAL_KEY", "k"); r = SK.call("pic_plain", "a road", http=_http(code, body)); assert r["state"] == "failed" and word in r["why"] and f"({code})" in r["why"], r

def test_an_empty_fal_account_is_one_card_and_the_next_short_is_not_started(monkeypatch, tmp_path, setting):
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True); monkeypatch.setenv("FAL_KEY", "k"); real = SK.call
    monkeypatch.setattr(SK, "call", lambda *a, **k: real(*a, **dict(k, http=_http(403, EMPTY))))
    for i in range(2):
        with pytest.raises(RuntimeError, match="nothing billed"): SL.buy("pic_plain", "a road", "SHT3A", str(tmp_path / f"f{i}.png"))
    c, = _cards("recharge"); assert "fal.ai/dashboard/billing" in c["text"] and _rows("SHT3A") == [] and core.S("FAL_STOP_AT")
    r = _start(monkeypatch, tmp_path, setting, "SHT3B", core.now_utc()); assert r["skipped"] == "fal_money" and _row("SHT3B") is None, r      # no script, no voice, no row
    SIL.note_stop(r, core.now_utc()); why, do = SIL.reason(core.now_utc()); assert "fal" in why and "top it up" in do.lower()

def test_after_the_hold_a_free_look_decides_and_nothing_waits_for_his_tap(monkeypatch, setting):
    now = core.now_utc(); setting("FAL_STOP_AT", core.iso(now - dt.timedelta(minutes=61))); setting("FAL_FUNDED_USD", "10")
    monkeypatch.setattr(STW, "FAKE", False); left = {"v": ("money", 0.1)}; monkeypatch.setattr(TW, "fal_left", lambda ask=None: left["v"]); monkeypatch.setattr(SL, "paid", _never)
    assert STW.fal_ready(now)[0] is False and core.S("FAL_STOP_AT"), "still empty: it waits on"
    left["v"] = ("dead", 0); ok, why = STW.fal_ready(now); assert ok is False and "key" in why
    left["v"] = ("unread", 0); assert STW.fal_ready(now)[0] is False
    left["v"] = ("money", 25.0); assert STW.fal_ready(now) == (True, "") and not core.S("FAL_STOP_AT")

def test_a_key_that_hides_the_balance_asks_with_one_picture_of_the_cheapest_maker(monkeypatch, setting):
    now = core.now_utc(); setting("FAL_STOP_AT", core.iso(now - dt.timedelta(minutes=61))); monkeypatch.setattr(STW, "FAKE", False); monkeypatch.setattr(TW, "fal_left", lambda ask=None: ("hidden", 0)); asked = []
    def refuse(kind, *a, **k): asked.append(kind); setting("FAL_STOP_AT", core.iso(now)); raise RuntimeError("fal refused the job (403): its balance is too low - nothing billed")
    monkeypatch.setattr(SL, "paid", refuse); assert STW.fal_ready(now)[0] is False and asked == ["pic_plain"]
    assert STW.fal_ready(now)[0] is False and asked == ["pic_plain"], "inside the hold nobody is asked"
    setting("FAL_STOP_AT", core.iso(now - dt.timedelta(minutes=61))); monkeypatch.setattr(SL, "paid", lambda kind, *a, **k: asked.append(kind)); assert STW.fal_ready(now) == (True, "") and not core.S("FAL_STOP_AT")
    assert SK.KINDS["pic_plain"]["bound"] * core.S("USD_INR", float) < 1, "under a rupee"

def test_our_own_count_at_zero_stops_a_short_before_its_script_and_says_how_to_go_on(monkeypatch, tmp_path, setting):
    setting("AUTO_RELOAD_ON", "FALSE"); setting("FAL_FUNDED_USD", "5"); core.cost("image", "fal", 1, 5.0, "SHOLD"); core.flush_costs(); assert G._left_ok("fal") is False
    r = _start(monkeypatch, tmp_path, setting, "SHT3C"); assert r["skipped"] == "fal_money" and "our count" in r["why"] and _row("SHT3C") is None, r
    why, do = SIL.reason(core.now_utc()); assert "our count" in why and "I have recharged" in do

def test_a_paid_answer_ends_the_stop_and_closes_the_card(sellers, tmp_path, setting):
    STW.tell_account("fal", "Exhausted balance"); assert core.S("FAL_STOP_AT") and _cards("recharge")[0]["status"] in ("OPEN", "QUEUED")
    SL.buy("pic_plain", "a road", "SHT3D", str(tmp_path / "f0.png")); assert not core.S("FAL_STOP_AT") and _cards("recharge")[0]["status"] not in ("OPEN", "QUEUED")

def test_no_stop_on_record_asks_nobody(monkeypatch):
    monkeypatch.setattr(STW, "FAKE", False); monkeypatch.setattr(TW, "fal_left", _never); assert STW.fal_ready(core.now_utc()) == (True, "")


# ------------------------------------------------------------------ the voice: the model or George gone
@pytest.mark.parametrize("state,note", [("gone", "fal, its seller, no longer offers it (x)"), ("left", "George is no longer among the voices of x"), ("newer", "x is gone; y is listed")])
def test_a_lost_voice_stops_the_short_before_its_script_with_one_card(monkeypatch, tmp_path, setting, state, note):
    monkeypatch.setattr(TW, "george", lambda ask=None: (state, note)); monkeypatch.setattr(TW, "looks_live", lambda: True)
    for i in range(2): r = _start(monkeypatch, tmp_path, setting, f"SHT3E{i}"); assert r["skipped"] == "voice_gone" and _row(f"SHT3E{i}") is None, r
    c, = _cards("voice_gone"); assert "Open Claude, paste this message" in c["text"] and "never" in c["default_action"], c["text"]
    SIL.note_stop(r); assert "voice" in SIL.reason()[0] and "Open Claude" in SIL.reason()[1]

@pytest.mark.parametrize("state", ["there", "leaving", "unread"])
def test_a_voice_that_is_there_or_could_not_be_looked_up_stops_nothing(monkeypatch, state):
    monkeypatch.setattr(TW, "george", lambda ask=None: (state, "x")); monkeypatch.setattr(TW, "looks_live", lambda: True); assert TW.voice_lost() == "" and _cards("voice_gone") == []

def test_the_words_of_elevenlabs_itself_never_bring_another_voice(monkeypatch, setting):
    """There is no ElevenLabs account of ours: characters used up or a plan ended is fal's trouble and reaches us as a refusal - the Short waits, nobody else speaks."""
    monkeypatch.setattr(EL, "FAKE", False) if hasattr(EL, "FAKE") else None; asked = []
    def no(mid, args): asked.append(args["voice"]); raise RuntimeError('fal submit 422: {"detail": "quota_exceeded: this voice request exceeds your quota"}')
    monkeypatch.setattr(EL, "_call", no); monkeypatch.setattr(EL, "door", lambda *a, **k: (True, "ok"))
    with pytest.raises(EL.ElevenFailed, match="quota"): EL.speak("One line.", "George", EL.TTS["v4"], 1, "SHT3F|short", only=True)
    assert asked == ["George"] + [EL.LASTING[v][0] for v in EL.SHORT_PICKS]      # the join of 23 Dec 2026: a refusal asks the next of his three (free), the same refusal for each says it is not the voice - and nobody spoke
    assert core.store().rows("Cost_Log") == []


# ------------------------------------------------------------------ 429 for an hour, no connection
def _seller(monkeypatch, answers):
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); slept = []; monkeypatch.setattr(SL, "_sleep", slept.append)
    def call(kind, *a, **k):
        why = answers.pop(0) if answers else ""
        return {"state": "failed", "usd": 0.0, "data": None, "extra": None, "model": "m", "why": why} if why else {"state": "paid", "usd": 0.01, "data": _png(), "extra": None, "model": "m", "why": ""}
    monkeypatch.setattr(SK, "call", call); return slept

def test_a_busy_seller_is_asked_again_and_the_picture_is_paid_once(monkeypatch, tmp_path):
    slept = _seller(monkeypatch, ["fal refused the job (429)", "fal: no connection"]); SL.buy("pic_plain", "a road", "SHT3G", str(tmp_path / "f0.png"))
    assert slept == list(SL.BUSY_WAITS[:2]) and len(_rows("SHT3G")) == 1

def test_a_seller_busy_for_an_hour_raises_busy_and_books_nothing(monkeypatch, tmp_path):
    slept = _seller(monkeypatch, ["fal refused the job (429)"] * 99)
    with pytest.raises(SL.Busy, match="429"): SL.buy("pic_plain", "a road", "SHT3H", str(tmp_path / "f0.png"))
    assert len(slept) == len(SL.BUSY_WAITS) and sum(slept) <= 600 and _rows("SHT3H") == []

@pytest.mark.parametrize("why", ["fal refused the job (422)", "fal refused the job (403): its balance is too low", "fal refused the job (404): " + SK.GONE, "Google refused the request (429): its monthly spending cap is reached"])
def test_no_other_refusal_is_asked_again(monkeypatch, tmp_path, why):
    slept = _seller(monkeypatch, [why] * 9)
    with pytest.raises(RuntimeError) as e: SL.buy("pic_plain", "a road", "SHT3I", str(tmp_path / "f0.png"))
    assert slept == [] and not isinstance(e.value, SL.Busy)

def test_a_short_whose_seller_stays_busy_keeps_its_script_and_waits(monkeypatch, tmp_path, setting):
    """Before: FAILED - the script paid again for the next one, and three in a row stopped the Shorts for three days."""
    def busy(*a, **k): raise SL.Busy("pic_plain: fal refused the job (429)")
    monkeypatch.setattr(SH, "make", busy); r = _start(monkeypatch, tmp_path, setting, "SHT3J", core.now_utc(), stop=False)
    row = _row("SHT3J"); assert r["skipped"] == "busy" and row["status"].startswith(SH.VOICE_WAITING) and json.loads(row["draft"])["sc"] and "voice" not in row["status"].split("(")[1], (r, row["status"])
    why, _do = SIL.reason(core.now_utc()); assert "busy" in why
    wrote = []; monkeypatch.setattr(SH, "write", lambda *a, **k: wrote.append(1)); later = core.now_utc() + dt.timedelta(hours=2); assert SH.voice_waiting(later)["id"] == "SHT3J"
    r = SH.run(force=True, publish=False, now=later); assert r["skipped"] == "busy" and wrote == [] and int(float(_row("SHT3J")["voice_tries"])) == 2, "the kept script is used, nothing is written twice"

def test_a_busy_seller_after_the_last_try_says_so(monkeypatch, tmp_path, setting):
    def busy(*a, **k): raise SL.Busy("pic_plain: fal refused the job (429)")
    monkeypatch.setattr(SH, "make", busy); _start(monkeypatch, tmp_path, setting, "SHT3K", core.now_utc(), stop=False); st = core.store(); t = core.now_utc()
    st.update("Specials", "id", "SHT3K", {"voice_tries": len(SH.VOICE_WAIT_H)}); r = SH.run(force=True, publish=False, now=t + dt.timedelta(days=2))
    assert _row("SHT3K")["status"].startswith("FAILED") and "429" in _row("SHT3K")["status"] and _cards("voice_month") == [], r


# ------------------------------------------------------------------ a reply of another shape
def test_a_maker_whose_answers_changed_gives_way_after_two(monkeypatch, tmp_path, setting):
    """Each such answer may be billed (booked at the bound), so it is never bought twice for one shot; two in a row and the next maker takes the work."""
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, "")); sent = []; bad = {SCHNELL: "the answer holds no file that could be fetched"}
    def call(kind, *a, **k):
        m = SK.KINDS[kind]["model"]; sent.append(kind); why = bad.get(m)
        return {"state": "unsettled" if why else "paid", "usd": SK.KINDS[kind]["bound"], "data": None if why else _png(), "extra": None, "model": m, "why": why or ""}
    monkeypatch.setattr(SK, "call", call)
    def one(ep): return MK.buy("plain", LK.plain_kind(), "a road", ep, str(tmp_path / f"{ep}.png"))
    setting("SHORT_PLAIN_BY_MONTH", ""); setting("SHORT_PLAIN_KIND", "pic_plain"); setting("SHORT_CLIP_KIND", "clip_heygen_768_5s"); k0 = LK.plain_kind(); assert SK.KINDS[k0]["model"] == SCHNELL
    with pytest.raises(SL.Unsettled): one("SHT3L")
    assert not MK.is_gone(k0)
    with pytest.raises(SL.Unsettled): one("SHT3M")
    assert MK.is_gone(k0) and LK.plain_kind() != k0; one("SHT3N"); assert sent == [k0, k0, LK.plain_kind()]
    t, = [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith("maker|")]; assert "answers" in t["text"] and "Nothing for you to do" in t["text"], t["text"]

def test_a_good_answer_between_two_bad_ones_counts_again_from_one(monkeypatch, tmp_path, setting):
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True); k0 = "pic_plain"; word = {"w": "fal result unreadable"}
    monkeypatch.setattr(SK, "call", lambda kind, *a, **k: {"state": "unsettled" if word["w"] else "paid", "usd": 0.003, "data": None if word["w"] else _png(), "extra": None, "model": "m", "why": word["w"]})
    def one(w):
        word["w"] = w
        try: MK.buy("plain", k0, "a road", "SHT3O", str(tmp_path / "x.png"))
        except SL.Unsettled: pass
    for w in ("fal result unreadable", "", "fal result unreadable", "fal: no finished result in 600 s", "fal submit answered 502: it may be queued and billed"): one(w)
    assert not MK.is_gone(k0), "a slow or a broken moment is no changed shape"


# ------------------------------------------------------------------ a doubled price
def test_a_doubled_price_of_the_voice_is_counted_from_that_day_and_told(monkeypatch, setting):
    from whatifs import scout as SC
    v = EL.model_id(LK.VOICE_KINDS[LK.voice_pick()[0]][1]); price = {"x": 0.05}
    monkeypatch.setattr(SC, "fal_prices", lambda ids: {v: {"unit_price": price["x"], "unit": "1000 characters", "currency": "USD"}} if v in ids else {})
    was = EL.usd_1k(v); MK.prices(T0); price["x"] = 0.1; assert MK.prices(T0 + dt.timedelta(days=7)) == [v] and abs(EL.usd_1k(v) - 2 * was) < 1e-6
    c, = _cards("scout_price"); assert "the voice" in c["text"] and "100% more" in c["text"]


# ------------------------------------------------------------------ no machine is started for a Short that cannot be made
def test_the_tick_starts_no_machine_while_fal_or_the_voice_is_out(monkeypatch, setting):
    from whatifs import builds as BLD, manage as MG, publicdoor as DOOR, machine_time as MT
    for k, v in (("PAUSED", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("DIGEST_DAILY_SENT", "2099-01-01")): setting(k, v)
    sent = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, *a, **k: sent.append((wf, (inputs or {}).get("kind"))) or True); monkeypatch.setattr(SH, "due", lambda *a, **k: True)
    monkeypatch.setattr(DOOR, "may_start", lambda kind, now=None, form=None: (kind == "short", "")); monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready")); monkeypatch.setattr(MT, "room", lambda *a, **k: (True, ""))
    out = {"w": ("voice_gone", "the voice of your Shorts: x")}; monkeypatch.setattr(TW, "short_waits", lambda now=None: out["w"])
    MG.tick(); assert ("special.yml", "short") not in sent and core.S("SILENCE_STOP").split("|")[1] == "voice_gone" and "voice" in SIL.reason()[0]
    out["w"] = ("", ""); MG.tick(); assert ("special.yml", "short") in sent

def test_short_waits_asks_the_money_first_then_the_voice(monkeypatch):
    monkeypatch.setattr(STW, "fal_ready", lambda now=None: (False, "empty")); monkeypatch.setattr(TW, "voice_lost", lambda tested=None: "gone"); assert TW.short_waits() == ("fal_money", "empty")
    monkeypatch.setattr(STW, "fal_ready", lambda now=None: (True, "")); assert TW.short_waits() == ("voice_gone", "gone")
    monkeypatch.setattr(TW, "voice_lost", lambda tested=None: ""); assert TW.short_waits() == ("", "")
