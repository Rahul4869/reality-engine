"""REVIEW1 LIST B (NOTES/LIVE_AUDIT/REVIEW1_MEND_BRIEF.md, 11 Dec 2026): the checks, the release, the money. Each test fails on ec6203f for the case
the review found and passes after its mend. No real call: every request to a service is captured."""
import json, socket
import pytest
from whatifs import core
from tests.test_mend_11dec import _ans, _PREM, _TITLE
from tests.test_v12_money import market  # noqa: F401 - the shipped money cells (a fixture)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """No test here reaches any service: a connection out of this process is refused (a model list asked in real mode included)."""
    def refuse(*a, **k): raise ConnectionRefusedError("no network in tests/test_review1_b.py")
    monkeypatch.setattr(socket.socket, "connect", refuse); monkeypatch.setattr(socket, "create_connection", refuse)


class _R:
    """A stand-in reply of `requests`: a status and a JSON body."""
    def __init__(self, code, j=None, text=""): self.status_code, self._j, self.text, self.headers = code, j, text, {}
    def json(self): return self._j


def _thinking_service(sent, thinks=4000, answers=700):
    """Google's service as its page tells it (the thinking guide, read 11 Dec 2026: the output limit "sets the maximum number of tokens a response
    can generate, including thought tokens"): the model thinks `thinks` tokens, then writes the answer of `answers` tokens; a reply that does not
    fit the request's maxOutputTokens is cut (finishReason MAX_TOKENS) and still billed for what was made."""
    def post(url, headers=None, json=None, timeout=None, **k):
        sent.append(json); room = int(json["generationConfig"]["maxOutputTokens"])
        cut = thinks + answers > room
        body = {"modelVersion": "fake-pro-3", "candidates": [{"content": {"parts": [] if cut else [{"text": _json.dumps(_ans())}]},
                                                              "finishReason": "MAX_TOKENS" if cut else "STOP"}],
                "usageMetadata": {"promptTokenCount": 900, "thoughtsTokenCount": min(thinks, room), "candidatesTokenCount": 0 if cut else answers}}
        return _R(200, body)
    return post

_json = json


# ------------------------------------------------------------------ B1 (area 2 no. 1): the stranger's call on the real service
def test_b1_the_strangers_call_has_room_to_think_and_still_answer_and_inr_prices_that_room(monkeypatch, tmp_path):
    """Review 1 area 2 no. 1: each stranger call allowed 2,500 output tokens (1,800 of thinking room + 700 for the answer) and Gemini's thinking
    shares that limit; a Pro model that thinks 4,000 tokens on one look (half the room the house's other video judge, org/floor.py, gives a look)
    was cut, paid, and read as COULD NOT LOOK. MENDED: the request carries the house's thinking room for a look and room for the whole answer;
    inr() prices exactly that room, so the money door counts the most the call can be billed."""
    from whatifs import stranger as STRG, models as M, governor as G
    from whatifs.org import floor as FL
    monkeypatch.setattr(STRG, "FAKE", False); monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False); monkeypatch.setattr(M, "model", lambda role: "fake-pro-3")
    sent = []; monkeypatch.setattr(M.requests, "post", _thinking_service(sent))
    wav = tmp_path / "voice.wav"; wav.write_bytes(b"RIFF" + b"\0" * 64)
    r = STRG.hear(str(wav), _PREM, _TITLE, "SH209912119101")
    assert len(sent) == 1 and r["status"] == "pass", (r, [s["generationConfig"] for s in sent])
    room = sent[0]["generationConfig"]["maxOutputTokens"]
    assert STRG.THINK >= FL.THINK and room == STRG.OUT_TOK == STRG.THINK + STRG.ANSWER and STRG.ANSWER >= 1000, (room, STRG.THINK)
    u = core.S("USD_INR", float); pin, pout = core.S("PRICE_GEM_PRO_IN", float), core.S("PRICE_GEM_PRO_OUT", float)
    plan = STRG.ANSWER + core.S("STRANGER_PLAN_THINK_TOK", int)                                          # REVIEW1 B1a: the plan prices the answer room and the PLANNED thinking (was: the whole room)
    from whatifs import direction as DIR      # V1 (29 Dec 2026): a finished film's look carries the direction, counted in its price
    assert plan < room and STRG.inr(30) == round(((30 * 100 + STRG.IN_TOK + DIR.tokens()) * pin + plan * pout) / 1e6 * u, 2)


