"""JOB 25 PART C - the sample-maker's money safety (whatifs/samples.py, .github/workflows/sample.yml). Runs against branch m0-sample-workflow (3643c8d).
Every test here FAILS on 3643c8d for the reason its docstring gives. No keys, no network: fake mode (tests/conftest.py), a fake seller, a fake GitHub."""
import os
import types
import pytest
from whatifs import governor

REAL_ROOM = governor.remaining_inr          # read before the fixture below puts a fixed Rs 5000 in its place


def _m0():
    """The sample-maker's own test helpers (tests/test_m0_samples.py), taken when a test runs: on main the module is not there yet."""
    from tests import test_m0_samples as M
    return M


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The world of the sample-maker's own tests (tests/test_m0_samples.py:128-141): a fake store, no socket, a step-output file, the month's room 5000."""
    import socket
    from whatifs import core
    st = core.store()
    for t, cols in core.TABS.items(): st.append(t, [{cols[0]: f"seed-{t}"}])
    def no_net(*a, **k): raise OSError("no network in this test")
    monkeypatch.setattr(socket.socket, "connect", no_net)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "gh_out")); monkeypatch.delenv("GITHUB_RUN_ID", raising=False)
    monkeypatch.setattr(governor, "remaining_inr", lambda: 5000.0)
    return types.SimpleNamespace(tmp=tmp_path, writes=[], st=st, core=core)


def test_a_bill_above_its_bound_never_takes_the_runs_past_their_stops(tmp_path):
    """When a seller bills one picture at almost three times main's bound, the run counts Rs 16.83 against its ceiling of Rs 5.94 and both runs end at Rs 510.89, past his Rs 500."""
    from whatifs import samples as SMP
    M = _m0(); bound_inr = M.SK_BOUND("pic_google") * 99
    past = {"101": {"inr": SMP.BOTH_MOST_INR - bound_inr, "step": "r1s1"}}                     # counted so far: Rs 494.06
    ceiling = SMP.ceiling("r2", past, 5000.0)                                                  # what GATE hands run 2: the room left under Rs 500
    assert ceiling == pytest.approx(bound_inr)
    L, st = M._buy(tmp_path, M._card(items=[M._item("a")]), M.Seller({1: {"usd": 0.17}}), ceiling=ceiling)      # one picture; its bill USD 0.17 (3 x the bound is 0.18)
    assert st == ["over"] and L["rows"][0]["usd"] == 0.17, L["rows"]
    both = past["101"]["inr"] + SMP.count_inr(L)
    assert SMP.count_inr(L) <= ceiling + 1e-6 and both <= SMP.BOTH_MOST_INR + 1e-6, (round(SMP.count_inr(L), 2), round(ceiling, 2), round(both, 2))


def test_a_run_whose_ledger_never_came_up_is_booked_at_what_the_gate_counts(world, monkeypatch):
    """When the buying machine dies before its ledger is kept, the run may have spent up to its ceiling and his month's spend never shows a rupee of it."""
    from whatifs import samples as SMP
    M = _m0()
    hub = M.Hub({1000: M._run(gate_inr=250, buy="failure"), 1001: M._run(ledger=M.LEDGER)})   # run 1000: its buy step started, no ledger came up
    assert SMP.past_spend(hub, world.st.rows("Cost_Log"), "1002")["1000"]["inr"] == 250       # every later GATE counts it at its whole ceiling
    monkeypatch.setattr(SMP, "_hub", lambda: hub); monkeypatch.setenv("GITHUB_RUN_ID", "1001")
    assert SMP.main(["book", os.path.join(M.FIX, "sample_ledger.json")]) == 0                 # the next run's BOOK ("earlier unbooked ledgers first")
    booked = sum(float(r.get("inr") or 0) for r in world.st.rows("Cost_Log") if r.get("episode_id") == "SMP1000")
    assert booked == pytest.approx(250), booked


def test_a_run_that_bought_nothing_never_stops_every_tap_once_its_files_expire(world):
    """Ninety days after a sample run that bought nothing, its two kept files expire and every later sample run is refused for good with 'run cannot be counted'."""
    M = _m0()
    nothing = M._ledger(101, rows=[M._row("sheet_B", "failed")])                               # the buy step ran, the seller refused the purchase: nothing to book
    g, gh, p = M._gate(world, M.Hub({101: M._run(ledger=nothing, gate_inr=98, buy="failure")}))
    assert g["go"], g                                                                          # while GitHub keeps the two files the run counts 0 and the next tap goes
    day_91 = M.Hub({101: M._run(ledger=nothing, gate_inr=98, buy="failure", expired=["sample-ledger-1", "sample-gate-1"])})      # retention-days: 90 (sample.yml:65, 109)
    g, gh, p = M._gate(world, day_91)
    assert g["go"], g


