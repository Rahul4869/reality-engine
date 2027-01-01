"""Next film (27 Dec 2026): the description opens on the film's own story, a new film rewrites
the marked first link line of the films just before it, and the first comment ends on an older
film to watch next. Fake writers and the offline seller only; nothing is sent."""
import datetime as dt, json
import pytest
from whatifs import core, comicfilm as CF, comicwrite as CW, ladder as LAD, publish as PUB, seo as SEO
from tests.test_comicwrite import spine as make_spine

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 20, 15, 0, tzinfo=UTC)
H = dt.timedelta(hours=1)
DAY = dt.timedelta(days=1)
HOOK = ["A quiet man who hates lying finds a kettle that sings whenever he tells a lie.",
        "He must choose between the truth he fears and the home and sister he stands to lose."]
WORDS = {"description": "The Kettle That Flew?\nOne wish starts it: a kettle that flies.\n\nOriginal story line.\n#whatif", "tags": ["kettle"]}

def on(setting):
    setting("NEXT_FILM_ON", "TRUE"); setting("PAUSED", "FALSE")

def rec(**kw):
    return dict({"id": "F1", "title": "The Kettle That Flew?", "wish": "a kettle that flies",
                 "chapters": [[0.0, "part 0"], [60.0, "part 1"]], "desc_hook": list(HOOK)}, **kw)

# ------------------------------------------------------------------ 1: the writer's two sentences
def test_the_spines_desc_hook_law_passes_and_fails_both_ways(setting):
    on(setting); setting("COMIC_DRAWER", "cutout")
    d = make_spine(); d["desc_hook"] = list(HOOK)
    CW.read_spine(d, strict=True, title="The Kettle That Flew?"); assert d["desc_hook"] == HOOK
    for bad in (["He lies, it sings.", HOOK[1]],                                            # under 60 letters
                ["x" * 160, HOOK[1]],                                                       # over 150 letters
                ["The Kettle That Flew? is the story of a man and his singing kettle at home.", HOOK[1]],   # the title again
                ["The final scene shows the kettle on the warm stove in the kitchen at last.", HOOK[1]]):  # the ending
        d = make_spine(); d["desc_hook"] = bad
        with pytest.raises(ValueError, match="desc_hook"): CW.desc_hook_of(d, "The Kettle That Flew?")
        assert CW.read_spine(d, strict=True, title="The Kettle That Flew?") is d and "desc_hook" not in d      # RULES 41: the words under a film never refuse its plot
    d = make_spine(); d.pop("desc_hook", None)
    CW.read_spine(d, strict=True, title="The Kettle That Flew?")                            # a paper of the old form stays without: no standard sentences
    assert not d.get("desc_hook")

def test_the_prompt_asks_the_writer_for_the_two_sentences(setting, tmp_path):
    on(setting); setting("COMIC_DRAWER", "cutout"); seen = {}
    d = make_spine(); d["desc_hook"] = list(HOOK)
    def ask(role, prompt, **kw): seen["prompt"] = prompt; return d
    CW.spine_step({"title": "The Kettle That Flew?", "wish": "a kettle that flies"}, CW.Purse("NF1", spent=lambda ep: 0.0, keep=0, stop=10 ** 9), ask, CW.Book("NF1", str(tmp_path)))
    assert "desc_hook" in CW.SPINE and "desc_hook" in seen["prompt"] and "60 to 150 letters" in seen["prompt"] and "never how it ends" in seen["prompt"]

def test_describe_opens_on_the_story_not_the_title(setting):
    on(setting); ls = CF.describe(rec(), "", WORDS).split("\n")
    assert ls[0] == HOOK[0] and ls[1] == HOOK[1]
    assert "The Kettle That Flew?" not in ls[0] + ls[1] and "One wish starts it" not in "\n".join(ls)
    assert "0:00 part 0" in ls and "Original story line." in ls
    ls = CF.describe(rec(), "VIDX", WORDS).split("\n")                                     # a later film already up: its marked line after the story (his order, 31 Dec 2026; it stood first)
    assert ls[:2] == HOOK and ls[3].startswith("The next film:") and "VIDX" in ls[3]

def test_without_the_writers_sentences_the_old_opening_stands_as_with_the_switch_off(setting):
    on(setting); ls = CF.describe(rec(desc_hook=[]), "", WORDS).split("\n")
    assert ls[0] == "The Kettle That Flew?" and ls[1].startswith("One wish starts it")
    setting("NEXT_FILM_ON", "FALSE"); ls = CF.describe(rec(), "", WORDS).split("\n")
    assert ls[0] == "The Kettle That Flew?" and ls[1].startswith("One wish starts it")

