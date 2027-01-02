"""JOB M16, NO FILM WAITS FOR EVER (29 Dec 2026): every place where a film, a Short or an order can be left waiting, held, sent, taken or mending has an end. One test a point. Offline, WI_FAKE=1."""
import datetime as dt, json, types

import pytest

from whatifs import core, comicwrite as CW, models as M, publish as PUB, sellers as SL, setfilm as SF, shorts2 as SH, spinoff as SPO, storyvoice as SV
from tests.test_comicfilm import Killed, NOW, paper, road, row, script      # noqa: F401 (road is a fixture)

H = lambda h: dt.timedelta(hours=h)
DAY = H(24)


@pytest.fixture(autouse=True)
def bought(setting): setting("COMIC_DRAWER", "cutout")


@pytest.fixture
def told(monkeypatch):
    from whatifs import notify as NT
    said = []; real = NT.send
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: (said.append((kind, text, k.get("dedupe_key"))), real(kind, text, *a, **k))[1])
    return said


def idea(i):
    from whatifs import storyshort as ST
    return next(json.loads(r["json"]) for r in ST.rows("comicidea") if r["id"] == i)

def spent(fid): return sum(float(r.get("inr") or 0) for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").split("|")[0] == fid)

def closed(fid): return next(str(r.get("short_id") or "") for r, d in paper() if d["id"] == fid)

def kill_once(monkeypatch, obj, name, when=lambda *a, **k: True, after=True):
    """The job dies in that call: after = it was paid (the call ran), and nothing of it was kept."""
    real = getattr(obj, name); n = {"left": 1}
    def dies(*a, **k):
        if n["left"] and when(*a, **k):
            n["left"] = 0
            if after: real(*a, **k)
            raise Killed()
        return real(*a, **k)
    monkeypatch.setattr(obj, name, dies)

def visits(start, hours, every=6):
    """The jobs of so many hours, one every `every` hours: their results, a killed one as None."""
    from whatifs import comicfilm as CF
    out, t = [], start
    while t <= start + H(hours):
        if CF.due(t):
            try: out.append((t, CF.run(t)))
            except Killed: out.append((t, None))
        t += H(every)
    return out

def given_up(fid, told, within=3):
    """The film is closed as given up, its idea waits again, one line told, the queue is free the same day."""
    from whatifs import comicfilm as CF
    assert closed(fid).startswith("none:"), closed(fid)
    lines = [t for k, t, key in told if key == f"comic_none|{fid}"]
    assert len(lines) == 1 and "\n" not in lines[0] and "idea is back" in lines[0], lines
    assert idea("idea-kettle")["state"] == "waiting" and (CF.current() or {}).get("id") != fid
    assert not any(d.get("idea") == "idea-kettle" for r, d in paper() if d["id"] == fid)
    return lines[0]


# ------------------------------------------------------------------ a killed job: its paid call is asked once more, never a third time
def _voice(monkeypatch): kill_once(monkeypatch, SV, "speak")
def _check(monkeypatch):
    import sys
    kill_once(monkeypatch, sys.modules["whatifs.comiccheck"], "verdict")
def _door(monkeypatch):
    from whatifs import publicdoor as DOOR
    kill_once(monkeypatch, DOOR, "sweep", after=False)
def _write(monkeypatch):
    real = CW.run
    def write(idea_, ep, ask=None, spent=None, **k):
        spent(ep); return real(idea_, ep, ask=ask, spent=spent, **k)
    monkeypatch.setattr(CW, "run", write); kill_once(monkeypatch, CW, "run")

@pytest.mark.parametrize("point", [_voice, _check, _door, _write], ids=["voice", "check", "door", "write"])
def test_a_job_killed_in_a_paid_call_asks_it_once_more_and_the_film_is_made(road, monkeypatch, setting, point):
    from whatifs import comicfilm as CF
    setting("COMIC_FILM_MAX_INR", "500"); setting("COMIC_OPEN_MOST", "1"); point(monkeypatch)      # these stand-in prices: with the first step already paid the plan passes 450 on every resume (tests/test_comicfilm.py)
    with pytest.raises(Killed): CF.run(NOW)
    r = CF.run(NOW + H(1)); assert r["ok"], r
    assert row(r["id"])["yt_id"] == "vidPUB" and spent(r["id"]) <= 500.0

def test_killed_twice_in_the_same_call_the_film_is_given_up_and_the_next_starts(road, monkeypatch, told):
    from whatifs import comicfilm as CF
    import sys
    cc = sys.modules["whatifs.comiccheck"]; real = cc.verdict
    def dies(rec, path=None): real(rec, path); raise Killed()
    monkeypatch.setattr(cc, "verdict", dies)
    for k in (0, 1):
        with pytest.raises(Killed): CF.run(NOW + H(k))
    r = CF.run(NOW + H(2)); assert not r["ok"] and "paid" in r["why"], r; fid = r["id"]
    given_up(fid, told); assert spent(fid) > 0 and CF.due(NOW + H(3)) == "film"
    monkeypatch.setattr(cc, "verdict", real); again = CF.run(NOW + H(3)); assert again["ok"] and again["id"] != fid


# ------------------------------------------------------------------ waits of the film in the making: three days with nothing new, then given up
def _order_out(monkeypatch):
    def write(*a, **k): raise M.BatchLater("writer: batch b1 cannot be read", "b1")
    monkeypatch.setattr(CW, "run", write)
def _writer_away(monkeypatch):
    from whatifs import comicfilm as CF
    def write(*a, **k): raise CF.Waits("writing waits: the writer is away")
    monkeypatch.setattr(CW, "run", write)
def _no_voice(monkeypatch):
    from whatifs import voice as V
    def speak(*a, **k): raise V.NewVoiceOnce("503 Server Error")
    monkeypatch.setattr(SV, "speak", speak)
def _check_void(monkeypatch):
    import sys
    monkeypatch.setattr(sys.modules["whatifs.comiccheck"], "verdict", lambda rec, path=None: ("void", {"why": "no answer"}))
def _door_void(monkeypatch):
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "sweep", lambda *a, **k: None)
def _drive_keeps_nothing(monkeypatch): monkeypatch.setattr(SH, "_keep_master", lambda *a, **k: {})
def _drive_away(monkeypatch):
    def store(*a, **k): raise RuntimeError("drive: 503 Server Error")
    monkeypatch.setattr(SF, "_store", store)
