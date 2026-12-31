"""G2 step 3 (22 Dec 2026): no Short STARTS unless Google's counted balance (GEMINI_FUNDED_USD less what Cost_Log says Google was paid) holds that
Short's whole Google part, the looks at the finished film included - before, a Short begun on an empty balance paid its clips and was never judged.
Else ONE recharge card and no paid call. BUILD_LIST row 27 (24 Dec 2026): an amount he never told holds nothing (it was "no Short starts" until then): Google's own refusal does,
a day at a time - so the tests below stand on a TOLD amount that is used up (SHORT)."""
import datetime as dt, json
import pytest
from tests.test_hitjoin_22dec import T, Started, world, rows      # noqa: F401 (world: the live cells, form D's judge proven, forty judged premises, every ask of the real run)
from whatifs import core, costguard as CG, governor as G, publicdoor as DOOR, settle as SET, shorts2 as SH
from whatifs.org import finance as FIN

DAY = T("2026-12-27 10:00")
SHORT = "0.01"       # told once, and used up

def part(fmt="D"): return FIN.google_part_inr(CG.lines("short", fmt=fmt))
def usd(inr): return inr / (core.S("USD_INR", float) or 117.0)
def told(setting, left):
    """His Sheet: what was loaded with Google, with USD 10 of it spent already."""
    core.store().append("Cost_Log", [{"ts": "2026-11-20T08:00:00Z", "provider": "google", "item": "gemini_pro", "role": "x", "inr": 10 * (core.S("USD_INR", float) or 117.0), "units": 1}])
    core.refresh_spend(); setting("GEMINI_FUNDED_USD", str(10 + left))
def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "recharge"]
def start(w, **k):
    w.now = DAY; n = len(rows())
    try: got = SH.run(publish=False, now=w.now, **k)
    except Started: got = "started"
    return got, len(rows()) - n


def test_a_shorts_google_part_is_its_pictures_its_writing_and_every_look_the_finished_film_included(world):
    by = {l["key"]: l["inr"] for l in CG.lines("short", fmt="D")}
    want = sum(by[k] for k in ("pictures", "writing", "psyche_tags", "stranger", "stranger_ear", "short_hook_score", "film_judge", "short_first_look"))
    assert want <= part() <= want + by.get("voice", 0) + 0.01 and part() > by["pictures"] + by["film_judge"] + by["stranger"]
    assert "hero_clips" not in FIN.GOOGLE_LINES and part() < CG.total(CG.lines("short", fmt="D")) - by["hero_clips"] + 0.01      # what fal and Claude are paid is not in it


def test_a_short_does_not_start_on_a_google_balance_that_cannot_judge_it(world, setting):
    told(setting, usd(part()) - 0.02)
    got, new = start(world)
    assert got != "started" and got["skipped"] == "google_balance" and new == 0, got                  # no row, no paid call
    c = cards(); assert len(c) == 1 and c[0]["dedupe_key"] == "recharge|google" and c[0]["tier"] == "now", c
    assert "no new Short is started" in c[0]["text"] and "https://aistudio.google.com/usage" in c[0]["text"] and "I have recharged" in c[0]["text"], c[0]["text"]
    assert start(world)[0]["skipped"] == "google_balance" and len(cards()) == 1                        # asked again: the same card


def test_the_public_log_says_which_door_and_never_his_balance(world, setting, capsys):
    """23 Dec 2026: the run's log is public; the line of a Short that waits for Google printed what is left there and what one Short costs, at every tick."""
    told(setting, usd(part()) - 0.02); capsys.readouterr(); start(world); out = [l for l in capsys.readouterr().out.splitlines() if "short: not started" in l]
    assert out and not any(ch.isdigit() for ch in out[0].split("not started")[1]) and "Google" in out[0], out
    core.flush_log(); assert any("USD" in str(r.get("message")) and "short: not started" in str(r.get("message")) for r in core.store().rows("Run_Log"))      # his private Sheet keeps the figures


def test_a_balance_that_holds_the_whole_part_starts_the_short(world, setting):
    told(setting, usd(part()) + 0.02)
    assert start(world) == ("started", 1) and cards() == []


@pytest.mark.parametrize("cell", ["", "0"])
def test_an_amount_never_told_starts_the_short_until_google_itself_refuses(world, setting, cell):
    setting("GEMINI_FUNDED_USD", cell); setting("GOOGLE_REFUSED_AT", core.iso(DAY)); got, new = start(world)
    assert got != "started" and got["skipped"] == "google_balance" and new == 0, got
    c = cards(); assert len(c) == 1 and "Google itself said that its balance ran out" in c[0]["text"] and "I have recharged" in c[0]["text"], c
    setting("GOOGLE_REFUSED_AT", ""); assert start(world) == ("started", 1)


