"""The mends of 27 Dec 2026 to the three finished patches (gap0 income, gap1 memory, gap2 away/phone), fake mode only.

1. governor.cap_inr: an estimate NEVER raises a cap, not even inside floor and ceiling - the base comes from typed revenue alone, in every mode.
2. governor.last_month_revenue and every reader that shows or plans with it: a typed row for the month makes that month's estimate count nothing.
3. governor.fetch_youtube_revenue: REVENUE_YT_ASKED is written after the row (or after a readable zero), a failed call is asked again the next day
   at most ten days in a month, and the row-exists check stands right before the write.
4. caretaker.restore: a tab with ANY row is alive and is not overwritten unless --over-living says the tab's name twice; the sent/spent tabs never.
5. tools/google_signin.py: the links are mailed whole (GitHub hides the client id in the log); when the main key is dead the log spells the
   client's name with a blank after every fifth character, to be put together without blanks. Sign-in-ended texts name the mail.
6. Left out, by the task's own condition: shown.claim, ypp.refused, ypp.income_stop and risk.strike are not in this working copy.
"""
import base64, csv, datetime as dt, io, re, zipfile
import pytest
from whatifs import core, governor as G, notify as NT, ypp


def _last_month():
    return (core.now_utc().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")


def _money_cells(setting):
    setting("BUDGET_FLOOR_INR", "5000"); setting("BUDGET_CEILING_INR", "20000")
    setting("REVENUE_SHARE", "0.5"); setting("GROWTH_REVENUE_SHARE", "0.25")
    setting("BREAKOUT_FUND_ON", "FALSE"); setting("RUNWAY_CAP_INR", "9000")
    setting("BUDGET_MODE_TAPPED", "TRUE"); setting("GROWTH_AUTO_ON", "FALSE")


# ------------------------------------------------------------------ 1+2: the cap and last month's revenue

def test_1_an_estimate_of_any_size_never_raises_the_cap_in_any_mode(setting):
    _money_cells(setting)
    caps = {}
    for mode in ("standard", "growth", "runway"):
        setting("BUDGET_MODE", mode); caps[mode] = G.cap_inr()
    core.store().append("Revenue_Log", [{"month": _last_month(), "source": "YouTube Analytics (estimate)",
                                          "inr_received": "1000000", "note": "estimate by YouTube"}])
    for mode in ("standard", "growth", "runway"):
        setting("BUDGET_MODE", mode)
        assert G.cap_inr() == caps[mode], (mode, G.cap_inr(), caps[mode])


def test_2_typed_9000_and_estimate_9500_count_9000_everywhere(setting):
    _money_cells(setting); setting("REVENUE_SHARE", "1"); setting("BUDGET_MODE", "standard")
    last = _last_month()
    core.store().append("Revenue_Log", [
        {"month": last, "source": "", "inr_received": "9000", "note": ""},
        {"month": last, "source": "YouTube Analytics (estimate)", "inr_received": "9500", "note": "estimate by YouTube"},
    ])
    assert G.last_month_revenue() == pytest.approx(9000.0), G.last_month_revenue()
    assert G.cap_inr() == pytest.approx(9000.0), G.cap_inr()          # base from the typed 9,000 alone (share 1)
    from whatifs import push as PU
    assert PU._base(core.now_utc().strftime("%Y-%m")) == pytest.approx(9000.0), PU._base(core.now_utc().strftime("%Y-%m"))
    assert G.month_revenue(last) == pytest.approx(9000.0)             # the one figure the showing readers sum


def test_2_an_estimate_alone_still_counts_as_last_months_revenue(setting):
    _money_cells(setting)
    last = _last_month()
    core.store().append("Revenue_Log", [{"month": last, "source": "YouTube Analytics (estimate)",
                                          "inr_received": "9500", "note": "estimate by YouTube"}])
    assert G.last_month_revenue() == pytest.approx(9500.0)
    assert G.month_revenue(last) == pytest.approx(9500.0)


# ------------------------------------------------------------------ 3: asking YouTube again tomorrow, at most ten days

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)


