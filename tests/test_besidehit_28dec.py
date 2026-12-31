"""THE BESIDE HIT (28 Dec 2026): one known long hit beside our opening and our highest moment, one look a film, mends in the viewer's own rounds, a note and a lesson, never a hold."""
import time_machine
import copy, json, os
import pytest
from whatifs import core, models as M, comicfilm as CF, comicwrite as CW, paintfilm as PF, viewer as VW
from whatifs import besidehit as BH


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the look is silent beside the one viewer; these tests are of the look itself


def _rows_script(n=2, secs=4.0, light="night"):
    words, clock_lines, rows = [], [], []
    for i in range(n):
        first = len(words)
        for j in range(int(secs * 2)):
            words.append({"w": f"word{j}", "t0": i * secs + j * 0.5, "t1": i * secs + (j + 1) * 0.5})
        clock_lines.append({"first": first, "last": len(words) - 1, "who": "hero"})
        rows.append({"line": i, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "light": light,
                     "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                     "who": [{"person": "hero", "action": "talk", "face": "calm"}, {"person": "Nina", "action": "listen", "face": "calm"}],
                     "things": [{"what": "kettle"}], "insert": None, "beats": [], "wants": "he wants tea", "sound": ""})
    return ({"drawer": "stage", "rows": rows, "lines": [{"say": "one two three four", "who": "hero", "place": "kitchen"} for _ in rows],
             "paper": {}, "rooms": [{"place": "kitchen", "set": "kitchen"}]},
            {"seconds": n * secs, "clock": {"words": words, "lines": clock_lines}, "units": []})


def _watch(channel, vid, title, views, published, length_s=480):
    return {"ts": published, "ring": "small", "channel": f"@{channel}", "channel_id": "UC" + channel.ljust(22, "x"),
            "video_id": vid, "title": title, "length_s": length_s, "age_d": 1, "views": views, "published": published,
            "purged": "", "mark": ""}


EVE, NEW = "2026-12-31T08:00:00Z", "2027-01-01T08:00:00Z"      # Google's prices step on 1 January 2027 (googleprices.STEP): each test below proves both days


@pytest.mark.parametrize("day, most", [(EVE, 4.0), (NEW, 7.0)])      # the same look is Rs 3.4 in 2026 and Rs 6.76 from 1 January: Flash doubles
def test_the_cell_ships_true_and_the_dearest_look_has_its_most_on_both_days(setting, day, most):
    with time_machine.travel(day, tick=True): _cell_and_price(setting, most)


def _cell_and_price(setting, most):
    assert core.DEFAULTS["BESIDE_HIT_ON"][0] == "TRUE" and BH.on()
    setting("BESIDE_HIT_ON", "FALSE"); assert not BH.on()
    setting("BESIDE_HIT_ON", "TRUE"); assert BH.on()
    i, o = M._flash_cells()
    usd = (BH.TOK_IN * i + BH.MAX_TOKENS * o) / 1e6
    assert BH.inr() < most and abs(BH.inr() - round(usd * core.S("USD_INR", float), 2)) < 0.011


def test_the_hit_is_the_freshest_long_hit_inside_its_own_channels_usual_not_raw_views(setting):
    core.store().append("Small_Watch", [_watch("alpha", f"a{k}", "A long film", 250_000 if k else 900_000, f"2026-12-{27 - k:02d}") for k in range(5)]
                        + [_watch("beta", f"b{k}", "Another long film", 80_000 if k else 400_000, f"2026-12-{18 - k:02d}") for k in range(5)])
    hit = BH.hit(now=core.parse_iso("2026-12-28T00:00:00Z"))
    assert hit and hit["video_id"] == "b0" and hit["link"] == "https://www.youtube.com/watch?v=b0", hit


