"""Tests for the three small jobs: hand-post card taps, one short weekly Studio list, and truthful GROWTH_REVENUE_SHARE wording."""
import datetime as dt
import json
import pytest
import re
from whatifs import core, dash as DS, digests as DG, hdgate as HG, notify as NT, publish as PUB, release as REL, seo as SEO, shorts2 as SH, shortslab as SL, storyshort as ST

URL_RX = re.compile(r"https://\S+")
NOW = dt.datetime(2026, 12, 27, 8, 0, tzinfo=dt.timezone.utc)


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _ago(days):
    return _iso(NOW - dt.timedelta(days=days))


# ------------------------------------------------------------------ Job 1: hand-post card has two more ready taps
def test_hand_text_adds_song_mood_and_first_comment_pin(setting):
    st = core.store()
    story = {"title": "Your Shadow Leaves", "mood": {"main": "TENDER"}, "plant": {"what": "shadow"},
             "figures": [], "places": [],
             "beats": [{"feeling": "quiet", "figures": [], "sound": {"room": "", "heart": False, "breath": False, "hits": []},
                        "shots": [{"start": "Her shadow stands up.", "end": "Her shadow walks out.", "act": "It leaves.", "place": ""}],
                        "lines": [{"say": "Your shadow walks out."}]}],
             "own_question": "Where would your shadow go first?"}
    st.append(ST.TAB, [{"kind": "story", "short_id": "SH1", "json": json.dumps(story)}])
    rec = {"id": "SH1", "kind": "short", "title": "Your Shadow Leaves", "premise": "What if your shadow left you?",
           "file": "drive:FILM1", "slate": "story:shadow", "hook": "story"}
    t = SH.hand_text(rec)
    assert t.isascii() and "\r" not in t
    lines = t.splitlines()
    song_lines = [l for l in lines if "add sound" in l.lower()]
    comment_lines = [l for l in lines if "first comment" in l.lower()]
    assert len(song_lines) == 1, t
    assert len(URL_RX.findall(song_lines[0])) == 1, song_lines[0]
    assert "soft piano" in song_lines[0].lower() and "low" in song_lines[0].lower(), song_lines[0]
    assert len(comment_lines) == 1, t
    assert len(URL_RX.findall(comment_lines[0])) == 1, comment_lines[0]
    assert "Where would your shadow go first?" in comment_lines[0] and "pin" in comment_lines[0].lower(), comment_lines[0]


def test_hand_taps_does_not_duplicate_existing_song_or_comment():
    rec = {"id": "SH2", "kind": "short", "title": "One Day Back", "premise": "What if you went back one day?",
           "file": "drive:FILM2"}
    with_both = (
        "Put this film up as PRIVATE.\n"
        "https://drive.google.com/file/d/FILM2/view\n"
        "Add a song: https://www.youtube.com/upload - tap Add sound, volume low.\n"
        "First comment: https://studio.youtube.com - paste it and tap Pin."
    )
    out = SH.hand_taps(rec, with_both)
    assert out.lower().count("add sound") == 1
    assert out.lower().count("first comment") == 1
    only_song = (
        "Put this film up as PRIVATE.\n"
        "Add a song: https://www.youtube.com/upload - tap Add sound, volume low."
    )
    out2 = SH.hand_taps(rec, only_song)
    assert out2.lower().count("add sound") == 1
    assert out2.lower().count("first comment") == 1
    assert "pin" in out2.lower()


def test_release_by_phone_long_film_card_carries_the_first_comment_and_no_song(setting, monkeypatch):
    """A channel is marked, as after Setup: with none marked nothing is handed to his phone (JOB K30 G2, a meant wait)."""
    setting("YT_CHANNEL_MARK", "x" * 16)
    from whatifs import comicidea as CI, publicdoor as PD
    setting("PAUSED", "FALSE")
    setting("POST_BY_HAND_ON", "TRUE")
    st = core.store()
    st.append("Specials", [{"ts": _ago(2), "id": "SF1", "kind": "setfilm", "title": "A Boy Wakes Up Tall",
                            "premise": "A boy wakes up tall.", "file": "drive:LONG1", "status": "HELD", "yt_id": ""}])
    st.append(ST.TAB, [{"kind": CI.REC, "id": "SF1", "ts": _ago(2), "json": json.dumps({"ask": "How tall would you want to be?"})}])
    PD.record("SF1", "pass", {}, "d1")
    monkeypatch.setattr(PUB, "on_channel", lambda *a, **k: "")
    assert REL.by_phone(NOW) == 1
    c, = [r for r in st.rows("Owner_Actions") if r.get("dedupe_key") == "special|SF1"]
    t = c["text"]
    assert t.isascii()
    song_lines = [l for l in t.splitlines() if "add sound" in l.lower()]
    comment_lines = [l for l in t.splitlines() if "first comment" in l.lower()]
    assert not song_lines, song_lines                        # the app has no "Add sound" for a long film
    assert len(comment_lines) == 1 and len(URL_RX.findall(comment_lines[0])) == 1
    assert "How tall would you want to be?" in comment_lines[0] and "pin" in comment_lines[0].lower()


