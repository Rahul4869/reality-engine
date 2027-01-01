"""1 Jan 2027: our best film goes on (a true Part 2), a film that runs gets a sister, and no film gets both. Offline; the films are invented."""
import datetime as dt, json, os
import pytest, time_machine
from whatifs import breakout as BRK, comicfilm as CF, comicwrite as CW, core, flowplan as FP, lifetime as LIFE, longlearn as LL, notify as NT, paintbuy as PB, publish as PUB, seo as SEO, setfilm as SF, setplan as SPL, telling as TL

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)
TOLD = "Nora keeps a windmill. She learns to stop the wind with one hand. In the end the wind obeys her, and the valley is saved."


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)


def film(fid, age, views=0, title="What If You Could Stop The Wind", plan=None, idea="", told=TOLD, how="made: x", fmt="comic", status="POSTED"):
    core.store().append("Specials", [{"ts": core.iso(NOW - age), "id": fid, "kind": "setfilm", "title": title, "format": fmt, "status": status, "yt_id": "yt_" + fid, "premise": "to stop the wind", "sec": 600}])
    if views: core.store().append(LIFE.TAB, [{"yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "published": core.iso(NOW - age), "marks": json.dumps({"3": [3.0, views]}), "days": "[]", "covered": 3}])
    SPL._row("comicfilm", fid, NOW - age, short_id=how, json=json.dumps({"id": fid, "idea": idea, "title": title, "plan": {"title": title, "wish": "to stop the wind", "palette": "cold", "world": "nature", "form": "power", **(plan or {})}}))
    if told:
        wd = os.path.join(CF.WORK, "t_" + fid); os.makedirs(wd, exist_ok=True)
        with open(os.path.join(wd, "script.json"), "w") as f: json.dump({"paper": {"telling": told, "people": [{"name": "Nora", "sex": "she", "want": "a quiet valley"}, {"name": "Tim"}], "rule": "One hand stops it.", "tell_kind": "POWER"}, "lines": []}, f)
        with open(os.path.join(wd, "comic.json"), "w") as f: json.dump({"clock": [], "seconds": 600}, f)
        SF._store({"id": fid}, "rec", wd, ["script.json", "comic.json"])


@pytest.fixture(autouse=True)
def work(tmp_path, monkeypatch): monkeypatch.setattr(CF, "WORK", str(tmp_path / "work"))


def tick(monkeypatch, views=None, now=NOW):
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: v for y, v in (views or {}).items() if y in ids})
    with time_machine.travel(now, tick=False): BRK.monitor(now)


def ideas(): return {r["id"]: (r, json.loads(r["json"])) for r in core.store().rows("Stories") if r["kind"] == "comicidea"}
def parts(): return [d for _r, d in ideas().values() if d.get("goes_on")]


# ------------------------------------------------------------------ the order
def test_one_public_film_with_the_views_after_three_days_gets_its_part_2(monkeypatch):
    film("SF1", 73 * H, 5200); core.store().append("Stories", [{"ts": core.iso(NOW - 20 * D), "kind": "comicidea", "id": "CIold", "title": "What If You Kept Every Receipt", "json": '{"state":"waiting"}'}])
    tick(monkeypatch); tick(monkeypatch)
    d, = parts(); p = d["pitch"]
    assert d["goes_on"] == d["hit"] == "SF1" and d["state"] == "waiting" and d["first"] and d["title"] == "What If You Could Stop The Wind, Part 2" and d["world"] == "nature" and d["tell_kind"] == "POWER"
    assert "same hero" in p and "BIGGER ENEMY" in p and "ONE sentence" in p and "WHOLE ENDING" in p and "Nora (she), wanted a quiet valley" in p and "the valley is saved" in p and "Nothing that happened" not in p
    assert CF.ideas(NOW)[0][1]["goes_on"] == "SF1"      # it stands before the older idea
    card, = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "breakout"]; assert "Part 2" in card["text"] and "5,200" in card["text"] and "Look once today in the Studio app, Content: does this film say Restrictions or Claims?" in card["text"]
    assert core.store().rows("Cost_Log") == [] and core.store().rows("Breakout_Queue") == []


@pytest.mark.parametrize("age,views,cell", [(71 * H, 9000, "5000"), (80 * H, 4900, "5000"), (80 * H, 9000, "0")])
def test_too_early_too_few_or_switched_off_gives_none(monkeypatch, setting, age, views, cell):
    setting("PART2_VIEWS", cell); film("SF1", age, views); tick(monkeypatch); assert parts() == []


