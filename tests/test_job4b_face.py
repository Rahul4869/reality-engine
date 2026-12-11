"""JOB 4B (the owner's face, the second closed list, 11 Dec 2026): the money he sees, the voice price of 2027, an optional title pick for a
Short and the one voice trial. Every rule is run through the real code path; the voice is the fake one."""
import json, os, re
from whatifs import core, notify as NT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _read(rel): return open(os.path.join(ROOT, rel), encoding="utf-8").read()


# ------------------------------------------------------------------ F1: the month's money he sees is his own, never the stale Rs 5,350
def test_f1_the_page_sample_and_his_texts_show_his_money_not_the_stale_5350():
    html = _read("mission_control/mission_control.html")      # the sample shows the cell's default (tests/test_v12_desk9_5.py pins it): BUDGET_CEILING_INR seeds 5350
    m = re.search(r"money: \{\s*month_spend: \d+, cap: (\d+),", html)
    assert m and m.group(1) == core.DEFAULTS["BUDGET_CEILING_INR"][0] and f'name: "Standard", cost: {m.group(1)},' in html
    for f in ("mission_control/worker.js", "whatifs/notify.py", "whatifs/wa.py", "whatifs/dash.py"):
        assert not re.search(r"5,?350", _read(f)), f                                    # nothing he reads names the old figure
    from tools import gen_docs as GEN
    money = next(l for l in GEN.render().splitlines() if l.startswith("- Money:"))
    assert "Rs 6,500 a month allowed as a ceiling, everything included" in money and "Rs 5,800" in money, money
    assert "hard cap Rs 5,350 a month, everything included" not in money, money


# ------------------------------------------------------------------ F2: the voice INPUT price switches on 1 Jan 2027, the way the output price does
def test_f2_the_voice_input_price_switches_on_1_jan_2027(monkeypatch, setting):
    import datetime as dt, inspect
    from whatifs import tts_gemini as TG
    assert core.DEFAULTS["PRICE_GEM_TTS_IN"][0] == "0.5" and core.DEFAULTS["PRICE_GEM_TTS_IN_2027"][0] == "1"      # Google's page (VOICE_NOTE.txt): USD 0.50 -> 1.00
    setting("PRICE_GEM_TTS_IN", "0.5"); setting("PRICE_GEM_TTS_IN_2027", "1")
    monkeypatch.setattr(TG, "now_utc", lambda: dt.datetime(2026, 12, 31, 23, 59, tzinfo=dt.timezone.utc))
    assert TG.price_in() == 0.5 and TG.price_out() == core.S("PRICE_GEM_TTS_OUT", float)
    monkeypatch.setattr(TG, "now_utc", lambda: dt.datetime(2027, 1, 1, 0, 1, tzinfo=dt.timezone.utc))
    assert TG.price_in() == 1.0 and TG.price_out() == core.S("PRICE_GEM_TTS_OUT_2027", float)
    src = inspect.getsource(TG.synth)
    assert 'S("PRICE_GEM_TTS_IN", float)' not in src and src.count("price_in(mid)") == 3      # every cost row of a voice request reads the switch (K12 V4: at the prices of the model that spoke)


# ------------------------------------------------------------------ F3: an optional pick of three titles for a Short; his silence = its own title, no delay
def _made_short(sid, yt="", status="AWAITING_APPROVAL", h=-1, title="The Moon Hits The Pacific"):
    import datetime as dt
    made = (core.now_utc() + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Specials", [{"ts": made, "id": sid, "kind": "short", "title": title, "premise": "What if the Moon fell into the Pacific?",
                                      "script": "In ten seconds the Moon touches the sea.\nYou feel the floor tilt under you.\nThe tide never comes back.",
                                      "status": status, "yt_id": yt, "made": made}])
    return sid

def _sp(sid): return next(r for r in core.store().rows("Specials") if r.get("id") == sid)
def _rows_of(kind, sid=None): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind and (sid is None or r.get("episode_id") == sid)]