# ------------------------------------------------------------------ B1a (the desk's ruling on B1): the call keeps its room, the plan prices a planned look
def test_b1a_the_plan_prices_a_planned_look_while_the_call_keeps_its_whole_room_and_the_hero_clip_still_fits(monkeypatch, setting, tmp_path, market):      # noqa: F811 - JOIN4: the fixture as an argument - the proof's serial runner (shim/minitest.py) gives no pytest.mark.usefixtures (tests/test_v12_floor.py)
    """The desk's ruling B1a: B1 priced each stranger look at its 9,000-token ceiling, so the month's line for a second of hero clip fell (on the
    joined head below the cheapest ranked hero clip: the rehearsal's clip pick did not fit). MENDED: the call still carries its whole room (a look is
    never cut); inr() - the plan lines, the estimates and the door - prices the answer room plus STRANGER_PLAN_THINK_TOK (1,500): the 2,500 output
    tokens priced before B1, so the month's numbers are the pre-B1 ones; the cell is read (a larger planned look costs more and leaves less)."""
    from whatifs import stranger as STRG, models as M, governor as G, clips as CL
    monkeypatch.setattr(STRG, "FAKE", False); monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False); monkeypatch.setattr(M, "model", lambda role: "fake-pro-3")
    sent = []; monkeypatch.setattr(M.requests, "post", _thinking_service(sent))
    wav = tmp_path / "voice.wav"; wav.write_bytes(b"RIFF" + b"\0" * 64)
    assert STRG.hear(str(wav), _PREM, _TITLE, "SH209912119111")["status"] == "pass" and sent[0]["generationConfig"]["maxOutputTokens"] == STRG.THINK + STRG.ANSWER == 9000
    monkeypatch.setattr(M, "FAKE", True); monkeypatch.setattr(STRG, "FAKE", True)
    setting("SHORTS_PER_MONTH", "12"); line = G.line_usd_s(); pk = CL.choice()                                   # his order: 12 Shorts a month
    assert 0.054 < line < 0.057 and pk and pk["fits"] and CL.usd_s(pk["row"]) <= line, (line, pk and pk["why"])     # the pre-B1 line (0.045704 measured); the cheapest ranked hero clip fits; the tools join part B (h6): at the seed 6370 (the standing need) measured 0.067986. MOVED BY JOB 34 Z6 (E4: a dollar is Rs 117): the same seed buys fewer dollars - measured 0.055294 (the window was 0.067 to 0.069 at Rs 99); the hero clip (USD 0.035) still fits
    assert (STRG.inr(30), STRG.inr(90)) == (4.45, 5.86), (STRG.inr(30), STRG.inr(90))                           # V1 (29 Dec 2026): 3 paise more, the direction's tokens; the pre-B1 prices of a look, at Rs 117 a dollar (JOB 34 Z6: they were 3.74 and 4.93 at Rs 99 - the same dollars)
    u, pin, pout = core.S("USD_INR", float), core.S("PRICE_GEM_PRO_IN", float), core.S("PRICE_GEM_PRO_OUT", float)
    from whatifs import direction as DIR      # V1 (29 Dec 2026): counted in the price of a finished film's look
    pre = lambda s, tok_s, more=DIR.tokens(): round(((s * tok_s + STRG.IN_TOK + more) * pin + 2500 * pout) / 1e6 * u, 2)                  # the figure priced before B1 (2,500 output tokens)
    assert core.S("STRANGER_PLAN_THINK_TOK", int) == 1500 and STRG.inr(30) == pre(30, 100) and STRG.inr(55, picture=False) == pre(55, 32, 0)
    setting("STRANGER_PLAN_THINK_TOK", "4000")
    assert STRG.inr(30) > pre(30, 100) and G.line_usd_s() < line, (STRG.inr(30), G.line_usd_s())                  # the cell is read: a larger planned look costs more and leaves less a second