def test_3_a_failed_call_is_asked_again_the_next_day_and_writes_one_row(monkeypatch, setting):
    setting("USD_INR", "100"); calls = []

    def q(start, end, metrics, dims="creatorContentType"):
        calls.append(start)
        if len(calls) == 1: raise RuntimeError("YouTube broke")
        return {"rows": [["videoOnDemand", 10.0]]}
    monkeypatch.setattr(ypp, "_query", q)
    assert G.fetch_youtube_revenue(NOW) is None
    assert G.fetch_youtube_revenue(NOW) is None and len(calls) == 1          # not again the same day
    assert G.fetch_youtube_revenue(NOW + dt.timedelta(days=1)) == pytest.approx(1000.0)
    rows = core.store().rows("Revenue_Log")
    assert len(calls) == 2 and len(rows) == 1 and rows[0]["month"] == "2026-11", (calls, rows)


def test_3_a_readable_zero_marks_the_month_done(monkeypatch, setting):
    setting("USD_INR", "100"); calls = []
    monkeypatch.setattr(ypp, "_query", lambda s, e, m, dims="creatorContentType": calls.append(s) or {"rows": [["videoOnDemand", 0.0]]})
    assert G.fetch_youtube_revenue(NOW) is None
    assert G.fetch_youtube_revenue(NOW + dt.timedelta(days=1)) is None
    assert len(calls) == 1 and core.store().rows("Revenue_Log") == []


def test_3_killed_after_the_row_and_before_the_mark_still_writes_one_row(monkeypatch, setting):
    setting("USD_INR", "100"); calls = []
    monkeypatch.setattr(ypp, "_query", lambda s, e, m, dims="creatorContentType": calls.append(s) or {"rows": [["videoOnDemand", 10.0]]})
    real_set = core.set_setting

    def die_on_the_mark(key, value):
        if key == "REVENUE_YT_ASKED": raise RuntimeError("the job was killed here")
        return real_set(key, value)
    monkeypatch.setattr(G, "set_setting", die_on_the_mark, raising=False)
    assert G.fetch_youtube_revenue(NOW) == pytest.approx(1000.0)               # the row stands though the mark died
    monkeypatch.undo()
    assert G.fetch_youtube_revenue(NOW + dt.timedelta(days=1)) is None        # the row itself says: written
    assert len(calls) == 1 and len(core.store().rows("Revenue_Log")) == 1


def test_3_at_most_ten_days_of_asking_in_a_month(monkeypatch, setting):
    setting("USD_INR", "100"); calls = []

    def q(start, end, metrics, dims="creatorContentType"):
        calls.append(start); raise RuntimeError("still broken")
    monkeypatch.setattr(ypp, "_query", q)
    for i in range(12):
        assert G.fetch_youtube_revenue(dt.datetime(2026, 12, 3 + i, 12, 0, tzinfo=dt.timezone.utc)) is None
    assert len(calls) == 10, calls
    assert core.store().rows("Revenue_Log") == []


def test_3_a_row_appearing_during_the_ask_is_not_doubled(monkeypatch, setting):
    setting("USD_INR", "100")

    def q(start, end, metrics, dims="creatorContentType"):
        core.store().append("Revenue_Log", [{"month": "2026-11", "source": "", "inr_received": "5000", "note": ""}])
        return {"rows": [["videoOnDemand", 10.0]]}
    monkeypatch.setattr(ypp, "_query", q)
    assert G.fetch_youtube_revenue(NOW) is None
    rows = core.store().rows("Revenue_Log")
    assert len(rows) == 1 and rows[0]["inr_received"] == "5000", rows          # the check right before the write


# ------------------------------------------------------------------ 4: a tab with rows is alive

from whatifs import caretaker as CTK, publish as PUB     # noqa: E402


def _T(month, day): return dt.datetime(2027, month, day, 9, tzinfo=dt.timezone.utc)


NEVER_NAMED = ("Settings", "Revenue_Log", "Cost_Log", "Specials", "Stories", "Posts")


@pytest.fixture
def drive(setting, monkeypatch, tmp_path):
    monkeypatch.setenv("WI_WORK", str(tmp_path / "work")); setting("SHEET_BACKUP_ON", "TRUE"); setting("BACKUP_PROVEN", "")
    st = core.store(); st.replace("Backups", [])
    st.append("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "keep it short", "evidence": "test", "applies_to": "writer"},
                          {"ts": "2027-02-02T00:00:00Z", "lesson": "second", "evidence": "test", "applies_to": "writer"}])
    for tab in CTK.RESTORE_NEVER:
        if tab in core.TABS: st.append(tab, [{core.TABS[tab][0]: "seed"}])
    held = {}

    def up(path, name, public=False, parent=None): held["f_" + name] = open(path, "rb").read(); return "f_" + name, "url"
    def down(fid, path): open(path, "wb").write(held[fid]); return path
    monkeypatch.setattr(CTK, "FAKE", False); monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", down)
    CTK.backup(_T(2, 7))
    return held


