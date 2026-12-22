"""JOB 30 E5 - HIS PICKS of 18 Dec 2026 for form D, and the two rules. The picks: look B; the voice ElevenLabs George (its own word timings kept
for the captions); the clip kind clip_heygen_768_5s; the maker of the pictures without the figure BY DATE - pic_google in December 2026, but
pic_plain for the rest of December once a form-D Short after the first three is planned with fewer than 12 moving shots; pic_plain in January
2027; pic_google from 1 February 2027. The living HeyGen rung of MODEL_LADDERS is 0.175, never lower. The two rules: form D's writer aims at the
film judge's words a second, and a clip is never slowed past 30% - a first line longer than its clip takes a second shot instead. Fake mode."""
import copy, datetime as dt, json, math, os
import pytest
from tests.test_s1d_look import SC
from tests.test_s1d_plan import _plan
from whatifs import core, clips as CL, eleven as EL, filmjudge as FJ, formats as FMT, looks as LK, manage as MG, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

UTC = dt.timezone.utc
HEY = "heygen/heygen-video/image-to-video"


def at(y, m, d, h=12): return dt.datetime(y, m, d, h, tzinfo=UTC)


def _settings(): return {r.get("key"): r.get("value") for r in core.store().rows("Settings")}


def _plan_with(moving, still=20):
    """A form-D plan with `moving` shots of paid clips and `still` moved pictures (only what the count reads)."""
    return {"format": "D", "shots": [{"type": "kling"}] * moving + [{"type": "still"}] * still}


# ---------------------------------------------------------------------------------------------------------------- the shipped values
def test_his_picks_are_what_ships():
    want = {"SHORT_LOOK": "B", "SHORT_VOICE_D": "voice_el_v4|Darian", "SHORT_CLIP_KIND": "clip_heygen_768_5s", "SHORT_PLAIN_KIND": "pic_google"}
    for cell, v in want.items(): assert core.DEFAULTS[cell][0] == v and core.S(cell) == v, cell
    assert LK.voice_pick() == ("voice_el_v4", "Darian") and "George" in EL.ENDS and "George" in core.DEFAULTS["SHORT_VOICE_D"][1]      # LASTING VOICES (22 Dec 2026, BY DESIGN): his pick George ends on 31 December; his ear picked Darian
    assert json.loads(core.DEFAULTS["SHORT_PLAIN_BY_MONTH"][0]) == {"2027-01": "pic_plain"}
    assert json.loads(core.DEFAULTS["SHORT_PLAIN_UNDER_MOVING"][0]) == {"2026-12": 12} and core.DEFAULTS["SHORT_PLAIN_SINCE"][0] == ""
    assert LK.FIRST_D == 3


def test_darian_speaks_and_elevenlabs_own_word_timings_are_kept(monkeypatch, tmp_path, setting):
    """The voice job of a form-D Short speaks as Darian on ElevenLabs, and every line's word times are the service's OWN (none measured again)."""
    monkeypatch.setattr(EL, "env", lambda name: "set" if name == "FAL_KEY" else "")      # the paid engine in use (its offline stand-in answers)
    sent = []; call = EL._call
    monkeypatch.setattr(EL, "_call", lambda mid, args: (sent.append(dict(args)), call(mid, args))[1])
    wd = str(tmp_path / "g"); os.makedirs(wd)
    with FMT.short_using("D"): v = SH.voice(SC, "SHE5G", wd)
    assert sent and {a["voice"] for a in sent} == {EL._voice_id("Darian")}, {a.get("voice") for a in sent}
    assert all(a.get("timestamps") is True for a in sent)                                  # the service is asked for its word timings
    tl = v["timeline"]; al = tl["align"]; units = tl["units"]
    assert tl["engine"] == "eleven" and set(tl["eleven_voices"].values()) == {"Darian"}, (tl["engine"], tl.get("eleven_voices"))
    assert set(al) == {"eleven"} and al["eleven"] == len(units), al                         # every line placed by ElevenLabs' own timings - none by a second measuring
    assert all(u.get("words") for u in units)                                              # ... and the captions' words carry them


