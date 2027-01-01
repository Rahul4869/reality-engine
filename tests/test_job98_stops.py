"""JOB 98 (1 Jan 2027): three small stops that last for months - a hit's next part is not kept waiting by a full stock or a full month, and a crash of our own
code costs one day and burns no second month. Offline."""
import datetime as dt, json, os
import pytest
import yaml
from whatifs import comicfilm as CF, core, storyshort as ST
from tests.test_comicfilm import NOW, road      # noqa: F401  (fixture: the ideas idea-kettle and idea-spoon wait)

D = dt.timedelta(days=1)


def _paper_row(fid, step="ready", when=NOW, short="", **more):
    core.store().append("Stories", [{"ts": core.iso(when), "kind": CF.PAPER, "id": fid, "short_id": short, "json": json.dumps({"id": fid, "idea": f"i-{fid}", "step": step, "title": f"Film {fid}", **more})}])


def _mark_first(idea_id):
    r = next(x for x in ST.rows(CF.IDEA) if x["id"] == idea_id); d = json.loads(r["json"]); d["first"] = True
    core.store().update("Stories", "id", idea_id, {"json": json.dumps(d)})


# ------------------------------------------------------------------ ITEM 1: a hit is not kept waiting by a full stock
def test_a_full_stock_lets_one_paper_of_a_hits_next_part_through_and_no_second(road, setting, monkeypatch):
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_open", lambda *a, **k: False); setting("COMIC_PAPERS_ON", "TRUE"); setting("COMIC_STOCK", "1"); setting("COMIC_STOCK_CREDIT", "1")
    _paper_row("SCA")
    assert CF._no_paper(NOW) == "the stock is full"                       # an ordinary idea waits as before
    _mark_first("idea-spoon"); assert CF._unwritten(NOW)[0][0]["id"] == "idea-spoon"
    assert CF._no_paper(NOW) == ""                                        # the hit's next part may be written over the full stock
    _paper_row("SCB", first=True); assert CF._no_paper(NOW) == "the stock is full"      # once its paper stands, a second such idea waits


# ------------------------------------------------------------------ ITEM 2: a crash of ours costs one day and burns no second month
def _crash():
    try: CF._brake_stands(None)      # a mistake inside our own code
    except Exception as x: return x


def _film_paper(fid, when):
    p = {"id": fid, "idea": f"i-{fid}", "title": f"Film {fid}", "step": "pictures", "seconds": 540.0, "begun": core.iso(when)}
    CF._keep(p, when); return p


def test_our_crash_at_one_place_for_a_day_lays_the_paid_film_aside_and_a_second_stops_the_third(road, monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "aaa111"); x = _crash()
    assert CF.where_broke(x) == "comicfilm._brake_stands" and CF.our_fault(x)
    a = _film_paper("SCA1", NOW); CF._ours(a, NOW, x)
    assert a["broke_at"] == {"where": "comicfilm._brake_stands", "commit": "aaa111", "since": core.iso(NOW), "at": core.iso(NOW)} and not CF._our_stop(NOW)
    CF._ours(a, NOW + dt.timedelta(hours=12), x); assert not str(next(r for r, d in CF.papers() if d["id"] == "SCA1").get("short_id") or "")      # not yet a day
    got = CF._ours(a, NOW + dt.timedelta(hours=25), x)
    assert got["why"].startswith("laid aside") and next(r for r, d in CF.papers() if d["id"] == "SCA1")["short_id"].startswith("none: laid aside: our own program")
    idea = json.loads(next(r for r in ST.rows(CF.IDEA) if r["id"] == "i-SCA1")["json"]); assert idea["kept"] == "SCA1"      # all it has is kept for its turn again
    b = _film_paper("SCB1", NOW + 2 * D); CF._ours(b, NOW + 2 * D, x)
    assert CF._our_stop(NOW + 2 * D) and not CF.room(NOW + 2 * D)
    cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("pipeline_stop|ourfault|comicfilm._brake_stands")]; assert len(cards) == 1
    CF._ours(b, NOW + 2 * D + dt.timedelta(hours=1), x); assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("pipeline_stop|ourfault|")]) == 1      # one card
    monkeypatch.setenv("GITHUB_SHA", "bbb222"); assert not CF._our_stop(NOW + 2 * D)      # another commit runs: it is open again
    monkeypatch.setenv("GITHUB_SHA", "aaa111"); assert not CF._our_stop(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc))      # ... and so does a new month