# ------------------------------------------------------------------ 2: a new film rewires the ones before it
def plant(fid, vid, when, kind, title, premise, desc=None):
    core.store().append("Specials", [{"ts": core.iso(when), "id": fid, "kind": "setfilm" if kind == "long" else "story",
                                      "title": title, "format": "", "yt_id": vid, "status": "POSTED", "premise": premise}])
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": title, "description": desc if desc is not None else f"{title}\nits own words\n\n#whatif", "tags": [], "categoryId": "24"},
                                        "status": {"privacyStatus": "public"}})

def desc_of(vid): return PUB.yt_read(vid)["description"]
def link_of(vid):
    """The marked line of a film's words; since 31 Dec 2026 it stands after the first sentences, never first."""
    ls = desc_of(vid).split("\n"); i = next(i for i, l in enumerate(ls) if l.startswith("The next film:")); assert i > 0; return ls[i]

def test_link_next_rewires_the_last_three_before_a_short_and_the_last_two_longs_before_a_long(setting):
    on(setting); setting("YT_QUOTA_ON", "TRUE")
    from whatifs import drift as DR
    plant("LONG1", "VIDL1", T0, "long", "Kettle that flew", "a kettle sings when he lies")
    plant("SHORT1", "VIDS1", T0 + DAY, "short", "Singing kettle", "a kettle sings lies")
    plant("SHORT2", "VIDS2", T0 + 2 * DAY, "short", "Garden dawn", "flowers that open at dawn")
    plant("SHORT3", "VIDS3", T0 + 3 * DAY, "short", "Lying kettle", "kettle sings lies at home")
    before = DR.yt_count("main", T0 + 3 * DAY)
    assert SEO.link_next(T0 + 3 * DAY + H) == 2                                           # SHORT3 is newest: its predecessors, the long film not (1 Jan 2027: only a long film follows a long film)
    assert link_of("VIDS1") == "The next film: Lying kettle (on this channel)"   # same wish; under a Short by its name (1 Jan 2027: an address is dead there)
    assert "The next film:" not in desc_of("VIDL1")
    assert "Lying kettle" in link_of("VIDS2") and "its own words" in desc_of("VIDS2")  # no same wish: newest film
    assert "The next film:" not in desc_of("VIDS3")
    assert DR.yt_count("main", T0 + 3 * DAY) - before == 100                              # 2 updates at the update kind's 50 units
    state = json.loads(core.S("NEXT_FILM_STATE") or "{}")
    assert state["VIDS1"]["to"] == "VIDS3" and state["VIDS1"]["was"].startswith("Singing kettle")  # old text kept on the film's record
    assert SEO.link_next(T0 + 3 * DAY + 2 * H) == 0 and DR.yt_count("main", T0 + 3 * DAY) - before == 100   # already set: nothing sent
    plant("LONG2", "VIDL2", T0 + 5 * DAY, "long", "Kettle lies again", "kettle sings lies at home")
    assert SEO.link_next(T0 + 5 * DAY + H) == 1                                           # a long film: the two longs before it (LONG1 alone is public)
    assert link_of("VIDL1").endswith("VIDL2") and "Lying kettle" in link_of("VIDS1")

def test_link_next_changes_a_film_at_most_once_a_day(setting):
    on(setting); setting("YT_QUOTA_ON", "TRUE")
    from whatifs import drift as DR
    plant("LONG1", "VIDL1", T0, "long", "Kettle one", "a kettle sings lies")
    plant("LONG2", "VIDL2", T0 + DAY, "long", "Kettle two", "a kettle sings lies")
    assert SEO.link_next(T0 + DAY + H) == 1 and link_of("VIDL1").endswith("VIDL2")
    plant("LONG3", "VIDL3", T0 + DAY + 12 * H, "long", "Kettle three", "a kettle sings lies")
    spent = DR.yt_count("main", T0 + DAY + 12 * H)
    assert SEO.link_next(T0 + DAY + 12 * H) == 1 and link_of("VIDL1").endswith("VIDL2")   # LONG1 inside its day: held; LONG2 (never changed) rewired
    assert link_of("VIDL2").endswith("VIDL3") and DR.yt_count("main", T0 + DAY + 12 * H) - spent == 50
    assert SEO.link_next(T0 + DAY + 25 * H) == 1 and link_of("VIDL1").endswith("VIDL3")   # a day on: LONG1 rewired, LONG2 inside its day

