"""JOB K22, the years: what the older years tests leave out - a key that expires, a machine that refuses, money that runs out mid film, a Drive or a YouTube that is down, a seller that ends a model."""
import datetime as dt, json, os, types
import pytest
from whatifs import core
from tests.test_comicfilm import road, bought_drawings, NOW, row, paper, made_steps      # the long film's road with its stand-ins

D = dt.timedelta(days=1)


def told(): return [str(r.get("text") or "") for r in core.store().rows("Owner_Actions")]


def day(CF, n):
    import time_machine
    with time_machine.travel(NOW + n * D, tick=False): return CF.run(NOW + n * D)


def open_paper(): return next(((r, d) for r, d in paper() if not str(r.get("short_id") or "").strip()), None)


# ------------------------------------------------------------------ 1. the GitHub key of the owner expires (a fine-grained key lives a year at most)
def test_an_expired_github_key_never_stops_the_films_and_he_is_told_which(monkeypatch):
    import requests
    from whatifs import builds as BLD
    good, sent = {"actions"}, []
    def post(url, headers=None, **k):
        key = headers["Authorization"].split()[-1]; sent.append(key)
        return types.SimpleNamespace(status_code=204 if key in good else 401, text="Bad credentials")
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setattr(requests, "post", post); monkeypatch.setattr(BLD, "_EXPIRED", [False])
    monkeypatch.setattr(requests, "get", lambda url, headers=None, **k: types.SimpleNamespace(status_code=200 if headers["Authorization"].split()[-1] in good else 401, text=""))
    monkeypatch.setenv("GH_MERGE_TOKEN", "owner"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "actions"); monkeypatch.setenv("GH_REPO", "o/r")
    assert BLD.dispatch("special.yml", {"kind": "set"}), "the job that makes the films was not started"
    assert sent == ["actions"] and len([t for t in told() if "GH_MERGE_TOKEN" in t]) == 1
    assert BLD.dispatch("special.yml", {"kind": "set"}) and len([t for t in told() if "GH_MERGE_TOKEN" in t]) == 1      # said once
    good.add("owner"); sent.clear()
    from whatifs import notify as NT
    assert BLD.dispatch("special.yml", {"kind": "set"}) and sent == ["owner"] and not [r for r in NT.open_rows() if "GH_MERGE_TOKEN" in str(r.get("text"))]


# ------------------------------------------------------------------ 2. the film machine refuses: a revoked key, a free month that ended
def test_a_film_machine_that_refuses_is_told_and_no_further_film_is_paid_for(tmp_path, monkeypatch, setting):
    from tests.test_paintalive_30dec import _film, _eye, FM, PA
    from whatifs import comicfilm as CF, flowplan as FP, paintfilm as PF, setfilm as SF
    setting("PAINT_ALIVE_ON", "TRUE"); setting("COMIC_ON", "TRUE")
    monkeypatch.setattr(PF, "_dump", lambda *a: None); monkeypatch.setattr(PF, "fetch_fields", lambda *a: None)
    for name in ("_store", "_back", "_clock"): monkeypatch.setattr(SF, name, lambda *a, **k: None)
    monkeypatch.setattr(SF, "_rows", lambda p: {}); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(PA, "FAKE", False); monkeypatch.setattr(FM, "_py", lambda: "python3")
    for k in FM.KEYS: monkeypatch.setenv(k, "revoked")
    def child(d, limit, allow, script="cloud_motion.py", tick=None):      # K30 E: a real client is looked after while it works
        if json.load(open(os.path.join(d, "in.json"))).get("what") != "meter":
            with open(os.path.join(d, "report.json"), "w") as f: json.dump({"closed": True, "usd": 0.0, "why": "refused", "takes": []}, f)
        return True
    monkeypatch.setattr(FM, "_child", child)
    answers = []; monkeypatch.setattr(FM, "_meter", lambda: 0.0 if answers else None)
    s, p = _film(tmp_path), {"id": "FILM1", "title": "The Hook"}
    for job in range(8):
        with pytest.raises(CF.Waits) as no: PA.step(p, s, {}, str(tmp_path), ask=_eye())
    assert not p.get("still") and p["alive_asks"] == 0, "a machine that refuses us is no ask: the film is not locked for it (1 Jan 2027)"
    done = []; monkeypatch.setattr(CF, "_voice_paid", lambda p: True); monkeypatch.setattr(CF, "_lay_aside", lambda p, why, now, unseen=False: done.append(why) or {"ok": False}); monkeypatch.setattr(FP, "tell_held", lambda *a, **k: None)
    ends = [CF._waited_out(p, str(no.value), NOW + n * D) for n in range(2 * CF.WAIT_D + 1)]
    assert ends[:-1] == [None] * (2 * CF.WAIT_D) and ends[-1] == {"ok": False} and len(done) == 1, "a wait without end is given up with all it paid for"
    assert len([t for t in told() if "Modal" in t and "MODAL_TOKEN" in t]) == 1, told()
    assert not PA.affordable(), "another film would be written, voiced and drawn for a machine that takes nothing"
    answers.append(1); assert PA.affordable()      # the new key: the next film is begun by itself