# ------------------------------------------------------------------ B2 (area 2 no. 2 + area 3 no. 3, by the desk's RULING)
def _quiet(monkeypatch):
    from whatifs import publish as PUB, notify as NT
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    sent = []; monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: sent.append(("private", v)) or True)
    monkeypatch.setattr(PUB, "yt_schedule", lambda v, s: sent.append(("schedule", v)) or True)
    return sent

def test_b2_i_a_long_video_the_stranger_did_not_pass_is_dropped_on_his_silence_and_frees_its_place(monkeypatch, setting):
    """Review 1 area 2 no. 2: the card of a long video the stranger did not pass got a 72 h expiry with the default "stays private"; after it the film
    stayed AWAITING_APPROVAL for ever, kept its place among the month's 4, and no road approved it. RULING: on his silence after its window the film is
    DROPPED (the file kept, its place freed) and the card says so; a late tap posts nothing. An older card (its own word "stays private") keeps its old
    behaviour."""
    import datetime as dt, inspect
    from whatifs import contract as CON, notify as NT, stranger as STRG, governor as G, episode as EP
    assert '"default": CON.STRANGER_DROP, "expires_h": S("CREATIVE_REVIEW_WAIT_H", float)} if _sg' in inspect.getsource(EP._finish)      # the card _finish serves for a miss or a could-not-look
    miss = STRG.long_card({"stranger": {"status": "fail", "line": 'A stranger who saw only the opening: "x" - never understood, would keep watching 3/10. It missed: it never understood the topic.'}})
    blind = STRG.long_card({"stranger": {"status": "unread", "why": "the stranger's answer could not be read"}})
    for c in (miss, blind):
        assert "If you do nothing: it is not posted, and the next long video takes its place this month." in c and "Approve posts it" in c, c
    for n, on in enumerate(("TRUE", "FALSE")):
        setting("TWO_SCREENS_ON", on); sent = _quiet(monkeypatch); st = core.store()
        now = core.now_utc(); t = now + dt.timedelta(hours=2); slot = t.strftime("%Y-%m-%dT%H:%M:%SZ"); ep = f"EP20991211B2{n}"
        st.append("Episodes", [{"episode_id": ep, "status": "UPLOADED", "yt_id": f"vB2{n}", "slot_et": slot, "title": f"Film {n}"}])
        n0 = G.long_videos_this_month(now=t)
        CON.await_approval(ep, f"vB2{n}", slot, miss + "Self-review: hook 8.", default=CON.STRANGER_DROP, expires_h=72)
        row = [r for r in st.rows("Owner_Actions") if r.get("kind") == "creative_review" and r.get("episode_id") == ep][-1]
        assert row["default_action"] == CON.STRANGER_DROP and "If you do nothing: it is not posted, and the next long video takes its place this month." in row["text"], row
        assert G.long_videos_this_month(now=t) == n0 - 1                                                # T23 (job 26, ruling DF): an approval left open is not counted as made toward the month's 4
        NT.expire_defaults(now=now + dt.timedelta(hours=73))
        e = next(r for r in st.rows("Episodes") if r["episode_id"] == ep); row = next(r for r in st.rows("Owner_Actions") if r["id"] == row["id"])
        assert e["status"] == "DROPPED" and G.long_videos_this_month(now=t) == n0 - 1, (on, e)              # dropped: its place in the month is freed
        assert row["status"] == "DEFAULTED" and row["answer"] == "it was not posted; the next long video takes its place this month", row
        ans = NT.answer(row["id"], f"APPROVE {ep}")                                                       # a late tap
        assert not str(ans).startswith("approved") and next(r for r in st.rows("Episodes") if r["episode_id"] == ep)["status"] == "DROPPED", ans
        assert ("schedule", f"vB2{n}") not in sent, sent                                                  # nothing was sent to YouTube's schedule
    ep = "EP20991211B2OLD"; core.store().append("Episodes", [{"episode_id": ep, "status": "UPLOADED", "yt_id": "vOLD", "slot_et": slot, "title": "Old"}])
    CON.await_approval(ep, "vOLD", slot, "s", default="stays private: the stranger's eye did not pass it", expires_h=72)      # a card sent before this change
    NT.expire_defaults(now=now + dt.timedelta(hours=73))
    assert next(r for r in core.store().rows("Episodes") if r["episode_id"] == ep)["status"] == "AWAITING_APPROVAL"        # the old word keeps its old behaviour