def _disk_full(monkeypatch):
    def store(*a, **k): raise OSError(28, "No space left on device")
    monkeypatch.setattr(SF, "_store", store)
def _no_money(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "film_holds", lambda ep, inr: False)
def _no_money_for_the_script(monkeypatch):
    from whatifs import comicfilm as CF
    def pays(p, what, need, after): raise CF.Held("money: Rs 0 are spent or out, the script costs Rs 999 at most")
    monkeypatch.setattr(CF, "_pays", pays)

WAITS = [_order_out, _writer_away, _no_voice, _check_void, _door_void, _drive_keeps_nothing, _drive_away, _disk_full, _no_money, _no_money_for_the_script]

@pytest.mark.parametrize("point", WAITS, ids=[f.__name__[1:] for f in WAITS])
def test_a_film_that_gets_nothing_new_is_given_up_after_three_days(road, monkeypatch, told, setting, point):
    from whatifs import comicfilm as CF
    setting("PAINTED_ON", "TRUE" if point is _no_money_for_the_script else "FALSE"); setting("TELLING_ON", "TRUE" if point is _no_money_for_the_script else "FALSE"); setting("COMIC_FILM_MAX_INR", "500"); setting("COMIC_OPEN_MOST", "1"); point(monkeypatch)      # K37: painted needs the telling
    first = CF.run(NOW); fid = first["id"]; assert "waits" in first, first
    visits(NOW + H(6), 60)
    assert CF.current()["id"] == fid, "not before its third day"
    for k in range(72, 79, 6):
        if CF.due(NOW + H(k)) and CF.current() and CF.current()["id"] == fid: CF.run(NOW + H(k))
    given_up(fid, told)
    assert CF.due(NOW + H(96)) == "film"