# ------------------------------------------------------------------ 3. the money or a balance runs out in the middle of a film
@pytest.mark.parametrize("what", ["month", "voice"])
def test_a_film_given_up_after_a_wait_says_what_it_waited_for(road, monkeypatch, what):
    """The rule "no film waits for ever" stays (tests/test_nowait_29dec.py); his line names the money or the seller, never only "nothing new came"."""
    from whatifs import governor as G, storyvoice as SV, voice as V
    from whatifs import comicfilm as CF
    real = G.extras_allowed
    if what == "month":
        monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="", ref="": (False, "paused: the month is at 95% of the cap") if kind == "film" and "write" in made_steps(ref) else real(inr, kind=kind, ref=ref))
    else:
        def broke(*a, **k): raise V.NewVoiceOnce("fal answered 402: the balance ran out")
        monkeypatch.setattr(SV, "speak", broke)
    for n in range(5): day(CF, n)
    line, = [t for t in told() if "given up" in t]
    assert ("95% of the cap" if what == "month" else "balance ran out") in line, line


# ------------------------------------------------------------------ 4. the Drive is down or full while pictures are bought
def test_a_picture_the_drive_did_not_keep_is_bought_again_and_never_drawn_flat(road, monkeypatch):
    import requests
    from whatifs import comicfilm as CF, publish as PUB
    real, down = PUB.drive_upload, [True]
    def upload(path, name, **k):
        if down[0] and "_pic-" in name: raise requests.HTTPError("503 Server Error: for url: https://www.googleapis.com/upload/drive/v3/files")
        return real(path, name, **k)
    monkeypatch.setattr(PUB, "drive_upload", upload)
    for n in range(2): day(CF, n)
    down[0] = False
    for n in range(2, 6):
        r = day(CF, n)
        if r.get("ok"): break
    assert r.get("ok"), r
    assert {"pic-place_kitchen", "pic-place_garden", "pic-place_roof", "pic-pic_3"} <= made_steps(r["id"])


def test_a_full_drive_buys_nothing_and_says_so(road, monkeypatch):
    from whatifs import comicfilm as CF, preflight as PF
    monkeypatch.setattr(PF, "drive_left_gb", lambda: 0.1)
    for n in range(5): r = day(CF, n)
    assert road.calls == [] and road.bought == [] and not paper(), (road.calls, r)      # nothing paid, no idea spent
    assert [t for t in told() if "Drive" in t and "long film" in t]
    monkeypatch.setattr(PF, "drive_left_gb", lambda: 50.0); assert day(CF, 5).get("ok")


def test_a_painted_sheet_the_drive_did_not_keep_stops_the_job_and_is_bought_again(tmp_path, monkeypatch, setting):
    from tests.test_flowplan_30dec import film, answer
    from whatifs import paintfilm as PF, publish as PUB
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt))
    real = PUB.drive_upload
    def upload(path, name, **k):
        if "_paint-" in name: raise RuntimeError("Drive upload 503")
        return real(path, name, **k)
    monkeypatch.setattr(PUB, "drive_upload", upload)
    with pytest.raises(RuntimeError): PF.prepare(p, script, v, wd)
    assert len(bought) == 1 and not str(p.get("out") or "").startswith("paint-"), (len(bought), p.get("out"))


# ------------------------------------------------------------------ 5. YouTube takes nothing for days: a strike, its quota, an outage
def test_a_strike_costs_no_finished_film(road, monkeypatch):
    from whatifs import comicfilm as CF, lastday as LD, spinoff as SPO
    shut, sends = [True], []; real = SPO._publish_long
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: sends.append(1) or real(*a, **k))
    monkeypatch.setattr(LD, "strike_until", lambda now=None: NOW + 8 * D if shut[0] else None)
    fid = day(CF, 0)["id"]
    for n in range(1, 8): day(CF, n)
    assert sends == [], "an upload was tried during the strike"
    shut[0] = False
    for n in range(9, 12): day(CF, n)
    assert row(fid)["yt_id"] == "vidPUB", (row(fid)["status"], told())


@pytest.mark.parametrize("why", ["quota", "outage"])
def test_a_film_youtube_would_not_take_goes_up_after_youtube_takes_a_later_one(road, monkeypatch, why):
    """It is still held after its days (tests/test_nowait_29dec.py: the queue goes on) - and it is no longer lost for that."""
    from whatifs import comicfilm as CF, drift as DR, spinoff as SPO
    shut, first, ups = [True], [], []; real = SPO._publish_long
    def up(path, title, desc, ep, **k):
        first[:1] = first[:1] or [ep]
        if shut[0]: raise DR.QuotaHeld("YouTube takes no request") if why == "quota" else RuntimeError("YouTube start 503: backend error")
        ups.append(ep); return real(path, title, desc, ep, **k)
    monkeypatch.setattr(SPO, "_publish_long", up)
    for n in range(6): day(CF, n)
    fid = first[0]; assert row(fid)["status"].startswith("HELD ("), row(fid)["status"]
    shut[0] = False      # the "later one" is a third idea: since 1 Jan 2027 a passed film that waits for its upload holds no other film up (comicfilm._holds_no_other), so both ideas of the road were made while YouTube was shut
    core.store().append("Stories", [{"ts": core.iso(NOW + 5 * D), "kind": "comicidea", "id": "idea-lamp", "json": json.dumps({"title": "The Lamp", "wish": "a lamp that walks", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})}])
    for n in range(6, 24): day(CF, n)
    assert row(fid)["yt_id"] == "vidPUB" and ups.count(fid) == 1 and len(set(ups)) >= 2, (row(fid)["status"], ups)


