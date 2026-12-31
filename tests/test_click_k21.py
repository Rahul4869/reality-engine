"""JOB K21: the click, posting and growth: what our figures say reaches the next film, and the thumbnail order says what its maker asked. Offline, WI_FAKE=1."""
import datetime as dt, json
from whatifs import core, comicwrite as CW, hdgate as HD, lessons as LS, longcold as LC, longlearn as LL, loudcover as LC2, marketeye as ME, publish as PUB, seo as SEO, setplan as SPL, worlds as W
from tests.test_longcold import NOW, film, group

UTC = dt.timezone.utc
DAY = dt.timedelta(days=1)


def idea(**kw):
    return dict({"moment": "the fist stops at his nose", "hero_does": "holding up one finger", "hero_face": "calm smile", "thing_giant": "the bully's enormous fist", "other": "", "sky_and_colours": "orange and blue",
                 "word": "STOP", "in_the_air": ["a shoe", "a pen"], "from_line": 0}, **kw)


SCRIPT = {"title": "What If You Could Stop Anyone", "paper": {"people": [{"name": "Nora", "called": "the tall woman in the red coat"}]}}


# 1 ------------------------------------------------------------- a full lesson book never pushes our own figures out of the writer's order
def test_our_figures_and_the_trial_lesson_reach_the_writer_when_the_book_is_full(monkeypatch):
    held = [f"LESSON (holds, in 5 of 5 of our films): held rule {k}" for k in range(8)]
    trial = "LESSON (trying, in 4 of 5 of our films): the rule on trial on this film"
    monkeypatch.setattr(LS, "writer_lines", lambda **k: held + [trial])
    monkeypatch.setattr(ME, "writer_lines", lambda ids=None: [f"MARKET LOOK (holds): market {k}" for k in range(3)])
    from whatifs import daytwo as DT
    cold = [f"VIEWERS LEFT ON THIS LINE {k}" for k in range(3)]; ours = [f"OUR LONG FILM {k}: most viewers left at 0:31" for k in range(3)]; turn = "THE TURN: open another way"
    monkeypatch.setattr(LC, "writer_lines", lambda: cold)
    monkeypatch.setattr(DT, "writer_lines", lambda limit=3: [f"DAY-TWO PACKAGING {k}" for k in range(3)])
    monkeypatch.setattr(LL, "_ours", lambda now: ours); monkeypatch.setattr(LL, "_turn", lambda now: [turn])
    monkeypatch.setattr(LL, "_asked", lambda now: []); monkeypatch.setattr(LL, "_outside", lambda now: [])
    figures = cold[:1] + ours + [turn]
    said = CW.learned(["L1"])
    assert all(f in said for f in figures) and trial in said and "held rule 0" in said, said
    assert len(said.splitlines()) <= 13      # the block is no longer than it was: the heading and twelve lines


# 2 ------------------------------------------------------------- the painter is given the giant thing (branch design of 30 Dec: the idea's "others")
def test_the_painter_is_given_the_giant_thing():
    said = LC2.order(idea(), SCRIPT)
    assert "the bully's enormous fist" in said and "He/she" not in said


# 3 ------------------------------------------------------------- the word on the thumbnail has a colour that carries the feeling
def test_the_word_on_the_thumbnail_is_given_a_colour():
    said = LC2.order(idea(colour="acid yellow"), SCRIPT)
    assert '"STOP"' in said and "acid yellow" in said
    assert "stands nowhere else" in LC2.order(idea(), SCRIPT)      # an idea that names none still gets its kind's colour
    assert "TEXT: none" in LC2.order(idea(word=""), SCRIPT)


# 4 ------------------------------------------------------------- the film that broke out leads to its sibling, however late that comes
def plant(fid, vid, when, title, premise, hit=""):
    core.store().append("Specials", [{"ts": core.iso(when), "id": fid, "kind": "setfilm", "format": "comic", "title": title, "yt_id": vid, "status": "POSTED", "premise": premise}])
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": title, "description": f"{title}\nits own words", "tags": [], "categoryId": "24"}, "status": {"privacyStatus": "public"}})
    SPL._row("comicfilm", fid, when, json=json.dumps({"id": fid, "plan": {"title": title, "wish": premise, **({"hit": hit} if hit else {})}}))


