"""The words next to a STORY Short (whatifs/seo.py; X_SEO section 8, items 1, 2, 5, 6, 7, 8 and 12). A science Short stays word for word. Fake mode."""
import datetime as dt, json
import pytest
from whatifs import core, publicdoor as DOOR, publish as PUB, release as REL, seo as SEO
from tests.test_v12_release import NOW, _quiet, _rc, _recs, _row, _sent, _shipped_cells, _short

GF = "What If Your Girlfriend Could Feel Everything You Feel?"
STORY = {"id": "SHSTORY", "kind": "short", "slate": "story:gf", "title": GF, "script": "Your girlfriend can feel everything you feel. You smile and her cheeks go warm.\nThen you see your old friend."}
SCIENCE = {"id": "SHT", "kind": "short", "title": "The  Day the Moon Left", "format": "S1", "script": "The Moon just left. You felt it in your knees.\nThe sea goes quiet.\nWould you look up?"}
STOP = dict(STORY, id="SH2", title="What if you could stop time for a day?", script="You can stop time. Your tea hangs in the air.")

@pytest.fixture(autouse=True)
def _clean(monkeypatch, setting):
    """Publishing's own tests: the older door (a film with no verdict passes) and the shipped clip cells, as tests/test_v12_release.py has them."""
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting)
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()

def _all(tx): return " ".join([tx["youtube"]["description"], " ".join(tx["youtube"]["tags"]), tx["instagram"]["caption"], tx["facebook"]["description"]])

# ------------------------------------------------------------------ item 1
def test_a_story_sends_no_science_word_and_category_24_and_a_science_short_is_unchanged():
    assert SEO.is_story(STORY) and not SEO.is_story(SCIENCE) and not SEO.is_story(dict(SCIENCE, slate="7")) and not SEO.is_story(None)
    tx = REL.texts(STORY); d = tx["youtube"]["description"]
    assert "science" not in _all(tx).lower() and "law of nature" not in _all(tx).lower(), tx
    assert d.split("\n")[0] == "Your girlfriend can feel everything you feel." and d.split("\n")[-1] == "#whatif #girlfriend #feel" and REL.HOW not in d, d
    body, want = REL.want_youtube(tx)
    assert body["snippet"]["categoryId"] == want["category"] == "24"
    assert all(REL.text_issues(p, x) == [] for p, x in (("youtube", d), ("instagram", tx["instagram"]["caption"]), ("facebook", tx["facebook"]["description"])))
    old = REL.texts(SCIENCE)
    assert old["youtube"] == {"title": "The Day the Moon Left", "description": "\n".join(["The Moon just left.", "You felt it in your knees.", "", REL.PROMISE, REL.HOW, "#whatif #science #moon"]),
                              "tags": ["whatif", "science", "what if", "moon"]}
    assert old["instagram"]["caption"] == "\n".join(["The Moon just left.", "", "The Day the Moon Left", REL.HOW, "#whatif #science"])
    assert REL.want_youtube(old)[1]["category"] == "28"

@pytest.mark.parametrize("title, own, marks", [
    ("What If You Woke Up Invisible?", ["invisible", "nobody"], "#invisible"), ("What If You Turned Invisible, Except One Sock?", ["invisible", "nobody"], "#invisible"),
    ("What If Time Stopped While You Held Your Breath?", ["stop time", "time stopped", "hold your breath"], "#stoptime #timestopped"), ("What If You Were Boss And Swapped The Stairs For A Slide?", ["boss", "work"], "#boss #work"),
    ("What If You Woke Up Invisible?", [], "#invisible"), ("What If Your Phone Showed Tomorrow's Photos?", [], "#tomorrows #photos")])
def test_a_story_is_marked_with_its_own_topic_and_never_with_a_verb_of_its_title(title, own, marks):
    """24 Dec 2026, found by the simulated life: the first film would have gone out with #woke, a word of politics. Its own topic words come first; without them the title's, helper verbs left out."""
    core.store().append("Stories", [{"kind": "story", "id": "x", "short_id": "SHSTORY", "title": title, "json": json.dumps({"topic_words": own})}])
    yt = REL.texts(dict(STORY, title=title))["youtube"]; assert yt["description"].split("\n")[-1] == "#whatif " + marks and not {"woke", "turned", "except", "showed", "nobody"} & set(yt["tags"])
    assert all(w in yt["tags"] for w in own if w != "nobody")      # as people type them, the space kept

def test_his_empty_hashtag_cell_stays_empty(setting):
    setting("SHORT_HASHTAGS", ""); assert "#" not in _all(REL.texts(STORY))

# ------------------------------------------------------------------ item 2
def test_the_typed_twin_stands_once_in_each_and_never_in_the_title_and_an_unmatched_story_gets_none():
    tx = REL.texts(STOP); d, c = tx["youtube"]["description"], tx["instagram"]["caption"]
    assert d.lower().count("how to stop time") == 1 and c.lower().count("how to stop time") == 1, tx
    assert "how to stop time" in d.split("\n")[1].lower() and "how to stop time" in c.split("\n")[1].lower()
    assert tx["youtube"]["tags"][0] == "how to stop time" and "how to" not in tx["youtube"]["title"].lower()
    none = REL.texts(dict(STORY, title="What if your shadow left without you?", script="Your shadow stands up."))
    assert "how to" not in _all(none).lower() and none["youtube"]["description"].split("\n")[1] == ""
    twice = REL.texts(dict(STOP, script="Nobody knows how to stop time. You do."))
    assert twice["youtube"]["description"].lower().count("how to stop time") == 1