def test_only_the_best_film_goes_on(monkeypatch):
    film("SF1", 20 * D, 9000); film("SF2", 4 * D, 6000); tick(monkeypatch); assert [d["goes_on"] for d in parts()] == ["SF1"]


def test_a_film_whose_story_cannot_be_read_gets_none(monkeypatch):
    film("SF1", 4 * D, 6000, told=""); tick(monkeypatch); assert parts() == []


def test_one_open_part_2_at_a_time_and_the_next_only_after_the_last_beat_our_middle(monkeypatch):
    film("SF1", 30 * D, 6000); tick(monkeypatch); (iid, _x), = ideas().items()
    film("SF2", 5 * D, 8000); tick(monkeypatch); assert len(parts()) == 1      # it waits still
    SPL._row("comicidea", iid, NOW, json=json.dumps(dict(ideas()[iid][1], state="taken")))
    film("SFB", 4 * D, 500, title="What If You Could Stop The Wind, Part 2", plan={"goes_on": "SF1", "hit": "SF1"}, idea=iid); tick(monkeypatch); assert len(parts()) == 1      # public, under the middle
    core.store().update_where(LIFE.TAB, {"video_key": "SFB"}, {"marks": json.dumps({"3": [3.0, 7500]})}); tick(monkeypatch)
    assert sorted(d["goes_on"] for d in parts()) == ["SF1", "SF2"]


def test_a_part_2_that_was_given_up_blocks_nothing(monkeypatch):
    film("SF1", 30 * D, 6000); tick(monkeypatch); (iid, (_r, d)), = ideas().items(); SPL._row("comicidea", iid, NOW, json=json.dumps(dict(d, state="not ready")))
    film("SF2", 5 * D, 8000); tick(monkeypatch); assert sorted(x["goes_on"] for x in parts()) == ["SF1", "SF2"]


def test_a_part_2_never_gets_a_third_part(monkeypatch):
    film("SFB", 4 * D, 9000, plan={"goes_on": "SF1"}); tick(monkeypatch); assert parts() == []


# ------------------------------------------------------------------ beside the old kind
def test_the_old_kind_goes_at_once_and_gives_way_while_it_still_waits(monkeypatch):
    film("SF1", 50 * H, 0); tick(monkeypatch, {"yt_SF1": 4000}); (_r, d), = ideas().values()
    assert "BIGGER" in d["pitch"] and not d.get("goes_on") and "not_before" not in d and CF.ideas(NOW)      # people are hot now: nothing holds it back
    tick(monkeypatch, {"yt_SF1": 5600}, NOW + 23 * H)
    assert len(parts()) == 1 and sorted(d["state"] for _r, d in ideas().values()) == ["replaced", "waiting"]
    tick(monkeypatch, {"yt_SF1": 30000}, NOW + 24 * H); assert len(ideas()) == 2      # at the old line nothing more is ordered


def _followup(short, **sp):
    SPL._row("comicfilm", "SFQ", NOW, short_id=short, json=json.dumps({"id": "SFQ", "idea": "CIH1", "plan": {"hit": "SF1"}}))
    if sp: core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SFQ", "kind": "setfilm", "format": "comic", "title": "x", **sp}])


def test_a_follow_up_in_the_making_shuts_no_part_2_out_and_part_2_begins_when_it_is_sent(monkeypatch):
    film("SF1", 73 * H, 21000); core.store().append("Stories", [{"ts": core.iso(NOW - D), "kind": "comicidea", "id": "CIH1", "title": "x", "json": '{"state":"taken","hit":"SF1"}'}]); _followup("")
    tick(monkeypatch); d, = parts(); assert d["goes_on"] == "SF1" and d["state"] == "waiting" and ideas()["CIH1"][1]["state"] == "taken"
    card = [r["text"] for r in core.store().rows("Owner_Actions") if "Part 2" in r["text"]]; assert len(card) == 1 and "once the film" in card[0]
    for k in range(20):      # it is held for as long as the other one is made, however long that takes
        now = NOW + k * D; tick(monkeypatch, now=now); assert CF.ideas(now) == [] and CF.ideas(now + 12 * H) == []
    _followup("made: x", status="", yt_id=""); tick(monkeypatch, now=NOW + 20 * D); assert CF.ideas(NOW + 20 * D) == [], "made and not yet sent"
    core.store().update("Specials", "id", "SFQ", {"status": "POSTED", "yt_id": "yt_SFQ"}); tick(monkeypatch, now=NOW + 21 * D)
    assert CF.ideas(NOW + 21 * D)[0][1]["goes_on"] == "SF1" and len(parts()) == 1


