"""The open rows, row 13 (23 Dec 2026): the Sheet's size is read once a month (a card from 8 million cells; Google stops a Sheet at 20, or at 100 MB), and once a year ONE mail names the three things only he
can look at. The WhatsApp key's end and the Google sign-in's kind were read already (drift.probe_tokens, preflight.signin_dated). Offline."""
import datetime as dt, inspect
import pytest

from whatifs import caretaker as CT, core, manage as MG, notify as NT

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


@pytest.fixture(autouse=True)
def fresh(setting):
    for k in ("SHEET_ROOM_MONTH", "YEARLY_LOOK_YEAR"): setting(k, "")
    setting("TWO_SCREENS_ON", "TRUE")
    setting("PAUSED", "FALSE")


def test_the_sheet_is_counted_once_a_month_and_a_full_one_is_one_card(monkeypatch):
    asked = []; monkeypatch.setattr(type(core.store()), "cell_counts", lambda self: asked.append(1) or {"Run_Log": 7_900_000, "Settings": 200_000})
    for d in ("2027-02-03 05:00", "2027-02-04 05:00"): CT.sheet_room(T(d))
    (c,) = rows("sheet_full"); assert len(asked) == 1 and "8.1 million" in c["text"] and "Run_Log" in c["text"] and "20 million" in c["text"]
    monkeypatch.setattr(type(core.store()), "cell_counts", lambda self: {"Run_Log": 100}); CT.sheet_room(T("2027-03-01 05:00")); assert rows("sheet_full")[0]["status"] == "ANSWERED"


def test_a_sheet_that_cannot_be_counted_is_asked_again_the_next_day(monkeypatch):
    monkeypatch.setattr(type(core.store()), "cell_counts", lambda self: 1 / 0); CT.sheet_room(T("2027-02-03 05:00")); assert core.S("SHEET_ROOM_MONTH") == "" and not rows("sheet_full")


def test_the_real_sheet_is_counted_by_its_grid(monkeypatch):
    s = core.SheetStore.__new__(core.SheetStore); s.id = "x"
    monkeypatch.setattr(core.SheetStore, "_req", lambda self, m, url, **k: {"sheets": [{"properties": {"title": "A", "gridProperties": {"rowCount": 1000, "columnCount": 26}}}, {"properties": {"title": "B", "gridProperties": {"rowCount": 10, "columnCount": 2}}}]})
    assert s.cell_counts() == {"A": 26000, "B": 20}


def test_one_mail_a_year_names_exactly_three_things_and_never_in_a_pause(setting):
    setting("PAUSED", "TRUE"); CT.yearly_look(T("2027-01-05 05:00")); assert not rows("yearly_look")
    setting("PAUSED", "FALSE")
    for d in ("2027-01-06 05:00", "2027-06-01 05:00"): CT.yearly_look(T(d))
    (r,) = rows("yearly_look"); assert all(x in r["text"] for x in ("1.", "2.", "3.")) and "4." not in r["text"] and "reality_engine_backup" in r["text"] and "Microsoft cloud folder" in r["text"] and "bank card" in r["text"] and "recovery" in r["text"]
    CT.yearly_look(T("2028-01-02 05:00")); assert len(rows("yearly_look")) == 2


def test_the_daily_job_asks_both():
    s = inspect.getsource(MG.learn); assert "sheet_room()" in s and "yearly_look()" in s