def test_one_look_sends_our_small_file_and_his_link_and_throws_out_a_mend_that_names_his_title(tmp_path, monkeypatch):
    script, v = _rows_script(); script["viewer_strongest"] = [1.5]
    film = tmp_path / "film.mp4"; film.write_bytes(b"0" * 32)
    calls = []
    def fake_gemini(role, system, prompt, mt, t, s, j, **k):
        calls.append({"role": role, "parts": k.get("parts"), "video": k.get("video"), "prompt": prompt, "mt": mt})
        return json.dumps({"opening": {"second": 1, "row": 0, "loses_in": "size on screen", "mend": "Put Maya's big face nearer the camera"},
                           "highest": {"second": 2, "row": 1, "loses_in": "contrast", "mend": "Brighten the face and cut to the hero sooner"}})
    monkeypatch.setattr(M, "_gemini", fake_gemini)
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "Maya's Moving Castle", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: str(film_))
    p = {"id": "BH1", "title": "t", "plan": {}, "flags": {}}
    got = BH.run(p, script, v, str(tmp_path), film=str(film), pay=lambda n: None)
    assert len(calls) == 1
    assert calls[0]["parts"][0]["inlineData"]["mimeType"] == "video/mp4" and calls[0]["video"][0] == "https://www.youtube.com/watch?v=hit12345678"
    assert calls[0]["video"][1] == BH.OPEN_S and calls[0]["role"] == "gem_flash"
    assert len(got["mend"]) == 1 and got["mend"][0]["row"] == 1 and "Maya" not in json.dumps(got["mend"])
    rec = script["beside_hit"]
    assert rec["link"] == "https://www.youtube.com/watch?v=hit12345678" and "seconds" in rec and rec["words"] and "Maya" not in json.dumps(rec)


def test_a_large_film_with_a_small_copy_is_looked_at_and_a_large_copy_is_made_smaller_once(tmp_path, monkeypatch):
    script, v = _rows_script(); script["viewer_strongest"] = [1.5]
    film = tmp_path / "film.mp4"
    with open(film, "wb") as fh: fh.truncate(300 * 1024 * 1024)
    def sized(n):
        path = tmp_path / f"c{n}.mp4"
        with open(path, "wb") as fh: fh.truncate(n * 1024 * 1024)
        return str(path)
    calls, again = [], []
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: calls.append(1) or json.dumps({"opening": {"second": 1, "row": 0, "loses_in": "contrast", "mend": "Brighten the face"}}))
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "A long film", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    six = sized(6); monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: six)
    assert BH.run({"id": "BH2", "title": "t", "plan": {}, "flags": {}}, script, v, str(tmp_path), film=str(film), pay=lambda n: None) and len(calls) == 1
    big = sized(16); monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: big); monkeypatch.setattr(BH, "_smaller", lambda clip, out: again.append(clip) or big)
    assert BH.run({"id": "BH3", "title": "t", "plan": {}, "flags": {}}, script, v, str(tmp_path), film=str(film), pay=lambda n: None) is None and again == [big] and len(calls) == 1


def test_the_stage_mend_goes_through_the_viewers_own_stage_mend_before_the_last_look_and_is_learned(tmp_path, monkeypatch, setting):
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2"); setting("BESIDE_HIT_ON", "TRUE")
    script, v = _rows_script(); wd = tmp_path / "film"; wd.mkdir(); (wd / "film.mp4").write_bytes(b"0" * 32)
    p = {"id": "BHSTAGE", "title": "t", "plan": {}, "flags": {}}
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "mend", lambda *a, **k: None)
    drew = []
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: drew.append(1))
    monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": os.path.join(str(wd), "film.mp4"), "sounded": 1, "missed": [], "sounds": []})
    monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: str(film_))
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "Maya's Moving Castle", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: json.dumps({"opening": {"second": 1, "row": 0, "loses_in": "dark", "mend": "brighter in bright daylight"},
                                                                  "highest": {"second": 6, "row": 1, "loses_in": "face", "mend": "show the face plainly"}}))
    looks = iter([{"mend": [], "lame": [], "strongest": [1.5], "back": []}, {"mend": [], "lame": [], "strongest": [1.5], "back": []}])
    made = CF._viewer(p, script, v, str(wd), measure=lambda *a, **k: next(looks))
    assert made is not None and drew and script["rows"][0]["light"] == "evening" and script["rows"][1]["camera"]["size"] == "face"
    assert p["viewer_rounds"] == 1
    rec = CF.record(p, script, v, {"sounds": [], "missed": []})
    assert rec["beside_hit"]["link"] == "https://www.youtube.com/watch?v=hit12345678"
    lessons = core.store().rows("Lessons")
    assert any(str(r.get("applies_to") or "") == "writer" and "BESIDE HIT" in str(r.get("lesson") or "") for r in lessons)
    assert "bright daylight" not in CW.learned()      # one look at one film is a row on tab Lessons, never a proven lesson with a sign of its own


