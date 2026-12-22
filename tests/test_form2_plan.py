"""FORM E "THE COUNTED EVENT" (22 Dec 2026), task 3: every scene is one whole bought clip (the first scene two), no view is cut out of a clip and nothing is a panned still; the question
stands from 0.0 to the last frame and under it ONE counter runs, drawn every 0.2 s, never stopping, never turning back."""
import copy, re, subprocess
import pytest
from tests.test_form2_form import T1
from whatifs import core, formats as FMT, looks as LK, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

def tl(sc, wps=3.1, head=0.25, gap=0.35, slow=None):
    """A voice timeline as the voice job writes it: one unit a line, its words evenly spread (3.1 words a second and its pauses = 2.9 over the whole Short, inside the form's 2.6 to 3.0); `slow` = {line: seconds it takes}."""
    t, units = head, []
    for i, b in enumerate(sc["beats"]):
        ws = b["line"].split(); d = (slow or {}).get(i, len(ws) / wps); units.append({"text": b["line"], "start": round(t, 3), "end": round(t + d, 3),
            "words": [{"w": w, "s": round(t + d * k / len(ws), 3), "e": round(t + d * (k + 1) / len(ws), 3)} for k, w in enumerate(ws)]}); t += d + gap
    return {"units": units, "duration": round(t - gap + 0.4, 2)}

def planned(sc=T1, **kw):
    with FMT.short_using("E"): return SEAT.shape(SH.plan(sc, tl(sc, **kw), "E"), sc, "E")


def test_every_scene_is_one_whole_clip_and_the_first_is_two():
    pl = planned(); s = pl["shots"]; told = s[:-1]; n = len(T1["beats"])
    assert {x["type"] for x in s} == {"kling"} and {x["src"] for x in told} == {"picture"} and s[-1]["src"] == "loop" and not any(x.get("part") for x in s)      # no still, no view
    assert [x["beat"] for x in told] == [0, 0] + list(range(1, n)) and len(pl["scenes"]) == n and s[0]["start"] == 0.0 and s[-1]["end"] == pl["seconds"]
    a, b = (x["end"] - x["start"] for x in told[:2]); assert abs(a - b) < 0.02 and 2.0 < a < 3.3 and told[0]["picture"] != told[1]["picture"]
    assert sum(1 for x in told if x["start"] < 18.0) >= 5                                                          # five different pictures inside 18 s
    assert all(x["buy"] == LK.clip_s() and 1.0 <= x["slow"] <= SEAT.STRETCH_MAX for x in told) and s[-1]["end"] - s[-1]["start"] <= 4.0


def test_every_picture_has_no_figure_and_carries_its_place_and_what_goes_on():
    told = planned()["shots"][:-1]
    assert all(x["nobody"] is True and x["figure"] is False and x["place"] == T1["place"] and not LK.shows_figure(x) for x in told)
    assert told[0].get("before") is None and told[2]["before"] == T1["beats"][0]["move"] and told[3]["before"] == T1["beats"][1]["move"] and told[2]["doing"] == T1["beats"][1]["move"]
    assert "before" not in told[1]                                                                                # the second picture of the first scene shows the same motion: nothing goes on from elsewhere
    assert "goes on from the clip before: " + T1["beats"][1]["move"] in LK.clip_words(told[3])


def test_a_scene_longer_than_one_clip_may_cover_takes_a_second_clip():
    told = planned(slow={3: 7.4})["shots"][:-1]; three = [x for x in told if x["beat"] == 3]
    assert len(three) == 2 and all(x["type"] == "kling" and x["slow"] <= SEAT.STRETCH_MAX for x in three) and three[0]["picture"] != three[1]["picture"]


def test_the_money_left_never_turns_a_scene_of_e_into_a_still(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "short_clip_s_max", lambda *a: 5.0); assert {x["type"] for x in planned()["shots"]} == {"kling"}      # the money door asks at the plan's own price; it is made whole or not at all


def test_the_question_is_the_title_and_stands_from_the_first_frame_to_the_last():
    pl = planned(); assert pl["promise"] == {"text": T1["title"], "at": 0.0} and pl["top_s"] == pl["seconds"]      # nine words: the six-word cut of the other forms is not for it


def test_the_counter_runs_from_the_first_frame_to_the_last_one_way():
    pl = planned(); c = pl["counter"]; assert c[0]["start"] == 0.0 and c[-1]["end"] == pl["seconds"] and all(a["end"] == b["start"] for a, b in zip(c, c[1:]))
    st = AB.counter_steps(pl); assert st[0][0] == 0.0 and st[-1][1] == pl["seconds"] and all(abs(a[1] - b[0]) < 1e-6 for a, b in zip(st, st[1:])) and max(e - a for a, e, *_ in st) <= 0.2 + 1e-6
    said = ["".join(x[2:]) for x in st]; assert said[0] == "SOUND ARRIVES IN 23:28" and "SOUND ARRIVES IN 0:00" in said and said[-1] == T1["beats"][-1]["count_to"]
    sound = [AB.reading(x)["value"] for x in said if x.startswith("SOUND")]; ash = [AB.reading(x)["value"] for x in said if x.startswith("ASH")]
    assert sound == sorted(sound, reverse=True) and ash == sorted(ash, reverse=True) and len(sound) + len(ash) == len(said) and len(set(sound)) > 60      # it never turns back and never stands


def _lines(path): return [l.split(",", 9) for l in open(path, encoding="utf-8") if l.startswith("Dialogue")]
def _sec(t): h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
def _bare(t): return re.sub(r"\{[^}]*\}", "", t).strip()