# ---------------------------------------------------------------------------------------------------------------- the plain maker, by date
def test_the_maker_of_the_shots_without_the_figure_follows_the_date(monkeypatch, setting, tmp_path):
    for t, want in ((at(2026, 12, 18), "pic_google"), (at(2026, 12, 31, 23), "pic_google"), (at(2027, 1, 1, 0), "pic_plain"), (at(2027, 1, 31, 23), "pic_plain"),
                    (at(2027, 2, 1, 0), "pic_plain"), (at(2027, 7, 1), "pic_plain")):      # MOVED BY FOREVER 6 (22 Dec 2026): January's entry stands until another one
        assert LK.plain_kind(t) == want, t
    # every reader asks by the clock: the buyer of a figure-free picture, its price before it is bought, form D's readiness
    setting("SHORT_SHEET_FILE", str(tmp_path / "sheet.png"))
    for t, want in ((at(2026, 12, 20), "pic_google"), (at(2027, 1, 10), "pic_plain"), (at(2027, 2, 3), "pic_plain")):
        monkeypatch.setattr(core, "now_utc", lambda t=t: t)
        from whatifs import samplekinds as SK
        assert LK.plain_kind() == want and LK.usd(False) == float(SK.KINDS[want]["bound"]) and LK.ready() == "", t
    # a kind he typed in the cell wins over every month; a month's entry that names no maker is not followed
    setting("SHORT_PLAIN_KIND", "pic_plain"); assert LK.plain_kind(at(2026, 12, 20)) == "pic_plain" and LK.plain_kind(at(2027, 2, 3)) == "pic_plain"
    setting("SHORT_PLAIN_KIND", "pic_google"); setting("SHORT_PLAIN_BY_MONTH", '{"2027-01": "pic_nobody"}'); assert LK.plain_kind(at(2027, 1, 10)) == "pic_google"
    setting("SHORT_PLAIN_BY_MONTH", "not json"); assert LK.plain_kind(at(2027, 1, 10)) == "pic_google"


def test_in_december_a_later_short_under_12_moving_shots_turns_the_maker_for_the_rest_of_the_month(setting):
    t = at(2026, 12, 22)
    assert LK.moving_shots(_plan_with(11)) == 11 and LK.moving_shots({"shots": [{"type": "kling", "src": "same"}, {"type": "kling", "src": "loop"}, {"type": "still"}]}) == 2
    # the first three form-D Shorts turn nothing, however few their moving shots
    for made in (0, 1, 2): assert LK.note_moving(_plan_with(3), made, t) is None
    assert core.S("SHORT_PLAIN_SINCE") == "" and LK.plain_kind(t) == "pic_google"
    # after them: 12 moving shots turn nothing; 11 do - from that moment to the end of December, this Short's own pictures included
    assert LK.note_moving(_plan_with(12), 3, t) is None and LK.plain_kind(t) == "pic_google"
    assert LK.note_moving(_plan_with(11), 3, t) == 11
    stamp = core.S("SHORT_PLAIN_SINCE"); assert stamp.startswith("2026-12-22T") and "11" in stamp
    assert LK.plain_kind(t) == "pic_plain" and LK.plain_kind(at(2026, 12, 31, 23)) == "pic_plain"
    assert LK.note_moving(_plan_with(2), 5, at(2026, 12, 25)) is None and core.S("SHORT_PLAIN_SINCE") == stamp      # written once a month
    assert LK.plain_kind(at(2027, 1, 5)) == "pic_plain" and LK.plain_kind(at(2027, 2, 1, 0)) == "pic_plain"        # January by its own entry; FOREVER 6: it stands after it too
    # a month without an entry in SHORT_PLAIN_UNDER_MOVING turns nothing (February); a Short of another form never does
    setting("SHORT_PLAIN_SINCE", ""); setting("SHORT_PLAIN_BY_MONTH", "")
    assert LK.note_moving(_plan_with(2), 9, at(2027, 2, 10)) is None and LK.plain_kind(at(2027, 2, 10)) == "pic_google"
    assert LK.note_moving(dict(_plan_with(2), format="B"), 9, t) is None and core.S("SHORT_PLAIN_SINCE") == ""


def test_the_run_notes_the_moving_shots_before_the_pictures_are_priced():
    """The call stands in the run between the short gate and the plan's estimate, with the count of form-D Shorts made (shorts2.d_made)."""
    src = open(SH.__file__, encoding="utf-8").read()
    a, b = src.index("LK.note_moving(pl, d_made(), now)"), src.index("est2 = est_inr(fmt, pl)")
    assert 0 < a < b and src.count("LK.note_moving(") == 1
    rows = [{"kind": "short", "format": "D", "made": "2026-12-21T02:00:00Z"}, {"kind": "short", "format": "D", "made": ""}, {"kind": "short", "format": "B", "made": "2026-12-20T02:00:00Z"}]
    assert SH.d_made(rows) == 1


