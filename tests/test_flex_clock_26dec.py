"""JOB 68 part 4 (26 Dec 2026): the clock. A half-price look waits only where its job has the time: the wait for one look is the smaller of 20 minutes,
what the film's waits have left of 15 minutes, the job's time left beyond what must still be done (shorts2.MAKE_MIN, judgejob.LEFT_MIN) and the time to two
hours before the film's hour (a long video's slot, a Short's open card, a story film's storyrun.slot; no hour = far). The older Shorts road's 60-second looks
and the live film judge always ask at the normal price. A stand-in clock and a stand-in Google that lets every half-price call wait; no keys, no network."""
import datetime as dt, threading, time
import pytest
from PIL import Image
from whatifs import core, models as M, governor as G, filmjudge as FJ, shorts2 as SH, storyrun as RUN, beat as BEAT
from whatifs.core import cost_mark
from tests import duet_outage_kit as K

_sleep = time.sleep
D_S = 8 * 60          # Google answers every half-price request after 8 minutes


@pytest.fixture
def film(monkeypatch):
    K.real(monkeypatch, M, FJ)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known)); monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setenv("ANTHROPIC_KEY", "k-test")
    core.set_setting("BATCH_ON", "FALSE"); core.set_setting("FLEX_LOOKS_ON", "TRUE"); K.waits(monkeypatch)
    M._CUR.task = ""; M._CALL.task = ""; M._CALL.last = {}
    c = {"t": 0.0, "waits": [], "pend": [], "seen": [], "delay": D_S}
    monkeypatch.setattr(M, "_flex_now", lambda: c["t"])
    monkeypatch.setattr(SH, "time_left_min", lambda: SH.SHORT_JOB_MIN - c["t"] / 60)
    def net(method, url, kw):
        body = dict(kw.get("json") or {}); c["seen"].append(body)
        if body.get("serviceTier") == "flex":
            ev = threading.Event(); c["pend"].append(ev); ev.wait(10)
            return K.Resp(200, _answer("flex"))
        return K.Resp(200, _answer("standard"))
    K.install(monkeypatch, net)
    def join(t, wait):
        n = len(c["pend"]); end = time.monotonic() + 5
        while len(c["pend"]) == n and t.is_alive() and time.monotonic() < end: _sleep(0.005)      # the request is out
        if c["delay"] <= wait: c["t"] += c["delay"]; c["waits"].append(c["delay"]); c["pend"][-1].set(); t.join(5)
        else: c["t"] += wait; c["waits"].append(wait)
    monkeypatch.setattr(M, "_flex_join", join)
    yield c
    for ev in c["pend"]: ev.set()
    for t in [t for t in threading.enumerate() if t.name.startswith("gemini-flex-")]: t.join(5)
    M._CUR.task = ""; M._CALL.task = ""


