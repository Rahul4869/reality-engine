"""TWO DATED DUTIES THAT ASKED A PERSON FOR ENGINEERING (the last rows, order 10, 23 Dec 2026). GitHub's machine price: the pipeline reads GitHub's own price page once a month and changes its own figure.
The first change the pipeline builds itself: watched by code - its tests on main, a revert when they are red - and closed when it stood seven days with green jobs. Neither is ever told to him, late or
not; the duties only he can do still are. Offline: the page and GitHub's answers are planted."""
import datetime as dt
import inspect
import json

import pytest

from whatifs import core, machine_time as MT, manage as MG
from whatifs.org import duties as DUT

N = dt.datetime(2027, 1, 15, 9, 0, tzinfo=dt.timezone.utc)
PAGE = ("<table><tr><td>Linux 1-core (x64)</td><td><code>actions_linux_<wbr/>slim</code></td><td>$%s</td></tr><tr><td>Linux 2-core (x64)</td><td><code>actions_linux</code></td><td>$%s</td></tr>"
        "<tr><td>Linux 2-core (arm64)</td><td><code>actions_linux_<wbr/>arm</code></td><td>$0.005</td></tr><tr><td>Windows 2-core</td><td><code>actions_windows</code></td><td>$0.010</td></tr></table>")
SEED = {r.get("by"): r["what"] for r in json.load(open(DUT.SEED, encoding="utf-8")) if r.get("by")}


@pytest.fixture
def on(setting): setting("DUTIES_ON", "TRUE"); setting("MACHINE_RATES", "std=0.006,slim=0.002"); setting("MACHINE_PRICE_READ", ""); return setting


def page(slim, std):
    from whatifs import drift as DR
    asked = []
    def go(url): asked.append(url); return DR._lines(PAGE % (slim, std))
    return go, asked


def test_the_price_page_is_read_once_a_month_and_the_figure_moves_by_itself(on):
    go, asked = page("0.003", "0.008"); assert MT.read_price(N, go) and core.S("MACHINE_RATES") == "std=0.008,slim=0.003" and asked == ["https://docs.github.com/en/billing/reference/actions-runner-pricing"]
    MT.read_price(N + dt.timedelta(days=10), go); assert len(asked) == 1; MT.read_price(N + dt.timedelta(days=20), go); assert len(asked) == 2
    assert MT.billed({"labels": ["ubuntu-slim"], "runner_group_name": "GitHub Actions", "started_at": "2027-01-15T04:00:00Z", "completed_at": "2027-01-15T04:09:30Z"}, N - dt.timedelta(days=9)) == pytest.approx(0.03)
    assert core.store().rows("Owner_Actions") == [] and "read_price(now)" in inspect.getsource(MT.each_tick)


@pytest.mark.parametrize("slim,std", [("9", "0.006"), ("0.008", "0.006"), ("0", "0.006"), ("0.0002", "0.0006")])
def test_a_page_that_makes_no_sense_changes_nothing_and_is_asked_once_a_day(on, slim, std):
    go, asked = page(slim, std); MT.read_price(N, go); MT.read_price(N + dt.timedelta(hours=1), go); assert core.S("MACHINE_RATES") == "std=0.006,slim=0.002" and len(asked) == 1
    MT.read_price(N + dt.timedelta(days=1), go); assert len(asked) == 2
    def dead(url): raise OSError("no page")
    MT.read_price(N + dt.timedelta(days=2), dead); assert core.S("MACHINE_RATES") == "std=0.006,slim=0.002" and MT.read_price(N + dt.timedelta(days=3), page("0.003", "0.008")[0])


def rows(what): return [r for r in core.store().rows("Duties") if r["what"] == what]
def duty(what, date="2027-01-18", every=""): core.store().append("Duties", [{"date": date, "what": what, "where": "w", "cells": "", "done": "", "told": "", "late": "", "was": "", "every": every}])


