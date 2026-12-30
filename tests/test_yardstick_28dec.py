"""THE NEW SCRIPT READ BLIND BESIDE OUR BEST FILM (28 Dec): the measure is picked by cell, by staying, then by the desk's newest paper; both scripts are cut to one length and read blind by one small reader; the old film winning earns exactly one mend. Made-up stories only (a man and a kettle)."""
import datetime as dt
import json

import pytest
from whatifs import comicwrite as CW, core, yardstick as YS
from whatifs.core import iso, now_utc, store
from tests.test_comicwrite import IDEA, Writer, good


@pytest.fixture(autouse=True)
def _on(setting):
    setting("COMIC_DRAWER", "cutout"); setting("YARDSTICK_ON", "TRUE"); setting("YARDSTICK_FILM", "")


def _lines(tag, n=6, who="hero"):
    return [{"say": f"{tag} words in line {i} of the made up film now", "who": who if i % 3 == 0 else "",
             "place": "the kitchen", "seen": "the kettle", "new": True, "joke": 1 if i % 2 else 0} for i in range(n)]


def _even(ep):
    return sum(map(ord, str(ep))) % 2 == 0          # the spec's rule, worked out here, not by the module


def _ep(parity):
    for i in range(1000):
        ep = f"YS{i}"
        if _even(ep) == parity:
            return ep
    raise AssertionError("no id")


def _reading(finish, new_first, power_new=5, power_old=5, next_new=5, next_old=5, thumbs_new=(2,), lacks="the new one lacks a reason to stay"):
    a_new = new_first
    return {"finish": "A" if (finish == "new") == a_new else "B",
            "thumb_a": list(thumbs_new) if a_new else [], "thumb_b": [] if a_new else list(thumbs_new),
            "power_a": power_new if a_new else power_old, "power_b": power_old if a_new else power_new,
            "next_a": next_new if a_new else next_old, "next_b": next_old if a_new else next_new,
            "lacks": lacks}


class FakeAsk:
    """The yardstick reader and its one mend, faked. readings are handed out in call order."""
    def __init__(self, readings=(), mend=None):
        self.readings = list(readings); self.mend = mend; self.seen = []

    def __call__(self, role, prompt, **kw):
        self.seen.append((kw.get("step"), role, prompt, kw.get("system") or ""))
        if kw.get("step") == "readers" and "FILM A" in prompt:
            return self.readings.pop(0)
        if kw.get("step") == "mend":
            return self.mend(prompt) if callable(self.mend) else self.mend
        raise AssertionError(f"unexpected step {kw.get('step')}")


def _steps(ask):
    return [s for s, _r, _p, _y in ask.seen]


def _run(lines, ep, ask, purse=None, tmp_path=None):
    from whatifs import yardstick as YS
    return YS.run(lines, ep, purse or CW.Purse(ep, spent=lambda e: 0.0), ask, CW.Book(ep, str(tmp_path)))


def _special(fid, script, title="a made up title", yt="ytold1"):
    store().append("Specials", [{"id": fid, "kind": "setfilm", "status": "POSTED", "yt_id": yt, "title": title, "script": script}])


def _script_text(tag, n=6):
    return "\n".join(f"{'HERO' if i % 3 == 0 else 'NARRATOR'}: {tag} words in line {i} of the made up film now" for i in range(n))


def _public(fid, yt, days_ago, avg, views=1000):
    then = now_utc() - dt.timedelta(days=days_ago)
    store().append("Episodes", [{"episode_id": fid, "yt_id": yt, "status": "LIVE", "slot_et": iso(then), "title": f"title of {fid}"}])
    store().append("Analytics", [{"episode_id": fid, "yt_id": yt, "avg_view_pct": str(avg), "views": str(views)}])


# ------------------------------------------------------------------ the measure

def test_measure_by_cell_wins_over_the_best_staying_film():
    from whatifs import yardstick as YS
    setting_film = "SCcell"
    _special(setting_film, _script_text("CELLMARK"))
    _public("SCstay", "ytstay1", 30, 80); _special("SCstay", _script_text("STAYMARK"), yt="ytstay1")
    core.set_setting("YARDSTICK_FILM", setting_film)
    assert YS.measure_id("SCnew1") == setting_film
    assert YS.words_of(setting_film)[0]["say"].startswith("CELLMARK")