def test_three_days_count_anew_as_long_as_something_new_comes(road, monkeypatch, told):
    from whatifs import comicfilm as CF, voice as V
    n = {"k": 0}; real = SV.speak
    def speak(st, ep, wd):
        n["k"] += 1
        if n["k"] % 2 == 0: return real(st, ep, wd)
        raise V.NewVoiceOnce("503 Server Error")
    monkeypatch.setattr(SV, "speak", speak)
    t, r = NOW, {}
    while not r.get("ok"):
        r = CF.run(t); assert r.get("ok") or "waits" in r, r; t += H(48)
        assert t < NOW + 30 * DAY
    assert not [k for _k, _t, k in told if str(k).startswith("comic_none")]

def test_a_film_twelve_jobs_did_not_finish_gives_its_idea_back(road, monkeypatch, told):
    from whatifs import comicfilm as CF
    def dies(*a, **k): raise Killed()
    monkeypatch.setattr(SF, "_store", dies)
    for k in range(CF.JOBS_MOST):
        with pytest.raises(Killed): CF.run(NOW + H(k))
    r = CF.run(NOW + H(13)); assert not r["ok"] and "jobs did not finish" in r["why"]; given_up(r["id"], told)

def test_a_given_up_film_has_its_open_orders_on_the_books(road, monkeypatch, setting):
    from whatifs import comicfilm as CF
    setting("COMIC_FILM_MAX_INR", "1000"); setting("COMIC_OPEN_MOST", "1")      # one film alone: since K79 a job takes up a second one where the first only waits
    def write(idea_, ep, **k):
        fid = ep.split("|")[0]
        if not core.store().rows("Text_Batches"): core.store().append("Text_Batches", [{"ts": core.iso(NOW), "key": f"later|{fid}|spine", "batch_id": "b1", "episode_id": fid, "role": "spine", "family": "opus", "model": "m", "state": "open", "usd": 1.0},
                                            {"ts": core.iso(NOW), "key": f"piclater|{fid}|a", "batch_id": "b2", "episode_id": fid, "role": "a", "family": "google", "model": "g", "state": "open", "usd": 0.5}])
        raise M.BatchLater("writer: batch b1 cannot be read", "b1")
    monkeypatch.setattr(CW, "run", write); fid = CF.run(NOW)["id"]; assert spent(fid) == 0
    CF.run(NOW + 3 * DAY); assert closed(fid).startswith("none:")
    core.flush_costs(); assert spent(fid) == pytest.approx(1.5 * core.S("USD_INR", float), abs=0.05)


# ------------------------------------------------------------------ a made film on its way up
def _quota(monkeypatch):
    from whatifs import drift as DR
    def up(*a, **k): raise DR.QuotaHeld("no request was sent")
    monkeypatch.setattr(SPO, "_publish_long", up)
def _list_unreadable(monkeypatch):
    def up(*a, **k): raise Killed()
    monkeypatch.setattr(SPO, "_publish_long", up)
    def read(*a, **k): raise RuntimeError("503 Server Error")
    monkeypatch.setattr(PUB, "unheld_all", read)

@pytest.mark.parametrize("point", [_quota, _list_unreadable], ids=["quota", "list-unreadable"])
def test_a_made_film_that_cannot_be_sent_is_held_after_three_days_and_the_queue_goes_on(road, monkeypatch, told, point):
    from whatifs import comicfilm as CF
    real = SPO._publish_long; point(monkeypatch)
    try: fid = CF.run(NOW)["id"]
    except Killed: fid = paper()[0][1]["id"]
    visits(NOW + H(1), 60); assert not str(row(fid)["status"]).startswith("HELD (YouTube") and CF.unsent(NOW + H(70)) is not None
    monkeypatch.setattr(SPO, "_publish_long", real)
    if point is _quota: _quota(monkeypatch)
    for k in (72, 78):
        if (CF.unsent(NOW + H(k)) or {}).get("id") == fid: CF.run(NOW + H(k))
    assert str(row(fid)["status"]).startswith("HELD (") and (CF.unsent(NOW + H(80)) or {}).get("id") != fid
    assert len([1 for _k, _t, key in told if key == f"comic_up|{fid}"]) == 1

