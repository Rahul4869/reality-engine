"""K32_2 (31 Dec 2026): the desk's ten rulings on K32, each held by what the program does."""
import json

from whatifs import core, caretaker as CT, cellmoves as CM, comicidea as CI, dash as DS, manage as MG, notify as NT, owner_brief as OB, publish as PUB, seo as SEO, storyrun as SR, storyshort as ST
from whatifs.org import palace as PAL


def test_one_list_of_the_long_films_under_the_newer_name():
    with open(SEO.__file__, encoding="utf-8") as f: assert f.read().count("\nLONG_LIST = ") == 1
    assert SEO.LONG_LIST[0] == "What if it happened to you: the full stories"


def test_a_new_sheet_is_seeded_with_no_passed_date():
    CT.ensure_expiry_seed()
    past = [r["item"] for r in core.store().rows("Expiry_Calendar") if r.get("expires") and r["expires"] < core.iso()[:10]]
    assert past == []


def test_a_trial_obeys_the_3d_switch(setting):
    setting("STORY_3D_ON", "FALSE")
    for kw in ({"rehearse": True}, {"own": 300.0}, {"rehearse": True, "own": 300.0}):
        got = SR.run(**kw); assert got["ok"] is False and got["skipped"] == "no 3D", (kw, got)


def test_painted_ships_on_and_the_older_tests_keep_the_old_look_in_their_own_sheet():
    """K51 (31 Dec 2026): a painted film is what the channel makes, so it ships TRUE; a Sheet that holds the older standard is moved."""
    assert core.DEFAULTS["PAINTED_ON"][0] == "TRUE" and "PAINTED_ON" not in CM.KEPT


def test_the_idea_lock_saves_a_film_idea_first_in_the_queue(setting):
    setting("STORY_ON", "TRUE")
    core.store().append(ST.TAB, [{"ts": "2026-12-01T00:00:00Z", "kind": CI.IDEA, "id": "CIold", "title": "older", "json": json.dumps({"title": "older", "state": "waiting"})}])
    for target in ("video", "reel"):
        said = f"What if your {target} of $1,000 could talk?"
        OB._save({"active": True, "target": target, "idea": said, "turns": []})
        reply, buttons = OB.lock()
        assert reply == f"Done: your idea '{said}' is saved as a film idea, and it is first in the queue." and [b[1] for b in buttons] == ["MENU|menu"]
        first = sorted(ST.rows(CI.IDEA), key=lambda r: str(r["ts"]))[0]; d = json.loads(first["json"])
        assert (first["title"], d["state"], d["source"]) == (said, "waiting", "owner")
    assert not core.S("OWNER_NEXT_PREMISE") and not core.S("OWNER_SPECIAL_TOPIC")
    assert "rest" in OB.button("BRIEF|preview")[0] and "rest" in OB.button("BRIEF|reelnow")[0]


def test_setup_buys_no_voice_sample_and_the_tick_waits_for_no_pick(setting, monkeypatch, capsys):
    import sys
    from whatifs import cli, voice_lab as VL
    setting("STORY_ON", "TRUE"); setting("VOICE", ""); setting("VOICE_SAMPLES_AT", "")
    monkeypatch.setattr(VL, "main", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a voice sample was bought")))
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "voices"]); cli.main()
    assert "no voice sample is bought" in capsys.readouterr().out
    assert not str(MG.tick().get("action")).startswith("waiting_for_voice")


def test_the_films_job_has_one_name_everywhere():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/.github/workflows/"
    with open(root + "special.yml", encoding="utf-8") as f: assert f.read().startswith("name: Films\n")
    with open(root + "repair.yml", encoding="utf-8") as f: assert ", Films, " in f.read()


def test_the_old_formats_left_the_founding_memory():
    PAL._SEED.clear(); PAL.ensure_seed(st=core.store())
    served = [r for r in PAL.rows() if r["status"] in PAL.SERVABLE]
    old = ("courtroom-comedy", "three short formats", "joke tournament", "trial's cast", "every topic starts as a short", "flat stage")
    assert not [(r["title"], w) for r in served for w in old if w in (str(r.get("title")) + " " + str(r.get("summary"))).lower()]