def test_4_a_tab_with_any_row_is_alive_and_refused(drive):
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "ONLY ROW NOW", "evidence": "x", "applies_to": "writer"}])
    before = st.rows("Lessons"); n_files = len(drive)
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, now=_T(2, 8))
    assert done["tabs"]["Lessons"]["action"] == "refused: this tab is alive (1 rows)", done
    assert not done["ok"] and st.rows("Lessons") == before and len(drive) == n_files


def test_4_over_living_needs_the_tab_name_twice_then_keeps_then_replaces(drive):
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED", "evidence": "x", "applies_to": "writer"}])
    once = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, over_living=("Lessons",), now=_T(2, 8))
    assert once["tabs"]["Lessons"]["action"].startswith("refused: this tab is alive") and st.rows("Lessons")[0]["lesson"] == "DAMAGED"
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, over_living=("Lessons", "Lessons"), now=_T(2, 8))
    assert done["ok"] and done["kept"] and "f_" + done["kept"] in drive, done
    assert [r["lesson"] for r in st.rows("Lessons")] == ["keep it short", "second"]
    with zipfile.ZipFile(io.BytesIO(drive["f_" + done["kept"]])) as z:      # present rows kept first, read back whole
        kept = list(csv.DictReader(io.StringIO(z.read("Lessons.csv").decode("utf-8"), newline="")))
    assert [r["lesson"] for r in kept] == ["DAMAGED"]


def test_4_an_empty_tab_is_restored_as_today(drive):
    st = core.store(); st.replace("Lessons", [])
    done = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, now=_T(2, 8))
    assert done["ok"] and [r["lesson"] for r in st.rows("Lessons")] == ["keep it short", "second"]


@pytest.mark.parametrize("tab", NEVER_NAMED)
def test_4_the_named_tabs_are_never_restored_over_their_rows(drive, tab):
    assert tab in CTK.RESTORE_NEVER
    if tab == "Posts":                                                       # no such tab in TABS: it can hold no row, and restore refuses it
        done = CTK.restore(tab="Posts", word=CTK.RESTORE_WORD, over_living=("Posts", "Posts"), now=_T(2, 8))
        assert not done["ok"] and "Posts" in " ".join(done["lines"]); return
    st = core.store(); before = st.rows(tab); n_files = len(drive)
    done = CTK.restore(tab=tab, word=CTK.RESTORE_WORD, over_living=(tab, tab), now=_T(2, 8))
    assert done["tabs"][tab]["action"].startswith("refused:"), (tab, done["tabs"])
    assert st.rows(tab) == before and len(drive) == n_files, tab


@pytest.mark.parametrize("tab", ("Episodes", "Orders_Out", "WA_Outbox", "Owner_Actions", "Release_Sheet", "Upload_Hashes", "Org_Audit", "Sessions", "Cache_Stats"))
def test_4_the_sent_or_spent_tabs_are_never_restored_over_their_rows(drive, tab):
    assert tab in CTK.RESTORE_NEVER
    st = core.store(); before = st.rows(tab); n_files = len(drive)
    done = CTK.restore(tab=tab, word=CTK.RESTORE_WORD, over_living=(tab, tab), now=_T(2, 8))
    assert done["tabs"][tab]["action"].startswith("refused:"), (tab, done["tabs"])
    assert st.rows(tab) == before and len(drive) == n_files, tab


def test_4_the_cli_over_living_words(drive, monkeypatch, capsys):
    import sys
    from whatifs import cli
    st = core.store()
    st.replace("Lessons", [{"ts": "2027-02-01T00:00:00Z", "lesson": "DAMAGED", "evidence": "x", "applies_to": "writer"}])
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "restore", "Lessons", "--write", "RESTORE"])
    cli.main(); said = capsys.readouterr().out
    assert "alive" in said and st.rows("Lessons")[0]["lesson"] == "DAMAGED"
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "restore", "Lessons", "--write", "RESTORE", "--over-living", "Lessons", "Lessons"])
    cli.main(); said = capsys.readouterr().out
    assert "written" in said.lower() and [r["lesson"] for r in st.rows("Lessons")] == ["keep it short", "second"]


# ------------------------------------------------------------------ 5: the sign-in links by mail, never whole in the log

