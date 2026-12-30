"""The long films' cold start (JOB K15): the FIRST shut door, worked on alone (whatifs/longcold.py).
Eight planted groups: doors 0-5 shut, too few numbers, and the cards. Fake mode, no keys, no network."""
import datetime as dt, json, sys, types
import pytest
from whatifs import core, longcold as LC

NOW = dt.datetime(2027, 6, 1, 12, 0, tzinfo=dt.timezone.utc)
HEALTHY = dict(imp=5000, ctr=0.05, ret30=70, drop15=3, watched=60, views7=500, stopped=False)

@pytest.fixture(autouse=True)
def _on(setting):
    setting("LONG_COLD_ON", "TRUE"); setting("CLICK_RULES_ON", "TRUE")

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def film(n, pub, title=None, **k):
    """One public drawn long film (Specials setfilm + Lifetime + Reach + its click row), published at pub (a datetime)."""
    m = dict(HEALTHY); m.update(k); fid, yt = f"LF{n}", f"yt{n}"
    imp, ctr = m.pop("imp"), m.pop("ctr"); swap = m.pop("cover", "B")
    row = {"id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": yt, "ts": _iso(pub),
           "title": title or f"Film {n}", "sec": 600, "premise": "to win back a lost day"}
    curve = {"s": 600, "lost": m["drop15"], "line": m.get("middle_line", "the middle line nobody stayed for"),
             "ret30": m["ret30"], "drop15": m["drop15"], "s15": 600, "line15": m.get("steep_line", "YOU wake up rich and the bill is already paid")}
    if m.get("no_curve"): curve = {}
    else: row["stranger"] = json.dumps({"curve": {"7": curve}})
    core.store().append("Specials", [row])
    days = [[0, m["views7"], 0, round(m["views7"] * m["watched"] / 100, 1), 0, 0]] if not m.get("no_life") else []
    marks = {"7": [7, m["views7"]], "28": [28, m["views7"] * 3]}
    core.store().append("Lifetime", [{"yt_id": yt, "video_key": fid, "kind": "long", "published": _iso(pub),
                                      "marks": json.dumps(marks), "days": json.dumps(days), "covered": 28,
                                      "best": m["views7"], "state": "stopped" if m["stopped"] else "growing"}])
    if imp is not None:
        d1 = (pub + dt.timedelta(days=1)).strftime("%Y-%m-%d"); d5 = (pub + dt.timedelta(days=5)).strftime("%Y-%m-%d")
        core.store().append("Reach", [{"key": f"{d1}|{yt}", "date": d1, "video_id": yt, "impressions": imp, "ctr": ctr},
                                      {"key": f"{d5}|{yt}", "date": d5, "video_id": yt, "impressions": imp, "ctr": ctr}])
    if swap == "B":
        from whatifs import setplan as SPL
        SPL._row("comicclick", fid, pub, json=json.dumps({"vid": yt, "swap": {"step": "B", "at": _iso(pub + dt.timedelta(days=3))}}))
    return fid

def group(n, **k):
    """n films of one kind, oldest first, the newest 35 days old (every reading ripe). Returns their ids."""
    base = NOW - dt.timedelta(days=35 + 5 * (n - 1))
    return [film(i, base + dt.timedelta(days=5 * i), **k) for i in range(n)]

def measured(): return {m["id"]: m for m in LC.measured(NOW)}

def cards(kind=None, keypart=None):
    out = [r for r in core.store().rows("Owner_Actions")]
    return [r for r in out if (kind is None or r.get("kind") == kind) and (keypart is None or keypart in str(r.get("dedupe_key") or ""))]

# ------------------------------------------------------------------ the marks are settings, plain
def test_the_marks_stand_in_the_settings_with_the_desks_numbers():
    d = core.DEFAULTS
    assert d["LONG_COLD_ON"][0] == "TRUE"
    assert d["LONG_COLD_SHOWED_UNDER"][0] == "100" and d["LONG_COLD_CLICK_SHOWINGS"][0] == "1000"
    assert d["LONG_COLD_CLICK_PCT"][0] == "2"                    # half of all channels are 2 to 10 in 100 (YouTube's usual)
    assert d["LONG_COLD_RET30_PCT"][0] == "55" and d["LONG_COLD_RET30_VIEWS"][0] == "100"
    assert d["LONG_COLD_MIDDLE_DROP_PCT"][0] == "8" and d["LONG_COLD_WATCH_PCT"][0] == "40"
    assert d["LONG_COLD_TAKEOFF_VIEWS7"][0] == "10000" and d["LONG_COLD_OWN_MIN"][0] == "12"
    for k in d:
        if k.startswith("LONG_COLD_"): assert "auto -" not in d[k][1] or k == "LONG_COLD_ON"