# ------------------------------------------------------------------ 6. a seller ends a model
@pytest.mark.parametrize("kind", ["clip_omni_wide_8s", "pic_gpt_wide", "pic_google"])
def test_a_model_a_seller_ended_is_told_once_in_one_line(monkeypatch, kind):
    from whatifs import samplekinds as SK, sellers as SL
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(SL, "_next_picture", lambda gone: None)
    who = "fal refused the job (404)" if SK.KINDS[kind]["provider"] == "fal" else "Google refused the request (404)"
    monkeypatch.setattr(SK, "call", lambda *a, **k: {"state": "failed", "usd": 0.0, "data": None, "extra": None, "model": SK.KINDS[kind]["model"], "why": who})
    for n in range(3):
        with pytest.raises(RuntimeError): SL.buy(kind, "a boat", "FILM", "/nowhere/x")
    assert len([t for t in told() if SK.KINDS[kind]["model"] in t]) == 1, told()


def test_a_busy_seller_or_a_refused_picture_is_no_ended_model(monkeypatch):
    from whatifs import samplekinds as SK, sellers as SL
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(SL, "BUSY_S", ())
    for why in ("Google answered 503", "declined (400): safety", "fal: no connection"):
        monkeypatch.setattr(SK, "call", lambda *a, **k: {"state": "failed", "usd": 0.0, "data": None, "extra": None, "model": "m", "why": why})
        with pytest.raises(RuntimeError): SL.buy("pic_google", "a boat", "FILM", "/nowhere/x")
    assert not [t for t in told() if "no longer serves" in t]


# ------------------------------------------------------------------ 7. a private repository near the end of its free minutes
def test_a_long_film_does_not_eat_the_minutes_the_releases_need(monkeypatch, setting):
    from whatifs import baitclip as BC, builds as BLD, machine_time as MT, setfilm as SF
    setting("COMIC_ON", "TRUE"); started = []
    monkeypatch.setattr(BC, "due", lambda now: False); monkeypatch.setattr(BLD, "dispatch", lambda w, i, ref="main": started.append(w) or True)
    monkeypatch.setattr(MT, "_private", lambda: True); monkeypatch.setattr(MT, "room", lambda kind, now=None: (False, "USD 0.80 of machine time is left"))
    due = ["film"]; monkeypatch.setattr(SF, "due", lambda now: due[0])
    held = []; monkeypatch.setattr(MT, "held", lambda kind, why, keep=None: held.append(kind))
    assert not SF.start(NOW) and started == [] and held == ["produce"]      # his alarm for machine time
    due[0] = "send"; assert SF.start(NOW) and started == ["special.yml"]      # a finished film still goes out
    monkeypatch.setattr(MT, "room", lambda kind, now=None: (True, "")); due[0] = "film"; core.set_setting("SET_LAST_DISPATCH", "")
    assert SF.start(NOW) and len(started) == 2


# ------------------------------------------------------------------ 8. the orders of the repair road
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_monthly_repair_order_says_one_thing_once(monkeypatch):
    from whatifs import enddates as ED
    mid = str(core.S("FAL_HERO_MODEL")); got = []
    core.set_setting("END_DATES", json.dumps([{"name": mid, "where": "the clip cell", "end": "2027-01-11", "source": "https://example.test/x"}]))
    ED.start_monthly(now=dt.datetime(2027, 1, 1), request=lambda spec, kind: got.append(spec) or True)
    spec, = got
    assert "Change nothing by itself" not in spec and spec.count("two days' rule") == 1 and "replaces it" in spec and "never by leaving out" in spec, spec
    assert "price" in spec and "limit" in spec and len(spec.split("It is named at")[1]) < 420, spec


def test_a_repair_is_told_never_to_leave_out_what_failed():
    from whatifs import prompts as P
    yml = open(os.path.join(ROOT, ".github", "workflows", "claude-build.yml"), encoding="utf-8").read()
    order = yml.split("prompt: |", 1)[1].split("# desk I1", 1)[0]
    assert "never mend a fault by leaving out or shrinking what failed" in order and len(order) <= 1.02 * 1391, len(order)
    assert "never by leaving out or shrinking what failed" in P.REPAIR and "A test failed" not in P.REPAIR and len(P.REPAIR) <= 1.05 * 450, len(P.REPAIR)
