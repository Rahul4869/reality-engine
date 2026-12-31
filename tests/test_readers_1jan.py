"""1 Jan 2027: small mends out of the readers' findings, one test each. Offline; every film, Short and Reel is invented."""
import datetime as dt, json
import pytest
from whatifs import breakout as BR, comicidea as CI, comicwrite as CW, core, daytwo as DT, ladder as LAD, lifetime as LIFE, longlearn as LL, notify as NT, papermend as PMD, publish as PUB, reachhelps as RH, release as REL, setplan as SPL
from whatifs.org import risk as RISK
from tests.test_daytwo_27dec import NOW as DAY, _fake_media, _plant_film

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)


@pytest.fixture
def sent(monkeypatch):
    out = []; monkeypatch.setattr(NT, "send", lambda *a, **k: out.append(a) or {}); monkeypatch.setattr(PUB, "email", lambda *a, **k: True); return out


# ------------------------------------------------------------------ posting-1, posting-3: a long film's scenes sent again
def scene_short(made=6 * D, meta=("OFF", "FAILED"), row_age=None):
    st = core.store(); t = core.iso(NOW - made)
    st.append("Specials", [{"ts": t, "id": "SH2", "kind": "short", "status": "POSTED", "made": t, "yt_id": "y2", "title": "a scene", "turns": "story_scene_of=LF;story_scene=1"}])
    for p, s, n in (("youtube", "DONE", "y2"), ("instagram", meta[0], ""), ("facebook", meta[1], "")):
        st.append("Release_Sheet", [{"ts": core.iso(NOW - (row_age or made)), "id": "SH2", "platform": p, "kind": "short", "native_id": n, "state": s, "checked": t}])
def recs(): return {r["platform"]: (r["state"], r["ts"], r["checked"]) for r in core.store().rows("Release_Sheet") if r["id"] == "SH2"}


def test_a_short_he_took_down_is_not_sent_to_instagram_and_facebook_again(setting):
    setting("META_ON", "TRUE"); scene_short(); was = recs(); RISK.his_own("y2", "his own delete", now=NOW - D)
    assert REL.scenes_again("LF", NOW) == [] and recs() == was


def test_a_reel_sent_again_counts_its_age_from_the_day_it_is_sent(setting):
    setting("META_ON", "TRUE"); scene_short(row_age=60 * H)
    assert REL.scenes_again("LF", NOW) == [("SH2", "instagram"), ("SH2", "facebook")]
    got = recs(); assert got["instagram"][:2] == ("RETRY", core.iso(NOW)) and got["facebook"][:2] == ("RETRY", core.iso(NOW)) and got["youtube"][1] == core.iso(NOW - 60 * H)


# ------------------------------------------------------------------ posting-2: a Reel a person posted
@pytest.fixture
def hand(setting, monkeypatch, sent):
    setting("META_ON", "TRUE"); setting("JUDGE_FROM", core.iso(NOW - 90 * D)); monkeypatch.setattr(PUB, "ig_signals", lambda mid: ({"views": 700, "reach": 600, "shares": 6}, ""), raising=False)
    def read(*reels):
        monkeypatch.setattr(PUB, "ig_newest", lambda n=10: [{"id": i, "ts": core.iso(NOW - age), "caption": c} for i, age, c in reels], raising=False)
        return BR.hand_reels(NOW)
    read.sent = sent; return read


@pytest.mark.parametrize("age,cards", [(50 * D, 0), (8 * D, 0), (7 * D, 1), (D, 1)])
def test_only_a_reel_of_the_last_week_is_told_as_taking_off_and_an_older_one_still_gives_its_wish(hand, age, cards):
    assert hand(("900", age, "To hold the tide back with one hand.")) == ["900"] and len(hand.sent) == cards
    assert [d["wish"] for _r, d in CI.newest(CI.WISH)] == ["To hold the tide back with one hand."]


def test_our_own_second_opening_is_no_reel_that_a_person_posted(hand):
    RH._put("SH1", "second|instagram", "out", NOW - D, id="IG_SECOND")
    assert hand(("IG_SECOND", D, "To hold the tide back with one hand.")) == [] and hand.sent == []


def test_a_second_opening_known_only_by_its_container_is_known_by_its_words(hand):
    words = "To hold the tide back with one hand.  #sea"
    core.store().append("Release_Sheet", [{"ts": core.iso(NOW - 3 * D), "id": "SH1", "platform": "instagram", "kind": "short", "native_id": "IG_FIRST", "state": "DONE", "sent": json.dumps({"caption": words})}])
    RH._put("SH1", "second|instagram", "sending", NOW - D, container="C1"); RH._put("SH1", "second|instagram", "out", NOW - D, id="C1")
    assert hand(("IG_SECOND", D, words), ("901", D, "To keep every night awake.")) == ["901"] and len(hand.sent) == 1


