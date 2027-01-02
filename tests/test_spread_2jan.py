"""GAPS 5 (2 Jan 2027): winning, keeping and bringing back viewers. Offline, WI_FAKE=1."""
import json

import pytest
from whatifs import carousel as CA, core, comicwrite as CW, filmteaser as FT, release as REL
from tests.test_filmteaser_1jan import film, short, picker, plan, on      # noqa: F401 - fixture

LINE = "Send this to the one who would take the deal"


# ------------------------------------------------------------------ 2. a reason to send it
def test_only_an_honest_send_line_is_kept():
    assert CW.send_of({"send_line": LINE + "."}) == LINE
    for bad in ("Send this to everyone you know right now today", "Please send this to the one who would take it", "Send this to the one; who=x would do it here",
                "Like and send this to the one who would", "Send this to a friend", "Tell the one who would take this deal today", "", None):
        assert CW.send_of({"send_line": bad}) == "", bad


def test_the_writer_is_asked_for_it_and_a_mend_keeps_it():
    assert "send_line" in CW.SEND_ASK
    out = CW._keep_sub({"x": 1}, {"send_line": LINE})
    assert out["send_line"] == LINE


def test_the_reel_s_last_row_carries_it(on, setting):
    setting("META_ON", "TRUE"); setting("IG_PROFILE_LINK_SURE", "TRUE")
    t, p = plan(ask=picker()[0]); p["send"] = LINE
    rows = FT.small(p, "meta"); words = [r[2] for r in rows]
    bottom = max(rows, key=lambda r: r[4])[2]
    assert "SEND THIS TO" in bottom and any("FULL FILM" in w for w in words)
    assert not any("SEND THIS" in r[2] for r in FT.small(p, "youtube"))
    assert FT.turns(p).endswith(";send=" + LINE)
    assert FT.turns_again("story_scene_of=X" + FT.turns(p), {}) == "story_scene_of=X"


def test_without_the_link_row_the_send_line_takes_the_follow_row_s_place(on, setting):
    setting("META_ON", "TRUE"); setting("FOLLOW_REST_SURE", "TRUE")
    t, p = plan(ask=picker()[0]); p["send"] = LINE
    words = " ".join(r[2] for r in FT.small(p, "meta"))
    assert "SEND THIS TO" in words and "FOLLOW" not in words


def test_no_line_no_send(on, setting):
    setting("META_ON", "TRUE")
    t, p = plan(ask=picker()[0])
    assert "SEND" not in " ".join(r[2] for r in FT.small(p, "meta")) and "send=" not in FT.turns(p)
    row = {"id": "S1", "kind": "short", "title": "What if cats could talk?", "script": "Your cat talks.", "turns": ""}
    assert "Send" not in json.dumps(REL.texts(row))


def test_the_caption_carries_it_on_instagram_and_facebook_only():
    row = {"id": "S1", "kind": "short", "title": "What if cats could talk?", "script": "Your cat talks.", "turns": "story_scene_of=L;send=" + LINE}
    tx = REL.texts(row)
    assert LINE + "." in tx["instagram"]["caption"] and LINE + "." in tx["facebook"]["description"]
    assert LINE not in tx["youtube"]["description"]
    assert not tx["instagram"]["caption"].split("\n")[-1].startswith(LINE) or "#" not in tx["instagram"]["caption"]
    assert REL.text_issues("instagram", tx["instagram"]["caption"]) == [] and REL.text_issues("facebook", tx["facebook"]["description"]) == []


# ------------------------------------------------------------------ 1. picture posts from the story films
def _public_film(setting, fid="LF1", hours=48):
    setting("META_ON", "TRUE")
    at = core.now_utc() - __import__("datetime").timedelta(hours=hours)
    core.store().append("Specials", [{"ts": core.iso(at), "id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "v1", "title": "What If Your Kettle Could Fly?", "file": "drive:F1", "publish_at": core.iso(at)}])


def test_the_words_of_a_picture_post():
    got = CA.story_words("What If Your Kettle Could Fly?", {"mirror": "Your mum would ground it.", "dare": {"claim": "It only flies when you lie.", "ask": "Would you lie?"}})
    assert 4 <= len(got) <= 6 and got[0][0] == "What If Your Kettle Could Fly?" and got[-1][0] == "THE WHOLE STORY"
    assert 4 <= len(CA.story_words("What If Dogs Talk", {})) <= 6


def test_stills_are_cut_from_the_film_to_four_by_five(tmp_path):
    import subprocess
    from PIL import Image
    film = str(tmp_path / "f.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=10:duration=20", film], check=True)
    got = CA.stills(film, 5, str(tmp_path / "s"))
    assert len(got) == 5 and all(Image.open(p).size == (864, 1080) for p in got)


def test_a_public_film_gets_one_picture_post_a_day(setting, monkeypatch):
    _public_film(setting); _public_film(setting, "LF2", 30)
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})

    def make(row):
        core.store().append("Carousels", [{"ts": core.iso(), "episode_id": k, "files": "a,b,c,d", "caption": "q?", "status": "READY", "ig_id": ""} for k in (row["id"], row["id"] + "|fb")]); return True
    monkeypatch.setattr(CA, "story_make", make)
    assert CA.story_tick() == "LF2"
    st = {r["episode_id"]: r["status"] for r in core.store().rows("Carousels")}
    assert st == {"LF2": "POSTED", "LF2|fb": "POSTED"}
    assert CA.story_tick() is None                                                          # its own day
    assert CA.story_tick(core.now_utc() + __import__("datetime").timedelta(hours=21)) == "LF1"