def _looks(monkeypatch, replies):
    """The stranger's eye on the real call path (no real call): `replies` answered in turn (an Exception is raised), the last one repeated."""
    from whatifs import stranger as STRG, models as M, governor as G
    monkeypatch.setattr(STRG, "FAKE", False); monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setattr(STRG, "small_copy", lambda path, out, seconds=None: (open(out, "wb").write(b"\0" * 64), out)[1])
    slept, calls = [], []
    class _Clock:                                              # JOIN5 (PR 15, Linux): STRG.time IS the time module - patched there, the list caught subprocess's own wait-loop sleeps;
        sleep = staticmethod(slept.append)                     # a stand-in for the stranger's own `time` records ONLY the stranger's waits, everything else passes through
        def __getattr__(self, k): return getattr(_time, k)
    import time as _time
    monkeypatch.setattr(STRG, "time", _Clock())
    def gem(role, system, prompt, mt, t, s, j, **k):
        calls.append(role); r = replies[min(len(calls), len(replies)) - 1]
        if isinstance(r, Exception): raise r
        return r
    monkeypatch.setattr(M, "_gemini", gem)
    return calls, slept

def test_b2_ii_an_eye_that_could_not_look_looks_again_at_most_twice_each_through_the_money_door(monkeypatch, tmp_path):
    """Review 1 area 2 no. 2 (ii), the desk's RULING: a stranger that COULD NOT LOOK (the call failed, cut off, unreadable) is never his matter and
    never a kept Short by itself: it looks again, at most 2 more tries, each through the money door, before a Short is kept or a card is served.
    On ec6203f one failed call was the verdict."""
    from whatifs import stranger as STRG, governor as G
    good = json.dumps(_ans())
    calls, slept = _looks(monkeypatch, [RuntimeError("Gemini 503: unavailable"), "not the form at all", good])
    r = STRG.look("made.mp4", _PREM, _TITLE, "SH209912119201", str(tmp_path))
    assert r["status"] == "pass" and len(calls) == 3 and slept == list(STRG.RETRY_WAIT_S), (r, calls, slept)      # a failed call, an unreadable answer, then it looked
    calls, slept = _looks(monkeypatch, [RuntimeError("Gemini 503: unavailable")])
    r = STRG.look("made.mp4", _PREM, _TITLE, "SH209912119202", str(tmp_path), kind="long")
    assert r["status"] == "unread" and len(calls) == 3 and len(slept) == 2, (r, calls)                               # at most 2 more tries; then it could not look
    calls, slept = _looks(monkeypatch, [RuntimeError("Gemini 503: unavailable")])
    door = []; monkeypatch.setattr(G, "production_room_inr", lambda: door.append(1) or 1.0)                       # the money door: Rs 1 of production money left
    r = STRG.look("made.mp4", _PREM, _TITLE, "SH209912119203", str(tmp_path))
    assert r["status"] == "unread" and len(calls) == 1 and slept == [] and door == [1], (r, calls, door)             # refused: no second paid look
    calls, slept = _looks(monkeypatch, [good])
    assert STRG.look("made.mp4", _PREM, _TITLE, "SH209912119204", str(tmp_path))["status"] == "pass" and len(calls) == 1 and slept == []