# ---------------------------------------------------------------------------------------------------------------- the living rung's price
def test_the_living_heygen_rung_is_fals_true_price_never_lower():
    lad = json.loads(core.DEFAULTS["MODEL_LADDERS"][0]); rung = next(e for e in lad["living"] if e["id"] == HEY)
    row = next(r for r in json.loads(core.DEFAULTS["CLIP_MODELS"][0]) if r["id"] == HEY)
    assert rung["usd"] == 0.175 and rung["usd"] >= 5 * CL.usd_s(row) - 1e-9 and rung["usd"] == float(core.DEFAULTS["PRICE_LIVING_USD"][0])
    assert MG.LADDER_LIVING_NEW == rung["usd"] and MG.LADDER_LIVING_NEW >= 0.175 and core.DEFAULTS["LADDERPRICE_FLIPS_DONE"][0] == ""


def test_the_one_time_move_prices_his_live_living_rung_once(monkeypatch):
    said = []; monkeypatch.setattr(MG, "log", lambda m, *a, **k: said.append((m, a)))
    old = json.loads(core.DEFAULTS["MODEL_LADDERS"][0]); next(e for e in old["living"] if e["id"] == HEY)["usd"] = 0.10
    core.set_setting("MODEL_LADDERS", json.dumps(old)); core.set_setting("LADDERPRICE_FLIPS_DONE", "")
    assert MG.ladderprice_upgrade(core.store()) == ["MODEL_LADDERS"]
    now = json.loads(_settings()["MODEL_LADDERS"]); want = copy.deepcopy(old); next(e for e in want["living"] if e["id"] == HEY)["usd"] = 0.175
    assert now == want                                                                     # that rung alone; every other rung and role as it was
    stamp = _settings()["LADDERPRICE_FLIPS_DONE"]; assert stamp.strip()
    core.set_setting("MODEL_LADDERS", json.dumps(old))                                    # a second call changes nothing
    assert MG.ladderprice_upgrade(core.store()) == [] and json.loads(_settings()["MODEL_LADDERS"]) == old and _settings()["LADDERPRICE_FLIPS_DONE"] == stamp
    # another figure under the true price: left, and named in ONE WARN line; a dearer figure, or the new one: left without a word
    for usd, lines in ((0.12, 1), (0.3, 0), (0.175, 0)):
        other = copy.deepcopy(old); next(e for e in other["living"] if e["id"] == HEY)["usd"] = usd
        core.set_setting("MODEL_LADDERS", json.dumps(other)); core.set_setting("LADDERPRICE_FLIPS_DONE", ""); del said[:]
        assert MG.ladderprice_upgrade(core.store()) == [] and json.loads(_settings()["MODEL_LADDERS"]) == other
        assert len([m for m, a in said if HEY in m and "WARN" in a]) == lines, (usd, said)
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: ladderprice_upgrade(st)") == 2      # setup and the tick, as the other one-time moves