def test_the_switch_and_the_door_stop_the_picture_post(setting, monkeypatch):
    _public_film(setting, hours=2)
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})
    assert CA.story_tick() is None and not core.store().rows("Carousels")                       # never the day it went public
    setting("PICTURE_POSTS_ON", "FALSE"); assert CA.story_tick(core.now_utc() + __import__("datetime").timedelta(days=2)) is None


# ------------------------------------------------------------------ 7. the hand list
def test_one_block_of_the_hand_list_in_the_order_of_doing(setting, monkeypatch):
    from whatifs import postpage as PP, shown as SHOWN
    _public_film(setting)
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})
    PP.keep("LF1", titles=["What If Your Kettle Flew?"], covers={"B": "drive:CB"})
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "yt_id": "s1", "turns": "story_scene_of=LF1;story_scene=1", "slate": "story:LF1.1"}])
    got = PP.hand_list()
    assert len(got) == 1 and got[0]["id"] == "LF1"
    do = [s["do"] for s in got[0]["steps"]]
    for word in ("cover 2 and title 2", "playlist", "pin", "Related video", "end screen", "dubs", "story", "first" if False else "one group", "second group", "Answer two comments"):
        assert any(word.lower() in x.lower() for x in do), word
    assert "What If Your Kettle Flew?" == got[0]["steps"][0]["copy"]
    assert PP.snapshot()["hand"][0]["id"] == "LF1"
    html = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert "function postHand(" in html and "${postHand(p)}" in html


def test_what_the_program_did_itself_is_not_listed(setting, monkeypatch):
    from whatifs import postpage as PP, shown as SHOWN, seo as SEO
    _public_film(setting)
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})
    core.store().append("Feature_Ledger", [{"stage": SEO.LONG_STAGE, "episode_id": "LF1", "status": "added", "feature": "playlist"}])
    assert not any("playlist '" in s["do"] for s in PP.hand_list()[0]["steps"])


def test_two_weak_days_give_one_card_with_a_new_title_and_cover(setting, monkeypatch):
    from whatifs import daytwo as DT, handback as HB, postpage as PP, notify as NT, longcold as LC
    setting("DAY_TWO_ON", "TRUE"); monkeypatch.setattr(HB, "hands_off", lambda: True)
    now = core.now_utc(); pub = now - __import__("datetime").timedelta(hours=72)
    monkeypatch.setattr(LC, "_films", lambda n: [({"id": "LF1", "yt_id": "v1", "title": "What If Your Kettle Could Fly?"}, pub)])
    monkeypatch.setattr(DT, "_numbers", lambda r, p: {"impressions": 0.0, "ctr": None, "avg_view_pct": None, "ret30": None})
    monkeypatch.setattr(DT, "_days_there", lambda *a: True)
    PP.keep("LF1", titles=["What If Your Kettle Flew?"], covers={"B": "drive:CB"})
    DT.read(now); DT.read(now)
    got = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "daytwo_hand|LF1"]
    assert len(got) == 1 and "What If Your Kettle Flew?" in got[0]["text"] and "CB" in got[0]["text"]


# ------------------------------------------------------------------ 3. Instagram and Facebook count
def test_a_reel_that_keeps_people_is_a_winner():
    from whatifs import breakout as BO
    sig = {"reach": 100000, "shares": 0, "reposts": 0, "ig_reels_avg_watch_time": 36000}
    assert BO.reel_hit(100, [], sig, 40)[0] == "stays"
    assert BO.reel_hit(100, [], dict(sig, ig_reels_avg_watch_time=12000), 40)[0] == ""
    assert BO.reel_hit(100, [], dict(sig, reach=3), 40)[0] == ""