def test_measure_by_staying_picks_the_long_public_film_whose_viewers_stayed_best_and_never_itself():
    from whatifs import yardstick as YS
    _public("SClow", "ytlow1", 30, 30); _special("SClow", _script_text("LOWMARK"), yt="ytlow1")
    _public("SCbest", "ytbest1", 30, 76); _special("SCbest", _script_text("BESTMARK"), yt="ytbest1")
    _public("SCyoung", "ytyoung1", 2, 99); _special("SCyoung", _script_text("YOUNGMARK"), yt="ytyoung1")     # under 7 days: never the measure
    assert YS.measure_id("SCnew2") == "SCbest"
    assert YS.measure_id("SCbest") == "SClow"      # a film never competes with itself


def test_measure_by_desk_picks_the_newest_film_the_desks_paper_made():
    from whatifs import yardstick as YS
    _special("SCdeskold", _script_text("DESKOLD"), yt="ytdeskold")
    _special("SCdesknew", _script_text("DESKNEW"), yt="ytdesknew")
    store().append("Stories", [
        {"ts": iso(now_utc() - dt.timedelta(days=9)), "kind": "comicfilm", "id": "SCdeskold",
         "json": json.dumps({"id": "SCdeskold", "desk": "an old paper", "title": "old desk film"})},
        {"ts": iso(now_utc() - dt.timedelta(days=1)), "kind": "comicfilm", "id": "SCdesknew",
         "json": json.dumps({"id": "SCdesknew", "desk": "a new paper", "title": "new desk film"})}])
    assert YS.measure_id("SCnew3") == "SCdesknew"
    assert YS.words_of("SCdesknew")[0]["say"].startswith("DESKNEW")


def test_no_measure_anywhere_skips_the_step_and_makes_no_call(tmp_path):
    lines = _lines("NEWMARK")
    ask = FakeAsk()
    got, result = _run(lines, "SCnew4", ask, tmp_path=tmp_path)
    assert got == lines and result is None and ask.seen == []


def test_words_come_from_a_kept_script_json_too(tmp_path):
    from whatifs import yardstick as YS
    film = "SCjson1"; wd = tmp_path / film; wd.mkdir()
    (wd / "script.json").write_text(json.dumps({"lines": _lines("JSONMARK", 3)}), encoding="utf-8")
    got = YS.words_of(film, work=str(tmp_path))
    assert [l["say"] for l in got] == [l["say"] for l in _lines("JSONMARK", 3)]


# ------------------------------------------------------------------ the reading

def test_order_is_decided_by_the_sum_of_the_new_films_id():
    from whatifs import yardstick as YS
    for ep in ("YS1", "SC20261228", "EP99", "a"):
        assert YS.new_first(ep) == _even(ep)


def test_both_scripts_are_cut_to_the_shorter_length_in_seconds_and_no_title_or_name_of_ours_is_in_the_ask(tmp_path):
    ep = _ep(True)       # even sum: the new one first
    _special("SCold5", _script_text("OLDMARK", 4), title="SECRETOLDTITLE")
    core.set_setting("YARDSTICK_FILM", "SCold5")
    new = _lines("NEWMARK", 10); new[0]["say"] = "NEWMARK opens the made up film right away now"
    ask = FakeAsk([_reading("new", True)])
    got, result = _run(new, ep, ask, tmp_path=tmp_path)
    assert _steps(ask) == ["readers"] and ask.seen[0][1] == CW.ROLE["readers"][1]
    _s, _r, prompt, system = ask.seen[0]
    a_part, b_part = prompt.split("FILM B", 1)
    assert "NEWMARK" in a_part and "OLDMARK" not in a_part        # even: new first, blind
    assert "OLDMARK" in b_part
    import re
    assert len(re.findall(r"^\d+\.", a_part, re.M)) == len(re.findall(r"^\d+\.", b_part, re.M)) == 4   # cut to one length
    for secret in ("SECRETOLDTITLE", "SCold5", ep, "title of SCold5"):
        assert secret not in prompt and secret not in system
    assert got == new and result["finish"] == "new" and result["power_new"] == 5


