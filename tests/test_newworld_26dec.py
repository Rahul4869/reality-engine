"""26 December 2026: the old plan leaves the texts, seeds and lists the departments live by; the free shelf of 3D Short stories is off; long films get their list and their card."""
import datetime as dt, glob, json, os, shutil

import pytest

from whatifs import core, costguard as CG, hdgate as HD, manage as MG, models as M, notify as NT, outlier_lab as OL, plain as PL, preprod as PP, publish as PUB, seo as SEO, smallwatch as SW, storyshort as ST, unwatched as UNW
from whatifs.org import palace as PAL

RETIRED = ("owner.breakout_fund", "owner.cadence_4_a_month", "plat.kling_hero", "fmt.case_files", "fmt.deep_trial", "growth.rpm", "v2cb.winner_gets_one_follow_up", "v2cb.three_a_week",
           "v2cb2c.no_cutdown_the_short_is_the_product")
ADDED = ("owner.one_kind", "owner.long_films_first", "owner.voices_narrator_and_figures", "plat.own_stage")
WAS = {   # the summaries a filled memory holds today
    "owner.never_cut": "Never cut to save money: packaging tests, the accuracy pass, the opening animated scene, the reserve. Long-episode money is reserved before any extra.",
    "owner.concept": "The channel <<CHANNEL>> (brand Reality Engine) is <<CHANNEL_IS>>. Never mundane.",
    "owner.taste_feel": "People must RELATE and FEEL: it happens to YOU, first person, inside the scene, my body. The product is a feeling - dread, wonder, scale, awe, shock.",
    "owner.not_adopted": "Explored and NOT adopted - do not re-propose unless the owner asks: a plain what-if or 'who would win' channel; small-claims court.",
}
OLD_WORDS = ("4 long videos a month", "carries over", "Kling", "3D", "first person", "plain what-if", "Case Files", "science framing", "cut-down")
NOW = dt.datetime(2026, 12, 26, 12, tzinfo=dt.timezone.utc)


def _id(key): return PAL.item_id("seed:" + key)


def _old_seed(to):
    """The founding files as they were: nothing retired, the new items not there, the reworded ones in their old words."""
    for f in glob.glob(os.path.join(PAL.SEED_DIR, "*.json")):
        with open(f, encoding="utf-8") as fh: doc = json.load(fh)
        if os.path.basename(f) in PAL.NOT_FOUNDING or not isinstance(doc, dict) or "items" not in doc: shutil.copy(f, to); continue
        items = [dict(i) for i in doc["items"] if i["key"] not in ADDED]
        for i in items:
            i.pop("status", None) if i["key"] in RETIRED else None
            if i["key"] in WAS: i["summary"] = WAS[i["key"]]
        with open(os.path.join(to, os.path.basename(f)), "w", encoding="utf-8") as fh: json.dump(dict(doc, items=items), fh)


def test_a_memory_that_holds_the_old_plan_ends_up_with_the_new_one(tmp_path, monkeypatch):
    old = tmp_path / "seed"; old.mkdir(); _old_seed(str(old)); st = core.store()
    new = PAL.SEED_DIR; monkeypatch.setattr(PAL, "SEED_DIR", str(old)); PAL._SEED.clear(); PAL.ensure_seed(st=st)
    monkeypatch.setattr(PAL, "SEED_DIR", new); PAL._SEED.clear()
    assert PAL.get(_id("owner.cadence_4_a_month"))["status"] == "accepted" and "plain what-if" in PAL.get(_id("owner.not_adopted"))["summary"]
    got = PAL.ensure_seed(st=st)
    assert PAL.seed_issues() == [] and got["added"] == len(ADDED) and got["retired"] == len(RETIRED) and got["updated"] >= len(WAS)
    by = {r["id"]: r for r in PAL.rows()}
    assert all(by[_id(k)]["status"] == "retired" for k in RETIRED), "a pinned item too: the plan it states is closed"
    assert all(by[_id(k)]["status"] == "accepted" for k in ADDED)
    served = {r["seed_key"]: by[r["id"]]["summary"] for r in PAL.seed_items()[0] if by[r["id"]]["status"] in PAL.SERVABLE}
    for k in (*WAS, *ADDED): assert not [w for w in OLD_WORDS if w in served[k]], (k, served[k])
    pb = PAL.playbook("D1", rs=PAL.rows(), record=False)["items"]
    assert _id("owner.long_films_first") in pb and _id("owner.cadence_4_a_month") not in pb
    words = " ".join(served[k] for k in ADDED)
    for w in ("long drawn what-if story films", "one impossible thing", "catch", "upright scenes", "3 a week", "5 once three", "No bought picture and no bought clip", "compilation", "carried over", "its own voice", "no gore"):
        assert w in words, w
    again = PAL.ensure_seed(st=st); assert "retired" not in again and again["updated"] == 0 and again["added"] == 0
    k = _id("growth.rpm"); PAL.transition(k, "proposed", "owner", "he asked for it back"); PAL.transition(k, "accepted", "owner", "he asked for it back")
    assert "retired" not in PAL.ensure_seed(st=st) and PAL.get(k)["status"] == "accepted", "retired once: what is brought back stays"


