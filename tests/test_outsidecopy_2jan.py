"""P25, 2 January 2027: the Sheet's weekly backup also lies outside his Google account, locked, in his own Cloudflare store, and a Sheet lost with its Drive comes back from there. A store of our own; no network."""
import base64, datetime as dt, inspect, os, re

import pytest

from tests.test_ow26_backup import T, drive      # drive is a fixture
from whatifs import caretaker as CT, core, dash as D, manage as MG, publish as PUB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Store:
    def __init__(s): s.m, s.code, s.calls = {}, 200, []
    def keys(s, prefix): return [k for k in s.m if k.startswith(prefix)]
    def raw(s, k): return s.m.get(k)
    def put(s, k, data, ctype="text/plain"):
        s.calls.append(k)
        if s.code < 300: s.m[k] = bytes(data)
        return s.code
    def delete(s, k): s.m.pop(k)


@pytest.fixture
def out(drive, setting, monkeypatch):
    kv = Store(); monkeypatch.setattr(D, "_kv", lambda: kv); monkeypatch.setenv("WA_RELAY_KEY", base64.b64encode(b"k" * 32).decode()); setting("SHEET_COPY_OUT", "TRUE"); setting("SHEET_COPY_SAID", ""); return kv


def late(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "outside_copy|late"]


def test_it_ships_off_and_then_writes_nothing(out, setting):
    setting("SHEET_COPY_OUT", "FALSE"); CT.backup(T(2, 7)); assert CT.copy_outside(T(2, 7)) == "" and not out.calls and core.DEFAULTS["SHEET_COPY_OUT"][0] == "FALSE"


def test_it_goes_locked_once_for_each_backup(out):
    CT.backup(T(2, 7)); n = CT.copy_outside(T(2, 7)); assert n and CT.copy_outside(T(2, 8)) == "" and len(out.calls) == 1; (box,) = out.m.values()
    assert b"Specials" not in box and b"PK" != box[:2] and b"counts" not in box and CT._outside_open(box)[0]["name"] == n
    assert not [x for x in os.listdir(os.environ["WI_WORK"]) if x.startswith("outside_")]      # no open copy is left on the machine


def test_eight_stand_and_an_old_one_leaves_only_after_the_new_one(out):
    for w in range(10): CT.backup(T(2, 7) + dt.timedelta(days=7 * w)); assert CT.copy_outside(T(2, 7) + dt.timedelta(days=7 * w))
    assert len(out.m) == CT.OUTSIDE_KEEP and max(out.m) == CT.OUTSIDE + core.store().rows("Backups")[-1]["name"]
    had = dict(out.m); out.code = 500; CT.backup(T(2, 7) + dt.timedelta(days=70)); assert CT.copy_outside(T(2, 7) + dt.timedelta(days=70)) == "" and out.m == had


def test_a_sheet_lost_with_its_drive_comes_back_from_there(out, drive, monkeypatch):
    CT.backup(T(2, 7)); n = CT.copy_outside(T(2, 7)); drive.clear(); st = core.store(); st.replace("Backups", []); monkeypatch.setattr(CT, "_found_backups", lambda: [])
    b, tmp, present = CT._good_backup(st, os.environ["WI_WORK"], PUB); assert b["name"] == n and "Specials" in present and [r["title"] for r in tmp.rows("Specials") if r["id"] == "S2"] == ["\u20b9 1,000"] and b["ts"].startswith("2027-02-07")
    k = next(iter(out.m)); out.m[k] = out.m[k][:-1] + b"x"; assert CT._good_backup(st, os.environ["WI_WORK"], PUB) == (None, None, [])      # a changed copy is never taken


def test_a_drive_that_answers_is_asked_first(out, monkeypatch):
    CT.backup(T(2, 7)); CT.copy_outside(T(2, 7)); monkeypatch.setattr(CT, "_outside_backup", lambda w: 1 / 0); assert CT._good_backup(core.store(), os.environ["WI_WORK"], PUB)[0]["file"].startswith("f_")


def test_a_store_that_fails_holds_nothing_and_is_told_once_after_two_weeks(out):
    CT.backup(T(2, 7)); CT.copy_outside(T(2, 7)); out.code = 403; CT.backup(T(2, 14)); assert CT.copy_outside(T(2, 14)) == "" and not late()
    for d in (23, 24, 25): CT.copy_outside(T(2, d))
    assert len(late()) == 1 and "Nothing for you to do" in late()[0]["text"]; out.code = 200; assert CT.copy_outside(T(2, 26)) and late()[0]["status"] != "OPEN"


def test_the_worker_shows_no_such_key_and_the_day_asks_for_it():
    w = open(os.path.join(ROOT, "mission_control", "worker.js"), encoding="utf-8").read(); assert CT.OUTSIDE not in w and not re.search(r"RE_KV\.get\(\s*(url|req|path|key)\b", w)
    assert "copy_outside()" in inspect.getsource(MG.learn)


def test_no_log_line_shows_an_address_or_a_mail(out, monkeypatch, capsys):
    def put(k, *a): raise ConnectionError("https://api.example/accounts/abc123/x?sheet=1SheetAddressOfHis for someone@example.org")
    CT.backup(T(2, 7)); monkeypatch.setattr(out, "put", put); assert CT.copy_outside(T(2, 7)) == ""; said = capsys.readouterr(); told = said.out + said.err
    assert "ConnectionError" in told and not any(x in told for x in ("abc123", "1SheetAddressOfHis", "someone@"))
