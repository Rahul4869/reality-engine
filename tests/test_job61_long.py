"""JOB 61 (24 Dec 2026): the first long film from its paper, BRIEFS/LONG_ONE_V2.md, and its price by the pipeline's own lines. Offline only, nothing is paid (WI_FAKE=1)."""
import json, os, re
import pytest
from whatifs import setfilm as SF, setjudge as SJ, setplan as SPL, storyshort as ST

PAPER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "BRIEFS", "LONG_ONE_V2.md")
WHO = {"N": "NARRATOR", "MAYA": "MAYA", "MOTHER": "MUM", "YOU": "YOU"}
CHANGED = {      # what stands above the table and changes its words (TO CHANGE WHEN IT IS WRITTEN AS CODE; the desk's check that each film opens on its own)
    "You hold your breath. The whole world stops.": ["You hold your breath, and the world stands still."],
    "Six wishes got you here. And one lost sock.": ["Six wishes got you here."],
    "Last Sunday. Two orange socks. One shoe: Biscuit got the other in March.": ["Last Sunday."],
    "All but one orange sock. The other one is gone.": ["All but one orange sock. The other one is gone. And one shoe: Biscuit got the other in March."],
    "Whatever you order gets done. You order a pool in the office.": ["Whatever you order gets done. You order a pool in the office.", "You also order everybody to subscribe. Yes, you too."]}      # ONE ASK: directly after the pool


@pytest.fixture(scope="module")
def p():
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: return SPL.read(json.load(f))

def paper_lines():
    out = []
    with open(PAPER, encoding="utf-8") as f:
        for row in f:
            cells = [c.strip() for c in row.strip().strip("|").split(" | ")]
            if len(cells) == 4 and re.fullmatch(r"[\d.]+-[\d.]+", cells[0]):
                for who, say in re.findall(r'\b(N|MAYA|MOTHER|YOU) "([^"]+)"', cells[1]): out += [(WHO[who], x) for x in CHANGED.get(say, [say])]
    return out


def test_every_word_of_the_paper_is_spoken_in_its_order_and_nothing_else(p):
    said = [(l["who"], l["say"]) for b in p["film"]["script"]["beats"] for l in b["lines"]]
    assert len(paper_lines()) > 100 and said == paper_lines()

def test_its_ten_chapters_are_the_papers_nine_parts_with_saturday_in_two(p):
    names = [x["name"] for x in p["film"]["parts"]]; ch = SPL.record(p)["chapters"]
    assert names[0] == "Ten children and one breath" and names[6:8] == ["Saturday: one breath", "Saturday: ten more"] and names[-1] == "The other sock" and len(ch) == 10 and SJ.chapters(ch, SPL.planned(p["film"]["script"])[-1]["end"]) == []

def test_it_asks_the_viewer_for_exactly_one_thing_where_the_paper_says(p):
    fs = p["film"]["script"]; sec = SPL.planned(fs)[-1]["end"]; got = SPL.asks(fs)
    assert [w for _t, _k, w in got] == ["You also order everybody to subscribe. Yes, you too."] and SPL.ASK_AT[0] * sec <= got[0][0] <= SPL.ASK_AT[1] * sec
    k = got[0][1]; assert [l["say"] for l in fs["beats"][k - 2]["lines"]] == ["Whatever you order gets done. You order a pool in the office."] and fs["beats"][k - 1]["shots"][0]["same"]      # the pool's picture again: nothing is bought for it
    assert not any(ST.NO_ASK.search(x["start"]) for x in ST.shots(fs)) and "ask" not in {c for c, _s in SPL.faults(p)}

def test_a_written_film_with_no_ask_or_two_asks_is_refused_and_its_writer_is_told(p):
    fs = p["film"]["script"]; k = SPL.asks(fs)[0][1]; beats = [dict(b, lines=[dict(l) for l in b["lines"]]) for b in fs["beats"]]
    none = dict(p, film=dict(p["film"], tries=1, script=dict(fs, beats=beats[:k - 1] + [dict(beats[k - 1], lines=[dict(beats[k - 1]["lines"][0], say="The old boss writes it down.")])] + beats[k:])))
    two = dict(p, film=dict(p["film"], tries=1, script=dict(fs, beats=beats[:-1] + [dict(beats[-1], lines=beats[-1]["lines"] + [dict(beats[-1]["lines"][0], say="Subscribe for more.")])])))
    late = dict(p, film=dict(p["film"], script=dict(fs, beats=beats[:k - 1] + [dict(beats[k - 1], lines=[dict(beats[k - 1]["lines"][0], say="The old boss writes it down.")])] + beats[k:-1] + [dict(beats[-1], lines=beats[-1]["lines"] + [dict(beats[-1]["lines"][0], say="Subscribe for more.")])])))
    assert "ask" in {c for c, _s in SPL.faults(none)} and "ask" in {c for c, _s in SPL.faults(two)} and "ask" in {c for c, _s in SPL.faults(late)}
    assert "ONE ASK: exactly one line of the NARRATOR" in SPL._fill(SPL.SCRIPT) and "ask" not in SPL.SOFT