def test_within_one_point_goes_on_without_a_mend(tmp_path):
    ep = _ep(False)      # old first
    _special("SCold6", _script_text("OLDMARK"), yt="ytold6")
    core.set_setting("YARDSTICK_FILM", "SCold6")
    lines = _lines("NEWMARK")
    ask = FakeAsk([_reading("old", False, power_new=8, power_old=8, next_new=7, next_old=8)])     # one point apart in all
    got, result = _run(lines, ep, ask, tmp_path=tmp_path)
    assert _steps(ask) == ["readers"] and got == lines and result["mended"] is False


def test_the_old_film_finishing_earns_one_mend_and_the_better_version_stays(tmp_path):
    ep = _ep(False)      # old first, both times: only the same order lets the two readings compare
    _special("SCold7", _script_text("OLDMARK"), yt="ytold7")
    core.set_setting("YARDSTICK_FILM", "SCold7")
    lines = _lines("NEWMARK")
    mended_line = dict(lines[1], say="NEWMARK mended line two holds the viewer now")
    ask = FakeAsk([_reading("old", False, power_new=4, power_old=9, next_new=4, next_old=9, lacks="a reason to stay past the middle"),
                   _reading("new", False, power_new=9, power_old=6, next_new=8, next_old=6)],
                  mend={"lines": [{"i": 1, "to": [mended_line]}]})
    got, result = _run(lines, ep, ask, tmp_path=tmp_path)
    assert _steps(ask) == ["readers", "mend", "readers"]      # one mend, one more look, never a second mend
    mend_prompt = ask.seen[1][2]
    assert "a reason to stay past the middle" in mend_prompt                # his lacks and his words go to the mend
    assert got[1]["say"] == mended_line["say"] and result["kept"] == "mended" and result["lacks"] == "a reason to stay past the middle"
    second_prompt = ask.seen[2][2]
    assert "NEWMARK" not in second_prompt.split("FILM B", 1)[0]             # the same order the second time


def test_no_named_line_means_no_mend_call(tmp_path):
    ep = _ep(False)
    _special("SCold8", _script_text("OLDMARK"), yt="ytold8")
    core.set_setting("YARDSTICK_FILM", "SCold8")
    lines = _lines("NEWMARK")
    ask = FakeAsk([_reading("old", False, power_new=3, power_old=9, next_new=3, next_old=9, thumbs_new=())])
    got, result = _run(lines, ep, ask, tmp_path=tmp_path)
    assert _steps(ask) == ["readers"] and got == lines and result["mended"] is False


def test_the_films_own_purse_empty_skips_the_step_before_any_call(tmp_path):
    _special("SCold9", _script_text("OLDMARK"), yt="ytold9")
    core.set_setting("YARDSTICK_FILM", "SCold9")
    lines = _lines("NEWMARK"); ask = FakeAsk([_reading("new", True)])
    purse = CW.Purse("SCnew9", spent=lambda e: 449.0)
    got, result = _run(lines, "SCnew9", ask, purse=purse, tmp_path=tmp_path)
    assert got == lines and result is None and ask.seen == []


# ------------------------------------------------------------------ the book and the switch

def test_the_result_is_on_the_films_record_and_one_line_is_in_the_lesson_book(tmp_path):
    ep = _ep(False)
    _special("SCold10", _script_text("OLDMARK"), yt="ytold10")
    core.set_setting("YARDSTICK_FILM", "SCold10")
    lines = _lines("NEWMARK")
    ask = FakeAsk([_reading("new", False, power_new=9, power_old=6, next_new=8, next_old=5, lacks="nothing much, it holds")])
    _got, result = _run(lines, ep, ask, tmp_path=tmp_path)
    from whatifs import yardstick as YS
    assert result["film"] == "SCold10" and result["finish"] == "new"
    book = YS.book_lines()
    assert book and book[-1].startswith("against our best film:") and "nothing much, it holds" in book[-1]
    assert book[-1] in CW.learned()          # the line the writer reads before the next film
    rows = [r for r in store().rows("Lessons") if str(r.get("lesson") or "").startswith("against our best film:")]
    assert len(rows) == 1 and "SCold10" in str(rows[0].get("evidence") or "")


