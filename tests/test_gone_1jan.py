"""1 Jan 2027: what nobody told him. The month's first look into Studio names every tap in the phone app; a Sheet that is gone whole (a new, empty one in its place) comes back page by page from the weekly copy, with nothing
at hand but the files in Drive, and Settings last, so a job cut off on the way goes on; the two pages for him exist and hold no word a program would need. Offline, with a stand-in for Google's Sheet."""
import datetime as dt, os, re
import pytest

from whatifs import caretaker as CTK, core, notify as NT, storymask as MASK, unwatched as UNW, silence as SIL
from tests.test_silentmonth_27dec import _fake_sheet_with_backup, T0

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILM = {"kind": "short", "id": "S1", "title": "A film", "yt_id": "vid1"}


@pytest.fixture
def gone(setting, monkeypatch):
    import time
    st, api, mails = _fake_sheet_with_backup(setting, monkeypatch); monkeypatch.setattr(time, "sleep", lambda s: None)
    setting("MESSAGES_FEW_ON", "TRUE")      # as it ships
    setting("CHANNEL_NAME", "My Real Channel"); setting("PAUSED", "FALSE")
    st.replace("Specials", [FILM]); st.replace("Stories", [{c: "x" for c in core.TABS["Stories"]}])
    st.replace("Run_Log", [{"ts": "2027-01-03T09:00:00Z", "job": "learn", "level": "INFO", "message": "x"}])
    name = CTK.backup(T0); found = [r for r in st.rows("Backups") if r["name"] == name][0]["file"]
    monkeypatch.setattr(MASK, "_in_store", lambda n, starts=False: core.S("DRIVE_FOLDER_ID") or [found])      # it asks a cell first, as the real one does; the Backups page is gone too: only the files in Drive are left
    for t in list(api.tabs): api.drop(t)
    core._settings_cache = None; st._sheet_state()["tabs"].clear()
    return st, api, mails


def _told(st): return [r["text"] for r in st.rows("Owner_Actions") if r.get("kind") == "backup_bad"]      # the law of few messages (notify.road, 1 Jan 2027): what was mended already is a card on the dashboard, never a mail


def test_a_new_empty_sheet_gets_every_page_back_and_he_is_told_once(gone):
    st, api, mails = gone; api.calls.clear()
    got = CTK.guard_settings(st=st, now=T0 + dt.timedelta(days=2), wait_s=0)
    assert got["whole"] and [r["yt_id"] for r in st.rows("Specials")] == ["vid1"] and len(st.rows("Stories")) == 1
    assert core.settings(refresh=True)["CHANNEL_NAME"] == "My Real Channel"
    said = _told(st); assert len(said) == 1 and mails == [] and "Google Sheet was empty" in said[0] and "03 January" in said[0] and "second time" in said[0], (said, mails)
    assert sum(m == 'GET' for m, _ in api.calls) < 400      # at 50 reads and 50 writes a minute it fits a tick's quarter of an hour
    assert CTK.guard_settings(st=st, now=T0 + dt.timedelta(days=2), wait_s=0)["state"] == "ok"


def test_a_job_cut_off_on_the_way_finds_settings_still_lost_and_the_next_one_ends_it(gone, monkeypatch):
    st, api, mails = gone; real = type(st).replace
    def cut(self, tab, rows):
        if tab == "Stories": raise RuntimeError("the job was stopped")
        return real(self, tab, rows)
    monkeypatch.setattr(type(st), "replace", cut)
    with pytest.raises(RuntimeError): CTK.guard_settings(st=st, now=T0, wait_s=0)
    assert not CTK._rows_or_none(st, "Settings") and len(st.rows("Specials")) == 1
    monkeypatch.setattr(type(st), "replace", real); assert CTK.guard_settings(st=st, now=T0, wait_s=0)["whole"]
    assert len(st.rows("Specials")) == 1 and len(st.rows("Stories")) == 1 and core.settings(refresh=True)["CHANNEL_NAME"] == "My Real Channel"