def _answer(tier):
    return {"candidates": [{"content": {"parts": [{"text": '{"ok": 1, "pairs": {"1": ["A", "x"]}}'}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 200, "serviceTier": tier}}

def _flex(c): return [b for b in c["seen"] if b.get("serviceTier") == "flex"]


def test_a_story_film_is_finished_in_its_job_its_waits_take_at_most_15_minutes_and_no_look_is_lost(film, tmp_path):
    pic = tmp_path / "a.png"; Image.new("RGB", (8, 8)).save(pic); views = [{"label": "A", "frames": [str(pic)]}]
    looks = ([lambda k=k: M.ask_vision("You judge a picture.", f"Picture {k}.", [("image/png", "AA%d" % k)], episode="SHCLK") for k in range(8)]      # its pictures
             + [lambda k=k: M.ask_vision("You look again.", f"Second look {k}.", [("image/png", "BB%d" % k)], episode="SHCLK") for k in range(4)]      # second looks
             + [lambda k=k: M.ask_watch("floor_gemini", "s", f"clip {k}", views, waits=(0, 0), episode="SHCLK") for k in range(3)]                     # its clips
             + [lambda: M.ask_video("A stranger.", "Fill in the form.", "https://www.youtube.com/watch?v=f", episode="SHCLK", role="gem_pro")
                or M.ask_video("A stranger.", "Fill in the form.", "https://www.youtube.com/watch?v=f", episode="SHCLK", role="gem_pro")]          # the finished film (the stranger tries again)
             + [lambda k=k: FJ.look("https://www.youtube.com/watch?v=f%d" % k, episode="SHCLK") for k in range(3)])                                  # the judge, live
    for i, look in enumerate(looks):
        n = len(film["seen"])
        with cost_mark(FJ.LIVE_MARK if i >= len(looks) - 3 else ""): got = look()
        assert got is not None or (i >= len(looks) - 3 and len(film["seen"]) == n + 1), i     # no look is lost (the judge reads its own form: one answered request each)
        film["t"] += 90                                                                      # the work between two looks
    assert sum(film["waits"]) <= M.FLEX_FILM_S == 15 * 60                                    # its waits together: at most 15 minutes
    assert film["t"] / 60 + SH.MAKE_MIN <= SH.SHORT_JOB_MIN                                 # finished in its job, with what must still be done
    assert len(_flex(film)) >= 2                                                             # half price while it had the time ...
    assert all(b.get("serviceTier") != "flex" for b in film["seen"][-3:])                    # ... and never for the live judge (one try a job)


@pytest.mark.parametrize("left_min,wait_s", [(60, 15 * 60), (30, 10 * 60), (21, 60), (20.5, 0)])
def test_a_look_waits_only_what_the_job_has_beyond_what_must_still_be_done(film, left_min, wait_s):
    film["t"] = (SH.SHORT_JOB_MIN - left_min) * 60; film["delay"] = 10 ** 6                  # Google never answers in the wait
    M.ask_vision("You judge.", "Look.", [("image/png", "AA")], episode="SHLEFT")
    assert film["waits"][:1] == ([wait_s] if wait_s else [])
    assert SH.MAKE_MIN >= __import__("whatifs.judgejob", fromlist=["LEFT_MIN"]).LEFT_MIN      # the film judge's own limit is inside it


def _card(ep, hours):
    core.store().append("Owner_Actions", [{"id": "c" + ep, "kind": "special_ready", "status": "OPEN", "episode_id": ep, "expires_at": core.iso(core.now_utc() + dt.timedelta(hours=hours))}])

def _story(ep): core.store().append("Specials", [{"id": ep, "slate": __import__("whatifs.storyshort", fromlist=["MARK"]).MARK + " a story"}])

@pytest.mark.parametrize("hours,wait_s", [(2.5, 15 * 60), (2 + 5 / 60, 5 * 60), (1.9, 0)])
def test_never_later_than_two_hours_before_a_shorts_hour_on_its_card(film, hours, wait_s):
    film["delay"] = 10 ** 6; _card("SHCARD", hours)
    M.ask_vision("You judge.", "Look.", [("image/png", "AA")], episode="SHCARD")
    assert film["waits"][:1] == ([pytest.approx(wait_s, abs=5)] if wait_s else [])          # the seconds the test itself takes are off the hour


def test_a_story_films_hour_is_the_one_storyrun_gives_it_and_no_hour_is_far(film, monkeypatch):
    film["delay"] = 10 ** 6; _story("SHNEAR"); _story("SHFAR")
    monkeypatch.setattr(RUN, "slot", lambda now=None, hit=False: core.now_utc() + dt.timedelta(hours=1.5))
    M.ask_vision("You judge.", "Look.", [("image/png", "AA")], episode="SHNEAR"); assert film["waits"] == [] and not _flex(film)
    monkeypatch.setattr(RUN, "slot", lambda now=None, hit=False: None)
    M.ask_vision("You judge.", "Look.", [("image/png", "AA")], episode="SHFAR"); assert film["waits"] == [15 * 60]      # the film's 15 minutes are less than 20


def test_the_older_roads_60_second_looks_always_ask_at_the_normal_price(film, tmp_path, monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: None)
    pic = tmp_path / "p.png"; Image.new("RGB", (64, 64)).save(pic)
    SH._picture_eye(str(pic), "the words", "a picture", "SHOLD")
    SH._stills_eye([str(pic), str(pic)], "SHOLD")
    BEAT.look(str(pic), "a premise", "SHOLD")
    assert len(film["seen"]) >= 3 and not _flex(film) and film["waits"] == []
    assert SH.PICTURE_LOOK_S == 60                                                           # its own clock is not raised
    M.ask_vision("You judge.", "Look.", [("image/png", "AA")], episode="SHOLD"); assert _flex(film)      # outside those looks: half price again


def test_a_task_an_earlier_call_left_on_the_thread_makes_no_bare_call_a_judgement(film):
    M._CUR.task = "critic"; M._CALL.task = "critic"                                         # what an earlier ask() of this thread left
    M._gemini("gem_flash", "s", "p" * 800, 100, 0.2, False, False, episode="SHBARE")
    assert film["seen"] and not _flex(film)
    assert M.ask("critic", "You are a critic.", "Judge this.", want_json=True, max_tokens=200, episode="SHBARE2") and film["seen"][-1].get("serviceTier") == "flex"      # inside ask: a judgement