def test_a_mark_moved_in_the_settings_moves_the_door(setting):
    group(2, imp=40)
    assert [measured()[i]["door"] for i in ("LF0", "LF1")] == [0, 0]
    setting("LONG_COLD_SHOWED_UNDER", "10"); assert [measured()[i]["door"] for i in ("LF0", "LF1")] != [0, 0]

def test_the_marks_move_to_our_own_lower_third_once_twelve_films_have_28_days(setting):
    for i in range(12): film(i, NOW - dt.timedelta(days=40 - i), ret30=30 if i < 4 else 70)
    got = LC.marks(list(LC.measured(NOW)))
    assert got["ret30"] == 70, got                              # the lower third of our own (30,30,30,30,70,...) tops at 70 by the sorted third
    setting("LONG_COLD_OWN_MIN", "13")
    assert LC.marks(list(LC.measured(NOW)))["ret30"] == 55      # under twelve aged films: still the desk's number

# ------------------------------------------------------------------ the eight planted groups
def test_door0_shown_to_nobody_acts_alone_even_when_every_later_door_is_also_shut():
    group(2, imp=40, ctr=0.0, ret30=5, drop15=40)
    st = LC.read(NOW); ms = measured()
    assert [ms[i]["door"] for i in ("LF0", "LF1")] == [0, 0]
    assert st["door"] == 0 and st["change"] == "scene_short" and st["since"] == "LF1"
    assert LC.now() == "scene_short" and LC.scene_for() == "LF1"
    lines = LC.week_lines(NOW); assert len(lines) == 1 and "Shown to 80" in lines[0] and "scene Short" in lines[0], lines

def test_door1_clicked_by_too_few_after_the_second_cover_acts_alone():
    group(2, imp=2000, ctr=0.01, ret30=10)
    st = LC.read(NOW); assert st["door"] == 1 and st["change"] == "other_kind"
    assert [measured()[i]["door"] for i in ("LF0", "LF1")] == [1, 1]

def test_door1_is_not_judged_before_the_second_cover_had_its_turn():
    group(2, imp=2000, ctr=0.01, cover=None)
    LC.read(NOW); assert LC.state().get("change", "") == "" and measured()["LF0"]["door"] is None

def test_door2_the_first_30_seconds_the_steepest_line_goes_word_for_word_to_the_writer():
    group(2, ret30=40, steep_line="YOU open the envelope and your name is inside")
    st = LC.read(NOW); assert st["door"] == 2 and st["change"] == "steepest_line"
    assert "YOU open the envelope and your name is inside" in "\n".join(LC.writer_lines())
    from whatifs import longlearn as LL
    assert any("YOU open the envelope" in l for l in LL.lines())

def test_door3_a_dead_stretch_in_the_middle():
    group(2, drop15=12, middle_line="the long wait at the station nobody stayed for")
    st = LC.read(NOW); assert st["door"] == 3 and st["change"] == "middle_lines"
    assert "the long wait at the station nobody stayed for" in "\n".join(LC.writer_lines())

def test_door4_liked_not_spread_the_next_place_goes_to_a_sibling():
    group(2, watched=55, stopped=True)
    st = LC.read(NOW); assert st["door"] == 4 and st["change"] == "sibling_next"

def test_door5_takes_off_the_follow_up_takes_the_next_place_and_no_film_is_added():
    ids = group(2, views7=12000)
    before = len(core.store().rows("Specials")); st = LC.read(NOW)
    assert set(st["winners"]) == set(ids)
    ideas = [r for r in core.store().rows("Stories") if r.get("kind") == "comicidea"]
    assert len(ideas) == 2 and len(core.store().rows("Specials")) == before
    assert "follow-up" in LC.week_lines(NOW)[0]

def test_too_few_numbers_nothing_is_said_and_nothing_changes():
    base = NOW - dt.timedelta(days=40)
    film(0, base, imp=None); film(1, base + dt.timedelta(days=5), imp=None)
    st = LC.read(NOW); ms = measured()
    assert ms["LF0"]["impressions4"] is None and ms["LF0"]["door"] is None and ms["LF1"]["door"] is None     # missing is never 0
    assert st.get("change", "") == "" and LC.week_lines(NOW) == [] and cards() == []

def test_under_a_thousand_showings_and_no_curve_the_click_is_not_judged():
    base = NOW - dt.timedelta(days=40)
    film(0, base, imp=250, ctr=0.0, no_curve=True); film(1, base + dt.timedelta(days=5), imp=250, ctr=0.0, no_curve=True)
    LC.read(NOW); assert LC.state().get("change", "") == ""         # 500 showings, 0 clicked, no curve: too few numbers for any door past SHOWN