def test_only_settings_lost_is_mended_as_before(setting, monkeypatch):
    st, api, mails = _fake_sheet_with_backup(setting, monkeypatch); setting("MESSAGES_FEW_ON", "TRUE"); setting("CHANNEL_NAME", "N"); st.replace("Specials", [FILM]); CTK.backup(T0); api.drop("Settings"); core._settings_cache = None
    monkeypatch.setattr(CTK, "restore", lambda *a, **k: 1 / 0); got = CTK.guard_settings(st=st, now=T0, wait_s=0)
    assert got["restored"] and "whole" not in got and mails == [] and len(_told(st)) == 1 and "lost the page Settings" in _told(st)[0]


def test_the_card_that_says_apply_points_to_the_steps():
    from whatifs import scoreboard as SB
    p = re.search(r"docs/[A-Z_]+\.md", SB.LOOK_FIRST)[0]; assert os.path.exists(os.path.join(ROOT, p)); src = open(SB.__file__, encoding="utf-8").read(); assert src.count("+ LOOK_FIRST)") == 2


def _looks(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "studio_week"]


def test_the_months_first_look_names_every_tap_and_the_other_weeks_stay_short(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("STUDIO_LOOK_MONTH", ""); monkeypatch.setattr(SIL, "last_public", lambda now=None: now)
    day = dt.datetime(2027, 1, 5, 6, tzinfo=dt.timezone.utc); made = []
    real = NT.send
    def send(kind, text, *a, **k):
        aid = real(kind, text, *a, **k); core.store().update("Owner_Actions", "id", aid, {"created": core.iso(clock[0])}); made.append((clock[0].date().isoformat(), text)); return aid
    monkeypatch.setattr(NT, "send", send); clock = [day]
    for n in range(0, 36):
        clock[0] = day + dt.timedelta(days=n); UNW.studio_week(clock[0])
    assert [d for d, t in made if t == UNW.STUDIO_MONTH] == ["2027-01-05", "2027-02-02"] and [t for d, t in made].count(UNW.STUDIO_TEXT) == 4
    assert len([r for r in _looks() if r["status"] in ("OPEN", "QUEUED")]) == 1      # never two at once
    for w in ("YouTube Studio app", "Account status", "Content", "Restrictions", "claim", "strike", "earnings", "letter from YouTube"): assert w in UNW.STUDIO_MONTH
    assert "http" not in UNW.STUDIO_MONTH and len(UNW.STUDIO_MONTH) < 700
    row = next(r for r in _looks() if r["text"] == UNW.STUDIO_MONTH)
    for screen in (NT.phone(row), NT._email_body(row)): assert all(s in screen for s in ("1. Tap your picture", "2. Go back", "3. In your mail")) and "whole text" not in screen      # a phone shows two sentences of a card: the steps are shown whole


def test_in_a_pause_the_month_waits_for_the_first_look_after_it(setting, monkeypatch):
    setting("PAUSED", "TRUE"); setting("STUDIO_LOOK_MONTH", ""); monkeypatch.setattr(SIL, "last_public", lambda now=None: now); day = dt.datetime(2027, 1, 5, 6, tzinfo=dt.timezone.utc)
    assert UNW.studio_week(day) == 0 and core.S("STUDIO_LOOK_MONTH") == ""
    setting("PAUSED", "FALSE"); assert UNW.studio_week(day) == 1 and _looks()[-1]["text"] == UNW.STUDIO_MONTH


@pytest.mark.parametrize("name", ["OWNER_MONEY_DAY.md", "OWNER_IF_SOMETHING_IS_GONE.md"])
def test_his_two_pages_are_plain_and_hold_nothing_of_his(name):
    t = open(os.path.join(ROOT, "docs", name), encoding="utf-8").read()
    assert t.isascii() and "\r" not in t and len(t.split()) < 1300 and not re.search(r"[\w.]+@[\w.]+\.\w+|docs\.google\.com/spreadsheets/d/", t)
    for f in re.findall(r"`([A-Z_]{5,})`", t): assert f in core.DEFAULTS or any(f in open(os.path.join(ROOT, ".github", "workflows", w), encoding="utf-8").read() for w in ("google_signin.yml", "pipeline.yml")), f
    for w in re.findall(r"job \*\*([^*]+)\*\*", t): assert any(f"name: {w}\n" in open(os.path.join(ROOT, ".github", "workflows", x), encoding="utf-8").read() for x in os.listdir(os.path.join(ROOT, ".github", "workflows")) if x.endswith(".yml")), w