# ---------------------------------------------------------------------------------------------------------------- rule 1: the writer's words a second
def test_form_ds_writer_aims_at_the_film_judges_words_a_second(monkeypatch):
    slow, fast = FJ.GATES["words_per_s"]; lo, hi = FMT.short_len("D")
    assert (slow, fast) == (2.6, 3.2) and (lo, hi) == (45.0, 75.0)
    band = FMT.word_band("D"); assert band == (math.ceil(lo * fast), int(hi * slow)) == (144, 195)
    # every count of the band, spoken at any pace the judge passes, is a Short of the judge's length
    for n in band:
        for wps in (slow, fast): assert FJ.GATES["length_s"][0] <= n / wps <= FJ.GATES["length_s"][1], (n, wps)
    assert f"about {band[0]} to {band[1]} words" in FMT.short_brief("D")                   # the writer is told it
    # the seat's one fix holds a script outside it, and not one inside it
    def script(n):
        sc = copy.deepcopy(SC); words = " ".join(str(b["line"]) for b in sc["beats"]).split(); per = max(1, n // len(sc["beats"]))
        for i, b in enumerate(sc["beats"]): b["line"] = " ".join((words * 9)[i * per:(i + 1) * per]).rstrip(".,") + "."
        return sc
    def count_said(issues): return [x for x in issues if "words, about" in x]
    assert count_said(SEAT.script_issues(script(120), "D")) and count_said(SEAT.script_issues(script(230), "D"))
    assert not count_said(SEAT.script_issues(script(168), "D"))
    # READ from the judge's table, no copy: another band there is another band here
    monkeypatch.setitem(FJ.GATES, "words_per_s", (2.8, 3.0)); assert FMT.word_band("D") == (135, 210) and "about 135 to 210 words" in FMT.short_brief("D")
    monkeypatch.setitem(FJ.GATES, "words_per_s", (1.0, 4.0)); assert FMT.word_band("D") == (int(45 * 2.5), int(75 * 2.5))      # no count fits every pace: the middle of the band
    # every other form: as before, by SHORT_WPS
    wps = SEAT._wps(); blo, bhi = FMT.short_len("B"); assert FMT.word_band("B") == (int(blo * wps * 0.9), int(bhi * wps * 0.85))
    assert FMT.word_band("B", wps, (0.8, 1.0)) == (int(blo * wps * 0.8), int(bhi * wps))


# ---------------------------------------------------------------------------------------------------------------- rule 2: never slowed past 30%
def _stretched(tl, first_s):
    """The timeline with its first line made `first_s` seconds long (every later word moved by the same amount)."""
    from whatifs.voice import parse_script
    tl = copy.deepcopy(tl); units = tl["units"]; n0 = len(parse_script(f"[{FMT.SHORT_VOICE}] {SC['beats'][0]['line']}"))
    add = first_s - (float(units[n0 - 1]["end"]) - float(units[0]["start"]))
    for k, u in enumerate(units):
        if k >= n0: u["start"] = round(float(u["start"]) + add, 3)
        if k >= n0 - 1: u["end"] = round(float(u["end"]) + add, 3)
    tl["duration"] = round(float(tl.get("duration") or units[-1]["end"]) + add, 2)
    return tl


def test_a_first_line_longer_than_its_clip_takes_a_second_shot(tmp_path, setting):
    setting("SHORT_MOTION_ON", "FALSE")      # MOVED BY P1 (22 Dec): E5's own cut stands with the switch off; with it on every long opening scene is cut (tests/test_p1_open.py)
    setting("SHORT_SIGHTS_ON", "TRUE"); wd = str(tmp_path / "p"); os.makedirs(wd)
    assert SEAT.STRETCH_MAX == 1.3 and LK.clip_s() == 5.0
    with FMT.short_using("D"):
        tl = SH.voice(SC, "SHE5P", wd)["timeline"]
        seen = set()
        for first_s in (4.0, 5.5, 6.8, 9.0, 12.5):
            pl = AB.plan(SC, _stretched(tl, first_s), "D"); shots = [s for s in pl["shots"] if s.get("src") != "loop"]
            scene_s = float(pl["scenes"][0]["end"]) - float(pl["scenes"][0]["start"])      # the first line's scene: its words and half the pause after them
            first = [s for s in shots if s["beat"] == 0]; own = [s for s in first if s["src"] == "picture"]      # the shots of the first line that have a picture of their own
            slow = max(float(s.get("slow") or 1.0) for s in pl["shots"] if s["type"] == "kling")
            assert slow <= SEAT.STRETCH_MAX + 1e-6, (first_s, slow)                           # NO clip of the plan is slowed past 30%
            assert own[0]["type"] == "kling" and own[0]["buy"] == 5.0                       # the first line opens on its paid clip, always
            seen.add(scene_s <= 5.0 * SEAT.STRETCH_MAX)
            if scene_s <= 5.0 * SEAT.STRETCH_MAX: assert len(own) == 1 and own[0]["slow"] == round(max(1.0, scene_s / 5.0), 4), (first_s, own)      # a clip that covers its line: one shot, as before
            else:
                assert len(own) == 2, (first_s, own)                                        # a longer first line: a SECOND shot instead of a slower clip
                assert own[0]["slow"] == 1.0 and abs(float(own[1]["start"]) - float(own[0]["start"]) - 5.0) < 0.02      # the clip at its own speed, then the cut
                assert own[1]["picture"] == own[0]["picture"] + AB.SECOND_SHOT and own[1]["i"] != own[0]["i"]             # a new picture of the same scene
            assert len(pl["scenes"]) == len(SC["beats"]) and pl["scenes"][0]["start"] == 0.0     # one scene a beat, two shots or one
            assert all("_beat" not in s for s in pl["scenes"])
            assert not [p for p in AB.pace_report(pl, "D")["problems"] if "slower" in p]
        assert seen == {True, False}                                                        # both sides of the rule were walked


def test_a_plan_with_a_clip_slowed_past_30_percent_is_held_before_any_picture(tmp_path, setting):
    pl, _units = _plan(SC, "SHE5S", tmp_path, setting)
    assert not [p for p in AB.pace_report(pl, "D")["problems"] if "slower" in p]
    k = next(i for i, s in enumerate(pl["shots"]) if s["type"] == "kling" and s.get("src") == "picture")
    bad = copy.deepcopy(pl); bad["shots"][k]["slow"] = 1.36
    said = [p for p in AB.pace_report(bad, "D")["problems"] if "slower" in p]
    assert said == ["a clip is played 36% slower than it was made (never more than 30%)"], said
    assert [p for p in SEAT.shape_report(SC, "D", plan=bad)["problems"] if "slower" in p]      # the seat's shape report carries it to the short gate
    ok = copy.deepcopy(pl); ok["shots"][k]["slow"] = 1.3; assert not [p for p in AB.pace_report(ok, "D")["problems"] if "slower" in p]