# ------------------------------------------------------------------ posting-4: the words of a Reel people send on
@pytest.mark.parametrize("said,has,has_not", [("512 people reached and 6 of them sent it on", "on Instagram: 512 people reached and 6 of them sent it on, in 40 hours. ", "it is at 512"), ("", "on Instagram: it is at 3.0 times the usual 300 after 40 hours. ", "in 40 hours")])
def test_the_card_of_a_reel_people_send_on_is_a_sentence(sent, said, has, has_not):
    LAD.order_followup("SHW", "yt_SHW", 900, 300, 40, NOW, where=" on Instagram", said=said)
    card, = [a[1] for a in sent if "taking off" in a[1]]; assert has in card and has_not not in card


# ------------------------------------------------------------------ story-1, story-2, story-3
def test_the_two_reasons_of_the_deal_never_tell_how_the_film_ends():
    assert '"for": "why a, as seen in the first half, never how it ends", "against": "why b, the same way"' in CW.SPINE


LINES = [{"say": "The baker opens his door.", "who": "", "place": "lane", "seen": "The Baker pushes his blue door open with one shoulder.", "felt": "calm"},
         {"say": "A goose stands there.", "who": "", "place": "lane", "seen": "A goose stands there and looks up at him.", "felt": "surprised"}]
ORDER = "The Goose marches past the Baker's boots into the warm shop, its white wings wide."
def script_of(): return {"drawer": "stage", "plan": {"title": "The Goose"}, "paper": {"people": []}, "rows": [{"line": i, "wants": x["seen"]} for i, x in enumerate(LINES)], "lines": [dict(x) for x in LINES]}


def test_an_order_whose_row_was_marked_late_is_laid_again_into_a_paper_made_anew():
    asked = {"1": {"seen": ORDER}}
    first, changed, refused = PMD.mended(script_of(), asked); assert not refused and "was" in changed["1"]
    _same, late, refused = PMD.mended(first, asked); assert not refused and "was" not in late["1"]      # the job was killed before it marked the row
    got, n = PMD.again(script_of(), {"lines": asked, "done": {"changed": late}})
    assert n == 1 and got["lines"][1]["seen"] == ORDER
    assert PMD.again(first, {"lines": asked, "done": {"changed": late}}) == (first, 0)      # it stands already
    other = script_of(); other["lines"][1]["say"] = "A heron stands there."
    assert PMD.again(other, {"lines": asked, "done": {"changed": late}}) == (other, 0)      # not the very same line


def test_a_row_of_words_whose_old_words_are_lost_is_still_not_laid_again():
    asked = {"1": {"seen": ORDER, "felt": "calm"}}
    late = {"1": {"say": PMD._say(LINES[1])}}
    assert PMD.again(script_of(), {"lines": asked, "done": {"changed": late}})[1] == 0


@pytest.mark.parametrize("old,want", [('The note says "one more."', "The note counts one more."), ('"Go home," says the goose.', "The note counts one more."),
                                      ('"Go home."', '"The note counts one more."'), ('"Go home,', '"The note counts one more.'), ("Go home.", "The note counts one more.")])
def test_a_line_that_held_a_quotation_inside_leaves_no_lone_mark(old, want):
    assert PMD._quotes("The note counts one more.", old) == want


# ------------------------------------------------------------------ alone-1, alone-2: what may block the next Part 2
def idea(iid, **d): SPL._row(LL.IDEA, iid, NOW, json=json.dumps(d))


@pytest.mark.parametrize("laid,free", [(120 * D, True), (None, False)])
def test_a_part_2_laid_aside_for_good_does_not_block_every_later_one(laid, free):
    idea("CIP1", title="x, Part 2", goes_on="SF1", state="waiting", kept="SCX", ordered=core.iso(NOW - 150 * D), **({"laid": core.iso(NOW - laid)} if laid else {}))
    SPL._row("comicfilm", "SCX", NOW - 120 * D, short_id="none: laid aside: x", json=json.dumps({"id": "SCX", "idea": "", "brake_again": 2, "plan": {"goes_on": "SF1"}}))
    assert LL.part2_free({}, [], NOW) is free


def test_a_part_2_laid_aside_a_short_while_ago_still_blocks():
    idea("CIP1", title="x, Part 2", goes_on="SF1", state="waiting", kept="SCX", ordered=core.iso(NOW - 30 * D), laid=core.iso(NOW - 20 * D))
    assert LL.part2_free({}, [], NOW) is False