# ------------------------------------------------------------------ B3 (area 2 no. 3, by the desk's RULING)
def test_b3_a_film_with_no_stored_verdict_gets_the_self_review_once_and_one_that_cannot_run_is_not_checked(monkeypatch):
    """Review 1 area 2 no. 3: a self-review not on record read N/A, and N/A posts (before LONG L1 a self-review that could not run was FAIL).
    RULING: no stored verdict -> the self-review runs once as before the change (one paid call through models.ask, the money door); if it cannot
    run -> not checked (FAIL), never N/A."""
    from whatifs import contract as CON, models as M
    asked = []; real = M.ask
    def ask(role, system, prompt, **k): asked.append(role); return real(role, system, prompt, **k)
    monkeypatch.setattr(M, "ask", ask)
    for room in ({}, {"critic": {}}, {"critic": {"verdict": "REVISE"}}, None):
        asked.clear(); cr = CON.critique({"room": room, "title": "T"}, "EPB3")
        assert asked == ["critic"] and CON.p_critique({"critique": cr})[0] == CON.PASS, (room, asked, cr)          # it ran once; the offline critic scores 7 and 8
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(role) or {"hook": 3, "clarity": 8, "humour": 8, "visual_variety": 8, "audio": 8, "accuracy": 8})
    assert CON.p_critique({"critique": CON.critique({"room": {}}, "EPB3")})[0] == CON.FAIL                       # its own bar still holds a weak film
    def down(*a, **k): raise RuntimeError("monthly budget cap reached; no new paid model calls will be started")
    for bad in (down, lambda *a, **k: {"notes": "no scores"}, lambda *a, **k: "not json"):
        monkeypatch.setattr(M, "ask", bad); s, why = CON.p_critique({"critique": CON.critique({"room": {}}, "EPB3")})
        assert s == CON.FAIL and "did not run" in why, (s, why)                                                    # could not run = not checked, never N/A
    assert CON.p_critique({"critique": {"verdict": "", "notes": "No critic verdict is on record for this script."}})[0] == CON.FAIL
    asked.clear(); monkeypatch.setattr(M, "ask", ask); from tests.test_long_l1 import _verdict
    assert CON.p_critique({"critique": CON.critique({"room": {"critic": _verdict(8)}}, "EPB3")})[0] == CON.PASS and asked == []      # a stored verdict: no call, as LONG L1


# ------------------------------------------------------------------ B4 (area 2 no. 6): the long video's stranger is paid only when it can matter, once a film
def test_b4_the_look_is_not_paid_for_a_film_the_self_review_holds(monkeypatch, setting):
    """Review 1 area 2 no. 6: the look at a long video was gated on a fake all-10s pre-critique, so it was paid even when the real self-review then held
    the film. MENDED: the floor's condition (the measured checks, the self-review and the Breakout bar) before the look."""
    from tests.test_long_l1 import _start, _made
    from whatifs import contract as CON, stranger as STRG
    _start(monkeypatch, setting, 8)
    looks = []; real = STRG.look; monkeypatch.setattr(STRG, "look", lambda *a, **k: looks.append(a[3]) or real(*a, **k))
    monkeypatch.setattr(CON, "critique", lambda ctx, ep: {"hook": 2.0, "humour": 8.0, "accuracy": 8.0, "verdict": "PASS", "notes": "weak"})
    r = _made("EP209906110900")
    assert r.get("held") and looks == [], (r, looks)                                                     # held by the self-review: no look paid

def test_b4_the_ear_is_not_paid_for_a_script_the_gate_failed(monkeypatch, setting):
    """Review 1 area 2 no. 6: _ear_reasons heard the long opening even when the script gate had failed. MENDED: the ear only when the gate passed."""
    from tests.test_long_l1 import _start, _made
    from whatifs import contract as CON, stranger as STRG
    _start(monkeypatch, setting, 8, rewrite=False)
    ears = []; monkeypatch.setattr(STRG, "hear_long", lambda wav, premise, title, ep, wd: ears.append(ep) or {"status": "pass", "why": "", "line": "", "answer": None})
    real = CON.run
    monkeypatch.setattr(CON, "run", lambda stage, ctx, e, **k: {"ok": False, "failed": [("hook_plain", "the hook is not plain")], "rows": []} if stage == "script" else real(stage, ctx, e, **k))
    r = _made("EP209906120900")
    assert not r.get("ok") and ears == [], (r, ears)