def test_the_dashboard_draws_no_switch_that_moves_nothing(setting):
    gone = ("affiliate_block", "skip_below_bar", "character_theater", "clip_sound")
    setting("STORY_ON", "TRUE"); s = DS.build_snapshot()
    assert not [k for k in gone if k in s["switches"]] and s["settings"]["shorts_per_week"] is None and s["program"] == {}
    setting("STORY_ON", "FALSE"); assert all(k in DS.build_snapshot()["switches"] for k in gone)


def test_a_setting_nobody_needs_says_so_first_also_on_a_live_sheet():
    for k in (*core.NEVER_READ, *core.OLDER_ROAD): assert core.DEFAULTS[k][1].startswith(core.UNUSED_WORDS), k
    st = core.store(); k = core.OLDER_ROAD[0]
    st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") != k] + [{"key": k, "value": "7", "note": "my own words"}]); core.settings(refresh=True)
    for _twice in (1, 2): CM.true_notes(st)
    row = next(r for r in st.rows("Settings") if r["key"] == k)
    assert (row["value"], row["note"]) == ("7", core.OLDER_PREFIX + "my own words")


class _Page:
    def __init__(self, j): self.status_code, self.text, self.j = 200, "", j
    def json(self): return self.j


def test_11_the_channel_page_gets_the_new_words_and_the_live_name_first(monkeypatch, setting):
    assert SEO.CHANNEL_DESCRIPTION == "You'd never dare.\nWe show you what happens if you do.\n\nSubscribe if you would."
    setting("CHANNEL_NAME", "Lantern Orchard")
    said = SEO.channel_keywords()
    assert said == ('"Lantern Orchard" lanternorchard "what if" "what if you" "what if animation" "what if stories" "what if stories animated" "what if you had powers" "what if you were a god" '
                    '"what if you could stop time" "what if love story" "superpower animation" "survival story animated" "hypothetical scenarios"') and len(said) <= 500
    setting("CHANNEL_NAME", "Very " + "long " * 120 + "name"); assert len(SEO.channel_keywords()) <= 500 and SEO.channel_keywords().count('"') % 2 == 0
    setting("CHANNEL_NAME", "Lantern Orchard")
    old = ("What if it happened to YOU? Powers, wishes, second chances, love: one impossible day, and you're inside it.\n\nWhat if you could read minds for one day?\nWhat if your dog could finally talk to you?\n"
           "What if you could go back and change one moment?\nWhat if your girlfriend could feel everything you feel?\n\nAnimated \"what if\" stories that start with a question you've secretly asked yourself, "
           "then go further than you expected.\n\nIf one of them makes you smile, subscribe and tell me in the comments: what's YOUR what if?")
    ch = {"description": old.replace("\n", "\r\n"), "keywords": '"what if" animation'}; put = []
    monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(SEO.requests, "get", lambda *a, **k: _Page({"items": [{"id": "UCx", "brandingSettings": {"channel": dict(ch)}}]}))
    monkeypatch.setattr(SEO.requests, "put", lambda url, **k: put.append(1) or ch.update(k["json"]["brandingSettings"]["channel"]) or _Page({}))
    setting("CHANNEL_WORDS_ON", "TRUE")
    assert SEO.channel_words() is True and ch == {"description": SEO.CHANNEL_DESCRIPTION, "keywords": said}
    assert SEO.channel_words() is False and len(put) == 1
    ch["description"] = old + " And a line of my own."; assert SEO.channel_words() is False and len(put) == 1


def test_12_no_channel_named_says_the_hold_once_and_asks_nothing(monkeypatch, setting):
    monkeypatch.setenv("G_REFRESH_YT", "new"); setting("YT_CHANNEL_OURS", ""); setting("YT_CHANNEL_MARK", "")
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "pipeline_stop|channel_unnamed"]
    PUB.tell_channel("unnamed"); card, = cards()
    assert card["text"] == "Uploads are on hold: no channel is named yet. Every finished film waits in Drive, nothing is lost. If this is on purpose, do nothing."
    assert NT.headline(card) == "Uploads are on hold" and NT.reason(card) != NT.ONLY_HE
    for _day in (1, 2, 3): PUB.tell_channel("unnamed")
    assert len(cards()) == 1 and NT.count_in(cards()[0].get("count"), 1) == 1
    core.store().update("Owner_Actions", "id", card["id"], {"status": "ANSWERED", "answer": "SEEN"})
    for _day in (1, 2): PUB.tell_channel("unnamed")
    assert len(cards()) == 1 and NT.count_in(cards()[0].get("count"), 1) == 1 and cards()[0]["status"] == "ANSWERED"
