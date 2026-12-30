"""LASTING VOICES (the desk for the help desk, 22 Dec 2026). ElevenLabs' own help page "What are Default voices?": all its Default voices - George, Brian,
Chris, Liam, Alice, Jessica and the others - "will expire on December 31, 2026"; its Infinity voices follow them (the page's table). fal's page of Eleven v4
takes one of its own names or "an ElevenLabs voice ID". Before this change a Short whose voice the seller refused was spoken by nobody. His ear picked the
Shorts' voice the same day (item 1057): Darian, then Sawyer, then Eldrin. Offline: FAL_KEY is a dummy, nothing is bought."""
import datetime as dt, json, re
import pytest
from whatifs import core, eleven as EL, looks as LK, manage as MG, notify as NT, shorts2 as SH, voice as VO
from tests.test_tools_v_eleven import DUMMY, LONG, long_blends, rows, script, tts, voice_of

DEC = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)
ID = {"Eldrin": "6WwXjDDEMyNmFG95zycZ", "Sawyer": "8dEUmyPMdDdK91vboYih", "Darian": "gOupLcAkjEnguROwi4oS"}      # the ids he heard, and the page's table
OLD = ("Roger", "Sarah", "Laura", "Charlie", "George", "River", "Harry", "Liam", "Alice", "Matilda", "Will", "Jessica", "Eric", "Chris", "Brian", "Daniel", "Lily", "Bill")      # the page's first column; Callum's follower is called Callum too
CELLS = {"SHORT_VOICE_D": "voice_el_v4|George", "ELEVEN_VOICE_A": "Brian", "ELEVEN_VOICE_B": "Chris", "ELEVEN_VOICE_DIRECTOR": "George|Alice", "ELEVEN_VOICE_SKEPTIC": "Liam|Jessica"}