def test_false_changes_nothing(tmp_path):
    core.set_setting("YARDSTICK_ON", "FALSE")
    _special("SCold11", _script_text("OLDMARK"), yt="ytold11")
    core.set_setting("YARDSTICK_FILM", "SCold11")
    lines = _lines("NEWMARK"); ask = FakeAsk([_reading("new", True)])
    got, result = _run(lines, "SCnew11", ask, tmp_path=tmp_path)
    assert got == lines and result is None and ask.seen == []
    assert not [r for r in store().rows("Lessons") if "against our best film" in str(r.get("lesson") or "")]


def test_the_cells_ship_true_and_empty_and_the_price_lines_stand_at_usual_and_most(setting):
    assert core.DEFAULTS["YARDSTICK_ON"][0] == "TRUE" and core.DEFAULTS["YARDSTICK_FILM"][0] == ""
    assert CW.ROLE["readers"][1] == "story_reader" and CW.ROLE["mend"] == ("story_writer",)     # the small model the readers use; the mend by mend_step's way
    from whatifs import costguard as CG, yardstick as YS
    by = {x["key"]: x for x in CG.paid_steps("long")}
    for k in ("readers", "mend"):      # the steps the yardstick's calls are paid through stand in the film's usual and most
        assert by[f"writing_{k}"]["most_inr"] > by[f"writing_{k}"]["usual_inr"] > 0
    got = YS.prices()
    assert [w for w, _u, _m in got] == ["the blind reading", "the one mend"]
    assert got[0][1] == pytest.approx(CW.inr(CW.STEP_INR["readers"]) / CW.CALLS["readers"]) and got[0][2] > got[0][1]
    assert got[1][1] == pytest.approx(CW.inr(CW.STEP_INR["mend"])) and got[1][2] > got[1][1]


def test_the_full_write_carries_the_result_on_the_films_paper_and_never_holds_it(tmp_path):
    ep = _ep(False)
    _special("SCold12", _script_text("OLDMARK"), yt="ytold12")
    core.set_setting("YARDSTICK_FILM", "SCold12")

    class YardWriter(Writer):
        def __init__(self):
            super().__init__(); self.yard = []

        def __call__(self, role, prompt, **kw):
            if kw.get("step") == "readers" and "FILM A" in prompt:
                self.log.append((role, "yardstick")); self.yard.append(prompt)
                return _reading("old", False, power_new=4, power_old=9, next_new=4, next_old=9, thumbs_new=(2,), lacks="a stronger middle")
            if kw.get("step") == "mend" and "THE YARDSTICK MEND" in (kw.get("system") or ""):
                self.log.append((role, "yardstick_mend"))
                data = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\nWHAT THE READER NAMED", 1)[0])
                line = dict(data[1]); line.pop("i", None); line["say"] = "the man sets the kettle down near window 1 and waits"
                return {"lines": [{"i": 1, "to": [line]}]}
            return super().__call__(role, prompt, **kw)

    w = YardWriter()
    got_ = CW.run(IDEA, ep, ask=w, spent=lambda e: 0.0, work=str(tmp_path))
    yard = got_["paper"]["yardstick"]
    assert yard["film"] == "SCold12" and yard["lacks"] == "a stronger middle"
    assert [s for _r, s in w.log].count("yardstick_mend") == 1
    assert CW.counts(got_["lines"], CW.estimate(got_["lines"])) == []


def test_a_named_line_is_a_line_the_last_one_too_and_only_a_larger_number_is_a_second():
    lines = _lines("NEWMARK", 6)
    assert YS._named(lines, [6]) == [5] and YS._named(lines, [1, 3]) == [0, 2]      # line numbers, the last line too
    assert "seconds" not in YS.ASK and "second" not in YS.VIEWER                    # he is asked for line numbers only


def test_the_lesson_book_gives_two_lines_so_other_lessons_keep_their_room():
    import inspect
    assert inspect.signature(YS.book_lines).parameters["n"].default == 2