def test_b4_the_strangers_verdict_is_kept_by_the_masters_hash_and_a_retry_of_the_same_film_pays_nothing(monkeypatch, tmp_path):
    """Review 1 area 2 no. 6: the look was paid again on every _finish of the same master (a resume, a retry). MENDED: the verdict is kept by the
    master's SHA-256 on the Episodes row; the same film reads it, a changed film or a look that could not look is asked again."""
    from whatifs import episode as EP, stranger as STRG
    ep = "EP209906130900"; core.store().append("Episodes", [{"episode_id": ep, "status": "PRODUCING", "assets": {"_ckpt_plan.zip": "f1"}}])
    master = tmp_path / "master.mp4"; master.write_bytes(b"film one")
    looks = []; out = [{"status": "fail", "why": "x", "line": "A stranger who saw only the opening: ...", "answer": {"about": "a"}}]
    monkeypatch.setattr(STRG, "look", lambda path, premise, title, e, wd, kind="short": looks.append(kind) or dict(out[0]))
    r1 = EP._stranger_look(str(master), "P", "T", ep); r2 = EP._stranger_look(str(master), "P", "T", ep)
    assert looks == ["long"] and r1["status"] == r2["status"] == "fail" and r2["line"] == r1["line"], (looks, r2)        # the same film: read, not paid again
    from whatifs import checkpoint as CK
    a = CK._assets_of(next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep))                         # the store keeps the dict as JSON text
    assert a["_ckpt_plan.zip"] == "f1" and a["_stranger"]["res"]["status"] == "fail", a                                   # the checkpoint ids are kept
    master.write_bytes(b"film two, made again"); EP._stranger_look(str(master), "P", "T", ep); assert looks == ["long", "long"]      # a changed film: asked again
    out[0] = {"status": "unread", "why": "503", "line": "", "answer": None}
    master.write_bytes(b"film three"); EP._stranger_look(str(master), "P", "T", ep); EP._stranger_look(str(master), "P", "T", ep)
    assert looks == ["long"] * 4, looks                                                                                     # could not look: never kept, asked again


# ------------------------------------------------------------------ B5 (area 2 no. 7) and B6 (area 2 no. 8): what the long video's stranger is sent and read
def test_b5_the_long_ear_sends_a_file_whose_container_matches_its_type(monkeypatch, tmp_path):
    """Review 1 area 2 no. 7: the long video's ear clip was written .m4a (an MP4 container) and sent as audio/aac. Google's audio page (read
    11 Dec 2026) lists "WAV - audio/wav" and "M4A - audio/m4a". MENDED: a 16 kHz mono WAV sent as audio/wav; an .m4a is named audio/m4a.
    Real mode, no real call: the request is captured (as test_k11)."""
    import base64, subprocess
    from whatifs import stranger as STRG, models as M, governor as G
    src = str(tmp_path / "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=330:duration=3", "-ar", "24000", src], check=True)
    sent = []; monkeypatch.setattr(STRG, "FAKE", False); monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: sent.append(k) or json.dumps(STRG.fake_answer(_PREM, _TITLE, picture=False)))
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    r = STRG.hear_long(src, _PREM, _TITLE, "EP209912119501", str(tmp_path))
    assert len(sent) == 1 and r["status"] in ("pass", "fail"), r
    part = sent[0]["parts"][0]["inlineData"]; data = base64.b64decode(part["data"])
    assert part["mimeType"] == "audio/wav" and data[:4] == b"RIFF" and data[8:12] == b"WAVE", (part["mimeType"], data[:12])      # the container is the type it is called
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels", "-of", "json", str(tmp_path / "stranger_ear.wav")], capture_output=True, text=True).stdout)
    assert [(s["codec_name"], s["sample_rate"], s["channels"]) for s in o["streams"]] == [("pcm_s16le", "16000", 1)], o
    m4a = tmp_path / "x.m4a"; m4a.write_bytes(b"\0" * 32); sent.clear()
    M.ask_video("s", "p", str(m4a), role="gem_pro"); assert sent[0]["parts"][0]["inlineData"]["mimeType"] == "audio/m4a"          # Google's own name for M4A

def test_b6_a_long_openings_answer_needs_no_mismatch_list_and_a_shorts_does():
    """Review 1 area 2 no. 8: the answer for a long video had to include the scene mismatch list the long bars never use; an answer without it was
    COULD NOT LOOK. MENDED: required only for a finished Short."""
    from whatifs import stranger as STRG
    a = _ans(); a.pop("mismatch")
    assert STRG.verdict(a, _PREM, _TITLE, "long")[0] == "pass"
    assert STRG.verdict(a, _PREM, _TITLE, "short")[0] == "unread"
    assert STRG.verdict(_ans(), _PREM, _TITLE, "short")[0] == "pass"