def test_a_cover_that_never_can_be_read_is_left_out_after_three_days(road, monkeypatch):
    from whatifs import comicfilm as CF
    def down(f, path):
        if str(path).endswith("thumb_up.jpg"): raise RuntimeError("503 Server Error")
        return real(f, path)
    real = PUB.drive_download; monkeypatch.setattr(PUB, "drive_download", down)
    def anew(*a, **k): raise RuntimeError("no cover can be made")
    monkeypatch.setattr(CF, "_cover_anew", anew)
    r = CF.run(NOW); fid = r["id"]; assert not row(fid).get("yt_id")
    visits(NOW + H(1), 66); assert not row(fid).get("yt_id")
    CF.run(NOW + H(72)); assert row(fid)["yt_id"] == "vidPUB"


# ------------------------------------------------------------------ a film a person puts up
def _by_hand(road, monkeypatch, setting):
    from whatifs import comicfilm as CF, handback as HB
    monkeypatch.setattr(HB, "long_word", lambda: "public"); monkeypatch.setattr(PUB, "drive_rename", lambda *a: None)
    r = CF.run(NOW); fid = r["id"]; assert row(fid)["status"] == SH.HAND_WAITS, row(fid)
    return CF, fid

def test_a_channel_that_cannot_be_read_holds_the_waiting_film_after_seven_days(road, monkeypatch, told, setting):
    CF, fid = _by_hand(road, monkeypatch, setting)
    monkeypatch.setattr(CF, "_on_channel_by_hand", lambda *a, **k: ("", None))
    CF.by_hand_tick(NOW + H(CF.HAND_OWN_H + 71)); assert row(fid)["status"] == SH.HAND_WAITS
    CF.by_hand_tick(NOW + H(CF.HAND_OWN_H + 72)); assert str(row(fid)["status"]).startswith("HELD (")
    assert len([1 for _k, _t, key in told if key == f"comic_up|{fid}"]) == 1 and not CF.waiting_by_hand()

def test_a_film_put_up_hidden_that_cannot_be_finished_is_held_after_three_days(road, monkeypatch, told, setting):
    CF, fid = _by_hand(road, monkeypatch, setting)
    CF._hand_keep(fid, dict(CF._hand(fid), state="found", by="person"), NOW); core.store().update("Specials", "id", fid, {"yt_id": "vidHIDDEN01"})
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"privacy": "private"}); monkeypatch.setattr(PUB, "yt_finish", lambda *a, **k: None)
    CF.by_hand_tick(NOW + H(1)); CF.by_hand_tick(NOW + H(72)); assert row(fid)["status"] == SH.HAND_WAITS
    CF.by_hand_tick(NOW + H(73)); assert str(row(fid)["status"]).startswith("HELD (") and len([1 for _k, _t, key in told if key == f"comic_up|{fid}"]) == 1


# ------------------------------------------------------------------ papers written ahead, and the desk's voices
def _ahead(step, monkeypatch, **more):
    from whatifs import comicfilm as CF
    p = {"id": "SCAHEAD", "idea": "idea-kettle", "title": "The Kettle That Flew", "next": "", "step": step, "jobs": 0, "rounds": 0, "plan": {}, "flags": {}, **more}
    CF._keep(p, NOW); CF._take((next(r for r in core.store().rows("Stories") if r["id"] == "idea-kettle"), idea("idea-kettle")), NOW); return CF, p

def test_a_paper_whose_order_is_never_answered_is_dropped_after_three_days(road, monkeypatch, told):
    CF, p = _ahead("ordered", monkeypatch)
    _order_out(monkeypatch); monkeypatch.setattr(CF, "_due_soon", lambda now: False)
    for k in (0, 24, 48): CF.write_ahead(NOW + H(k))
    assert not closed("SCAHEAD")
    CF.write_ahead(NOW + H(72)); assert closed("SCAHEAD").startswith("broken")
    again = [d for r, d in paper() if d.get("idea") == "idea-kettle" and d["id"] != "SCAHEAD"]
    assert idea("idea-kettle")["state"] == "waiting" or again      # its idea went back on the list (and the same visit may have begun its paper anew)
    assert len([1 for _k, _t, key in told if key == "comic_none|SCAHEAD"]) == 1

