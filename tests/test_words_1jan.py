"""Texts a person reads (report A1, 1 January 2027): one test for each repaired text maker; each is red without its repair."""
import datetime as dt, json, os

from whatifs import caretaker as CT, comicfilm as CF, core, digests as DG, filmlaws as FL, filmmodels as FMD, governor as G, ladder as LAD, makingof as MO
from whatifs import microscope as MS, notify as NT, publish as PUB, release as REL, seo as SEO, setplan as SPL, steward as STW, storyshort as ST, unwatched as UNW
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401 - fixtures
from tests.test_dead_ends_1jan import braked

H = lambda h: dt.timedelta(hours=h)


def caught(monkeypatch):
    got = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: got.append((kind, text)) or "id"); return got


def late_film(road, monkeypatch, setting):
    """A comic film made and passed whose upload is only late: YouTube was never asked."""
    for k, v in (("POST_BY_HAND_ON", "TRUE"), ("YT_CHANNEL_MARK", "x" * 16), ("PAUSED", "FALSE")): setting(k, v)
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: "")
    real = CF.send; monkeypatch.setattr(CF, "send", lambda r, private, now=None: {"status": r["status"]})
    fid = CF.run(NOW)["id"]; monkeypatch.setattr(CF, "send", real)
    return fid


def card_of(fid): return next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"special|{fid}")["text"]


def test_row1_a_short_comment_never_names_one_film_twice(monkeypatch, setting):
    from whatifs import drift as DR, manage as MG
    setting("NEXT_FILM_ON", "TRUE"); setting("SHORT_OWN_COMMENT_ON", "TRUE")      # the live cells: the older tests run with both off (conftest)
    now = core.now_utc(); ago = lambda d: core.iso(now - dt.timedelta(days=d))
    core.store().append("Specials", [{"id": "L1", "kind": "setfilm", "format": CF.FORMAT, "status": "POSTED", "yt_id": "LONGFILM001", "title": "What If Your Shadow Started Giving Orders?", "ts": ago(3)}])
    core.store().append("Ladder", [{"id": "S9", "yt_id": "SHORTFILM09", "premise": "What if money rained every Monday?", "hook": "story", "posted": ago(0.5)}])
    said = {}; monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(DR, "yt_allowed", lambda *a: True)
    monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: said.setdefault(vid, text) and "cid" + vid)
    LAD.own_comment(now)
    assert said["SHORTFILM09"].count("What If Your Shadow Started Giving Orders?") == 1 and "LONGFILM001" not in said["SHORTFILM09"]      # by its name: YouTube makes no link of an address under a Short (A1)


def test_row2_the_card_by_hand_carries_the_words_the_upload_sends(road, monkeypatch, setting):
    fid = late_film(road, monkeypatch, setting)
    assert REL.by_phone(core.now_utc() + H(73)) == 1
    text = card_of(fid); link = next(w for l in text.splitlines() if l.startswith("Description:") for w in l.split() if w.startswith("https://"))
    with open(os.path.join(core.WORK, "_drive", link.split("/d/")[1].split("/")[0]), encoding="utf-8") as f: words = f.read()
    assert CF.run(NOW + H(4))["ok"]
    (_how, title, sent), = road.up
    assert words == PUB.clean_meta(title, sent, [])[1] and "0:00 part 0" in words
    assert len(text) <= 1500 and NT.long_card({"kind": "post_film", "text": text})      # every screen shows the card whole


def test_row2_no_card_goes_out_without_the_words_and_it_comes_when_they_can_be_made(road, monkeypatch, setting):
    fid = late_film(road, monkeypatch, setting); real = PUB.drive_upload
    def down(*a, **k): raise RuntimeError("Drive did not answer")
    monkeypatch.setattr(PUB, "drive_upload", down)
    assert REL.by_phone(core.now_utc() + H(73)) == 0 and not CF.phone_card(fid)
    monkeypatch.setattr(PUB, "drive_upload", real)
    assert REL.by_phone(core.now_utc() + H(74)) == 1 and CF.phone_card(fid)


def test_row2_a_film_whose_record_is_gone_still_gets_its_card_and_never_the_premise(monkeypatch, setting):
    for k, v in (("POST_BY_HAND_ON", "TRUE"), ("YT_CHANNEL_MARK", "x" * 16), ("PAUSED", "FALSE")): setting(k, v)
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: "")
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SC9", "kind": "setfilm", "format": CF.FORMAT, "status": "HELD", "title": "A Kettle", "premise": "to have a kettle that flies", "file": "drive:x", "yt_id": ""}])
    from whatifs import publicdoor as DOOR
    DOOR.record("SC9", "pass", {}, "d1")
    assert REL.by_phone(NOW) == 1
    assert "Description: leave it empty." in card_of("SC9").split("\n") and "kettle that flies" not in card_of("SC9")


def test_row4_a_question_that_offers_the_choice_is_not_asked_twice():
    deal = {"claim": "x", "ask": "Do you obey it or switch off the light", "a": "obey it", "b": "lights off"}
    assert FL.deal_question(deal) == "Do you obey it or switch off the light?"
    assert FL.deal_question({"ask": "Which do you keep", "a": "your shadow", "b": "your job"}) == "Which do you keep: your shadow or your job?"