def test_a_film_whose_voice_is_not_paid_or_that_breaks_elsewhere_is_not_laid_aside(road, monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "aaa111"); x = _crash()
    a = dict(_film_paper("SCC1", NOW)); a.pop("seconds"); CF._keep(a, NOW)
    CF._ours(a, NOW, x); assert CF._ours(a, NOW + 2 * D, x) is None      # nothing of it is paid: it rests as before
    b = _film_paper("SCD1", NOW); CF._ours(b, NOW, x)
    try: json.loads("{")
    except Exception as y: other = y
    CF._ours(b, NOW + dt.timedelta(hours=25), other); assert CF._ours(b, NOW + dt.timedelta(hours=26), x) is None      # its place changed: the clock begins again


def _break_film(monkeypatch, fid, fault):
    """A film in the making whose next step breaks with `fault`: CF._film is run as a job runs it; returns its paper after."""
    from whatifs import governor as G, preflight as PRE
    _film_paper(fid, NOW)
    monkeypatch.setattr(PRE, "drive_room", lambda now=None: True); monkeypatch.setattr(G, "film_holds", lambda ep, inr: True)
    def make(p, wd, now): raise fault
    monkeypatch.setattr(CF, "make", make)
    with pytest.raises(type(fault)): CF._film(NOW, False)
    return next(d for r, d in CF.papers() if d["id"] == fid)


def test_a_fault_from_outside_changes_nothing(road, monkeypatch):
    for x in (ConnectionError("no route"), TimeoutError("slow"), OSError(28, "No space left on device")): assert CF.our_fault(x) == ""
    monkeypatch.setenv("GITHUB_SHA", "aaa111")
    out = _break_film(monkeypatch, "SCO1", MemoryError("the runner ran out of memory"))      # weather of the machine: it goes up as it went up before, nothing of ours is written
    assert "broke_at" not in out and "ours" not in out and out["jobs"] == 1 and not CF._our_stop(NOW)
    assert not str(next(r for r, d in CF.papers() if d["id"] == "SCO1").get("short_id") or "")
    CF._close(out, "none: test", NOW)
    ours = _break_film(monkeypatch, "SCO2", _crash())      # the same road with a crash of our own marks it: the test sees the difference
    assert ours["broke_at"]["where"] == "comicfilm._brake_stands" and ours["ours"] == 1 and ours["jobs"] == 0


# ------------------------------------------------------------------ ITEM 4: a hit at the end of the month does not wait for the next
@pytest.fixture
def month(road, setting, monkeypatch):
    from whatifs import facts as FCT, governor as G
    monkeypatch.setattr(G, "comic_month", lambda *a: 6); monkeypatch.setattr(CF, "week_most", lambda now: 99); monkeypatch.setattr(FCT, "held", lambda now: False)
    monkeypatch.setattr(G, "long_first", lambda: False); setting("PAINTED_ON", "FALSE"); money = [1]
    monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: money[0])
    if hasattr(G, "films_now"): monkeypatch.setattr(G, "films_now", lambda now=None: money[0])
    return money


def _begun(n, when):
    for k in range(n): _paper_row(f"SCM{k}", step="pictures", when=when, begun=core.iso(when))