# ------------------------------------------------------------------ Job 2: one short weekly Studio-only list
def _ended(st, fid, status="EXPIRED"):
    """The film's own end-screen card of the day it went public, ended without Done."""
    st.append("Owner_Actions", [{"id": "ES" + fid, "created": _ago(2), "tier": "week", "kind": "end_screen", "episode_id": fid, "text": "end screen", "buttons": "[]",
                                 "default_action": "it stays without an end screen", "expires_at": _ago(1), "status": status, "dedupe_key": f"end_screen|{fid}"}])


def _seed_studio_world(st):
    # Two long films: one recent (3 days ago), one too old (25 days ago)
    st.append("Specials", [
        {"ts": _ago(3), "id": "LF_NEW", "kind": "setfilm", "title": "New Long Film", "yt_id": "ytLFNEW", "status": "POSTED"},
        {"ts": _ago(25), "id": "LF_OLD", "kind": "setfilm", "title": "Old Long Film", "yt_id": "ytLFOLD", "status": "POSTED"},
        # Shorts: 1 old (23 days), 1 flat (10 days), 4 rising/recent (1-4 days)
        {"ts": _ago(23), "id": "S_TOO_OLD", "kind": "short", "title": "Too Old Short", "yt_id": "sOLD23", "status": "POSTED", "slate": "story:a"},
        {"ts": _ago(12), "id": "S_FLAT", "kind": "short", "title": "Flat Older Short", "yt_id": "sFLAT12", "status": "POSTED", "slate": "story:b"},
        {"ts": _ago(5), "id": "S_RISING", "kind": "short", "title": "Rising Now Short", "yt_id": "sRISE05", "status": "POSTED", "slate": "story:c"},
        {"ts": _ago(2), "id": "S_HIT_DONE", "kind": "short", "title": "Already Linked Hit", "yt_id": "sHIT02", "status": "POSTED", "slate": "story:d"},
        {"ts": _ago(1), "id": "S_ONE", "kind": "short", "title": "Recent Short One", "yt_id": "sONE01", "status": "POSTED", "slate": "story:e"},
        {"ts": _ago(1), "id": "S_TWO", "kind": "short", "title": "Recent Short Two", "yt_id": "sTWO01", "status": "POSTED", "slate": "story:f"},
        {"ts": _ago(1), "id": "S_THREE", "kind": "short", "title": "Recent Short Three", "yt_id": "sTHR01", "status": "POSTED", "slate": "story:g"},
    ])
    # Lifetime rows: S_RISING is "growing"; S_FLAT is "stopped"
    st.append("Lifetime", [
        {"yt_id": "sRISE05", "video_key": "S_RISING", "kind": "short", "published": _ago(5), "state": "growing", "best": 5000, "days": json.dumps([[0, 100], [1, 400], [2, 2000]])},
        {"yt_id": "sFLAT12", "video_key": "S_FLAT", "kind": "short", "published": _ago(12), "state": "stopped", "best": 800, "days": json.dumps([[0, 800], [1, 20], [2, 5]])},
        {"yt_id": "sONE01", "video_key": "S_ONE", "kind": "short", "published": _ago(1), "state": "early", "best": 300, "days": json.dumps([[0, 300]])},
    ])
    # Planned next episode for community_post
    st.append("Episodes", [
        {"episode_id": "EP_NEXT", "slot_et": _iso(NOW + dt.timedelta(days=5)), "status": "DRAFTING", "premise": "What if gravity stopped for one hour?"},
    ])
    # S_HIT_DONE already has a hit_lead card (must not be duplicated in the weekly card)
    st.append("Owner_Actions", [
        {"id": "HIT1", "created": _ago(1), "tier": "now", "kind": "hit_lead", "episode_id": "S_HIT_DONE",
         "text": "Already linked hit", "buttons": json.dumps([["Done", "LINKED"]]), "default_action": "nothing",
         "expires_at": _iso(NOW + dt.timedelta(days=6)), "status": "OPEN", "dedupe_key": "linkpack|hit|sHIT02"},
    ])