def test_the_channel_is_one_sentence_of_the_one_kind(setting):
    for on in ("TRUE", "FALSE"):
        setting("STORY_ON", on); said = core.channel_is()
        assert "long drawn what-if stories" in said and "flat stage" in said and "3D" not in said and "court" not in said


def test_the_old_shelf_is_off_and_no_model_is_asked(setting, monkeypatch):
    def never(*a, **k): raise AssertionError("asked")
    for mod, name in ((ST, "write_ahead"), (ST, "ahead_due"), (UNW, "pictures_ahead"), (UNW, "pictures_due"), (M, "ask"), (PP, "_draft")): monkeypatch.setattr(mod, name, never)
    setting("STORY_ON", "TRUE"); setting("PREPROD_ON", "TRUE"); setting("STORY_AHEAD_N", "30")      # the live Sheet may still say 30
    assert core.DEFAULTS["STORY_AHEAD_N"][0] == "0" and PP.OLD_SHELF is False
    for force in (False, True): assert PP.run(check_only=True, force=force) == "no" and PP.run(force=force) == {"ok": True, "due": False, "paper": {"written": 0, "why": "no idea waits"}}      # the long films' papers are its one work
    setting("PAUSED", "TRUE"); assert PP.run(check_only=True) == "no" and PP.run()["due"] is False


def _film(i, status="PRIVATE (the desk looks at it and opens it)", fmt="comic", ts=None):
    core.store().append("Specials", [{"ts": ts or core.iso(NOW), "id": i, "kind": "setfilm", "format": fmt, "title": "T " + i, "yt_id": "v" + i, "status": status}])


def test_a_public_long_film_goes_into_the_one_list_and_has_one_card(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); listed, seen = [], {"vA": "public", "vB": "private"}
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": seen[v]}); monkeypatch.setattr(PUB, "yt_playlist", lambda v, name, about="": listed.append((v, name)) or True)
    _film("A"); _film("B")
    HD.long_tick(NOW); HD.long_tick(NOW)
    cards = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "end_screen"]
    assert len(cards) == 1 and "https://studio.youtube.com/video/vA/edit" in cards[0]["text"] and listed == [("vA", SEO.LONG_LIST[0])]
    assert "end_screen" in NT.OPTIONAL and "end_screen" in NT.NOBODY and "end_screen" in PL.BY_LINK
    seen["vB"] = "public"; HD.long_tick(NOW); assert [v for v, _n in listed] == ["vA", "vB"]


def test_the_niche_cells_reach_a_filled_sheet_once_and_a_typed_value_stays(setting):
    st = core.store(); old = dict(MG.NICHE_FLIPS)
    for k in old: setting(k, old[k][0])
    setting("RESEARCH_YT_QUERIES", "my own words"); setting("NICHE_MOVE_DONE", "")
    assert set(MG.niche_move(st)) == set(old) - {"RESEARCH_YT_QUERIES"} and core.S("STORY_AHEAD_N") == "0" and core.S("RESEARCH_YT_QUERIES") == "my own words"
    seen = core.S("TREND_CHANNELS").split(","); assert len(seen) == len(set(seen)) == 10 and all(SW._ID.match(c) for c in seen)
    setting("STORY_AHEAD_N", "30"); assert MG.niche_move(st) == [] and core.S("STORY_AHEAD_N") == "30"
    assert "science" not in core.DEFAULTS["RESEARCH_YT_QUERIES"][0] and "survive" not in core.DEFAULTS["SCOUT_QUERIES"][0]