def test_a_mend_whose_order_is_never_answered_is_left_out_after_three_days(road, monkeypatch, told):
    CF, p = _ahead("ready", monkeypatch, mending=True)
    def relaw(*a, **k): raise M.BatchLater("writer: batch b1 cannot be read", "b1")
    monkeypatch.setattr(CF, "_relaw", relaw); monkeypatch.setattr(CF, "_due_soon", lambda now: False)
    for k in (0, 24, 48): CF.write_ahead(NOW + H(k))
    assert CF._ready()[0].get("mending")
    CF.write_ahead(NOW + H(72)); d = CF._ready()[0]; assert d["id"] == "SCAHEAD" and not d.get("mending") and d["own_mend"] and not closed("SCAHEAD")

def test_the_desks_voices_left_half_bought_are_closed_after_three_days(road, monkeypatch, told):
    CF, p = _ahead("speaking", monkeypatch, desk="kettle")
    CF.by_hand_tick(NOW + H(71)); assert not closed("SCAHEAD")
    CF.by_hand_tick(NOW + H(72)); assert closed("SCAHEAD").startswith("none") and len([1 for _k, _t, key in told if key == "comic_none|SCAHEAD"]) == 1


# ------------------------------------------------------------------ one practice month, a job killed at a different point every day
def _month(road, monkeypatch, kills):
    """31 days, a job every three hours. kills: each day the job dies at the next of these points. -> (public films, the longest a row waited, the days a job died)."""
    import sys
    from whatifs import comicfilm as CF, publicdoor as DOOR
    core.store().append("Stories", [{"ts": core.iso(NOW - DAY + dt.timedelta(minutes=i)), "kind": "comicidea", "id": f"idea-{i}", "json": json.dumps({"title": f"The Spoon {i}", "wish": "a spoon that sings", "engine": "rule", "palette": "sea", "opening": "sound", "ending": "gift", "state": "waiting"})} for i in range(60)])
    real_write = CW.run
    def write(idea_, ep, ask=None, spent=None, **k):
        spent(ep); return real_write(idea_, ep, ask=ask, spent=spent, **k)
    monkeypatch.setattr(CW, "run", write)
    room = CF.room      # a film a day, so that every day has a job to be killed (the week's pace alone would make them in one day of seven)
    monkeypatch.setattr(CF, "room", lambda now: room(now) and not any(str(d.get("begun") or r.get("ts"))[:10] == core.iso(now)[:10] for r, d in paper()))
    armed = {"point": None}; died = []
    def trap(obj, name, point, after=True, when=lambda *a: True):
        real = getattr(obj, name)
        def call(*a, **k):
            if armed["point"] == point and when(*a):
                armed["point"] = None; died.append(point)
                if after: real(*a, **k)
                raise Killed()
            return real(*a, **k)
        monkeypatch.setattr(obj, name, call)
    cc = sys.modules["whatifs.comiccheck"]
    trap(CW, "run", "write"); trap(SV, "speak", "voice"); trap(SL, "buy", "picture"); trap(cc, "verdict", "check"); trap(DOOR, "sweep", "door", after=False)
    trap(SPO, "_publish_long", "upload-lost", after=False); trap(SH, "_keep_master", "master")
    for what in ("script", "voice", "film", "covers", "rec"):
        trap(SF, "_store", f"kept-{what}", when=lambda p, w, *a, what=what: w == what)
    public = []; monkeypatch.setattr(SPO, "_publish_long", (lambda f: lambda path, title, desc, ep, **k: (f(path, title, desc, ep, **k), public.append(ep), {"yt_id": f"v{len(public)}", "status": "PUBLIC"})[2])(SPO._publish_long))
    monkeypatch.setattr(PUB, "unheld_all", lambda *a, **k: [])
    open_since, longest = {}, H(0)
    points = list(kills)
    for hour in range(0, 31 * 24, 3):
        t = NOW + H(hour)
        if kills and hour % 24 == 0 and not armed["point"]: armed["point"] = points[len(died) % len(points)]      # the next point of the list; one that no job reached that day waits for the next
        if CF.due(t):
            try: CF.run(t)
            except Killed: pass
        waiting = {d["id"] for r, d in paper() if not str(r.get("short_id") or "").strip()}
        waiting |= {"row " + r["id"] for r in core.store().rows("Specials") if r.get("kind") == "setfilm" and (r.get("status") == "SENDING" or r.get("status") == DOOR.NO_VERDICT or r.get("status") == SH.HAND_WAITS)}
        longest = max([longest] + [t - x for x in open_since.values()])      # until this look, also for one that has just ended
        open_since = {k: open_since.get(k, t) for k in waiting}
    return len(public), longest, died