def test_the_hit_film_leads_to_its_sibling_though_two_other_films_came_between(setting):
    setting("NEXT_FILM_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("YT_QUOTA_ON", "TRUE")
    t0 = core.now_utc().replace(microsecond=0) - 9 * DAY
    plant("SCHIT", "VIDHIT", t0, "What If You Could Stop Anyone", "a word stops anyone")
    plant("SCONE", "VIDONE", t0 + DAY, "Garden", "flowers at dawn")
    plant("SCTWO", "VIDTWO", t0 + 2 * DAY, "Bridge", "a bridge of glass")
    plant("SCSIB", "VIDSIB", t0 + 3 * DAY, "What If You Could Stop Anyone, Part Two", "a word stops anyone", hit="SCHIT")
    core.store().append("Specials", [{"ts": core.iso(t0 + 3 * DAY + dt.timedelta(minutes=30)), "id": "SH1", "kind": "story", "title": "A kettle", "yt_id": "VIDSHORT", "status": "POSTED", "premise": "a kettle"}])      # a Short went out before the next look
    PUB._fake_put("youtube", "VIDSHORT", sent={"snippet": {"title": "A kettle", "description": "d", "tags": []}, "status": {"privacyStatus": "public"}})
    SEO.link_next(t0 + 3 * DAY + dt.timedelta(hours=1))
    assert any(x.endswith("VIDSIB") for x in PUB.yt_read("VIDHIT")["description"].split("\n"))      # after the story's first sentences (DESC_STORY_FIRST_ON), no longer before them
    HD.film_cards(t0 + 3 * DAY + dt.timedelta(hours=1))
    cards = {str(r.get("dedupe_key")): json.dumps(r) for r in core.store().rows("Owner_Actions")}
    assert "https://studio.youtube.com/video/VIDHIT/edit" in cards["end_screen|SCSIB"] and "VIDHIT" not in cards["end_screen|SCTWO"]


# 5 ------------------------------------------------------------- "another kind" and "a sibling next" still pick, with the worlds on
def test_the_cold_starts_pick_stands_while_the_worlds_are_on(setting, monkeypatch):
    setting("WORLDS_ON", "TRUE"); monkeypatch.setattr(LC, "other_kinds", lambda exclude=(): ["only_you"])
    w = lambda i, **d: ({"id": i}, dict({"title": i, "world": "school", "state": "waiting"}, **d))
    waiting = [w("A", kind="danger_love"), w("B", kind="danger_love", hit="vid_of_others"), w("C", kind="only_you")]
    assert LC.pick_idea(waiting, "other_kind")[0]["id"] == "C"
    assert LC.pick_idea(waiting, "sibling_next")[0]["id"] == "B"
    assert LC.pick_idea(waiting, "")[0]["id"] == "A"
    assert LC.pick_idea(waiting + [w("H", source="owner")], "other_kind")[0]["id"] == "H"      # his own still goes first


# 6 ------------------------------------------------------------- "another kind of cover" changes the loud cover too
def test_another_kind_of_cover_changes_the_loud_order(setting, capsys):
    setting("LONG_COLD_ON", "TRUE")
    usual = LC2.order(idea(), SCRIPT)
    assert "from the waist up, cut by the edge" in usual
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 1, "change": "other_cover"}))
    said = LC2.order(idea(), SCRIPT)
    assert "from the waist up" not in said and "head to foot" in said and "holding up one finger" in said
    assert "[WARN]" not in capsys.readouterr().out


# 7 ------------------------------------------------------------- a change is not judged on films that were made before it
def test_a_change_is_not_judged_on_films_made_before_it_was_set(setting):
    setting("LONG_COLD_ON", "TRUE"); setting("CLICK_RULES_ON", "TRUE")
    group(2, imp=2000, ctr=0.01)
    assert LC.read(NOW)["change"] == "other_kind"
    later = NOW + 30 * DAY
    film(2, NOW - 20 * DAY, imp=2000, ctr=0.01); film(3, NOW - 15 * DAY, imp=2000, ctr=0.01)      # on the channel after the two that were judged, made before the change was set
    st = LC.read(later)
    assert st["change"] == "other_kind" and not st["tried"], st["tried"]
    film(4, NOW + 2 * DAY, imp=2000, ctr=0.06); film(5, NOW + 5 * DAY, imp=2000, ctr=0.06)
    st = LC.read(later)
    assert [(t["change"], t["result"], t["films"]) for t in st["tried"]] == [("other_kind", "kept", ["LF4", "LF5"])], st["tried"]


# 8 ------------------------------------------------------------- a market line learned once is not held for ever
def test_a_held_market_line_lapses_and_only_the_newest_three_are_said(setting):
    setting("MARKET_EYE_ON", "TRUE")
    now = core.now_utc()
    row = lambda k, age: {"id": f"ME-{k}", "say": f"market line {k}", "state": "holds", "since": core.iso(now - age * DAY), "held_at": core.iso(now - age * DAY), "tried_in": ["X", "Y"]}
    ME._save({"week": core.iso(now), "lines": [row(k, a) for k, a in enumerate((200, 50, 40, 30, 20))]}, now)
    assert [l.split(": ")[1] for l in ME.writer_lines()] == ["market line 4", "market line 3", "market line 2"]
    ME.review_trials(now=now)
    got = {l["id"]: (l["state"], l.get("tried_in")) for l in ME.lines()}
    assert got["ME-0"] == ("waiting", []) and got["ME-1"][0] == "holds"      # an old one must prove itself again on two films
    assert ME.assign_trial("NEXT", now=now) == ["ME-0"]
