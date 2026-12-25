"""Job 64 part 1 (24 Dec 2026): the evening message's "This week:" names the week's PUBLIC films, Shorts and long, title and views as last read, newest first,
at most six, then "and N more"; a week without one says "nothing went public this week" and the reason the silence alarm knows. Offline."""
from whatifs import core, notify as NT, silence as SIL
from tests.test_lostdays_24dec import D, H, _mails, short      # noqa: F401 - helpers

z = core.iso
def week(body): return str(body).split("<b>This week:</b> ", 1)[1].split("</p>", 1)[0]


def test_the_week_names_its_public_films_newest_first_with_their_views(monkeypatch):
    box = _mails(monkeypatch); now = core.now_utc(); st = core.store()
    short("SHA", "POSTED", now - 5 * D, posted=now - 4 * D, title="What if socks <could> talk?")
    st.append("Monitor48", [{"yt_id": "ySHA", "kind": "short", "published": z(now - 4 * D), "v24": "310", "v48": "1250"}])
    short("SHB", "POSTED", now - 3 * D, posted=now - 2 * D, title="The last bus home")      # public, nothing read yet
    short("SHC", "UPLOAD_WAITING (one film a day)", now - D, title="Film SHC")                 # finished, not public: never named as one of the week's films
    short("SHE", "POSTED", now - 20 * D, posted=now - 9 * D, title="Film SHE")                 # public, but last week
    short("SHG", "POSTED", now - 2 * D, posted=now - D, title="Film SHG"); st.append("HD_Wait", [{"vid": "ySHG", "kind": "short", "uploaded": z(now - D), "state": "WAITING"}])      # uploaded, kept private by the gate
    st.append("Episodes", [{"episode_id": "EP9", "title": "Reality on Trial: the Moon", "slot_et": z(now - 3 * D - H), "status": "LIVE", "yt_id": "yEP9"},
                           {"episode_id": "EP8", "title": "A film that failed", "slot_et": z(now - D), "status": "FAILED", "yt_id": ""}])
    st.append("Analytics", [{"episode_id": "EP9", "yt_id": "yEP9", "pulled": z(now - D), "views": "4321"}])
    assert NT.digest(force=True)
    assert week(box[-1]) == "The last bus home (views not read yet), Reality on Trial: the Moon (4,321 views), What if socks &lt;could> talk? (1,250 views)", week(box[-1])


def test_more_than_six_end_with_and_n_more(monkeypatch):
    box = _mails(monkeypatch); now = core.now_utc()
    for k in range(9): short(f"SH{k}", "POSTED", now - 6 * D, posted=now - (8 - k) * 15 * H, title=f"Film {k}")
    assert NT.digest(force=True); w = week(box[-1])
    assert w.startswith("Film 8 (views not read yet), Film 7") and w.endswith("Film 3 (views not read yet) and 3 more") and w.count("Film") == 6, w


def test_a_week_with_nothing_public_says_so_and_why(monkeypatch):
    box = _mails(monkeypatch); now = core.now_utc(); short("SHC", "UPLOAD_WAITING (one film a day)", now - D, title="Film SHC")
    why = SIL.reason(now, now - 7 * D)[0]; assert NT.digest(force=True); w = week(box[-1])
    assert w.startswith("nothing went public this week: ") and why.rstrip(". ").replace("<", "&lt;") in w and "Film SHC" not in w and "no videos yet" not in w, w


def test_a_long_video_still_on_its_way_is_never_called_public(monkeypatch):
    box = _mails(monkeypatch); now = core.now_utc()
    core.store().append("Episodes", [{"episode_id": "EPW", "title": "The Moon Falls", "slot_et": z(now + D), "status": "RESUMING", "yt_id": ""}, {"episode_id": "EPF", "title": "A lost one", "slot_et": z(now - D), "status": "FAILED", "yt_id": ""}])
    assert NT.digest(force=True); body = str(box[-1]); w = week(body)
    assert "The Moon Falls" not in w and "<b>On the way:</b> The Moon Falls [" + NT.plain_status("RESUMING") + "]</p>" in body and "A lost one" not in body, body