# ------------------------------------------------------------------ B9 (Duet's job 14 F1, verified no. 3): the month's turn inside one job
def test_b9_a_job_that_runs_across_the_months_turn_reads_the_new_months_spend(monkeypatch):
    """Verified Duet no. 3: core._spend_base read the month's spend once a process; a job running past midnight UTC on the month's last day counted
    last month's whole spend as this month's (on 31 Jan: January's Rs 4,600 against February's cap). MENDED (Duet's 062aeb9, 3 lines in core): the
    base remembers its month and reads Cost_Log again when the clock's month differs."""
    import datetime as dt
    clock = [dt.datetime(2027, 1, 31, 23, 50, tzinfo=dt.timezone.utc)]; monkeypatch.setattr(core, "now_utc", lambda: clock[0])
    core.store().append("Cost_Log", [{"ts": "2027-01-31T23:00:00Z", "episode_id": "EPB9", "item": "hero_clip", "provider": "fal", "units": 1, "inr": 4600}])
    core.refresh_spend(); assert core.month_spend() >= 4600 and core.month_spend("fal") >= 4600
    clock[0] = dt.datetime(2027, 2, 1, 0, 10, tzinfo=dt.timezone.utc)                                   # the same job, ten minutes into February
    assert core.month_spend() < 1 and core.month_spend("fal") < 1, core.month_spend()                   # January's spend is not February's


# ------------------------------------------------------------------ B10 (Duet's job 6 #4 and #5, verified nos. 9 and 10): two workflows
def _wf(name):
    import os, yaml
    return yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", name), encoding="utf-8"))

def test_b10_the_sheets_job_carries_the_google_key_its_pictures_are_drawn_with():
    """Verified Duet no. 9: sheets.run draws every character-portrait picture through anim.gemini_image, which sends env GEMINI_KEY; sheets.yml never
    passed it, so every paid sheet picture failed. MENDED (Duet's 3594074)."""
    import inspect
    from whatifs import anim as AN
    assert 'env("GEMINI_KEY")' in inspect.getsource(AN.gemini_image) or "env('GEMINI_KEY')" in inspect.getsource(AN.gemini_image)
    envs = [dict(j.get("env") or {}) for j in _wf("sheets.yml")["jobs"].values()]
    assert envs and all(e.get("GEMINI_KEY") == "${{ secrets.GEMINI_KEY }}" for e in envs), envs

def test_b10_the_brief_job_outlives_its_own_batch_wait():
    """Verified Duet no. 10: brief.yml gave the job 20 minutes while the brief's batch is polled up to BATCH_MAX_WAIT_MIN (40) before one direct call:
    GitHub would kill the job mid-wait and the month's brief would be lost. MENDED (Duet's 3f8a3ea): 60."""
    import inspect
    from whatifs import manage as MG
    assert "ask_batch(" in inspect.getsource(MG.monthly_brief) and "max_wait_min" not in inspect.getsource(MG.monthly_brief)      # the default wait applies
    for j in _wf("brief.yml")["jobs"].values():
        assert int(j["timeout-minutes"]) >= core.S("BATCH_MAX_WAIT_MIN", float) + 15, j["timeout-minutes"]                         # the wait, the installs and the direct call


# ------------------------------------------------------------------ B11 (verified Duet no. 14, first half) and B14 (area 4 no. 8): two workflow steps
def test_b11_the_shorts_job_and_the_rehearsal_fetch_the_font_with_retries_and_never_hide_a_failure():
    """Verified Duet no. 14: checks.yml never fetched Anton (the rehearsal judged a Short in a fallback font); special.yml fetched it once with
    "|| true" and no retry. MENDED: the render job's retrying step and its cache in both, and no "|| true": a font that cannot be fetched stops the
    job before any paid step (tests/test_long_l6.py pins the step's shape in all four jobs)."""
    for wf, job in (("special.yml", "special"), ("checks.yml", "guard_and_rehearsal")):
        steps = _wf(wf)["jobs"][job]["steps"]; i = next(k for k, s in enumerate(steps) if str(s.get("name", "")).startswith("Tools"))
        lines = [l for l in steps[i]["run"].splitlines() if "curl" in l]
        assert len(lines) == 2 and any("Anton-Regular" in l for l in lines) and not any("|| true" in l for l in lines), (wf, lines)
        assert any(str(s.get("uses", "")).startswith("actions/cache@") and (s.get("with") or {}).get("key") == "fonts-v1" for s in steps[:i]), wf
        run = next(k for k, s in enumerate(steps) if "whatifs.cli special" in str(s.get("run", "")) or "whatifs.cli rehearsal" in str(s.get("run", "")))
        assert i < run, (wf, i, run)                                                                    # fetched before the Short is made or rehearsed