@pytest.fixture
def seller(monkeypatch, setting):
    """fal's stand-in with a seller that refuses the voices in `no` (its words in `says`): {no, says, seen}."""
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("TTS_CACHE_ON", "TRUE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    b = {"no": set(), "says": "fal result 422: {'loc': ['body', 'voice'], 'msg': 'the voice was not found'} (fake)", "seen": []}; real = EL._fake
    def fake(mid, args):
        b["seen"].append((mid, dict(args)))
        if "/tts/" in mid and args["voice"] in b["no"]: raise RuntimeError(b["says"])
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", fake); return b


def refused(*names):
    """ONE VOICE (24 Dec 2026, BY DESIGN): the next voice speaks only once the seller has refused these for 12 hours (tests/test_steady2_24dec.py) - so these tests begin after them."""
    now = core.now_utc(); core.set_setting("SHORT_VOICE_OUT", json.dumps({n: [core.iso(now - dt.timedelta(hours=73)), core.iso(now - dt.timedelta(hours=20))] for n in names}))

def asked(b): return [a["voice"] for _m, a in tts(b["seen"])]
def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_gone"]
def cell(k): return next((str(r.get("value")) for r in core.store().rows("Settings") if r.get("key") == k), None)


# ------------------------------------------------------------------ a refused voice: the next of the three, one card, nothing twice
def buttons(c): return [x[0] for x in json.loads(c["buttons"])]

def test_the_seller_refuses_george_and_the_short_is_spoken_by_darian_with_one_card(seller, tmp_path, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|George"); seller["no"] = {"George"}; refused("George")
    v = voice_of(script("A"), "SHV1", tmp_path)
    assert v["timeline"]["engine"] == "eleven" and asked(seller) == ["George", ID["Darian"]] and set(v["timeline"]["eleven_voices"].values()) == {"Darian"}
    voice_of(script("A"), "SHV2", tmp_path)                                              # the next Short of the same job: the refused voice is not asked again
    assert asked(seller) == ["George", ID["Darian"], ID["Darian"]]
    c, = cards()
    assert "ElevenLabs did not take George, the voice of your Shorts, for 12 hours." in c["text"] and "Darian speaks for your Shorts instead" in c["text"] and "31 December 2026" in c["text"]
    assert buttons(c) == ["Keep Darian", "Use Sawyer", "Use Eldrin"] and c["default_action"] == "Darian speaks"


@pytest.mark.parametrize("no,who,said,tap", [(("Darian",), "Sawyer", "Sawyer speaks for your Shorts instead.", ["Keep Sawyer", "Use Eldrin"]),
                                             (("Darian", "Sawyer"), "Eldrin", "Eldrin speaks for your Shorts instead (Sawyer was refused too).", ["Keep Eldrin"])])
def test_darian_then_sawyer_then_eldrin_and_he_is_told_once(seller, tmp_path, no, who, said, tap):
    """His ear, item 1057. The shipped cell, nothing set."""
    seller["no"] = {ID[n] for n in no}; refused("Darian"); order = [ID[n] for n in no + (who,)]
    for k in range(2): assert voice_of(script("A"), f"SHN{k}", tmp_path)["timeline"]["eleven_voices"]["NARRATOR"] == who
    assert asked(seller) == order + [ID[who]] and len(rows("eleven_tts")) == 2
    c, = cards(); assert "did not take Darian, the voice of your Shorts, for 12 hours." in c["text"] and said in c["text"] and buttons(c) == tap and "31 December" not in c["text"]


def test_a_refused_voice_takes_no_try_from_the_one_that_speaks(seller, tmp_path, monkeypatch):
    """Three tries a request (ELEVEN_MAX_RETRIES): two refusals and then a busy answer still leave the last voice its own three."""
    seller["no"] = {ID["Darian"], ID["Sawyer"]}; refused("Darian"); real = EL._fake; busy = [1, 1]
    def fake(mid, args):
        if args.get("voice") == ID["Eldrin"] and busy: busy.pop(); seller["seen"].append((mid, dict(args))); raise RuntimeError("fal result 503: busy (fake)")
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", fake)
    assert voice_of(script("A"), "SHN9", tmp_path)["timeline"]["engine"] == "eleven" and asked(seller) == [ID["Darian"], ID["Sawyer"]] + [ID["Eldrin"]] * 3


def test_nothing_is_paid_twice_for_a_refused_voice(seller, tmp_path, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|George"); seller["no"] = {"George"}; refused("George")
    voice_of(script("A"), "SHV3", tmp_path); one = sum(float(r["inr"]) for r in rows("eleven_tts")); n = len(rows("eleven_tts"))
    assert n == 1 and one > 0                                                            # the refused request is no row: the seller bills none
    EL._GONE.clear(); voice_of(script("A"), "SHV3", tmp_path / "again")                  # the same Short in a later job: the voice that took the place is asked, and its take is kept
    assert asked(seller) == ["George", ID["Darian"]] and len(rows("eleven_tts")) == n and len(cards()) == 1


def test_his_tap_names_the_shorts_voice(seller, tmp_path, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|George"); seller["no"] = {"George"}; refused("George"); voice_of(script("A"), "SHV4", tmp_path)
    said = NT.answer(cards()[0]["id"], "VOICE Sawyer")
    assert cell("SHORT_VOICE_D") == "voice_el_v4|Sawyer" and "Sawyer" in said; seller["seen"].clear()
    voice_of(script("A"), "SHV5", tmp_path); assert asked(seller) == [ID["Sawyer"]]
    assert EL._voice_answer({}, "VOICE nobody") == "noted" and EL._voice_answer({}, "NOTED") == "noted" and cell("SHORT_VOICE_D") == "voice_el_v4|Sawyer"


def test_a_refusal_in_other_words_asks_the_stand_in_and_a_busy_or_unpaid_seller_never_does(seller, tmp_path, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|George"); seller.update(no={"George"}, says="fal result 422: unprocessable (fake)"); refused("George")
    assert voice_of(script("A"), "SHV7", tmp_path)["timeline"]["engine"] == "eleven" and asked(seller) == ["George", ID["Darian"]] and len(cards()) == 1
    for k, says in enumerate(("fal result 503: busy (fake)", "fal submit 403: exhausted balance (fake)", "fal submit 401: no access (fake)")):
        EL._GONE.clear(); seller["seen"].clear(); seller["says"] = says; setting("SHORT_VOICE_D", "voice_el_v4|George"); refused("George")
        with pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), f"SHV8{k}", tmp_path)
        assert set(asked(seller)) == {"George"}                                          # item 874: no failure but a refusal gives a Short to another voice
    assert len(cards()) == 1


def test_when_all_three_are_refused_the_short_waits_and_he_is_told(seller, tmp_path):
    seller["no"] = {ID["Darian"]}; refused("Darian"); voice_of(script("A"), "SHV8", tmp_path); EL._GONE.clear(); seller["seen"].clear(); seller["no"] = set(ID.values()); n = len(rows("eleven_tts")); refused("Sawyer")      # Sawyer has the place now; he is refused for three days as well
    for k in range(2):
        with pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHV9", tmp_path)     # its row waits for its voice, as today (shorts2.voice_waiting)
    assert asked(seller) == [ID["Sawyer"], ID["Darian"], ID["Eldrin"]] * 2 and len(rows("eleven_tts")) == n
    a, b = cards(); assert buttons(a) == ["Keep Sawyer", "Use Eldrin"]                   # the card that Sawyer speaks is open already: the worse news still reaches him, once
    assert "Darian and Eldrin were refused too, so the Short waits and is tried again" in b["text"] and "Nothing for you to do." in b["text"] and buttons(b) == ["Noted"]


def test_a_long_videos_voice_that_ended_is_spoken_by_its_follower(seller, tmp_path, setting, monkeypatch):
    setting("ELEVEN_VOICE_DIRECTOR", "George|Alice"); setting("ELEVEN_VOICE_SKEPTIC", "Liam|Jessica")
    monkeypatch.setattr(EL, "live_voices", lambda mid: ("Rachel", "Liam")); seller["no"] = {"Liam"}      # George is off the list, Liam still on it and refused
    d, sb = long_blends(); tl = json.load(open(VO.narrate(LONG, d, str(tmp_path / "l"), seed="EPV1", speaker_blends=sb).timeline_path, encoding="utf-8"))
    assert tl["engine"] == "eleven" and tl["eleven_voices"]["SKEPTIC"] == "Lawrence" and {ID["Eldrin"], EL.LASTING["Lawrence"][0], "Liam"} == set(asked(seller))
    assert sorted(re.search(r"George|Liam", c["text"]).group(0) for c in cards()) == ["George", "Liam"] and all(json.loads(c["buttons"]) == [["Noted", "NOTED"]] for c in cards())


# ------------------------------------------------------------------ the cells
def _old_cells(done=""):
    for k, v in CELLS.items(): core.set_setting(k, v)
    core.set_setting("VOICE_FLIPS_DONE", done)


def test_a_cell_with_the_old_default_moves_once_and_a_typed_one_never(setting):
    _old_cells(); core.set_setting("ELEVEN_VOICE_A", "Daniel"); core.set_setting("ELEVEN_VOICE_DIRECTOR", "George|Lily")
    assert MG.voice_upgrade(core.store()) == ["SHORT_VOICE_D", "ELEVEN_VOICE_B", "ELEVEN_VOICE_SKEPTIC"]
    assert [cell(k) for k in CELLS] == ["voice_el_v4|Darian", "Daniel", "Caleb", "George|Lily", "Lawrence|Jade"] and cell("VOICE_FLIPS_DONE")
    core.set_setting("SHORT_VOICE_D", "voice_el_v4|George")                              # he types the old name afterwards: his word stands
    assert MG.voice_upgrade(core.store()) == [] and cell("SHORT_VOICE_D") == "voice_el_v4|George"


def test_the_first_short_after_his_resume_moves_them_before_it_is_written(monkeypatch, setting):
    from whatifs import publicdoor as DOOR
    class Started(Exception): pass
    def go(*a, **k): raise Started()
    _old_cells(); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "history", go)
    with pytest.raises(Started): SH.run(force=True, publish=False, now=DEC)
    assert LK.voice_pick() == ("voice_el_v4", "Darian") and cell("ELEVEN_VOICE_DIRECTOR") == "Eldrin|Alicia"


# ------------------------------------------------------------------ the lists and the screens
def test_no_ending_name_is_left_in_the_live_lists_and_the_shorts_voice_is_named_once():
    live = set(EL.DOC_VOICES) | set(EL.CLOSEST) | set(EL.CLOSEST.values()) | {EL.DEFAULT_VOICE} | set(EL.SHORT_PICKS)
    for k in CELLS: live |= set(core.DEFAULTS[k][0].split("|"))
    assert not live & set(OLD) and live - {"voice_el_v4"} <= set(EL.LASTING)
    assert len(EL.LASTING) == 19 and len({i for i, _o in EL.LASTING.values()}) == 19 and all(re.fullmatch(r"[A-Za-z0-9]{20}", i) for i, _o in EL.LASTING.values())
    assert {n: EL.LASTING[n][0] for n in ID} == ID and set(EL.ENDS) == set(OLD) and EL.SHORT_PICKS == ("Darian", "Sawyer", "Eldrin")
    assert "Finley" not in EL.CLOSEST.values()                                           # not chosen: he speaks only where somebody types him
    assert core.DEFAULTS["SHORT_VOICE_D"][0] == "voice_el_v4|Darian" and EL.DEFAULT_VOICE == "Darian" and LK.ready() == LK.ready()


def test_no_screen_message_or_timeline_shows_an_id(seller, tmp_path, setting):
    setting("SHORT_VOICE_D", f"voice_el_v4|{ID['Darian']}"); v = voice_of(script("A"), "SHVA", tmp_path)      # an id he typed himself speaks, and is shown by its name
    assert asked(seller) == [ID["Darian"]]; seller["no"] = {ID["Darian"], EL.LASTING["Lawrence"][0]}; EL._GONE.clear(); refused("Darian")
    voice_of(script("B"), "SHVB", tmp_path); d, sb = long_blends()
    tl = open(VO.narrate(LONG, d, str(tmp_path / "l"), seed="EPV2", speaker_blends=sb).timeline_path, encoding="utf-8").read()
    shown = tl + json.dumps(v["timeline"]) + json.dumps([[r for r in core.store().rows(t)] for t in ("Owner_Actions", "Cost_Log", "Run_Log")])
    assert len(cards()) == 2 and "Darian" in shown and "Lawrence" in shown and not [n for n, (i, _o) in EL.LASTING.items() if i in shown]


def test_a_new_voice_is_a_new_take_and_an_old_one_is_kept_under_its_own_name(seller, tmp_path, setting):
    """What the move costs: a Short already voiced in the old voice is not voiced again; one that waits for its voice pays its take once, in the new one."""
    setting("SHORT_VOICE_D", "voice_el_v4|George"); voice_of(script("A"), "SHVC", tmp_path); n = len(rows("eleven_tts"))
    setting("SHORT_VOICE_D", "voice_el_v4|Darian"); voice_of(script("A"), "SHVC", tmp_path / "b"); assert len(rows("eleven_tts")) == n + 1
    voice_of(script("A"), "SHVC", tmp_path / "c"); assert len(rows("eleven_tts")) == n + 1 and asked(seller) == ["George", ID["Darian"]]