@pytest.mark.parametrize("ordered,free", [(170 * D, True), (91 * D, True), (90 * D, False), (60 * D, False)])
def test_one_weak_part_2_does_not_end_all_part_2s(ordered, free):
    idea("CIP1", title="x, Part 2", goes_on="SF1", state="taken", ordered=core.iso(NOW - ordered))
    SPL._row("comicfilm", "SFB", NOW - ordered, short_id="made: x", json=json.dumps({"id": "SFB", "idea": "CIP1", "plan": {"goes_on": "SF1"}}))
    best = {"SFB": (3000, "ytB"), "A": (5000, "ytA"), "C": (500000, "ytC")}
    assert LL.part2_free(best, ["C", "SFB", "A"], NOW) is free


# ------------------------------------------------------------------ alone-3: one sister waits at a time
def sisters_of(marks):
    return {r["id"]: json.loads(r["json"]) for r in core.store().rows("Stories") if r["kind"] == LL.IDEA and json.loads(r["json"]).get("sister") and r["id"] not in marks}


def test_a_grown_channel_orders_one_sister_and_no_next_while_it_waits(monkeypatch, sent, setting):
    setting("FOLLOW_DAY_VIEWS", "2000"); monkeypatch.setattr(LL, "_day_views", lambda *a: (2020.0, 2000.0))
    ids = [f"SF{k:02d}" for k in range(12)]; out = {k: core.iso(NOW - (5 + 5 * n) * D) for n, k in enumerate(ids)}
    for k in ids: core.store().append("Specials", [{"ts": out[k], "id": k, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt_" + k, "title": f"What If Film {k}", "premise": "to stop the wind"}])
    best = {k: (2020, "yt_" + k) for k in ids}; tick = lambda: LL.sisters(best, ids, out, {}, NOW)
    assert tick() == ["SF00"] and tick() == [] and len(sisters_of(())) == 1 and len(sent) == 1
    (iid, d), = sisters_of(()).items(); idea(iid, **dict(d, state="waiting", kept="SCX", laid=core.iso(NOW)))      # its film was laid aside: it blocks nothing
    assert tick() == ["SF01"] and len(sisters_of(())) == 2


def test_no_third_sister_in_a_row_even_while_none_waits(monkeypatch, sent, setting):
    monkeypatch.setattr(LL, "_twice_the_last", lambda *a: True)
    for k, plan in (("SF0", {}), ("SF1", {"hit": "SF0", "sister": True}), ("SF2", {"hit": "SF1", "sister": True})): SPL._row("comicfilm", k, NOW, short_id="made: x", json=json.dumps({"id": k, "plan": plan}))
    core.store().append("Specials", [{"ts": core.iso(NOW - 5 * D), "id": "SF2", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt_SF2", "title": "What If Film"}])
    assert LL.sisters({"SF2": (10, "yt_SF2")}, ["SF2"], {"SF2": core.iso(NOW - 5 * D)}, {}, NOW) == []


# ------------------------------------------------------------------ upgrade-3: a change of the cover alone, read by the code before this update
def test_the_record_of_a_cover_change_carries_a_new_title_too(monkeypatch, setting):
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True); _fake_media(monkeypatch)
    for k in ("DAY_TWO_ON", "CLICK_RULES_ON", "LONG_COLD_ON"): setting(k, "TRUE")
    _plant_film("SLOW", DAY - 2 * D, reach_days=[(0, 4000, 0.01), (1, 4000, 0.01)], life_days=[[0, 90, 0, 40, 0, 0], [1, 80, 0, 40, 0, 0]])
    assert DT.read(DAY) == [("SLOW", "b")]
    ch = DT.row("SLOW")["change"]; assert ch["what"] == "cover" and ch["new_title"] == ch["old_title"] == "What If You Never Slept"


# ------------------------------------------------------------------ alone-4: the rate at which a film runs grows with the channel
def life(fid, last): return {"yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "days": json.dumps([[0, last], [1, last], [2, last]]), "marks": "{}"}


@pytest.mark.parametrize("others,mine,climbs", [(5, 2200, False), (5, 5999, False), (5, 6000, True), (4, 2200, True), (4, 1999, False), (0, 2200, True)])
def test_a_film_runs_at_twice_our_usual_day_once_five_films_tell_it(setting, others, mine, climbs):
    setting("FOLLOW_DAY_VIEWS", "2000")
    core.store().append(LIFE.TAB, [life(f"O{k}", 3000) for k in range(others)] + [life("ME", mine)])
    assert DT._climbing(life("ME", mine)) is climbs


def test_our_small_films_never_lower_the_rate_under_the_cell(setting):
    setting("FOLLOW_DAY_VIEWS", "2000"); core.store().append(LIFE.TAB, [life(f"O{k}", 100) for k in range(6)])
    assert DT._climbing(life("ME", 1900)) is False and DT._climbing(life("ME", 2000)) is True