POINTS = ["write", "voice", "picture", "check", "door", "upload-lost", "master", "kept-script", "kept-voice", "kept-film", "kept-covers", "kept-rec"]

def test_one_practice_month_with_a_job_killed_at_a_different_point_every_day(road, monkeypatch, setting):
    for k, v in (("COMIC_WEEK_FIRST", "7"), ("COMIC_WEEK_THEN", "7"), ("COMIC_FILMS_MONTH", "40"), ("COMIC_FILM_MAX_INR", "500")): setting(k, v)      # 500: these stand-in prices (tests/test_comicfilm.py)
    m = pytest.MonkeyPatch(); clean, waited, _ = _month(road, m, []); m.undo()
    assert clean >= 8 and waited <= 3 * DAY
    from whatifs import comicfilm as CF
    st = core.store(); st.d = {t: (rows if t == "Settings" else []) for t, rows in st.d.items()}; st.save(); monkeypatch.setattr(CF, "WORK", CF.WORK + "_killed")
    once = core.month_spend(); core._session.clear(); core._base["v"] = None      # the first month's money too: where the real month is the practice month (January 2027) this process would count both months as one
    st.append("Stories", [{"ts": core.iso(NOW - 2 * DAY), "kind": "comicidea", "id": "idea-kettle", "json": json.dumps({"title": "The Kettle That Flew", "wish": "a kettle that flies", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})}])
    cut, waited, died = _month(road, monkeypatch, POINTS)
    print("undisturbed", clean, "killed", cut, "longest wait", waited, "jobs died", len(died), sorted(set(died)))
    assert waited <= 3 * DAY and cut >= clean - 2 and len(set(died)) >= 10
    assert 0 < core.month_spend() <= once * 1.1, (once, core.month_spend())      # what a killed job had paid is not paid again: 27 killed jobs cost the month Rs 40 more on 1 January 2027


# ------------------------------------------------------------------ Shorts, stories, scene Shorts, release records
def _short(sid, status, **k):
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": sid, "kind": "short", "title": "A made-up Short", "status": status, "yt_id": "", "made": "", **k}])

def test_a_short_whose_voice_never_comes_is_set_aside_after_three_days(told):
    _short("SHV1", SH.VOICE_WAITING + " (voiced again in 1 h)", draft=json.dumps({"since": core.iso(NOW)}), voice_tries=2)
    SH.end_waits(NOW + H(75)); assert row("SHV1")["status"].startswith(SH.VOICE_WAITING)
    SH.end_waits(NOW + H(76)); assert row("SHV1")["status"].startswith("FAILED (") and len([1 for _k, _t, key in told if key == "special_held|waited|SHV1"]) == 1

def test_the_voice_wait_keeps_its_first_day():
    rec = {"id": "SHV2", "kind": "short", "voice_tries": 1, "ts": core.iso(NOW)}; core.store().append("Specials", [dict(rec, status=SH.MAKING)])
    for k, t in enumerate((NOW, NOW + H(30))):
        SH._voice_wait(dict(rec, voice_tries=k + 1), {}, {}, {}, False, RuntimeError("503"), t); assert json.loads(row("SHV2")["draft"])["since"] == core.iso(NOW)

def test_a_short_too_old_to_be_sent_that_nobody_puts_up_is_held_after_three_days(monkeypatch, told):
    from whatifs import notify as NT
    monkeypatch.setattr(SH, "_past", lambda r, now=None: True); _short("SHH1", SH.HAND_WAITS, made=core.iso(NOW))
    core.store().append("Owner_Actions", [{"id": "c1", "dedupe_key": "special|SHH1", "status": "OPEN", "created": core.iso(NOW), "kind": "post_film"}]); closed_ = []
    monkeypatch.setattr(NT, "close_key", lambda key, *a, **k: closed_.append(key))
    SH.end_waits(NOW + H(71)); assert row("SHH1")["status"] == SH.HAND_WAITS
    SH.end_waits(NOW + H(72)); assert row("SHH1")["status"].startswith("HELD (") and closed_ == ["special|SHH1"] and len([1 for _k, _t, key in told if key == "special_held|waited|SHH1"]) == 1