@pytest.mark.parametrize("W,H", [(1080, 1920), (360, 640)])
def test_the_words_on_the_screen_question_counter_and_headline(tmp_path, W, H):
    pl = planned(); path = AB.ass(tl(T1), str(tmp_path / "a.ass"), pl, W, H); L = _lines(path); end = pl["seconds"]
    q = [l for l in L if l[3] == "Top"]; assert " ".join(_bare(l[9]) for l in q) == T1["title"].upper() and len(q) == 2 and all(_sec(l[1]) == 0 and _sec(l[2]) >= end for l in q)
    c = [l for l in L if l[3] == "Count"]; assert _sec(c[0][1]) == 0 and abs(_sec(c[-1][2]) - end) < 0.02 and max(_sec(l[2]) - _sec(l[1]) for l in c if re.search(r"\d", _bare(l[9]))) <= 0.215      # its number; its words may have a line of their own that stands
    lab = [l for l in L if l[3] == "Label"]; assert {"767 MPH"} <= {_bare(l[9]) for l in lab} and all(_sec(l[1]) > 4.0 for l in lab)      # the first scene has the question and the counter alone
    ty = pl["type"]; bands = [ty["question_band"], ty["counter_band"], ty["label_band"]]
    assert bands[0][0] >= 0.018 and all(a[1] <= b[0] + 0.006 for a, b in zip(bands, bands[1:])) and bands[-1][1] <= AB.TYPE_TOP[1] + 1e-6 and ty["mark_none"]      # one under the other, above the band that carries no words
    assert not any(l[3] in ("Kept", "Mark", "Stamp") for l in L)


def test_the_counter_is_drawn_in_every_frame_and_read_tall_enough_on_the_made_picture(tmp_path):
    pl = planned(); path = AB.ass(tl(T1), str(tmp_path / "a.ass"), pl, 1080, 1920); out = str(tmp_path / "v.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x507090:s=1080x1920:r=5:d={pl['seconds']}", "-vf", f"ass={path}:fontsdir={AB.fonts_dir()}", "-preset", "ultrafast", out], check=True)
    r = AB.type_report(out, pl, tl(T1)["units"]); assert r["problems"] == [] and r["top_pct"] >= 4.0, r
    (y0, y1), (l0, l1) = pl["type"]["counter_band"], pl["type"]["label_band"]
    for t in (0.0, 9.0, 21.0, pl["seconds"] - 0.3): assert 100 * AB.text_height(AB._frame(out, t, 1080, 1920), int(1920 * y0), int(1920 * y1) + 1) / 1920 >= 3.5, f"no counter at {t:g} s"      # a last count of one digit has few edges for the ruler: 3.5 here, 4 at the first second above
    assert AB.text_height(AB._frame(out, 1.0, 1080, 1920), int(1920 * l0) + 2, int(1920 * l1)) == 0 and AB.text_height(AB._frame(out, 9.0, 1080, 1920), int(1920 * l0), int(1920 * l1) + 1) > 0      # no headline over the first scene, one over the second


def test_the_seat_passes_the_plan_and_names_a_still_a_slow_clip_and_a_counter_with_a_hole():
    pl = planned(); assert SEAT.shape_report(T1, "E", tl(T1)["units"], pl)["problems"] == []
    bad = copy.deepcopy(pl); bad["shots"][4].update(type="still", move="push"); bad["shots"][5]["slow"] = 1.5; bad["counter"][2]["end"] -= 1.0
    said = " | ".join(SEAT.shape_report(T1, "E", tl(T1)["units"], bad)["problems"]); assert "not a whole moving clip" in said and "50% slower" in said and "the counter is not on the screen" in said


def test_a_scene_change_nobody_can_see_is_said_not_held_because_the_place_never_changes(tmp_path):
    """Two of the five model films have no cut at all: a cut of form E that is not seen on the file is a line on the record. A jump nobody planned stays a fault."""
    pl = {"scenes": [{"start": 0.0, "end": 2.0}, {"start": 2.0, "end": 4.0}], "loop_at": 4.0, "seconds": 5.0, "shots": [{"beat": 0, "start": 0.0, "src": "picture"}, {"beat": 1, "start": 2.0, "src": "picture"}]}
    out = str(tmp_path / "one.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x507090:s=90x160:r=30:d=5", out], check=True)
    r = AB.scenes_report(out, pl, "E"); assert r["problems"] == [] and r["unseen"] == 1
    assert any("missing" in p for p in AB.scenes_report(out, pl, "D")["problems"])
    two = str(tmp_path / "two.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x101010:s=90x160:r=30:d=3", "-f", "lavfi", "-i", "color=c=0xf0f0f0:s=90x160:r=30:d=2", "-filter_complex", "concat=n=2", two], check=True)
    assert any("unplanned jump" in p for p in AB.scenes_report(two, pl, "E")["problems"])


def test_a_slow_counter_shows_a_decimal_so_that_it_is_seen_to_run():
    st = AB.counter_steps(planned()); ash = [(a, e, n) for a, e, b, n, c in st if b.startswith("ASH")]; assert (ash[0][2], ash[-1][2]) == ("6.0", "0")
    stood, was = 0.0, None
    for a, e, n in ash:
        since = a if n != was else since; was = n; stood = max(stood, e - since)
    assert stood <= 1.0, stood                                                                                 # six hours over fifteen seconds: as whole hours one number stood for three seconds
    assert all(":" in n for a, e, b, n, c in st if b.startswith("SOUND"))                                         # a clock stays a clock