def test_one_film_alone_never_changes_anything():
    film(0, NOW - dt.timedelta(days=40), imp=2000, ctr=0.01)
    st = LC.read(NOW); assert st.get("change", "") == "" and LC.now() == "" and LC.week_lines(NOW) == []

def test_two_doors_shut_at_once_only_the_first_acts():
    group(2, imp=2000, ctr=0.01, ret30=10, drop15=30)               # CLICKED and FIRST 30 SECONDS (and MIDDLE) all shut
    LC.read(NOW); assert LC.state()["door"] == 1 and LC.now() == "other_kind"
    assert LC.writer_lines() == []                                   # no opening lesson yet: the click door is worked on alone

# ------------------------------------------------------------------ held two films, set beside the two before
def test_a_change_that_helped_stays():
    group(2, imp=2000, ctr=0.01)
    base = NOW - dt.timedelta(days=35)
    film(2, base + dt.timedelta(days=10), imp=2000, ctr=0.06); film(3, base + dt.timedelta(days=15), imp=3000, ctr=0.05)
    st = LC.read(NOW)
    assert LC.now() == "other_kind" and st["tried"] and st["tried"][0]["result"] == "kept" and st["tried"][0]["change"] == "other_kind"

def test_a_change_that_did_not_help_is_taken_back_and_the_next_is_tried():
    group(6, imp=2000, ctr=0.01)
    st = LC.read(NOW)
    got = [(t["change"], t["result"]) for t in st["tried"]]
    assert got == [("other_kind", "rolled_back"), ("other_cover", "rolled_back")], got
    assert LC.now() == "other_title_form"

def test_the_film_being_made_is_never_touched():
    group(2, imp=40)
    LC.read(NOW)
    assert LC.now(begun=NOW - dt.timedelta(days=10)) == ""          # begun before the change was set: untouched
    assert LC.now(begun=NOW + dt.timedelta(days=1)) == "scene_short"
    assert LC.now() == "scene_short"

def test_the_check_passes_clean_and_fails_when_a_change_touches_the_film_in_hand():
    from whatifs import contract as CON
    film(0, NOW - dt.timedelta(days=40))
    assert CON.p_long_cold({"ep": "LF0"})[0] == CON.PASS
    assert CON.p_long_cold({"ep": "NOPE"})[0] == CON.NA
    from whatifs import setplan as SPL
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 0, "change": "scene_short", "applies_after": "LF0",
                                                           "activated": _iso(NOW + dt.timedelta(days=1))}))
    st, ev = CON.p_long_cold({"ep": "LF0"}); assert st == CON.FAIL and "being made" in ev

# ------------------------------------------------------------------ the cards, once each, with their default
def test_door0_four_in_a_row_the_phone_card_comes_once_with_its_default(monkeypatch):
    monkeypatch.setattr(LC, "_by_hand", lambda: True)      # the card waits for the by-hand road
    group(4, imp=30)
    LC.read(NOW); got = cards("longcold_phone")
    assert len(got) == 1 and "phone" in got[0]["text"] and "two minutes" in got[0]["text"]
    assert got[0].get("default_action") and "nothing changes" in got[0]["default_action"]
    LC.read(NOW + dt.timedelta(days=1)); assert len(cards("longcold_phone")) == 1

def test_door0_six_in_a_row_the_resting_card_comes_once():
    group(6, imp=30)
    LC.read(NOW); got = cards("posting_rest")
    assert len(got) == 1 and core.S("POSTING_RESTS_UNTIL")
    LC.read(NOW + dt.timedelta(days=1)); assert len(cards("posting_rest")) == 1

def test_after_two_failed_groups_of_five_the_halve_card_comes_once_with_its_default():
    group(10, imp=30)
    LC.read(NOW); got = cards("half_year")
    assert len(got) == 1 and "halve" in got[0]["text"].lower()
    assert "BUDGETSET" in got[0]["buttons"] and "nothing changes" in got[0]["default_action"]
    LC.read(NOW + dt.timedelta(days=1)); assert len(cards("half_year")) == 1

def test_a_year_at_door0_ends_in_the_resting_card_and_never_in_silence(monkeypatch):
    monkeypatch.setattr(LC, "_by_hand", lambda: True)      # the card waits for the by-hand road
    n = 52; base = NOW - dt.timedelta(days=35 + 7 * (n - 1))
    for i in range(n): film(i, base + dt.timedelta(days=7 * i), imp=30)
    before = len(core.store().rows("Specials"))
    LC.read(NOW)
    assert cards("posting_rest") and cards("longcold_phone") and cards("half_year")
    assert LC.week_lines(NOW) and LC.state()
    assert len(core.store().rows("Specials")) == before and core.store().rows("Cost_Log") == []