def test_the_beside_hit_look_runs_when_the_viewer_is_not_paid(tmp_path, monkeypatch, setting):
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2"); setting("BESIDE_HIT_ON", "TRUE")
    script, v = _rows_script(); wd = tmp_path / "film"; wd.mkdir(); (wd / "film.mp4").write_bytes(b"0" * 32)
    p = {"id": "BHSTAGE", "title": "t", "plan": {}, "flags": {}}
    def pays(p_, what, *a, **k):
        if what == "the viewer's looks": raise RuntimeError("money: over the stop")
    monkeypatch.setattr(CF, "_pays", pays)
    monkeypatch.setattr(CF, "mend", lambda *a, **k: None)
    drew = []
    monkeypatch.setattr(CF, "scenes", lambda *a, **k: drew.append(1))
    monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": os.path.join(str(wd), "film.mp4"), "sounded": 1, "missed": [], "sounds": []})
    monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: str(film_))
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "Maya's Moving Castle", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: json.dumps({"opening": {"second": 1, "row": 0, "loses_in": "dark", "mend": "brighter in bright daylight"},
                                                                  "highest": {"second": 6, "row": 1, "loses_in": "face", "mend": "show the face plainly"}}))
    made = CF._viewer(p, script, v, str(wd), measure=lambda *a, **k: pytest.fail("the viewer was measured unpaid"))
    assert made is not None and drew and script["rows"][0]["light"] == "evening" and p["viewer_rounds"] == 1
    assert "beside_hit" in script


def test_a_painted_row_is_mended_with_mend_and_pf_film_and_a_broken_answer_never_holds(tmp_path, monkeypatch, setting):
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "2"); setting("BESIDE_HIT_ON", "TRUE")
    script, v = _rows_script(); script["painted"] = {"fields": {}, "sheets": [], "plans": [], "shots": []}
    wd = tmp_path / "film"; wd.mkdir(); (wd / "film.mp4").write_bytes(b"0" * 32)
    p = {"id": "BHP", "title": "t", "plan": {}, "flags": {}}
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    mends, films = [], []
    monkeypatch.setattr(CF, "mend", lambda p_, s_, ev_, wd_: mends.append(copy.deepcopy(ev_)) or 0.0)
    monkeypatch.setattr(PF, "film", lambda p_, s_, v_, wd_: films.append(1))
    monkeypatch.setattr(CF, "sound", lambda *a, **k: {"path": os.path.join(str(wd), "film.mp4"), "missed": [], "sounds": []})
    monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: str(film_))
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "Maya's Moving Castle", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no answer")))
    looks = iter([{"mend": [{"rows": [0], "why": "dark", "from": 0, "to": 4, "place": "kitchen"}], "lame": [], "strongest": [1.5], "back": []},
                  {"mend": [], "lame": [], "strongest": [1.5], "back": []}])
    made = CF._viewer(p, script, v, str(wd), measure=lambda *a, **k: next(looks))
    assert made is not None and mends and films and "beside_hit" not in script


def _one_second(tmp_path, monkeypatch, first):
    script, v = _rows_script(); script["viewer_strongest"] = [1.5]
    film = tmp_path / "film.mp4"; film.write_bytes(b"0" * 32)
    calls = []
    def fake_gemini(*a, **k):
        calls.append(1)
        return json.dumps(dict({"highest": {"second": 2, "row": 1, "loses_in": "contrast", "mend": "Brighten the face sooner"}}, **({"first_frame": first} if first else {})))
    monkeypatch.setattr(M, "_gemini", fake_gemini)
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "Some Castle", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: str(film_))
    got = BH.run({"id": "BH9", "title": "t", "plan": {}, "flags": {}}, script, v, str(tmp_path), film=str(film), pay=lambda n: None)
    assert len(calls) == 1
    return got, script


def test_a_first_frame_that_asks_nothing_is_one_mend_on_the_first_row(tmp_path, monkeypatch):
    got, script = _one_second(tmp_path, monkeypatch, {"asks": "nothing", "strange": False, "better_s": 7})
    assert [m["row"] for m in got["mend"]] == [0, 1] and got["mend"][0]["mend"].startswith("the first picture asks nothing") and got["mend"][0]["second"] == 7
    assert script["beside_hit"]["first_frame"] == {"why": "the first picture asks nothing", "better_s": 7}


def test_a_strange_first_frame_or_no_answer_to_it_changes_nothing(tmp_path, monkeypatch):
    for first in ({"asks": "why is he in the air", "strange": True, "better_s": 7}, None, {"strange": False, "better_s": 40}, {"strange": False, "better_s": None}):
        got, script = _one_second(tmp_path, monkeypatch, first)
        assert [m["row"] for m in got["mend"]] == [1] and "first_frame" not in script["beside_hit"], first