def test_the_price_is_at_most_45_pictures_and_12_clips_inside_rs_976_by_its_own_lines_with_the_real_voice_and_januarys_prices(p, capsys, monkeypatch):
    """Priced as it will be made: with the Shorts' paid voice (ElevenLabs through fal: FAL_KEY) and on and after 1 Jan 2027, when Google's Flash price steps up (models._flash_cells). At 45 pictures it would be Rs 980:
    so it buys 43 (two shots stand on an earlier picture), never more than the recipe."""
    import datetime as dt, time_machine
    monkeypatch.setenv("FAL_KEY", "made-up"); fs = p["film"]["script"]; sec = SPL.planned(fs)[-1]["end"]; lines = []
    for when in (dt.datetime(2026, 12, 26, 10, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 2, 10, tzinfo=dt.timezone.utc)):
        with time_machine.travel(when, tick=False):
            got = SF.price(len(SPL.drawn(fs)), len(SPL.clips(fs)), sec, SF._shown(p, sec), writing=False); lines.append((when.date(), got))
            assert got["machine_usd"] == 0.0 and got["inr"] <= 976.0 == float(SF.S("SET_COST_MAX_INR", float)) and "money" not in {c for c, _s in SPL.faults(p)}, got
            assert abs(sum(got["lines"].values()) - got["inr"]) < 0.15 and set(got["lines"]) == {"pictures", "clips", "looks at them", "voices", "judge", "script"}
    assert SPL.RECIPE == (45, 12) and len(SPL.drawn(fs)) <= 45 and len(SPL.clips(fs)) == 12
    with capsys.disabled():
        for d, got in lines: print(f"\nset one on {d}, its price by line:", ", ".join(f"{k} Rs {v:.1f}" for k, v in got["lines"].items()), f"= Rs {got['inr']:.1f}")

def test_its_12_clips_are_where_a_face_or_a_body_must_act(p):
    fs = p["film"]["script"]; xs = ST.shots(fs)
    assert all(xs[k - 1]["figures"] and xs[k - 1]["hero"] for k in SPL.clips(fs)) and SPL.clips(fs)[0] == 1
    said = [" ".join(l["say"] for l in fs["beats"][c["beat"] - 1]["lines"]) for c, x in zip(SPL.planned(fs), xs) if x["clip"]]
    assert "Took you a week." in said and "Maya did. Hello." in said and any(s.startswith("You knock.") for s in said)

def test_every_shot_that_is_not_bought_stands_on_a_bought_picture_or_on_two_shorts(p):
    fs = p["film"]["script"]; xs = ST.shots(fs); bought = set(SPL.drawn(fs))
    for k, x in enumerate(xs, 1):
        assert k in bought or x["beside"] or ST.base(fs, k) in bought, k
        if x.get("take") in ("again", "held") or x["back"]: assert xs[x["same"] - 1]["clip"], k      # a clip again, held or backwards is one that is bought
    assert sum(1 for x in xs if x["beside"]) == 7 and sum(1 for x in xs if x.get("take") or x.get("near") or x.get("flip") or x.get("light")) >= 25

def test_a_written_film_over_the_recipe_is_refused(p):
    fs = p["film"]["script"]; xs = [dict(x) for x in ST.shots(fs)]; more_n = 46 - len(SPL.drawn(fs))      # so many more pictures make it one over the recipe
    for i in [k for k, x in enumerate(xs) if x.get("same") and not x.get("take") and not x["back"] and not x["clip"]][:more_n]: xs[i].pop("same")
    it = iter(xs); more = dict(fs, beats=[dict(b, shots=[next(it) for _x in b["shots"]]) for b in fs["beats"]])
    assert "recipe" in {c for c, _s in SPL.faults(dict(p, film=dict(p["film"], tries=1, script=more)))} and "recipe" not in {c for c, _s in SPL.faults(dict(p, film=dict(p["film"], tries=1)))}

def test_film_twos_two_weak_places_cut_to_something_near_and_no_picture_stands_there_long():
    """LONG_OPEN point 10: from 2:24 to 2:40 and 4:09 to 4:39 film two showed standing pictures where little happens. Now each of its pictures there is cut to a near shot of one thing in it (storytake: no picture is bought
    for it): no picture stands there longer than 3.5 s, and the film is as long as before."""
    with open(os.path.join(SPL.DOOR, "set-two.json"), encoding="utf-8") as f: q = SPL.read(json.load(f))
    fs = q["film"]["script"]; xs = ST.shots(fs); t, long = 0.0, []
    for k, x in enumerate(xs, 1):
        if (144 <= t < 160 or 249 <= t < 279) and not x["clip"] and x["seconds"] > 3.5: long.append((k, round(t), x["seconds"]))
        t += x["seconds"]
    assert long == [] and round(SPL.planned(fs)[-1]["end"], 1) == 542.7 and len(SPL.drawn(fs)) == 80