def test_no_more_films_and_no_more_money_in_a_planted_month():
    group(2, imp=2000, ctr=0.01); group(2, ret30=40)
    before_films = len(core.store().rows("Specials")); before_cost = len(core.store().rows("Cost_Log"))
    before_ideas = len([r for r in core.store().rows("Stories") if r.get("kind") == "comicidea"])
    LC.read(NOW)
    assert len(core.store().rows("Specials")) == before_films and len(core.store().rows("Cost_Log")) == before_cost
    assert len([r for r in core.store().rows("Stories") if r.get("kind") == "comicidea"]) == before_ideas
    assert len([r for r in core.store().rows("Stories") if r.get("kind") == "longcold"]) == 1      # ONE row, kept

def test_read_works_in_a_pause_and_is_idempotent_and_off_means_off(setting):
    setting("PAUSED", "TRUE"); group(2, imp=40)
    LC.read(NOW); first = LC.state(); LC.read(NOW)
    assert first["change"] == "scene_short" and LC.state()["change"] == "scene_short"
    setting("LONG_COLD_ON", "FALSE"); assert LC.now() == "" and LC.week_lines(NOW) == []
    assert LC.read(NOW).get("change", "") == ""

def test_a_film_from_before_the_channel_began_counts_for_no_door(setting):
    film(0, NOW - dt.timedelta(days=60), imp=30); film(1, NOW - dt.timedelta(days=40), imp=30); film(2, NOW - dt.timedelta(days=35), imp=30)
    setting("JUDGE_FROM", _iso(NOW - dt.timedelta(days=50)))
    assert set(measured()) == {"LF1", "LF2"}

def test_three_times_our_own_middle_is_a_takeoff_beside_the_fixed_line():
    film(0, NOW - dt.timedelta(days=50), views7=1000); film(1, NOW - dt.timedelta(days=45), views7=1000)
    film(2, NOW - dt.timedelta(days=40), views7=3500)
    ms = measured(); assert ms["LF2"]["winner"] is True and ms["LF0"]["winner"] is False

# ------------------------------------------------------------------ the places that choose ask now()
def test_the_cover_is_built_the_other_way_when_the_click_door_says_so(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    seen = []
    def run(paper, d, *a, **k):
        seen.append(json.load(open(paper)))
        from PIL import Image
        Image.new("RGB", (1280, 720), (200, 30, 30)).save(d + "/f00000.jpg")
        Image.new("RGB", (1280, 720), (255, 0, 255)).save(d + "/z00000.png")
        json.dump({"cover": {"heads": {"hero": [0, 0, 100, 100], "other": [300, 0, 400, 100]}, "boxes": {}, "hands": []}}, open(d + "/notes.json", "w"))
    order = {"hero": "you", "other": "lady", "hero_face": "sly", "other_face": "angry", "thing": "clock", "words": "TOO LATE"}
    CK.draw_cover(order, CK.WALLS[0], str(tmp_path / "plain"), run=run)
    plain = [e for e in seen[-1]["cover"]["elements"] if e["kind"] == "figure"][0]["headH"]
    from whatifs import setplan as SPL
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 1, "change": "other_cover", "activated": _iso(NOW - dt.timedelta(days=1))}))
    CK.draw_cover(order, CK.WALLS[0], str(tmp_path / "other"), run=run)
    other = [e for e in seen[-1]["cover"]["elements"] if e["kind"] == "figure"][0]["headH"]
    assert other < plain, (plain, other)                            # face not close: the whole scene

def test_another_form_of_title_stands_only_when_the_door_says_so(setting):
    setting("CLICK_RULES_ON", "FALSE")
    from whatifs import comicidea as CI, setplan as SPL
    idea = {"title": "What Happens If You Waved At Every Bus For Ten Years", "wish": "to be noticed by everyone",
            "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return",
            "rule": "you wave", "catch": "it never stops", "stakes": "your job"}
    assert CI.screen([idea])[0] == []
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 1, "change": "other_title_form", "activated": _iso(NOW - dt.timedelta(days=1))}))
    assert len(CI.screen([idea])[0]) == 1