def test_f3_a_short_gets_an_optional_three_title_pick_and_his_silence_keeps_its_title(monkeypatch, setting):
    import datetime as dt, inspect
    from whatifs import packaging as PK, manage as MG, cli as CLI, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE"); setting("SHORT_TITLE_PICK_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    switched = []; monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: switched.append((vid, t)) or True)
    a = _made_short("SH209912110931")                                                       # waits for his Approve: not up yet
    ts = PK.short_titles(_sp(a))
    assert ts[0] == "The Moon Hits The Pacific" and set(ts[1:]) == {"What if the Moon fell into the Pacific?", "In ten seconds the Moon touches the sea."}, ts
    assert PK.short_title_ready() == 1 and PK.short_title_ready() == 0                       # one card a Short, once
    row = _rows_of("short_title", a)[0]
    assert json.loads(row["buttons"]) == [["Keep 1", f"STITLE {a} 1"], ["Use 2", f"STITLE {a} 2"], ["Use 3", f"STITLE {a} 3"]], row["buttons"]
    assert "title 1 stays" in row["default_action"] and all(t in NT.phone(row) for t in ts), NT.phone(row)      # all three titles on his phone
    assert _sp(a)["status"] == "AWAITING_APPROVAL"                                           # the card holds nothing back
    NT.answer(row["id"], f"STITLE {a} 2"); assert _sp(a)["title"] == ts[1] and switched == []      # not up yet: the upload goes out with his title
    b = _made_short("SH209912110932", yt="vidS", status="POSTED"); tb = PK.short_titles(_sp(b)); PK.short_title_ready()
    NT.answer(_rows_of("short_title", b)[0]["id"], f"STITLE {b} 3"); assert switched == [("vidS", tb[2])] and _sp(b)["title"] == tb[2]      # up: YouTube's title is switched
    c = _made_short("SH209912110933", yt="vidT", status="POSTED"); PK.short_title_ready()
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=core.S("SHORT_TITLE_PICK_HOURS", float) + 1))
    assert _rows_of("short_title", c)[0]["status"] == "DEFAULTED" and _sp(c)["title"] == "The Moon Hits The Pacific" and len(switched) == 1      # silence: its own title
    _made_short("SH209912110934", status="HELD"); _made_short("SH209912110935", h=-30); _made_short("SH209912110936", title="")
    assert PK.short_title_ready() == 0                                                       # a held Short, an old one, one with no title: nothing
    setting("SHORT_TITLE_PICK_ON", "FALSE"); _made_short("SH209912110937"); assert PK.short_title_ready() == 0      # his switch off: nothing
    assert "short_title_ready()" in inspect.getsource(MG.tick) and "short_title_ready()" in inspect.getsource(CLI)


# ------------------------------------------------------------------ F4: ONE voice trial - three samples of the same lines, one tap each; his silence keeps today's voice
def test_f4_one_voice_trial_three_samples_one_tap_each_and_his_silence_keeps_todays_voice(monkeypatch, setting):
    import datetime as dt, inspect
    from whatifs import voice_trial as VL, voice as VO, tts_gemini as TG, shorts2 as SH2, cli as CLI
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE"); setting("VOICE_TRIAL_ON", "TRUE"); setting("VOICE_TRIAL_AT", ""); setting("SHORT_GUIDE_VOICE", "")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    calls = []; real = TG.synth
    monkeypatch.setattr(TG, "synth", lambda turns, voices, episode=None: calls.append((turns, voices)) or real(turns, voices, episode))      # the fake voice (WI_FAKE)
    _made_short("SH209912110941", yt="vidV", status="POSTED")
    out = VL.trial()
    assert len(calls) == 3 and VL.trial() == {} and len(calls) == 3                         # fired once
    voices = [list(v.values())[0] for _t, v in calls]; words = {t[0][1] for t, _v in calls}
    assert len(set(voices)) == 3 and voices[0] == VL.todays_voice()[0] and len(words) == 1, (voices, words)      # today's voice first, the same lines three times
    assert words == {"In ten seconds the Moon touches the sea. You feel the floor tilt under you. The tide never comes back."}, words
    row = _rows_of("voice_trial")[0]; t = row["text"]
    assert json.loads(row["buttons"]) == [["Use voice 1", "VOICETRIAL KEEP"], ["Use voice 2", f"VOICETRIAL {voices[1]}"], ["Use voice 3", f"VOICETRIAL {voices[2]}"]]
    assert t.count("https://example.invalid/") == 4 and "today's voice" in row["default_action"] and "https://example.invalid/" in NT.phone(row), t
    assert out["inr"] == round(TG.est_inr(out["seconds"]), 2) and f"Rs {out['inr']:.2f}" in t and out["seconds"] > 0, out      # its cost from the price cells
    NT.answer(row["id"], f"VOICETRIAL {voices[1]}"); pick = core.S("SHORT_GUIDE_VOICE")
    assert pick.startswith(voices[1] + "|"), pick                                            # his tap is written to the cell the Short's voice reads
    d = VO.Blend("director", {"am_puck": 1.0}, gvoice="Gacrux", gstyle="")
    b, spk = VO.short_pick(d, {"DIRECTOR": d}, "SH1|short"); assert b.gvoice == voices[1] and spk["DIRECTOR"].gvoice == voices[1]
    b, spk = VO.short_pick(d, {"DIRECTOR": d}, "EP1"); assert b is d and spk["DIRECTOR"] is d      # a long video keeps its own voices
    assert 'seed=f"{ep}|short"' in inspect.getsource(SH2.voice) and "short_pick(" in inspect.getsource(VO.narrate)
    setting("SHORT_GUIDE_VOICE", ""); setting("VOICE_TRIAL_AT", ""); VL.trial()                  # silence
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=core.S("VOICE_WAIT_HOURS", float) + 1))
    assert [r["status"] for r in _rows_of("voice_trial")][-1] == "DEFAULTED" and core.S("SHORT_GUIDE_VOICE") == ""      # today's voice stays
    setting("VOICE_TRIAL_ON", "FALSE"); setting("VOICE_TRIAL_AT", ""); n = len(calls); assert VL.trial() == {} and len(calls) == n      # his switch off: nothing
    assert "VL.trial()" in inspect.getsource(CLI)
