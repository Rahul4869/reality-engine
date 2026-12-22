"""Batch 2 (22 Dec 2026): what only the join of the launch slate and the beat sheet can break, and the live cell of the first sentence's end moved where a Short starts."""
import datetime as dt
import json, os
import pytest
from whatifs import beat as BEAT, core, formats as FMT, manage as MG, shorts2 as SH
from tests.test_first_pictures import approved, _made, _sha      # noqa: F401  (approved: a fixture)
from tests.test_beat_22dec import SC


# ------------------------------------------------------------------ the voice step: take() has two joins in it (beat's folder of the second take, desk 2's one-voice rule)
def test_one_shorts_voice_is_made_in_fake_mode_both_takes_of_it(tmp_path, monkeypatch, setting):
    """The real voice() with the real narrate(), nothing stood in: a name take() does not know any more fails HERE, before any Short's job. The second take is asked for as
    the beat sheet asks for it (a pace over its band), so both roads through take() run."""
    asked = []; real = BEAT.retake
    def retake(vo, again, band, ep): v2 = again(); asked.append((vo, v2)); return real(vo, lambda: v2, band, ep)
    monkeypatch.setattr(BEAT, "retake", retake); setting("SHORT_BEAT_ON", "TRUE"); setting("SHORT_GAP_MAX_S", core.DEFAULTS["SHORT_GAP_MAX_S"][0])
    with FMT.short_using("D"): v = SH.voice(json.loads(json.dumps(SC)), "SHJOINV", str(tmp_path))
    assert v["seconds"] > 0 and os.path.getsize(v["wav"]) > 1000 and v["timeline"]["units"][0]["text"], v
    (a, b), = asked; assert os.path.isfile(a.wav_path) and os.path.isfile(b.wav_path) and a.wav_path != b.wav_path      # the second take never writes over the first


# ------------------------------------------------------------------ the first picture: one he approved is never looked at as a stranger sees it, nor made again
def test_the_beat_sheet_never_touches_an_approved_first_picture(tmp_path, monkeypatch, setting, approved):
    pic, write = approved; setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_BEAT_ON", "TRUE"); asked = []
    monkeypatch.setattr(BEAT, "look", lambda *a, **k: asked.append(a) or {"ok": False, "seen": "a street", "moment": "before", "size": "under a quarter"})
    eye = lambda *a, **k: {"shows": True, "clean": True, "why": ""}
    bought, _, _, err = _made(tmp_path, monkeypatch, setting, write(), "SHJOINP", first=SH.slate_picture("1-thundercloud"), eye=eye); assert err is None, err
    assert asked == [] and 0 not in [b["i"] for b in bought]
    from tests import test_s1d_look as LT
    assert _sha([c for c in LT.CLIPS if c["i"] == 0][0]["start"]) == _sha(pic)


# ------------------------------------------------------------------ the live cell: 3 stands on his Sheet as a value, so the new default does nothing by itself
def _start(monkeypatch):
    """One Short started as the first one after his Resume and the trial Short are (shorts2.run), up to its topic: what the cells say by then."""
    from whatifs import launch as LA, publicdoor as DOOR
    seen = []; monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(LA, "lock_state", lambda: "off")
    monkeypatch.setattr(SH, "pick_topic", lambda *a, **k: seen.append((core.S("SHORT_HOOK_BY_S"), core.S("SHORT_HOOK_WORDS_AIM"))))
    r = SH.run(force=True, publish=False); assert r.get("skipped") == "no topic", r
    return seen


@pytest.mark.parametrize("paused", ["TRUE", "FALSE"])
def test_a_short_that_starts_before_the_daily_pass_already_has_the_new_limit(monkeypatch, setting, paused):
    for k, v in (("SHORT_HOOK_BY_S", "3"), ("SHORT_HOOK_WORDS_AIM", "8"), ("BEAT_FLIPS_DONE", ""), ("PAUSED", paused)): setting(k, v)
    assert _start(monkeypatch) == [("3.6", "10")] and core.S("BEAT_FLIPS_DONE")
    setting("SHORT_HOOK_BY_S", "3"); assert _start(monkeypatch) == [("3", "10")]                    # once: a 3 typed after the move is his


def test_a_limit_he_typed_is_left_and_a_move_that_fails_never_stops_the_short(monkeypatch, setting):
    for k, v in (("SHORT_HOOK_BY_S", "4"), ("SHORT_HOOK_WORDS_AIM", "9"), ("BEAT_FLIPS_DONE", "")): setting(k, v)
    assert _start(monkeypatch) == [("4", "9")] and core.S("BEAT_FLIPS_DONE").endswith("none")
    setting("BEAT_FLIPS_DONE", ""); monkeypatch.setattr(MG, "beat_upgrade", lambda st: 1 / 0); assert _start(monkeypatch) == [("4", "9")]


# ------------------------------------------------------------------ the month's money: the moving opening's share reads batch 1's own list of the kinds a judge can pass
def test_the_months_money_is_kept_for_one_long_video_not_four(monkeypatch):
    from whatifs import governor as G, publicdoor as DOOR
    monkeypatch.setattr(DOOR, "LEGACY", False); now = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)      # January 2027: five Saturdays, four long videos at most
    assert DOOR.JUDGED_KINDS == ("short",) and G.long_kept(now) == 1                                # the list as batch 1 ships it, nothing put in its place
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long")); assert G.long_kept(now) == 4