def test_the_hour_moves_only_when_door0_says_so():
    from whatifs import comicfilm as CF, setplan as SPL
    import datetime as _dt
    early = NOW - dt.timedelta(hours=6)      # the day's hour lies more than HD_LEAD_H ahead: a nearer one is no hour for a film any more, moved or not
    plain = CF.publish_slot(early)
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 0, "change": "other_hour", "activated": _iso(NOW - dt.timedelta(days=1))}))
    moved = CF.publish_slot(early)
    assert plain and moved and _dt.datetime.fromisoformat(moved) - _dt.datetime.fromisoformat(plain) == _dt.timedelta(hours=6)

def test_the_next_title_comes_from_the_words_people_type_when_door0_says_so():
    from whatifs import setplan as SPL
    core.store().append("Search_Terms", [{"ts": _iso(NOW), "since": "", "term": "what if you could fly home", "views": 900, "engaged": 10}])
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 0, "change": "search_title", "activated": _iso(NOW - dt.timedelta(days=1))}))
    assert any("what if you could fly home" in l for l in LC.writer_lines())

def test_the_sibling_and_another_kind_pick_the_waiting_idea_by_the_standing_kinds(monkeypatch):
    from whatifs import comicidea as CI, topickinds as TK
    def idea(i, **k): return ({"id": i}, dict({"title": f"T{i}", "kind": "plain"}, **k))
    waiting = [idea("A"), idea("B", hit="LF9"), idea("C", kind="hunt")]
    assert LC.pick_idea(waiting, "sibling_next")[0]["id"] == "B"
    assert LC.pick_idea(waiting, "")[0]["id"] == "A"
    monkeypatch.setattr(TK, "on", lambda: True); monkeypatch.setattr(TK, "load", lambda: {}); monkeypatch.setattr(TK, "_effective", lambda s: (["hunt"], [], set(), set()))
    monkeypatch.setattr(CI, "ideas", lambda state=None: [{"kind": "plain"}])
    assert LC.pick_idea(waiting, "other_kind")[0]["id"] == "C"
    monkeypatch.setattr(CI, "ideas", lambda state=None: [{"kind": "plain"}, {"kind": "hunt"}])
    assert LC.pick_idea(waiting, "other_kind")[0]["id"] == "A"                    # one of our last three films had it
    monkeypatch.setattr(TK, "on", lambda: False); monkeypatch.setattr(CI, "ideas", lambda state=None: [])
    assert LC.pick_idea(waiting, "other_kind")[0]["id"] == "A"

def test_a_filed_idea_keeps_its_kind_of_topic():
    from whatifs import comicidea as CI
    CI.file_ideas([{"title": "What If You Kept A Kind", "kind": "only_you"}], NOW)
    assert CI.ideas("waiting")[0]["kind"] == "only_you"

def test_the_middle_fall_moves_to_the_upper_third_of_our_own_films():
    mets = [{"age": 30, "ret30": None, "drop15": float(i)} for i in range(1, 13)]
    assert LC.marks(mets)["drop"] == 9.0

def test_a_film_whose_door_is_not_read_yet_is_neither_kept_nor_taken_back():
    def met(i, age, ctr): return {"id": i, "winner": False, "door": None, "line15": "", "s15": 0, "line": "", "drop15": None, "ret30": None, "views": None,
                                  "impressions4": 5000, "impressions8": 5000 if age >= 8 else None, "ctr8": ctr, "cover_turned": age >= 8, "age": age, "marks": {}}
    shut = [dict(met(i, 30, 0.001), door=1) for i in ("A", "B")]
    st, _ev = LC._judge(shut + [met("C", 5, None), met("D", 5, None)])
    assert st["change"] == "other_kind" and st["tried"] == [], st

def test_the_by_hand_road_is_joined_so_the_phone_card_goes_out():
    group(4, imp=30)      # 27 Dec 2026: cell LONG_BY_HAND is in the code
    LC.read(NOW); assert LC._by_hand() and len(cards("longcold_phone")) == 1


def test_a_scene_short_is_due_for_the_door0_film(monkeypatch):
    from whatifs import scenecut as SC, setplan as SPL
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"door": 0, "change": "scene_short", "scene_for": "LF1", "activated": _iso(NOW - dt.timedelta(days=1))}))
    monkeypatch.setattr(SC, "on", lambda: True); monkeypatch.setattr(SC, "films", lambda now=None: [{"id": "LF1"}])
    assert SC.due(NOW) == "LF1"


def test_the_phone_cards_tap_opens_the_by_hand_road():
    from whatifs import core, handback as HB
    assert HB.long_word() == ""
    assert LC._phone_answer({}, "PHONE UPLOAD").startswith("noted") and HB.long_word() == "private" and core.S("LONG_BY_HAND") == "private"