def test_every_frame_of_the_stock_holds_its_typed_words_and_passes_the_text_rules():
    rows = SEO.stock(); assert len(rows) >= 10
    for r in rows:
        assert r["twin"] and r["match"] and 3 <= len(r["frames"]) <= 4, r
        for f in r["frames"]:
            assert f.lower().count(r["twin"]) == 1 and REL.text_issues("youtube", f) == [] and f.isascii(), f

def test_the_girlfriend_story_finds_its_row_and_a_twin_over_the_tag_limit_is_left_out_of_the_tags_never_cut():
    twin, said = SEO.twin(STORY)
    assert twin == "what does it feel like to be in love" and said in REL.texts(STORY)["youtube"]["description"].split("\n")[1]
    assert all(len(t) <= REL.TAG_MAX for t in REL.texts(STORY)["youtube"]["tags"])
    assert SEO.twin(dict(STORY, title="What if your boss could feel everything you feel?")) == ("", "")

# ------------------------------------------------------------------ item 5
LINES = "You can stop time. Your tea hangs in the air and nobody else can move at all.\nThen she blinks."

def _timed(row): return dict(row, line_map=json.dumps([[0.0, 4.0, 0, "kling", False, LINES.split("\n")[0][:40]], [4.0, 5.5, 1, "still", False, "Then she blinks."]]))

def test_the_captions_words_equal_the_script_and_a_map_that_does_not_fit_makes_none(tmp_path):
    p = SEO.captions(_timed(dict(STOP, script=LINES)), str(tmp_path / "a.srt"))
    blocks = open(p).read().strip().split("\n\n")
    assert " ".join(b.split("\n", 2)[2] for b in blocks).split() == LINES.split() and blocks[0].split("\n")[1].startswith("00:00:00,000 --> ")
    assert SEO.captions(dict(STOP, script=LINES), str(tmp_path / "b.srt")) is None                     # no line map
    assert SEO.captions(_timed(dict(STOP, script="Other words entirely.")), str(tmp_path / "c.srt")) is None

def test_a_short_gets_its_own_caption_file_once(monkeypatch, setting):
    sent = []; real = PUB.yt_captions
    monkeypatch.setattr(PUB, "yt_captions", lambda v, p: sent.append(open(p).read()) or real(v, p))
    _short(monkeypatch, setting, "SHCAP1")
    assert _rc("SHCAP1", "youtube", "captions")[0] == REL.SENT and len(sent) == 1 and "-->" in sent[0], _recs("SHCAP1")["youtube"]["receipts"]
    REL.short("SHCAP1", now=NOW); assert len(sent) == 1

def test_a_refused_caption_file_is_recorded_and_the_film_stays_out(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"refuse": ("captions",)}
    _short(monkeypatch, setting, "SHCAP2")
    assert _rc("SHCAP2", "youtube", "captions")[0] == REL.REFUSED and _row("SHCAP2")["status"] == "POSTED"

def test_the_quota_kept_for_the_day_covers_the_caption_call():
    assert core.DEFAULTS["YT_QUOTA_RESERVE"][0] == "1900" and ("youtube", "captions") in {(r[0], r[1]) for r in REL.SHEET}

# ------------------------------------------------------------------ item 6
def test_the_search_terms_are_read_once_a_week_and_an_empty_reply_writes_no_row(monkeypatch):
    asked = []
    def ask(now): asked.append(now); return {"rows": [["how to stop time", 41, 30]]}
    monkeypatch.setattr(SEO, "_ask_terms", ask)
    SEO.weekly(NOW); SEO.weekly(NOW + dt.timedelta(days=2))
    rows = core.store().rows("Search_Terms")
    assert len(asked) == 1 and [(r["term"], int(r["views"]), int(r["engaged"])) for r in rows] == [("how to stop time", 41, 30)]
    monkeypatch.setattr(SEO, "_ask_terms", lambda now: {"rows": []}); SEO.weekly(NOW + dt.timedelta(days=8))
    assert core.store().rows("Search_Terms") == []
    monkeypatch.setattr(SEO, "_ask_terms", lambda now: 1 / 0); SEO.weekly(NOW + dt.timedelta(days=16))        # never raises

def test_the_tick_reads_them(monkeypatch):
    seen = []; monkeypatch.setattr(SEO, "weekly", lambda now=None: seen.append(1)); REL.settle(NOW); assert seen