def test_row6_a_name_is_not_lowercased_when_no_sentence_tells_of_it(monkeypatch):
    monkeypatch.setattr(ST, "on", lambda: True); monkeypatch.setattr(CF, "current", lambda: None); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [None] if y]); monkeypatch.setattr(CF, "_ready", lambda: []); monkeypatch.setattr(CF.ST, "rows", lambda *a: [])
    monkeypatch.setattr(CF, "ideas", lambda now=None: [({}, {"title": "What If India Had No Night?"}), ({}, {"title": "What If Your Shadow Talked?", "wish": "to have a shadow that talks"})])
    assert DG.community_post().endswith("What would you do first if your shadow talked?")


def test_row7_the_claim_over_a_question_ends_as_a_sentence(monkeypatch):
    monkeypatch.setattr(SEO, "_story_no", lambda row: ("L1", 2))      # the deal opens the second little story since a film has two or three of them
    monkeypatch.setattr(SEO, "_paper_words", lambda lid: {"dare": {"claim": "a shadow is still yours", "ask": "Do you keep it", "a": "keep it", "b": "lose it", "for": "it knows you", "against": "it wants your life"}})
    assert SEO.travels({"id": "S3"})[0] == "A shadow is still yours."


def test_row8_two_making_ofs_do_not_carry_the_same_words():
    one, two = (MO.description(MO.words_of(i)) for i in ("a shadow that gives orders", "a cat that can talk"))
    assert one != two and "A shadow that gives orders" in one and "AI tools" in one
    assert "AI tools" in MO.description({})


def test_row9_a_late_film_is_not_called_refused_and_the_card_says_film(road, monkeypatch, setting):
    fid = late_film(road, monkeypatch, setting)
    assert REL.by_phone(core.now_utc() + H(73)) == 1
    text = card_of(fid)
    lines = text.split("\n")
    assert text.startswith("A long film is not on YouTube yet.") and "did not reach" not in text and lines[lines.index("If the page does not open:") + 1].startswith("https://") and "File:" not in text


def test_row10_the_card_says_how_to_reach_a_coding_assistant(monkeypatch):
    got = caught(monkeypatch); monkeypatch.setattr(CF, "_brake_row", lambda: True)
    CF._row_told({"id": "SC1"})
    assert "copy this message into a chat with a coding assistant." in got[0][1]


def test_row11_a_check_without_a_verdict_is_told_without_the_raw_fault(road, monkeypatch):
    got = caught(monkeypatch); road.verdicts += [("void", {"why": "HTTPSConnectionPool(host='x', port=443): Read timed out"})] * 9
    CF.run(NOW); CF.run(NOW + H(21)); CF.run(NOW + H(42))
    said = [t for _k, t in got if "waits:" in t]
    assert said and "it could not be checked yet" in said[0] and "HTTPS" not in said[0] and "judge" not in said[0]


def test_row12_a_film_set_aside_names_no_machine(monkeypatch):
    got = caught(monkeypatch); monkeypatch.setattr(CF, "_close", lambda p, why, now: None)
    CF._lay_aside({"id": "SC1", "idea": "", "title": "A", "alive_brake": braked()}, "the brake", NOW)
    assert "its pictures did not move well enough (7 of its first 12" in got[-1][1] and "machine" not in got[-1][1]


def test_row13_one_film_that_comes_back_is_one(monkeypatch):
    for name, value in (("long_first", True), ("costs_unread", False), ("remaining_inr", 9000), ("cap_inr", 20000), ("long_videos_this_month", 2), ("films_now", 3), ("long_kept", 4)):
        monkeypatch.setattr(G, name, lambda *a, _v=value, **k: _v)
    assert "the other one comes back by itself after a recharge" in G.month_line()
    monkeypatch.setattr(G, "films_now", lambda *a, **k: 1)
    assert "the other 3 come back by themselves after a recharge" in G.month_line()


def test_row14_the_sum_of_one_film_and_one_short_is_said_right(monkeypatch):
    got = caught(monkeypatch); now = core.now_utc()
    monkeypatch.setattr(UNW, "_claude_due", lambda n=None: {"end": now.date(), "left": 1, "later": None}); monkeypatch.setattr(UNW, "purse_asks", lambda n=None: set())
    for name, value in (("month_need_usd", 15), ("long_planned", 1), ("month_films", 1), ("bought_usd", 0)): monkeypatch.setattr(UNW, name, lambda *a, _v=value: _v)
    UNW.claude_card(now)
    assert "The sum is the writing of 1 long film, 1 Short and one repair" in got[0][1]


def test_row15_one_rule_is_one_rule(monkeypatch):
    got = caught(monkeypatch); monkeypatch.setattr(MS, "active_rules", lambda: ["r"])
    CT.advisor()
    assert "1 rule learned from your own viewers is guiding the writers now." in got[0][1]


def test_row16_the_money_warning_speaks_of_no_models_of_claude_s_work(setting):
    for on in ("TRUE", "FALSE"):
        setting("STORY_3D_ON", on); said = STW.what_stops("claude")
        assert "what Claude checks goes to Google instead" in said and "Google's models" not in said


def test_row17_the_card_of_an_ending_voice_names_no_model(monkeypatch):
    from whatifs import eleven as EL
    got = caught(monkeypatch); monkeypatch.setattr(FMD, "voice_second", lambda kind: "second"); monkeypatch.setattr(FMD, "voice_gone", lambda kind: False)
    FMD.voice_ended(EL.TTS[FMD.VOICES[0][9:]], "deprecated")
    assert "fal says the voice of your films (" in got[0][1] and "a second voice service speaks" in got[0][1]
