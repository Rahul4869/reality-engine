"""Duet job 40 (G6): the weekly link card lists EVERY public Short of the week, each with its Studio edit link and the long video to set as its
Related video (the one built from it, else growth.related_episode, else the newest, said as "newest"). Cell LINK_PACK_ALL. No keys, no network."""
import datetime as dt
from whatifs import core, shortslab as SL, publish as PUB


def _ago(hours):
    return (core.now_utc() - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _week(scored):
    """Six standalone Shorts of the week; two have a long video built from them on the Ladder (E1, E2); the newest live long video is E4 and,
    when `scored`, E3 has the best Analytics score (growth.related_episode picks it)."""
    st = core.store()
    st.append("Episodes", [{"episode_id": f"E{i}", "slot_et": _ago(24 * (20 - i)), "status": "LIVE", "yt_id": f"L{i}", "title": f"Long {i}"} for i in (1, 2, 3, 4)]
              + [{"episode_id": "E5", "slot_et": _ago(2), "status": "SCHEDULED", "yt_id": "L5", "title": "Not public yet"}])
    st.append("Specials", [{"ts": _ago(30 + i), "id": f"SP{i}", "kind": "short", "title": f"Short {i}", "yt_id": f"s{i}", "status": "POSTED"} for i in range(6)])
    st.append("Ladder", [{"id": "SP0", "yt_id": "s0", "state": "USED", "episode_id": "E1"}, {"id": "SP1", "yt_id": "s1", "state": "USED", "episode_id": "E2"},
                         {"id": "SP2", "yt_id": "s2", "state": "USED", "episode_id": "E5"}])        # SP2's long video is not public: it falls through
    if scored: st.append("Analytics", [{"episode_id": "E3", "score": "9"}, {"episode_id": "E4", "score": "1"}])


def _card():
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "linkpack"]
    assert len(rows) == 1
    return rows[0]["text"]


def test_every_short_listed_with_its_own_long_video_else_related(monkeypatch):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    _week(scored=True)
    ids = SL.link_pack(views={})                                    # no view reading is needed
    assert len(ids) == 5 and set(ids) <= {f"s{i}" for i in range(6)}      # 27 Dec 2026: the one weekly Studio list is at most five lines
    got = {p["yt_id"]: (p["url"], p["how"]) for p in SL.pairs()}
    assert got["s0"] == ("https://youtu.be/L1", "made from it") and got["s1"] == ("https://youtu.be/L2", "made from it")
    for s in ("s2", "s3", "s4", "s5"): assert got[s] == ("https://youtu.be/L3", "related")
    text = _card()
    for i in ids: assert f"studio.youtube.com/video/{i}/edit" in text
    assert text.count("to 'Long 1'") == 1 and text.count("to 'Long 2'") == 1 and text.count("to 'Long 3'") == 3
    assert "Not public yet" not in text and "<a " not in text      # a long video that is not public is never offered; plain text, the long video by its name
    assert SL.link_pack(views={}) == ids and len([r for r in core.store().rows("Owner_Actions") if r["kind"] == "linkpack"]) == 1      # once a week


def test_no_related_signal_means_the_newest_said_as_newest(monkeypatch):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    _week(scored=False)
    got = {p["yt_id"]: (p["url"], p["how"]) for p in SL.pairs()}
    assert got["s0"] == ("https://youtu.be/L1", "made from it") and got["s1"] == ("https://youtu.be/L2", "made from it")
    for s in ("s2", "s3", "s4", "s5"): assert got[s] == ("https://youtu.be/L4", "newest")
    SL.link_pack(views={})
    assert _card().count("to 'Long 4'") == 3 and len([l for l in _card().splitlines() if "https://" in l]) == 5


def test_a_reel_links_to_the_long_video_it_was_cut_from(monkeypatch):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    core.store().append("Episodes", [{"episode_id": "E7", "slot_et": _ago(30), "status": "LIVE", "yt_id": "L7", "title": "Long 7", "reel1_yt": "r7"},
                                     {"episode_id": "E8", "slot_et": _ago(5), "status": "LIVE", "yt_id": "L8", "title": "Long 8"}])
    assert [(p["yt_id"], p["url"], p["how"]) for p in SL.pairs()] == [("r7", "https://youtu.be/L7", "made from it")]


def test_no_live_long_video_lists_the_short_without_a_link(monkeypatch):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    core.store().append("Specials", [{"ts": _ago(30), "id": "SPa", "kind": "short", "title": "Alone", "yt_id": "sa", "status": "POSTED"}])
    assert [(p["yt_id"], p["url"]) for p in SL.pairs()] == [("sa", "")]
    assert SL.link_pack(views={}) == []                              # nothing to link to yet: no card


def test_link_pack_all_false_keeps_the_winners_only_rule(monkeypatch, setting):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    setting("LINK_PACK_ALL", "FALSE")
    _week(scored=True)
    views = {"s0": 50, "s1": 900, "s2": 60, "s3": 70, "s4": 2000, "s5": 40}
    assert SL.link_pack(views=views) == ["s4", "s1", "s3"]          # above the median (65), best first, at most SHORTS_LINK_MAX
    text = _card()
    assert "studio.youtube.com/video/s4/edit" in text and "s0/edit" not in text and "youtu.be" not in text


def test_the_cell_sits_right_after_shorts_link_max():
    keys = list(core.DEFAULTS)
    assert keys[keys.index("SHORTS_LINK_MAX") + 1] == "LINK_PACK_ALL" and core.DEFAULTS["LINK_PACK_ALL"][0] == "TRUE"


def test_the_card_is_titled_for_what_it_asks_him_to_do():
    """Desk A4, job 40b: the card asks him to set each Short's Related video to its long video in Studio - every Short of the week, not only the
    winners - so neither title may say "winning". The dashboard card shows plain.TABLE's title; the WhatsApp list row and the dashboard list show
    notify.NAMES' (within 24 characters, WhatsApp's limit for a row's title). Before job 40b both read "Link the winning Shorts"."""
    from whatifs import plain as PL, notify as NT
    assert PL.TABLE["linkpack"][1] == "Link each Short to its long video"
    assert PL.words({"kind": "linkpack"})["title"] == "Link each Short to its long video"
    assert NT.NAMES["linkpack"] == "Link Shorts to videos" and NT.name("linkpack") == "Link Shorts to videos" and len(NT.name("linkpack")) <= 24
    assert "winning" not in (PL.TABLE["linkpack"][1] + NT.name("linkpack")).lower()


def test_the_link_pack_has_its_one_row_in_the_enforcement_matrix():
    """Desk A4, job 40b: ENFORCEMENT_MATRIX.md names the code that lists every Short with its long video and the test that holds it. The matrix's own
    meta-test (tests/test_v111_enforce.py) proves each fn: reference exists; this proves the row is there, once, and says what the card does."""
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rows = [l for l in open(os.path.join(root, "docs", "CURRENT", "ENFORCEMENT_MATRIX.md"), encoding="utf-8").read().splitlines() if "`fn:whatifs.shortslab." in l]
    assert len(rows) == 1, rows
    row = rows[0]
    assert row.startswith("| EVERY SHORT OF THE WEEK IS LISTED WITH THE LONG VIDEO TO SET AS ITS RELATED VIDEO (JOB 40, desk A4 / JOB 40b, 22 Dec 2026")
    for ref in ("fn:whatifs.shortslab.pairs", "fn:whatifs.shortslab.link_pack", "fn:whatifs.shortslab._link_all", "setting:LINK_PACK_ALL"):
        assert f"`{ref}`" in row, ref
    assert "tests/test_job40_linkpack.py" in row and row.endswith("|")