def test_the_tick_sends_no_job_for_it_and_he_is_told(world, setting):
    """manage.tick asks may_start('short') before it starts the job on GitHub: the card goes out there, no machine is started."""
    setting("GEMINI_FUNDED_USD", SHORT); world.now = DAY
    ok, why = DOOR.may_start("short")
    assert not ok and why.startswith(DOOR.GOOGLE_WHY) and len(cards()) == 1
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG.tick); assert "raise _NotStarted(why_s)" in src                          # the log says the true reason, not "the film judge is not ready"


def test_his_word_opens_the_door_and_the_card_leaves(world, setting):
    from whatifs import dash as DS, notify as NT
    setting("GEMINI_FUNDED_USD", SHORT); start(world); assert len(cards()) == 1
    ok, note = DS.route("FUNDED|google|12"); assert ok, note
    core.refresh_spend(); SET.run()
    assert [r["status"] for r in cards()] == ["ANSWERED"] and start(world) == ("started", 1)


def test_a_google_call_that_works_does_not_close_a_card_that_is_still_true(world, setting):
    """steward.account_ok closes Google's card at the first answer of any Google model (a grade costs a rupee): with the count short the card would go and
    come again at every tick."""
    from whatifs import steward as STW
    setting("GEMINI_FUNDED_USD", SHORT); start(world); STW._ANSWERED.discard("google")
    STW.account_ok("google"); SET.run()
    assert [r["status"] for r in cards()] == ["OPEN"]
    setting("GEMINI_FUNDED_USD", "500"); STW._ANSWERED.discard("google"); STW.account_ok("google")
    assert [r["status"] for r in cards()] == ["ANSWERED"]


def test_a_seen_card_is_not_sent_again_at_every_tick(world, setting):
    from whatifs import notify as NT
    setting("GEMINI_FUNDED_USD", SHORT); start(world); c = cards()[0]
    assert json.loads(c["buttons"]) == []                                                                  # nothing to tap away: it leaves with its cause
    for h in range(1, 60): DOOR.may_start("short", DAY + dt.timedelta(hours=h))
    assert len(cards()) == 1


def test_a_waiting_voice_and_a_push_order_ask_the_same_door(world, setting, monkeypatch):
    setting("GEMINI_FUNDED_USD", SHORT)
    got, new = start(world, force=True); assert got["skipped"] == "google_balance" and new == 0
    got, new = start(world, rehearse=True); assert got["skipped"] == "google_balance" and new == 0


def test_long_videos_are_not_asked(world, setting):
    setting("GEMINI_FUNDED_USD", SHORT); DOOR.may_start("long"); assert cards() == []


def test_the_switch_off_is_the_old_road(world, setting):
    setting("GEMINI_FUNDED_USD", SHORT); setting("SHORT_GOOGLE_HOLD_ON", "FALSE")
    assert start(world) == ("started", 1) and cards() == []


def test_no_card_says_that_a_stand_in_voice_speaks_when_nothing_is_made():
    from whatifs import steward as STW
    assert "stand-in voice" not in STW.effect("google") and "Short" in STW.effect("google")


@pytest.mark.parametrize("cell", [SHORT, "20"])
def test_its_mail_says_that_it_needs_him(world, setting, cell):
    """The first test life (22 Dec 2026) sent this card as "No action needed: No Short is started ...": only he can act on it, so its subject says so."""
    from whatifs import publish as PUB
    core.store().append("Cost_Log", [{"ts": core.iso(), "provider": "google", "item": "x", "role": "", "inr": 19.5 * 117}]); core.refresh_spend(); setting("GEMINI_FUNDED_USD", cell)
    words = DOOR.google_short("D"); assert words and PUB.mail_state(words[:90], words) == "ask", words[:120]
    assert "no new Short is started" in words[:60]                                                       # the first line his phone shows says what stopped


def test_the_top_up_reminder_says_what_an_empty_google_balance_does():
    """The daily mail still said "the narration uses the free stand-in voice and the checks move to Claude": untrue since the film judge looks through Google alone."""
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG); assert "the checks move to Claude" not in src and 'STW.what_stops("google")' in src
    from whatifs import steward as STW
    assert "no new film or Short is made" in STW.what_stops("google")