def test_the_months_last_place_waits_for_a_hit_until_the_25th(month):
    d20, d26 = dt.datetime(2026, 12, 20, 9, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 26, 9, tzinfo=dt.timezone.utc)
    _begun(5, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc))
    assert not CF.room(d20) and CF.room(d26)                  # an ordinary idea: refused on the 20th, begun on the 26th
    _mark_first("idea-spoon"); assert CF.room(d20)            # a hit's next part takes it on the 20th


def test_a_full_month_begins_one_hit_above_the_number_with_money_and_never_two(month, monkeypatch):
    from whatifs import governor as G
    more = [True]; monkeypatch.setattr(G, "one_more_film", lambda now: more[0]); monkeypatch.setattr(CF, "old_paper", lambda p: "")
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc)); d = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)
    _paper_row("SCN"); assert not CF.room(d)                  # ordinary: the month is full
    _paper_row("SCH", first=True); assert CF.room(d)          # a hit: one above the number
    more[0] = False; assert not CF.room(d); more[0] = True    # the money does not carry it: none
    p = CF.begin(d); assert p["id"] == "SCH" and p["above"] is True and CF.above(d) == 1 and not CF.above(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc))
    CF._close(dict(p), "made", d); _paper_row("SCH2", first=True); assert not CF.room(d) and CF.above(d) == 1      # never two


def test_one_film_more_is_a_question_of_money_and_what_cannot_be_read_is_a_no(month, monkeypatch):
    from whatifs import governor as G, paintalive as PA
    monkeypatch.setattr(G, "long_kept", lambda now=None, **k: 1); monkeypatch.setattr(G, "purse_films", lambda now=None: None); room = [0.0]
    monkeypatch.setattr(G, "long_price", lambda: 1000.0); monkeypatch.setattr(G, "film_short_inr", lambda: 0.0); monkeypatch.setattr(G, "_had_ahead", lambda: []); monkeypatch.setattr(G, "production_room_inr", lambda: room[0])
    monkeypatch.setattr(PA, "month_inr", lambda n: 100.0 * n); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True)
    assert not G.one_more_film(NOW); room[0] = 1900.0; assert not G.one_more_film(NOW); room[0] = 3000.0; assert G.one_more_film(NOW)
    monkeypatch.setattr(G, "purse_films", lambda now=None: 1); assert not G.one_more_film(NOW); monkeypatch.setattr(G, "purse_films", lambda now=None: None)
    monkeypatch.setattr(PA, "month_inr", lambda n: 1 / 0); assert not G.one_more_film(NOW)


def test_beside_the_line_ahead_it_is_the_film_really_begun_that_takes_the_last_place(month, monkeypatch):
    """A hit's part waits behind two films of the line: it goes before them, and while none is a hit's the place stays free."""
    d20 = dt.datetime(2026, 12, 20, 9, tzinfo=dt.timezone.utc); _begun(5, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc)); monkeypatch.setattr(CF, "old_paper", lambda p: "")
    _paper_row("SCL1", step="directed", lined="1"); _paper_row("SCL2", step="voiced", lined="2"); _mark_first("idea-spoon")
    assert not CF.room(d20)                                   # the hit's idea has no paper yet: a film of the line would be begun
    _paper_row("SCH", first=True); assert CF.room(d20) and CF.begin(d20)["id"] == "SCH" and [d["id"] for d in CF._line()] == ["SCL1", "SCL2"]


# ------------------------------------------------------------------ ITEM 3: fewer wasted test runs
def test_two_pushes_to_one_pull_request_leave_one_run_and_main_is_never_in_that_group():
    wf = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "checks.yml"), encoding="utf-8"))
    c = wf["concurrency"]; g = c["group"]
    assert "github.event.pull_request.number" in g and "github.run_id" in g and "github.event_name == 'pull_request'" in g      # one group per pull request; every other run a group of its own
    assert c["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"                                               # a push to main or a start by hand is never stopped
    assert wf["jobs"]["bitten"]["timeout-minutes"] == 60      # its time is not raised here: a longer one costs more of the month's machine minutes once the code is private