def test_the_weekly_look_reads_a_channel_by_its_id(setting, monkeypatch):
    asked = []
    class R:
        def __init__(self, j): self.j = j
        def json(self): return self.j
    def get(url, headers=None, params=None, timeout=0):
        if url.endswith("channels"): asked.append(params); return R({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]})
        if url.endswith("playlistItems"): return R({"items": [{"contentDetails": {"videoId": "a"}}]})
        return R({"items": [{"snippet": {"title": "t", "channelTitle": "Their Name"}, "statistics": {"viewCount": "5"}, "contentDetails": {"duration": "PT9M"}}]})
    cid = "UC" + "x" * 22; setting("TREND_CHANNELS", cid + ",@h"); monkeypatch.setattr(MG.requests, "get", get); monkeypatch.setattr(MG, "gheaders", lambda: {})
    assert [o["channel"] for o in MG._outliers()] == ["Their Name", "Their Name"] and asked[0]["id"] == cid and asked[1]["forHandle"] == "@h"


def test_the_lab_watches_one_long_hit_a_week_whole_and_keeps_none_of_their_words(setting, monkeypatch):
    cid = "UC" + "y" * 22
    vids = [{"video_id": f"long{k}", "title": f"Their Own Words {k}", "length_s": 600, "published": core.iso(NOW - dt.timedelta(days=3 + k)), "views": 900_000 - k if k < 2 else 1000} for k in range(6)]
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", cid); monkeypatch.setattr(SW, "_read", lambda c, now: vids); monkeypatch.setattr(OL, "now_utc", lambda: NOW)
    looks, cards = [], []
    from whatifs import craft as CR, drift as DR, governor as G, orchestra as OR
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: None)
    monkeypatch.setattr(OR, "heavy_allowed", lambda **k: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(M, "ask_video", lambda system, prompt, url, seconds=60, **k: looks.append((system, seconds, k.get("low"))) or {"why_it_works": "w", "turns": "40 s", "chapters": "3", "end": "answer"})
    monkeypatch.setattr(CR, "intake_technique", lambda card, *a: cards.append(card) or {"status": "trial"})
    setting("OUTLIER_LAB_ON", "TRUE"); setting("OBS_LAB_ENDS_ON", "TRUE")
    assert OL.run() == ["long0"] and len(looks) == 1 and looks[0][1:] == (600, True) and "turns" in looks[0][0] and "chapters" in looks[0][0]
    assert "chapters: 3" in cards[0]["payoff_structure"] and "40 s" in cards[0]["cut_rhythm"]
    assert OL.run() == [] and len(looks) == 1, "one long film a week"
    stored = repr(core.store().rows("Outlier_Lab")) + repr(cards) + repr(core.store().rows(SW.TAB)); assert "Their Own Words" not in stored


def test_the_weekly_cost_mail_sets_a_drawn_film_beside_its_own_price(setting, monkeypatch):
    from whatifs import comicfilm as CF
    sent = []; monkeypatch.setattr(NT, "mail", lambda *a, **k: sent.append(a)); setting("STORY_ON", "TRUE"); setting("COMIC_DRAWER", "stage")
    assert CF.pictures_most({}) == 0
    monkeypatch.setattr(CG, "deviation_report", lambda days=7: [("visuals", 300.0, 200.0, 50)])
    setting("DEVIATION_MAIL_WEEK", ""); assert CG.weekly_deviation_mail() is False and not sent, "the old long video is compared with nothing"
    _film("C", ts=core.iso()); core.cost("claude_opus", "anthropic", 1, 20.0, "C"); core.flush_costs()
    setting("DEVIATION_MAIL_WEEK", ""); assert CG.weekly_deviation_mail() and "a long film cost more than planned: about Rs " in sent[0][2] and "a video" not in sent[0][2]
    assert f"against Rs {round(CF.plan_inr(pictures=0)['all']):,}." in sent[0][2], "today's kept price, no bought picture in it"