def test_link_next_refusal_is_kept_and_not_retried_inside_the_day(setting, monkeypatch):
    on(setting); setting("YT_QUOTA_ON", "TRUE")
    from whatifs import drift as DR
    plant("LONG1", "VIDL1", T0, "long", "Kettle one", "a kettle sings lies")
    plant("LONG2", "VIDL2", T0 + DAY, "long", "Kettle two", "a kettle sings lies")
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": ("description",)})
    assert SEO.link_next(T0 + DAY + H) == 0 and "The next film:" not in desc_of("VIDL1")
    spent = DR.yt_count("main", T0 + DAY + H)
    assert SEO.link_next(T0 + DAY + 2 * H) == 0 and DR.yt_count("main", T0 + DAY + H) == spent   # the try is on record: no second send today
    state = json.loads(core.S("NEXT_FILM_STATE") or "{}"); assert state["VIDL1"]["to"] == "VIDL2" and state["VIDL1"]["was"].startswith("Kettle one")

def test_the_marked_line_is_replaced_in_place_or_put_after_the_first_sentences():
    old = "first line\nThe next film: https://www.youtube.com/watch?v=OLD\nrest"
    assert SEO.with_next_line(old, "NEW") == "first line\nThe next film: https://www.youtube.com/watch?v=NEW\nrest"
    assert SEO.with_next_line("first line\n\nrest", "NEW") == "first line\n\nThe next film: https://www.youtube.com/watch?v=NEW\n\nrest"
    assert SEO.next_line("NEW") == "The next film: https://www.youtube.com/watch?v=NEW"
    assert "link_next" in open("whatifs/manage.py", encoding="utf-8").read()             # wired into the tick

# ------------------------------------------------------------------ 3: the first comment ends on an older film
def plant_short(sid, vid, when, premise):
    core.store().append("Ladder", [{"id": sid, "topic": sid, "premise": premise, "title": premise, "format": "", "hook": "",
                                    "yt_id": vid, "posted": core.iso(when), "state": "POSTED", "footage": "", "by": "D14", "note": ""}])
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": premise, "description": "d", "tags": []}, "status": {"privacyStatus": "public"}})

def comments(vid): return [c["text"] for c in PUB._fake_get("youtube", vid).get("comments") or []]

def test_a_shorts_first_comment_ends_with_the_older_film_to_watch(setting):
    on(setting); setting("SHORT_OWN_COMMENT_ON", "TRUE")
    plant_short("OLD1", "VIDOLD", T0, "a kettle sings when you lie")
    plant_short("NEW1", "VIDNEW", T0 + 2 * H, "a kettle sings when you lie")
    assert LAD.own_comment(T0 + 3 * H) == 2
    assert comments("VIDNEW")[-1].split("\n")[-1] == "Watch this one next, on this channel: a kettle sings when you lie"      # 1 Jan 2027: by its name, an address is dead under a Short
    assert "Watch this one next" not in comments("VIDOLD")[-1]                                         # the older film has no older one: unchanged tail

def test_a_long_films_first_comment_ends_with_the_older_film_to_watch(setting):
    on(setting); setting("SHORT_OWN_COMMENT_ON", "TRUE")
    plant("LONGOLD", "VIDLOLD", T0, "long", "Singing kettle", "a kettle sings lies")
    plant("LONGNEW", "VIDLNEW", T0 + 2 * H, "long", "Lying kettle", "a kettle sings lies")
    assert LAD.own_comment(T0 + 3 * H) >= 1
    assert comments("VIDLNEW")[-1].split("\n")[-1] == "Watch this one next: https://youtu.be/VIDLOLD"

def test_a_long_film_leads_to_a_long_film_never_to_a_short_even_one_cut_out_of_itself(setting):
    """1 Jan 2027: a scene Short carries its film's title as its wish, so it won by shared words: viewers of a hit were sent to 35 seconds they had just seen."""
    on(setting)
    plant("L0", "vL0", T0, "long", "What If You Ruled The Sea?", "the sea obeys"); plant("L1", "vL1", T0 + DAY, "long", "What If You Could Pause Everyone?", "everything waits"); plant("S1", "vS1", T0 + 2 * DAY, "short", "He pauses the bus", "What If You Could Pause Everyone? everything waits")
    now = T0 + 3 * DAY; SEO.link_next(now); assert "vS1" not in desc_of("vL1") and "vS1" not in desc_of("vL0")      # no later long film yet: no line
    plant("L2", "vL2", now, "long", "What If Your Shadow Left?", "a shadow walks off"); now += H; SEO.link_next(now); assert "watch?v=vL2" in desc_of("vL1") and "vS1" not in desc_of("vL1")
    plant("L3", "vL3", now, "long", "The bus he could pause", "What If You Could Pause Everyone? everything waits"); r = next(r for r in core.store().rows("Specials") if r["id"] == "L3")
    assert LAD._older_tail(r, now, now + H).endswith("youtu.be/vL1")      # its first comment too
    s = next(r for r in core.store().rows("Specials") if r["id"] == "S1"); assert LAD._older_tail(s, now, now + H).endswith(": What If You Could Pause Everyone?")      # a Short still leads to the film; 1 Jan 2027: by its name, for an address under a Short is dead
