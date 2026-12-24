"""THE STEADY RECIPE, what runs outside the story road (24 Dec 2026; STEADY_AUDIT_24DEC.md and READ_69.md): one voice, today's price, a pause that is one, a film nobody takes, whose channel. One section a change.
Offline: FAL_KEY is a dummy, nothing is bought, nobody is asked."""
import datetime as dt, json, re
import pytest, time_machine
from whatifs import core, eleven as EL, looks as LK, manage as MG, notify as NT, publish as PUB, release as REL, shorts2 as SH, voice as VO
from tests.test_lasting_voices_22dec import ID, asked, buttons, cards, cell, seller      # noqa: F401 - fixture
from tests.test_tools_v_eleven import rows, script, voice_of
from tests.test_years_24dec import live, plain      # noqa: F401 - fixture

T0 = dt.datetime(2026, 12, 29, 6, tzinfo=dt.timezone.utc)
H, D = dt.timedelta(hours=1), dt.timedelta(days=1)
def at(t): return time_machine.travel(t, tick=False)


# ------------------------------------------------------------------ 1. one voice: the model is pinned, a refused voice is waited for, after three days the next one stays
def tries(tmp_path, hours, ep="SHW1"):
    """The same Short voiced at these hours after T0, each in a job of its own: who spoke it, or None = it waits."""
    out = []
    for h in hours:
        EL._GONE.clear()
        with at(T0 + h * H):
            try: out.append(voice_of(script("A"), ep, tmp_path / f"h{h}")["timeline"]["eleven_voices"]["NARRATOR"])
            except VO.NewVoiceOnce: out.append(None)
    return out

def test_1_a_refused_voice_is_waited_for_three_days_and_then_the_next_one_stays(seller, tmp_path):
    seller["no"] = {ID["Darian"]}; hours = [0]
    for h in SH.VOICE_WAIT_H: hours.append(hours[-1] + h)
    assert hours[-1] >= 24 * EL.REFUSED_D == 72 and all(x < 72 for x in hours[:-1])      # its last try of the row comes after the three days: a film never dies waiting for this
    assert tries(tmp_path, hours[:-1]) == [None] * (len(hours) - 1) and asked(seller) == [ID["Darian"]] * (len(hours) - 1) and not cards() and cell("SHORT_VOICE_D") in (None, "voice_el_v4|Darian")
    assert tries(tmp_path, hours[-1:]) == ["Sawyer"] and cell("SHORT_VOICE_D") == "voice_el_v4|Sawyer"
    c, = cards(); plain(c["text"]); assert "did not take Darian, the voice of your Shorts, for 3 days" in c["text"] and "from now on Sawyer speaks for your Shorts" in c["text"] and buttons(c) == ["Keep Sawyer", "Use Eldrin"]
    seller["no"] = set(); seller["seen"].clear()                                          # Darian is back: nothing jumps back by itself
    assert tries(tmp_path, [hours[-1] + 40], "SHW2") == ["Sawyer"] and asked(seller) == [ID["Sawyer"]] and len(cards()) == 1

def test_1_one_passing_error_starts_nothing_that_lasts(seller, tmp_path):
    seller.update(no={ID["Darian"]}, says="fal result 422: unprocessable (fake)"); assert tries(tmp_path, [0]) == [None] and "Darian" in cell("SHORT_VOICE_OUT")
    seller["no"] = set(); assert tries(tmp_path, [1]) == ["Darian"] and cell("SHORT_VOICE_OUT") == ""      # a success clears it
    seller["no"] = {ID["Darian"]}; assert tries(tmp_path, [80, 81], "SHW3") == [None, None]      # another one days later begins at its own first hour
    assert tries(tmp_path, [81 + 24 * 6], "SHW4") == [None] and not cards()               # and so does one after a long pause: six days in which nobody asked are not six days of refusing

def test_1_a_figure_s_voice_is_waited_for_too_and_its_place_is_taken_for_good(seller, tmp_path):
    from whatifs import storyshort as ST, storysound as SS, storyvoice as SV
    from tests.test_story_voice import first
    she = SS.CAST["SHE"]; near = EL.CLOSEST[she]; seller["no"] = {EL._voice_id(she)}
    def go(h, ep):
        EL._GONE.clear()
        with at(T0 + h * H): return SV.speak(first(), ep, str(tmp_path / f"{ep}{h}"))["timeline"]["eleven_voices"]
    for h in (0, 40, 71):
        with pytest.raises(VO.NewVoiceOnce): go(h, "SHW5")
    assert not cards(); v = go(73, "SHW5"); assert v["SHE"] == near and v["NARRATOR"] == "Darian" and len(cards()) == 1 and f"from now on {near} speaks for a figure in your story Shorts" in cards()[0]["text"]
    seller["no"] = set(); seller["seen"].clear(); assert go(120, "SHW6")["SHE"] == near and EL._voice_id(she) not in asked(seller) and cell("SHORT_VOICE_D") in (None, "voice_el_v4|Darian")

def test_1_the_ear_s_second_take_waits_for_nobody_and_moves_no_cell(seller, tmp_path):
    seller["no"] = {ID["Sawyer"]}
    with at(T0), EL.forcing("eleven", "v4", "Sawyer"), pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHW7", tmp_path)
    with at(T0 + 30 * H), EL.forcing("eleven", "v4", "Sawyer"), pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHW7", tmp_path)
    EL._GONE.clear()
    with at(T0 + 73 * H), EL.forcing("eleven", "v4", "Sawyer"): voice_of(script("A"), "SHW7", tmp_path)
    assert cell("SHORT_VOICE_D") in (None, "voice_el_v4|Darian")                          # the cell names another voice than the refused one: it stays

def test_1_a_newer_version_on_the_seller_s_list_never_speaks_and_is_told_once(monkeypatch, setting):
    from whatifs import scout as SC
    ids = [("elevenlabs/tts/eleven-v3", "active"), ("elevenlabs/tts/eleven-v4", "active"), ("elevenlabs/tts/eleven-v5", "active"), ("elevenlabs/tts/eleven-v6", "deprecated"), ("elevenlabs/tts/eleven-v5-turbo", "active")]
    asked_ = []; monkeypatch.setattr(SC, "_get", lambda url, params=None, headers=None: asked_.append(url) or {"models": [{"endpoint_id": i, "metadata": {"status": s}} for i, s in ids]})
    monkeypatch.setattr(EL, "FAKE", False); monkeypatch.setenv("FAL_KEY", "made-up")
    assert EL.model_id() == "elevenlabs/tts/eleven-v4" and EL.model_id("turbo") == "elevenlabs/tts/eleven-v4-turbo" and asked_ == []      # no list is asked before a voice speaks
    said = lambda: [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("newer_voice|")]
    EL.newer(); EL.newer(); r, = said(); plain(r["text"]); assert "version 5" in r["text"] and "nothing changes" in r["text"].lower() and EL.model_id() == "elevenlabs/tts/eleven-v4"
    core.store().replace("Owner_Actions", [dict(x, status="EXPIRED") for x in core.store().rows("Owner_Actions")]); EL.newer(); assert len(said()) == 1      # once for each version, read or not
    ids.append(("elevenlabs/tts/eleven-v7", "active")); EL.newer(); assert len(said()) == 2