def test_a_key_that_begins_with_a_dot_never_buys_a_file_that_is_left_behind(tmp_path):
    """A purchase whose key begins with a dot is paid for and its file never reaches him: GitHub's upload of the bought files leaves hidden files out."""
    from whatifs import samples as SMP
    M = _m0(); card = M._card(items=[M._item(".fig1")])
    L, st = M._buy(tmp_path, card, M.Seller())                                                 # BUY pays and writes bought/.fig1.png
    assert st == ["paid"] and os.listdir(tmp_path / "out" / "bought") == [".fig1.png"]
    yml = open(M.SAMPLE_YML, encoding="utf-8").read()                                          # actions/upload-artifact: "hidden files are excluded by default"
    assert SMP.check_card(card) or "include-hidden-files: true" in yml, "the card check lets the key in and the upload leaves hidden files out"


def test_a_second_attempt_never_uploads_a_name_the_first_attempt_took():
    """A full re-run of a stage-2 or run-2 tap ends red at the gate, which uploads the name sample-prev a second time, so the re-run that should finish the books books nothing."""
    import yaml
    wf = yaml.safe_load(open(_m0().SAMPLE_YML, encoding="utf-8"))
    ups = [s for s in wf["jobs"]["gate"]["steps"] if str(s.get("uses", "")).startswith("actions/upload-artifact@")]
    assert len(ups) == 2, ups                                                                  # sample-prev and sample-gate-<attempt>
    twice = [s["with"]["name"] for s in ups if "github.run_attempt" not in s["with"]["name"] and not s["with"].get("overwrite")]
    assert twice == [], twice


def test_a_card_of_nested_brackets_is_refused_with_a_reason_never_a_crash():
    """A card that is only nested brackets makes the gate end with a page of code instead of the one plain line that says why nothing was made."""
    from whatifs import samples as SMP
    raw = b"[" * 11999 + b"]" * 11999                                                          # 23,998 bytes, inside the card's own limit (on the workflow's Python 3.11 a depth of 1,000 does it)
    assert SMP.check_card(raw) == ["the card is not a JSON object"]


def test_a_sample_run_never_takes_money_the_months_videos_still_need(world, monkeypatch):
    """In a tight month a sample run is let in with money the month's Shorts and long videos still need, so they are made poorer for a sample."""
    from whatifs import core
    M = _m0()
    monkeypatch.setattr(governor, "remaining_inr", REAL_ROOM)                                  # the month as the pipeline's own money rules read it
    core.cost("test_spend", "fal", 1, (REAL_ROOM() - 400.0) / core.S("USD_INR", float))        # the month has Rs 400 left under his cap
    free = governor.split()["free_inr"]                                                        # what is free after the videos still to make (a build may take only this: governor.build_room_inr)
    assert REAL_ROOM() == pytest.approx(400, abs=1) and free <= 0, (REAL_ROOM(), free)
    g, gh, p = M._gate(world)
    assert not g["go"], (g.get("ceiling_inr"), free)


def test_the_google_key_never_follows_a_redirect_to_another_host(monkeypatch):
    """If Google's address ever answers a paid request with a redirect, the request and the Google key are sent on to the other host."""
    import io
    import requests
    from whatifs import samplekinds as SK
    monkeypatch.setenv("GEMINI_KEY", "gemkeyTESTONLY456")                                      # the stand-in of tests/test_m0_kinds.py: no real key
    seen = []
    class Wire(requests.adapters.BaseAdapter):
        """No socket: Google's host answers 307 to another host, every other host 200; each request's host and key header are kept."""
        def send(self, request, **kw):
            host = requests.utils.urlparse(request.url).hostname
            seen.append((request.method, host, request.headers.get("x-goog-api-key")))
            r = requests.Response(); r.request, r.url, r.raw, r._content = request, request.url, io.BytesIO(b"{}"), b"{}"
            r.status_code = 307 if host == SK.GOOGLE_HOST else 200
            if r.status_code == 307: r.headers["Location"] = "https://elsewhere.example.com/x"
            return r
        def close(self): pass
    wire = requests.Session(); wire.trust_env = False; wire.mount("https://", Wire())
    SK.call("pic_google", "TEST WORDS", http=wire)                                             # samplekinds.py:157 follows redirects; the clip link (205) does not
    assert seen and seen[0][1] == SK.GOOGLE_HOST, seen
    assert [x for x in seen if x[1] != SK.GOOGLE_HOST and x[2]] == [], seen