def test_a_winning_reel_steers_the_next_long_film(monkeypatch):
    from whatifs import breakout as BO, longlearn as LL, scenecut as SC
    got = []
    monkeypatch.setattr(SC, "_special", lambda k: {"SH1": {"id": "SH1", "turns": "story_scene_of=LF1;story_scene=1", "slate": "story:LF1.1"}, "LF1": {"id": "LF1", "yt_id": "v1"}}.get(k, {}))
    monkeypatch.setattr(LL, "hit", lambda *a, **k: got.append((a[0], a[1], k.get("reel"))))
    BO._steers("SH1", 50000, "instagram", core.now_utc())
    assert got == [("LF1", "v1", "Instagram")]


def test_demand_and_the_newest_hit_lift_an_idea(setting):
    from whatifs import comicidea as CI, comicfilm as CF
    kept = [{"title": "plain", "best": 7.0}, {"title": "wanted", "best": 6.0}, {"title": "proven", "best": 6.5, "hit": "v9"}]
    CI.rank_up(kept, [{"hit": "v9", "views": 5e6}], lambda q: [2_000_000] if q == "wanted" else [10])
    best = {i["title"]: i["best"] for i in kept}
    assert best == {"plain": 7.0, "wanted": 8.0, "proven": 7.5}


# ------------------------------------------------------------------ 4. a reason to come back
def test_the_one_ask_names_the_next_films_question(setting, monkeypatch):
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "_line", lambda: [{"id": "CF2", "title": "What if the moon was glass?"}])
    monkeypatch.setattr(CF, "_ready", lambda: [])
    assert CW.next_question("CF1") == "What if the moon was glass?"
    assert CW.next_question("CF2") == ""
    p = {"sub_ask": "Subscribe. Draw it yourself.", "next_q": "What if the moon was glass?"}
    assert CW.sub_lines(p)[1] == "Coming: What if the moon was glass? Subscribe."
    assert CW.sub_lines({"sub_ask": "Subscribe. Draw it yourself."})[1] == "Subscribe. Draw it yourself."
    setting("NEXT_ASK_ON", "FALSE"); assert CW.next_question("CF1") == ""


def test_a_day_is_named_only_with_two_films_waiting(setting, monkeypatch):
    import datetime as dt
    from whatifs import postpage as PP, shown as SHOWN, comicfilm as CF
    now = core.parse_iso("2027-01-04T12:00:00Z")
    rows = [{"id": i, "kind": CF.KIND, "yt_id": "v" + i, "status": "POSTED"} for i in "ab"]
    monkeypatch.setattr(core, "store", core.store)
    monkeypatch.setattr(PP, "store", lambda: type("S", (), {"rows": lambda self, t: rows})())
    hours = {"a": now + dt.timedelta(days=1), "b": now + dt.timedelta(days=3)}
    monkeypatch.setattr(SHOWN, "public_hours", lambda r, n=None: hours)
    assert PP.next_day(now) == "Tuesday"
    hours.pop("b"); assert PP.next_day(now) == ""


def test_three_parts_are_asked_one_after_the_other(setting, monkeypatch):
    from whatifs import comicidea as CI, longlearn as LL, shown as SHOWN, storyshort as ST, setplan as SPL
    kept, asked, done = [], [], {}
    monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [({"id": i, "yt_id": "v" + i}, None) for i in ("B", "A")])
    monkeypatch.setattr(ST, "rows", lambda kind: kept)
    monkeypatch.setattr(SPL, "_row", lambda kind, i, now, **k: kept.append(dict(k, id=i)))
    monkeypatch.setattr(LL, "second_parts", lambda: done)
    monkeypatch.setattr(LL, "part2", lambda fid, yt, v, now=None, no=2, trial=False: asked.append((fid, no)) or "i" + fid)
    CI.three_parts(); CI.three_parts()
    assert asked == [("B", 2)]
    done["B"] = "A"; CI.three_parts()
    assert asked == [("B", 2), ("A", 3)]
    assert LL._part2_title("What if the sea stood still?", 3).endswith("Part 3")


# ------------------------------------------------------------------ 5. the first 30 seconds and every minute
SPINE = {"rule": "whatever he draws comes alive", "bill": "every drawing eats one memory"}


def _lines(*says): return [{"say": s, "who": "", "place": "room"} for s in says]


def test_the_rule_the_price_and_the_open_question_are_looked_for():
    good = _lines("Whatever he draws comes alive.", "But each drawing eats a memory of his.", "What will he forget first?")
    assert CW.opening_faults(good, SPINE) == []
    bad = _lines(*(["A man sits at a table and looks at the wall for a long quiet while."] * 60))
    got = " | ".join(CW.opening_faults(bad, SPINE))
    assert "second 12" in got and "second 30" in got and "left open" in got