@pytest.mark.parametrize("how", ["broken: x", "gaveway: x"])
def test_part_2_goes_on_when_the_follow_up_is_given_up_and_the_follow_up_does_not_come_beside_it(monkeypatch, how):
    film("SF1", 73 * H, 21000); core.store().append("Stories", [{"ts": core.iso(NOW - D), "kind": "comicidea", "id": "CIH1", "title": "x", "json": '{"state":"taken","hit":"SF1"}'}]); _followup(""); tick(monkeypatch); assert CF.ideas(NOW) == []
    _followup(how); SPL._row("comicidea", "CIH1", NOW, json=json.dumps({"state": "waiting" if how[0] == "g" else "taken", "hit": "SF1"})); tick(monkeypatch, now=NOW + H)
    assert [d.get("goes_on") for _r, d in CF.ideas(NOW + H)] == ["SF1"]


def test_a_part_2_held_by_a_tick_that_never_comes_again_is_free_by_itself(monkeypatch):
    film("SF1", 73 * H, 21000); core.store().append("Stories", [{"ts": core.iso(NOW - D), "kind": "comicidea", "id": "CIH1", "title": "x", "json": '{"state":"taken","hit":"SF1"}'}]); _followup(""); tick(monkeypatch)
    assert CF.ideas(NOW + 2 * D) == [] and CF.ideas(NOW + 4 * D)