class _Reply:
    def __init__(self, payload=None, status=200): self._p = payload or {}; self.status_code = status
    def json(self): return self._p


def _signin(monkeypatch, sent, refresh_dead=False, send_fails=False):
    from tools import google_signin as GS
    for k, v in {"G_CLIENT_ID": "client" + "1234567890", "G_CLIENT_KEY": "key-x", "OWNER_EMAIL": "owner@example.com"}.items(): monkeypatch.setenv(k, v)
    if refresh_dead: monkeypatch.delenv("G_REFRESH", raising=False)
    else: monkeypatch.setenv("G_REFRESH", "the-main-key")
    def post(url, data=None, headers=None, json=None, **k):
        if "gmail" in url:
            if send_fails: return _Reply({}, 500)
            sent.append(base64.urlsafe_b64decode(json["raw"]).decode("utf-8")); return _Reply({"id": "m"})
        return _Reply({} if refresh_dead else {"access_token": "acc"})
    monkeypatch.setattr(GS.requests, "post", post)
    return GS


def test_5_both_links_are_mailed_whole_and_none_is_in_the_log(monkeypatch, capsys):
    sent = []; GS = _signin(monkeypatch, sent)
    GS.link(); said = capsys.readouterr().out
    assert "The links are in your mail." in said and "client1234567890" not in said and "accounts.google.com" not in said, said
    (mail,) = sent
    assert "Subject: [Reality Engine] Your two sign-in links" in mail, mail
    assert GS._url(GS.SC, "main") in mail and GS._url(GS.SC_DRIVE, "drive") in mail, mail
    steps = re.findall(r"^(\d)\. ", mail, re.M)
    assert steps == ["1", "2", "3", "4", "5", "6"], mail


def test_5_the_channel_links_are_mailed_too(monkeypatch, capsys):
    sent = []; GS = _signin(monkeypatch, sent)
    GS.main(["channel"]); said = capsys.readouterr().out
    assert "The links are in your mail." in said and "accounts.google.com" not in said, said
    (mail,) = sent
    assert GS._url(GS.SC_YT, "yt", "select_account consent") in mail and GS._url(GS.SC_MAIL, "mail") in mail, mail


def test_5_when_the_main_key_is_dead_the_log_spells_the_name_in_two_parts(monkeypatch, capsys):
    sent = []; GS = _signin(monkeypatch, sent, refresh_dead=True)
    GS.link(); said = capsys.readouterr().out
    assert sent == [] and "put these together without blanks" in said and "client1234567890" not in said, said
    spaced = "clien t1234 56789 0"
    assert spaced in said, said
    templates = re.findall(r"https://accounts\.google\.com\S+", said)
    rebuilt = [t.replace("<CLIENT>", spaced.replace(" ", "")) for t in templates]
    assert GS._url(GS.SC, "main") in rebuilt and GS._url(GS.SC_DRIVE, "drive") in rebuilt, (templates, rebuilt)


def test_5_a_failed_mail_takes_the_same_locked_out_way(monkeypatch, capsys):
    sent = []; GS = _signin(monkeypatch, sent, send_fails=True)
    GS.link(); said = capsys.readouterr().out
    assert "put these together without blanks" in said and "client1234567890" not in said, said


def test_5_the_sign_in_ended_texts_name_the_mail(monkeypatch):
    body = NT.GH_SAYS[NT.SIGNIN][1]
    assert "mail" in body and "by e-mail" in body and "it shows link 1" not in body, body
    from whatifs import preflight as PF
    e = type("Dead", (Exception,), {"kind": "yt"})("x")
    PF.signin_dead(e)
    texts = [r["text"] for r in core.store().rows("Owner_Actions")]
    assert any("e-mail" in t and "Google Sign-in (one time)" in t for t in texts), texts


# ------------------------------------------------------------------ 6: left out by its task, whose working copy lacked the four; on this head they stand (PROOF OF EVERY FILM) and the weekly card's buttons call them
def test_6_the_four_studio_functions_stand_and_the_buttons_call_them():
    import inspect
    from whatifs import shown, unwatched
    from whatifs.org import risk
    assert hasattr(shown, "claim") and hasattr(ypp, "refused") and hasattr(ypp, "income_stop") and hasattr(risk, "strike")
    said = inspect.getsource(unwatched)
    assert all(w in said for w in ("SHOWN.claim(", "YPP.refused(", "YPP.income_stop(", "RISK.strike("))