def test_a_miss_is_rewritten_once_and_never_stops_the_film(setting, monkeypatch):
    bad = _lines("A man sits at a table.", "He looks at the wall.")
    good = _lines("Whatever he draws comes alive.", "But each drawing eats a memory of his.")
    asked = []
    monkeypatch.setattr(CW, "laws_step", lambda *a, **k: asked.append(1) or (good, []))
    assert CW.opening_step(bad, [], SPINE, None, None, None, lambda l, c: [])[0] == good and asked == [1]
    def boom(*a, **k): raise CW.Held("money: no room")
    monkeypatch.setattr(CW, "laws_step", boom)
    assert CW.opening_step(bad, [], SPINE, None, None, None, lambda l, c: [])[0] == bad
    setting("OPENING_CHECK_ON", "FALSE")
    assert CW.opening_step(bad, [], SPINE, None, None, None, lambda l, c: [])[0] == bad


# ------------------------------------------------------------------ 8. never colour alone
def test_the_picture_order_says_never_by_colour_alone(setting, monkeypatch, tmp_path):
    from whatifs import paintbuy as PB
    sent = []
    monkeypatch.setattr(PB, "flow_rules", lambda sheet, text, most: sent.append(text) or text)
    def stop(*a, **k): raise RuntimeError("far enough")
    monkeypatch.setattr(PB, "kind_of", lambda s: "")
    monkeypatch.setattr(PB, "_paper", stop)
    for on in (True, False):
        setting("COLOUR_PLUS_SHAPE_ON", "TRUE" if on else "FALSE")
        try: PB.buy_sheet("F1", {"id": "s1", "text": "One picture."}, str(tmp_path))
        except RuntimeError: pass
        assert (PB.NOT_BY_COLOUR in sent[-1]) is on


def test_each_new_piece_has_its_own_switch(setting):
    from whatifs import postpage as PP
    for cell in ("SEND_LINE_ON", "HAND_LIST_ON", "PICTURE_POSTS_ON", "REEL_STEERS_ON", "IDEA_RANK_ON", "NEXT_ASK_ON", "THREE_PART_ON", "OPENING_CHECK_ON", "COLOUR_PLUS_SHAPE_ON"): assert core.S(cell, bool), cell
    setting("HAND_LIST_ON", "FALSE")
    assert PP.hand_list() == []


# ------------------------------------------------------------------ the reader's four small points (18, 22, 39, 40)
def test_a_shorts_page_offers_its_spare_titles(setting, monkeypatch):
    from whatifs import postpage as PP, storyshort as ST
    monkeypatch.setattr(ST, "rows", lambda kind: [{"id": "S1", "json": '{"titles": ["Two", "Three"]}'}] if kind == "shorttitles" else [])
    assert PP._spares("S1") == ["Two", "Three"] and PP._spares("S2") == []


def test_the_page_says_watch_it_first():
    import pathlib
    from whatifs import postpage as PP
    html = (pathlib.Path(__file__).parent.parent / "mission_control" / "mission_control.html").read_text(encoding="utf-8")
    assert html.count("+ watch +") == 2 and "sound on, before you publish" in PP.WATCH_FIRST and core.S("WATCH_FIRST_ON", bool)


def test_a_hand_film_gets_one_plain_word(setting, monkeypatch):
    from whatifs import monday as MON, handback as HB
    rows = [{"kind": "short", "video_key": k, "yt_id": "v" + k, "published": "2027-01-02T00:00:00Z", "title": k} for k in ("a", "b", "c")]
    monkeypatch.setattr(MON, "store", lambda: type("S", (), {"rows": lambda self, t: [] if t == "Specials" else rows})())
    monkeypatch.setattr(HB, "_ledger", lambda: set())
    monkeypatch.setattr(HB, "_by_person", lambda r, led: True)
    monkeypatch.setattr(HB, "_read", lambda r, days=2: r["video_key"] != "c")
    monkeypatch.setattr(HB, "_spread", lambda r, kind="short", days=None: 500 if r["video_key"] == "a" else 3)
    got = sorted(MON.hand_words(core.parse_iso("2027-01-04T00:00:00Z")))
    assert got == ["a: shown to strangers.", "b: not shown yet.", "c: too early to say."]


def test_clicks_and_thirty_seconds_stand_side_by_side(setting, monkeypatch):
    from whatifs import monday as MON, daytwo as D2, longcold as LC
    t = core.parse_iso("2027-01-02T00:00:00Z")
    monkeypatch.setattr(LC, "_films", lambda now: [({"id": "F1", "title": "Glass moon"}, t)])
    monkeypatch.setattr(D2, "_numbers", lambda r, p: {"ctr": 0.06, "ret30": 30.0})
    monkeypatch.setattr(D2, "_prior_medians", lambda f, p: (None, None))
    assert MON.two_figures(t) == ["Glass moon: clicks 6.0%, still watching at 30 s 30%; weak side: the first half minute."]