# ------------------------------------------------------------------ item 7
def test_a_story_goes_into_one_family_with_two_sentences_and_no_family_is_the_default(monkeypatch, setting):
    assert SEO.playlist(STORY)[0] == "What if your girlfriend ..." and SEO.playlist(STOP)[0] == "What if you could bend time"
    assert SEO.playlist(dict(STORY, title="What if nobody could lie?"))[0] == "What if you could ..."
    for t in (STORY, STOP, dict(STORY, title="What if nobody could lie?")):
        name, about = SEO.playlist(t); assert len(name) <= 150 and about.count(". ") == 1 and about.endswith("."), about
    assert PUB.yt_playlist("v1", "What if you could ...", "A. B.") and PUB._fake_get("youtube", "v1")["playlist_about"] == "A. B."

# ------------------------------------------------------------------ item 8
class _R:
    def __init__(self, j): self.j, self.status_code, self.text = j, 200, ""
    def json(self): return self.j

def test_the_channel_words_are_off_by_default_and_on_they_change_nothing_else(monkeypatch, setting):
    have = {"items": [{"id": "UCx", "brandingSettings": {"channel": {"title": "T", "country": "US", "description": "Real physics & brutal biology of one question.", "unsubscribedTrailer": "abc"}, "image": {"bannerExternalUrl": "b"}}}]}
    put = []
    monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(SEO.requests, "get", lambda *a, **k: _R(json.loads(json.dumps(have))))
    monkeypatch.setattr(SEO.requests, "put", lambda url, **k: put.append(k["json"]) or _R({}))
    assert core.DEFAULTS["CHANNEL_WORDS_ON"][0] == "FALSE" and SEO.channel_words() is False and put == []
    setting("CHANNEL_WORDS_ON", "TRUE"); assert SEO.channel_words() is True
    bs = put[0]["brandingSettings"]; ch = bs["channel"]
    assert put[0]["id"] == "UCx" and bs["image"] == {"bannerExternalUrl": "b"} and {k: ch[k] for k in ("title", "country", "unsubscribedTrailer")} == {"title": "T", "country": "US", "unsubscribedTrailer": "abc"}
    assert ch["description"] == SEO.CHANNEL_DESCRIPTION and ch["keywords"] == SEO.channel_keywords()
    have["items"][0]["brandingSettings"] = bs; assert SEO.channel_words() is False and len(put) == 1          # already there: nothing written

# ------------------------------------------------------------------ item 12, and the whole road of a story
def test_a_story_reel_is_named_after_its_question_and_his_blank_stays_blank(monkeypatch, setting):
    assert SEO.sound(STORY, "Reality Engine") == GF and SEO.sound(SCIENCE, "Reality Engine") == "Reality Engine" and SEO.sound(STORY, "") == ""

def test_a_story_short_goes_out_with_its_own_words(monkeypatch, setting):
    monkeypatch.setattr(SEO, "is_story", lambda row: True)
    _short(monkeypatch, setting, "SHSTO1")
    yt = _sent("SHSTO1", "youtube")["snippet"]; ig = _sent("SHSTO1", "instagram")
    assert yt["categoryId"] == "24" and "science" not in (yt["description"] + " ".join(yt["tags"])).lower() and ig["audio_name"] == _row("SHSTO1")["title"]
    assert _rc("SHSTO1", "youtube", "category")[0] == REL.KEPT and _rc("SHSTO1", "youtube", "playlist")[1].startswith("'What if ")

def test_the_channel_words_are_the_owners_new_text_and_a_hand_change_is_left_alone_and_told_once(monkeypatch, setting):
    assert SEO.CHANNEL_DESCRIPTION.startswith("You'd never dare.\n") and SEO.CHANNEL_DESCRIPTION.endswith("\n\nSubscribe if you would.")
    assert len(SEO.CHANNEL_DESCRIPTION) <= 1000 and '"what if you could stop time"' in SEO.channel_keywords() and len(SEO.channel_keywords()) <= 500
    ch = {"description": "words he typed before the first look", "keywords": "k"}; put = []
    def got(*a, **k): return _R({"items": [{"id": "UCx", "brandingSettings": {"channel": dict(ch)}}]})
    monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(SEO.requests, "get", got)
    monkeypatch.setattr(SEO.requests, "put", lambda url, **k: put.append(k["json"]) or ch.update(k["json"]["brandingSettings"]["channel"]) or _R({}))
    setting("CHANNEL_WORDS_ON", "TRUE")
    told = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "channel_text"]
    assert SEO.channel_words() is False and SEO.channel_words() is False and put == [] and len(told()) == 1      # foreign at the first look too: his, told once
    ch["description"] = "Real physics & brutal biology of one question."
    assert SEO.channel_words() is True and len(put) == 1 and len(told()) == 1                             # only the known old text is replaced
    ch["description"] = "words he typed himself"
    assert SEO.channel_words() is False and SEO.channel_words() is False and len(put) == 1 and ch["description"] == "words he typed himself"
    assert len(told()) == 2 and "\n" not in told()[1]["text"]
    ch["description"] = ""; assert SEO.channel_words() is True and len(put) == 2                           # an empty one is filled
    ch["description"] = SEO.CHANNEL_DESCRIPTION.replace("\n", "\r\n"); assert SEO.channel_words() is False and len(put) == 2 and len(told()) == 2      # pasted by his hand: ours