def test_the_price_duty_closes_itself_and_is_never_told_even_late(on):
    duty(SEED["machine_price"], every="90"); DUT.sweep(N); DUT.sweep(N + dt.timedelta(days=9)); r, = rows(SEED["machine_price"]); assert not r["done"] and core.store().rows("Owner_Actions") == []      # no page read yet
    MT.read_price(N + dt.timedelta(days=9), page("0.002", "0.006")[0]); DUT.sweep(N + dt.timedelta(days=9)); a, b = rows(SEED["machine_price"]); assert a["done"] and not b["done"] and b["date"] == "2027-04-24"
    duty("something only he can do"); assert DUT.sweep(N) == 1 and "only he" in core.store().rows("Owner_Actions")[0]["text"]


def test_a_card_that_already_stands_goes_when_the_program_has_done_it(on):
    from whatifs import notify as NT
    duty(SEED["machine_price"]); NT.send("duty", "old card", buttons=[("Done", "DONE")], tier="week", default="x", dedupe_key=f"duty|2027-01-18|{SEED['machine_price']}")
    MT.read_price(N, page("0.002", "0.006")[0]); DUT.sweep(N); assert core.store().rows("Owner_Actions")[0]["status"] == "ANSWERED"


def ticket(state="verified", merged="2027-01-04T09:00:00Z", tid="T1", pr="41", created="2027-01-02T09:00:00Z"):
    core.store().append("Tickets", [{"id": tid, "created": created, "lever_class": "E", "state": state, "pr": pr, "new": "abc" + pr}])
    if merged: core.store().append("Lever_Changes", [{"ts": merged, "ticket_id": tid, "lever_class": "E", "action": "merged"}])


def jobs(monkeypatch, *runs):
    asked = []; monkeypatch.setattr(MG, "_gh", lambda path: asked.append(path) or {"workflow_runs": [{"name": n, "conclusion": c, "created_at": t} for n, c, t in runs]}); return asked


GREEN = [("Pipeline", "success", "2027-01-15T08:00:00Z"), ("Pipeline", "failure", "2027-01-12T08:00:00Z"), ("Checks", "success", "2027-01-05T08:00:00Z")]


def test_the_first_own_change_is_watched_for_seven_days_by_the_program(on, monkeypatch):
    what = SEED["first_build"]; duty(what); asked = jobs(monkeypatch, *GREEN); DUT.sweep(N); assert not rows(what)[0]["done"] and asked == []                 # nothing built yet
    ticket(merged="2027-01-10T09:00:00Z"); DUT.sweep(N); assert not rows(what)[0]["done"] and asked == []                                                      # five days only
    DUT.sweep(N + dt.timedelta(days=3)); assert "#41" in rows(what)[0]["done"] and asked and core.store().rows("Owner_Actions") == []


def test_a_red_job_or_a_change_taken_back_keeps_it_open_and_the_next_change_is_watched(on, monkeypatch):
    what = SEED["first_build"]; duty(what); ticket(); jobs(monkeypatch, ("Pipeline", "failure", "2027-01-15T08:30:00Z"), *GREEN); DUT.sweep(N); assert not rows(what)[0]["done"]
    core.store().update("Tickets", "id", "T1", {"state": "rolled_back"}); jobs(monkeypatch, *GREEN); DUT.sweep(N); assert not rows(what)[0]["done"]
    ticket(tid="T2", pr="52", merged="2027-01-07T09:00:00Z", created="2027-01-06T09:00:00Z"); DUT.sweep(N); assert "#52" in rows(what)[0]["done"] and core.store().rows("Owner_Actions") == []


def test_github_not_answering_is_no_proof_and_no_card(on, monkeypatch):
    what = SEED["first_build"]; duty(what); ticket()
    def dead(path): raise RuntimeError("GitHub answered 502")
    monkeypatch.setattr(MG, "_gh", dead); DUT.sweep(N); assert not rows(what)[0]["done"] and core.store().rows("Owner_Actions") == []