def test_a_scene_short_whose_film_is_not_public_is_held_after_three_days(told):
    _short("SHS1", "UPLOAD_WAITING (its long film is not public)", made=core.iso(NOW))
    SH.end_waits(NOW + H(71)); assert row("SHS1")["status"].startswith("UPLOAD_WAITING")
    SH.end_waits(NOW + H(72)); assert row("SHS1")["status"] == "HELD (its long film is not public)"

def test_a_scene_short_begun_and_never_finished_is_left_out_after_three_days(monkeypatch, told, setting):
    from whatifs import scenecut as SC
    setting("SCENE_ON", "TRUE"); monkeypatch.setattr(SC, "films", lambda now=None: [])
    SC._keep("SC1", {"made": [], "now": {"scene": 1, "ep": "SHSC1", "tries": 0}, "plan": [], "no": ""}, NOW)
    for k in (0, 48, 71): assert SC.run("SC1", NOW + H(k)).get("skipped") == SC.NOT_PUBLIC
    assert SC._state("SC1")["now"]
    r = SC.run("SC1", NOW + H(72)); st = SC._state("SC1"); assert not r["ok"] and st["now"] is None and "3 days" in st["made"][0]["failed"]
    assert len([1 for _k, _t, key in told if key == "special_held|waited|SHSC1"]) == 1

def _record(monkeypatch, setting, platform, note):
    from whatifs import release as REL
    setting("RELEASE_SHEET_ON", "TRUE"); monkeypatch.setattr(REL, "gate", lambda *a, **k: None); monkeypatch.setattr(REL, "short", lambda sid, **k: None)
    _short("SHR1", "UPLOAD_WAITING (it waits)", made=core.iso(NOW))
    core.store().append(REL.TAB, [{"ts": core.iso(NOW), "id": "SHR1", "platform": platform, "kind": "short", "state": REL.RETRY, "note": note, "sent": "{}", "got": "{}", "receipts": "{}", "tries": 0, "checked": "", "native_id": "", "sha": ""}])
    return REL, lambda: next(r for r in REL.records("SHR1") if r["platform"] == platform)

def _ends(REL, rec, told, platform):
    for k in (0, 24, 71): REL.settle(NOW + H(k)); assert rec()["state"] == REL.RETRY, k
    REL.settle(NOW + H(72)); assert rec()["state"] == REL.FAILED and len([1 for _k, _t, key in told if key == f"special_held|waited|SHR1|{platform}"]) == 1

def test_a_release_record_the_door_holds_ends_after_three_days(monkeypatch, told, setting):
    REL, rec = _record(monkeypatch, setting, "youtube", "held at the door: not this film"); _ends(REL, rec, told, "youtube")

def test_a_release_record_whose_platform_never_says_ends_after_three_days(monkeypatch, told, setting):
    REL, rec = _record(monkeypatch, setting, "instagram", "")
    class Unsure(RuntimeError): pass
    def send(*a): raise Unsure("Instagram has not said whether it is out")
    monkeypatch.setattr(REL, "connected", lambda p: ""); monkeypatch.setattr(REL, "fit", lambda *a: []); monkeypatch.setattr(REL, "_ask_reel", lambda p, sid, r, now: r)
    monkeypatch.setitem(REL._SEND, "instagram", send)
    assert REL._one("instagram", {"id": "SHR1"}, "x.mp4", "d", "", {}, {}, rec(), NOW) == REL.RETRY
    _ends(REL, rec, told, "instagram")

@pytest.mark.parametrize("platform, note", [("youtube", "waiting: YouTube's quota is used up"), ("youtube", "waiting: since 2026-12-26T09:00:00Z, last try 2026-12-26T09:00:00Z, again every 6 h: invalid_grant"), ("instagram", "META")])
def test_what_shuts_a_whole_channel_ends_no_film(monkeypatch, told, setting, platform, note):
    """Left on purpose (Job 67: forty shut days cost no film): these waits have no day limit."""
    from whatifs import release as R
    REL, rec = _record(monkeypatch, setting, platform, R.META_WAIT if note == "META" else note)
    for k in (0, 72, 240): REL.settle(NOW + H(k))
    assert rec()["state"] == REL.RETRY