def test_b14_the_tick_installs_its_packages_on_every_run_so_a_newer_python_patch_never_fails_on_import():
    """Review 1 area 4 no. 8: on a cache hit the tick skipped pip; a newer Python 3.11 patch on the runner (setup-python takes the newest in the tool
    cache) would have no packages and every tick would fail on import. MENDED: pip runs on every tick, after setup-python; on a hit it finds the
    packages installed."""
    steps = _wf("pipeline.yml")["jobs"]["tick"]["steps"]
    i_py = next(i for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("actions/setup-python@"))
    i_pip = next(i for i, s in enumerate(steps) if str(s.get("run", "")).startswith("pip install"))
    assert i_py < i_pip and "if" not in steps[i_pip] and steps[i_pip + 1]["run"] == "python -m whatifs.cli tick", steps[i_pip]


# ------------------------------------------------------------------ B7 (area 2 no. 9, first half): the ear's rewrite is priced as a Short's voice
def test_b7_the_ear_rewrite_estimate_prices_the_shorts_own_voice(setting):
    """Review 1 area 2 no. 9: the estimate of an ear miss's rewrite priced its new voice take without short=True, so with the Pro voice on for Shorts
    (SHORT_VOICE_PRO_ON) the money door was asked for the cheaper voice. MENDED: priced as the Short's guide is (costguard.voice_inr(short=True))."""
    from whatifs import stranger as STRG, costguard as CG
    setting("TTS_ENGINE", "gemini"); setting("SHORT_VOICE_PRO_ON", "TRUE")
    want = round(core.S("SHORT_VARIANT_EST_INR", float) + core.S("PSYCHE_EST_INR", float) + CG.voice_inr(30.0, short=True), 2)
    assert CG.voice_inr(30.0, short=True) > CG.voice_inr(30.0) and STRG.miss_inr(30.0) == want, (STRG.miss_inr(30.0), want)
    setting("SHORT_VOICE_PRO_ON", "FALSE"); assert STRG.miss_inr(30.0, psyche=False) == round(core.S("SHORT_VARIANT_EST_INR", float) + CG.voice_inr(30.0), 2)      # off: as before


# ------------------------------------------------------------------ B8 (area 2 no. 10): no batch is created that the job's guard would cancel at once
def test_b8_a_batch_is_not_created_when_the_jobs_guard_leaves_no_time_to_wait_for_it(monkeypatch):
    """Review 1 area 2 no. 10: with the job's guard under BATCH_CLOSE_LOOKS x BATCH_CLOSE_GAP_S (180 s) away, ask_batch created a batch and then
    cancelled it at once (its wait ends before it starts), then asked directly. MENDED: the deadline is read first - the direct call, no batch."""
    import time
    from whatifs import models as M, governor as G
    posted, direct = [], []
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(G, "claude_allowed", lambda: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setattr(G, "opus_allowed", lambda: True); monkeypatch.setattr(M, "_claude_body", lambda *a, **k: ({"model": "fake-sonnet", "temperature": 0.8}, {}, {}, 0, "fake-sonnet", None))
    monkeypatch.setattr(M.requests, "post", lambda url, **k: posted.append(url) or _R(500, {}, "refused"))
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: direct.append(role) or {"ok": 1})
    monkeypatch.setattr(M, "PREPROD", {"on": True, "deadline": time.time() + 150})
    assert M.ask_batch("sonnet", "s", "p", force=True) == {"ok": 1} and direct == ["sonnet"] and posted == [], posted      # no batch made only to be cancelled
    monkeypatch.setattr(M, "PREPROD", {"on": True, "deadline": time.time() + 3600}); direct.clear()
    M.ask_batch("sonnet", "s", "p", force=True); assert any("messages/batches" in u for u in posted) and direct == ["sonnet"], posted      # time to wait: the batch is tried as before