def test_weekly_studio_list_one_card_max_five_lines_rising_first_and_21d_expiry(monkeypatch, setting):
    setting("LINK_PACK_ALL", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    st = core.store()
    _seed_studio_world(st); _ended(st, "LF_NEW"); _ended(st, "LF_OLD")

    got = SL.link_pack(NOW)
    assert len(got) <= 5 and len(got) >= 3, got
    cards = [r for r in st.rows("Owner_Actions") if r.get("kind") == "linkpack" and str(r.get("dedupe_key")).startswith("linkpack|20")]
    assert len(cards) == 1
    body_lines = [l for l in cards[0]["text"].splitlines() if "https://" in l]
    assert 1 <= len(body_lines) <= 5, cards[0]["text"]
    # Each item line: strictly ONE link, plain text (no HTML tags), ASCII
    for line in body_lines:
        assert line.isascii()
        assert "<a " not in line and "<br>" not in line
        assert len(URL_RX.findall(line)) == 1, line
    # Rising Short comes FIRST, before the long film end screen and before older/flat Shorts
    assert "sRISE05" in body_lines[0], body_lines
    # Older than 21 days is gone; already-handled hit_lead Short is gone
    full = "\n".join(body_lines)
    assert "sOLD23" not in full and "LF_OLD" not in full and "Old Long Film" not in full
    assert "sHIT02" not in full
    # End screen of the new long film IS included in the same weekly card
    assert "ytLFNEW" in full, full
    # Calling again the same week never creates a second card
    SL.link_pack(NOW)
    cards2 = [r for r in st.rows("Owner_Actions") if r.get("kind") == "linkpack" and str(r.get("dedupe_key")).startswith("linkpack|20")]
    assert len(cards2) == 1


def test_weekly_studio_list_includes_community_post_and_drops_done_items(monkeypatch, setting):
    setting("LINK_PACK_ALL", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    st = core.store()
    st.append("Specials", [
        {"ts": _ago(2), "id": "LF1", "kind": "setfilm", "title": "Long One", "yt_id": "ytLONG1", "status": "POSTED"},
        {"ts": _ago(2), "id": "SH1", "kind": "short", "title": "Short One", "yt_id": "ytSH1", "status": "POSTED", "slate": "story:a"},
    ])
    st.append("Episodes", [
        {"episode_id": "EP_NEXT", "slot_et": _iso(NOW + dt.timedelta(days=5)), "status": "DRAFTING", "premise": "What if every clock stopped?"},
    ])
    _ended(st, "LF1")
    SL.link_pack(NOW)
    c, = [r for r in st.rows("Owner_Actions") if r.get("kind") == "linkpack"]
    t = c["text"]
    assert "ytSH1" in t and "ytLONG1" in t and "Community tab" in t and "every clock stopped" in t
    # Answer this week's card -> next week's run does NOT repeat the done items
    NT.answer(c["id"], "LINKED")
    nxt = NOW + dt.timedelta(days=7)
    SL.link_pack(nxt)
    nxt_cards = [r for r in st.rows("Owner_Actions") if r.get("dedupe_key") == f"linkpack|{nxt:%G-W%V}"]
    if nxt_cards:
        assert "ytSH1" not in nxt_cards[0]["text"] and "ytLONG1" not in nxt_cards[0]["text"]


def test_a_public_long_film_keeps_its_one_end_screen_card_and_is_listed_once(monkeypatch, setting):
    setting("PAUSED", "FALSE")
    setting("TWO_SCREENS_ON", "TRUE")
    st = core.store()
    st.append("Specials", [{"ts": _ago(1), "id": "SFA", "kind": "setfilm", "format": "comic", "title": "Long A", "yt_id": "ytA", "status": "POSTED"}])
    listed = []
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public"})
    monkeypatch.setattr(PUB, "yt_playlist", lambda v, name, about="": listed.append((v, name)) or True)
    HG.film_card(NOW)
    HG.film_cards(NOW); HG.film_cards(NOW)
    assert [r["dedupe_key"] for r in st.rows("Owner_Actions") if r.get("kind") == "end_screen"] == ["end_screen|SFA"]
    assert not [r for r in st.rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("linkpack|film|")]
    assert listed == [("ytA", SEO.LONG_LIST[0])]


@pytest.mark.parametrize("state", ["no card yet", "open", "done"])
def test_the_weekly_list_names_an_end_screen_only_when_its_card_ended_without_done(monkeypatch, setting, state):
    setting("LINK_PACK_ALL", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    st = core.store()
    st.append("Specials", [{"ts": _ago(2), "id": "LF1", "kind": "setfilm", "title": "Long One", "yt_id": "ytLONG1", "status": "POSTED"}])
    if state == "open": _ended(st, "LF1", "OPEN")
    if state == "done":
        _ended(st, "LF1", "OPEN"); NT.answer("ESLF1", "DONE")
    SL.link_pack(NOW)
    assert not [r for r in st.rows("Owner_Actions") if r.get("kind") == "linkpack" and "ytLONG1" in str(r.get("text"))]


# ------------------------------------------------------------------ Job 3: truthful words about GROWTH_REVENUE_SHARE
def test_growth_revenue_share_words_match_code():
    note = core.DEFAULTS["GROWTH_REVENUE_SHARE"][1].lower()
    assert "on top of the cap" not in note, note
    assert any(w in note for w in ("all-in", "limit", "cap", "override")), note
    gov_src = open("whatifs/governor.py", encoding="utf-8").read()
    growth_line = next(l for l in gov_src.splitlines() if "GROWTH_REVENUE_SHARE" in l and "mode == \"growth\"" in l)
    assert "on top of the cap" not in growth_line.lower(), growth_line
    modes = {m["id"]: m["text"].lower() for m in DS._modes()}
    assert "cap" in modes["growth"] or "limit" in modes["growth"], modes["growth"]