# ------------------------------------------------------------------ a film that rises
def snaps(fid, *seen): core.store().append("Snapshots", [{"ts": core.iso(NOW), "yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "age_min": h * 60, "views": v} for h, v in seen])

def test_a_film_that_rises_gets_a_sister_at_once_and_one_that_still_waits_gives_way(monkeypatch, setting):
    setting("WORLDS_ON", "TRUE"); film("SF1", 46 * H); snaps("SF1", (8, 100), (16, 300), (22, 700), (30, 1500), (38, 2300)); tick(monkeypatch, {"yt_SF1": 3200})
    (_r, d), = ideas().values(); t = d["pitch"]; assert d["sister"] and d["hit"] == "SF1" and all(x in t for x in ("A SISTER", "ANOTHER OPPONENT", "ANOTHER PLACE", "ANOTHER OUTCOME", "the role its hero has")) and d["world"] not in ("", "nature") and d["wish"] == "to stop the wind" and "goes_on" not in d
    assert CF.ideas(NOW)[0][1]["sister"]      # it is the next free film while people are hot
    tick(monkeypatch, {"yt_SF1": 6000}, NOW + 27 * H); assert len(parts()) == 1 and sorted(d["state"] for _r, d in ideas().values()) == ["replaced", "waiting"]      # it still waits: the true Part 2 takes its place


def test_a_film_that_is_not_our_best_gets_its_sister_at_once(monkeypatch):
    film("SF0", 60 * D, 90000, told=""); film("SF1", 46 * H); snaps("SF1", (8, 100), (16, 300), (22, 700), (30, 1500), (38, 2300)); tick(monkeypatch, {"yt_SF1": 3200})
    d, = [d for _r, d in ideas().values() if d["hit"] == "SF1"]; assert d["sister"] and "not_before" not in d


def mark48(fid, v): core.store().append("Monitor48", [{"yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "published": core.iso(NOW - 9 * D), "v24": 1, "v48": v}])

@pytest.mark.parametrize("before,mine,cell,got", [(500, 1000, "1000", 1), (501, 1000, "1000", 0), (100, 999, "1000", 0), (None, 4000, "1000", 0), (500, 4000, "0", 0)])
def test_a_thousand_at_48_hours_and_twice_the_film_before_it_gives_a_sister(monkeypatch, setting, before, mine, cell, got):
    setting("SISTER_VIEWS", cell); film("SF0", 9 * D, 600); film("SF1", 4 * D, mine)
    if before is not None: mark48("SF0", before)
    mark48("SF1", mine); tick(monkeypatch); tick(monkeypatch)
    assert [d["hit"] for _r, d in ideas().values() if d.get("sister")] == ["SF1"] * got


def test_at_most_two_sisters_in_a_row(monkeypatch):
    film("SF0", 30 * D, 100); mark48("SF0", 10); film("SF1", 20 * D, 1200, plan={"hit": "SF0", "sister": True}); mark48("SF1", 1200)
    tick(monkeypatch); assert [d["hit"] for _r, d in ideas().values()] == ["SF1"]      # the second
    film("SF2", 6 * D, 3000, plan={"hit": "SF1", "sister": True}); mark48("SF2", 3000); tick(monkeypatch); assert [d["hit"] for _r, d in ideas().values()] == ["SF1"]      # no third


@pytest.mark.parametrize("seen,now_views", [(((8, 1500), (16, 2600), (22, 3000), (30, 3900), (38, 4700)), 5100), (((8, 100), (16, 300), (22, 700), (30, 1100)), 2400), (((8, 100),), 3200)])
def test_falling_too_few_or_unread_is_no_rise(monkeypatch, setting, seen, now_views):
    setting("BREAKOUT_MIN_VIEWS", "99999"); film("SF1", 46 * H); snaps("SF1", *seen); tick(monkeypatch, {"yt_SF1": now_views}); assert ideas() == {}


def test_an_older_film_is_read_by_youtubes_own_days(monkeypatch):
    film("SF1", 12 * D + H); core.store().append(LIFE.TAB, [{"yt_id": "yt_SF1", "video_key": "SF1", "kind": "long", "published": core.iso(NOW - 12 * D - H), "marks": "{}", "covered": 10, "days": json.dumps([[0, 50], [8, 900], [9, 2100]])}])
    tick(monkeypatch); (_r, d), = ideas().values(); assert d["sister"]


# ------------------------------------------------------------------ the writer, the title, the words under both films
def test_the_paper_carries_the_field_and_the_teller_reads_part_1_and_keeps_the_hero(monkeypatch, tmp_path):
    film("SF1", 4 * D, 6000); tick(monkeypatch); p = CF._paper(CF.ideas(NOW), NOW)
    assert p["plan"]["goes_on"] == "SF1" and p["title"].endswith("Part 2") and CF._no_part(p) == {"title": "What If You Could Stop The Wind"} and CF._title_words("What If You Rode 40 Bulls, Part 2", __import__("re").search(r"\d", "2")) == "40"
    monkeypatch.setattr(CW, "painted_told", lambda: True); monkeypatch.setattr(CW, "_hero_history", lambda ep="": [{"age": "old", "sex": "her", "day": "a baker", "home": "a flat"}]); seen = {}
    monkeypatch.setattr(TL, "tell", lambda idea, spine, purse, ask, book, more="": seen.setdefault("more", more) and "")
    class Purse: ep = "SCX"; usual = top = 0.0; at = None
    TL.first(p["plan"], [], Purse(), None, CW.Book("SCX", str(tmp_path / "book")))
    assert TOLD in seen["more"] and "THIS IS PART 2" in seen["more"] and "Choose another kind" not in seen["more"] and "- Could Stop The Wind" not in seen["more"]


def test_the_titles_of_a_part_2_all_end_so():
    long_ = "What If You Could Hear Every Thought Of Everyone In The City"
    for t in ("What If You Could Fly?", long_, "What If You Could Fly, Part Two"):
        got = LL._part2_title(t); assert got.endswith("Part 2") and len(got) <= 60 and got.count("Part") == 1
    assert LL._part2_title("What If You Could Fly?") == "What If You Could Fly? Part 2"


def test_both_descriptions_link_to_each_other_and_part_1_is_changed_once(setting, monkeypatch):
    for k, v in {"NEXT_FILM_ON": "TRUE", "PAUSED": "FALSE", "YT_QUOTA_ON": "TRUE"}.items(): setting(k, v)
    film("SF1", 12 * D, 6000); film("SFX", 8 * D, 100, title="What If You Owned A Bridge"); film("SFB", 5 * D, 100, title="What If You Could Stop The Wind, Part 2", plan={"goes_on": "SF1"})
    for f in ("SF1", "SFX", "SFB", "SFY"): PUB._fake_put("youtube", "yt_" + f, sent={"snippet": {"title": f, "description": f"The story of {f}.\n\n0:00 begin", "tags": [], "categoryId": "24"}, "status": {"privacyStatus": "public"}})
    sent = []; was = PUB.yt_set_description; monkeypatch.setattr(PUB, "yt_set_description", lambda v, t: sent.append(v) or was(v, t))
    SEO.link_next(NOW); assert "The next film: Part 2 of this story, https://www.youtube.com/watch?v=yt_SFB" in PUB.yt_read("yt_SF1")["description"].split("\n")
    film("SFY", 2 * D, 100, title="What If You Could Stop The Wind Again"); SEO.link_next(NOW + 2 * D); SEO.link_next(NOW + 4 * D)
    assert sent.count("yt_SF1") == 1 and "yt_SFB" in PUB.yt_read("yt_SF1")["description"]
    words = CF.describe({"id": "SFB", "title": "T", "goes_on": "SF1", "chapters": [(0, "begin")]}, "", {"description": "A story.\n\ntail"})
    assert "Part 1, where this story began: https://www.youtube.com/watch?v=yt_SF1" in words.split("\n")
    assert "Part 1" not in CF.describe({"id": "SFX", "title": "T", "chapters": [(0, "begin")]}, "", {"description": "A story.\n\ntail"})


# ------------------------------------------------------------------ the people's pages
from tests.test_flowplan_30dec import PEOPLE, answer, film as flowfilm

@pytest.mark.parametrize("there", [True, False])
def test_the_pages_of_the_people_are_used_again_while_they_exist(tmp_path, monkeypatch, setting, there):
    from whatifs import paintfilm as PF
    p, script, v, wd, bought = flowfilm(tmp_path, monkeypatch, setting, lambda role, prompt, **k: answer(prompt)); assert PF.prepare(p, script, v, wd)
    cast1 = [b for b in bought if b["file"].endswith("flow_cast_1.png")]; assert len(cast1) == 1
    if not there:
        for n in os.listdir(PUB._fake_drive()):
            if n.startswith("paint_flowfilm_flow_cast_1"): os.remove(os.path.join(PUB._fake_drive(), n))
    first = json.load(open(os.path.join(wd, "script.json"))); bought.clear(); seen = []
    third = {"name": "Storm King", "called": "the huge man of black cloud", "look": "a giant", "clothes": "a long dark coat"}
    def ask(role, prompt, **k):
        seen.append(prompt); d = answer(prompt); d["people"] = [third]
        for s in d["scenes"]: s["who"] = ["Nora", "Tim", "Storm King"]
        return d
    two = {k: x for k, x in script.items() if k != "painted"}; two["plan"] = dict(script["plan"], goes_on="FLOWFILM"); q = {**{k: x for k, x in p.items() if k in ("idea", "title", "next", "step", "jobs", "rounds", "law", "own_mend")}, "id": "FLOWTWO", "plan": two["plan"]}
    CF._keep(q, dt.datetime(2026, 12, 31, 9, tzinfo=dt.timezone.utc)); wd2 = str(tmp_path / "two"); os.makedirs(wd2)
    for n, x in (("script.json", two), ("voice.json", v)): json.dump(x, open(os.path.join(wd2, n), "w"))
    monkeypatch.setattr(CW, "_door", ask); assert PF.prepare(q, two, v, wd2)
    assert "PEOPLE (they stand; name only somebody new)" in seen[0] and "red felt coat" in seen[0]
    cast = [s for s in two["painted"]["sheets"] if s["flow"] == "cast"]; files = [b["file"] for b in bought]
    if there:
        assert [s["beings"] for s in cast] == [["Nora", "Tim"], ["Storm King"]] and not any(f.endswith("flow_cast_1.png") for f in files) and sum(f.endswith("flow_cast_2.png") for f in files) == 1
        wide = [b for b in bought if "_cast_" not in b["file"]]; assert wide and all("paint_flowtwo_flow_cast_1.png" in b["refs"] and "paint_flowtwo_flow_cast_2.png" in b["refs"] for b in wide), [b["refs"] for b in wide]
        names = [f["name"] for s in cast for f in s["fields"]]; assert len(names) == len(set(names)) and two["painted"]["fields"]["cast_1"]["pic"] == first["painted"]["fields"]["cast_1"]["pic"] and os.path.isfile(os.path.join(wd2, two["painted"]["fields"]["cast_1"]["pic"]))
    else: assert [s["beings"] for s in cast] == [["Nora", "Tim", "Storm King"]] and sum("flow_cast_" in f for f in files) == 1
