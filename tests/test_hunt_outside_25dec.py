"""Fifteen faults an outside reader proved on 24 Dec 2026 (each red then, green with its mend). No keys, no network."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
import requests
import soundfile as sf
from whatifs import (core as C, governor as G, lifetime as Life, outbook as OB,
    publish as Pub, release as Rel, sellers, shorts2 as Sh, storycold as Cold,
    storycut as Cut, storypics as P, storyrun as R, storyshort as S,
    storysound as Sound, storyvoice as V)
from whatifs.storyshort import first_list as shipped, cast as cast_now
from tests.test_story_run import road, quick, go, NOW, H
from tests.test_years_24dec import _seen, T26
from tests.test_steady_24dec import shop, eye, HEY, H3
from tests.test_orders_out_24dec import shop as orders, cap, clip
from tests.test_byhand_24dec import film as manual, VID, UP, row
from tests.test_voicein_24dec import _mux, _norm, SR

@pytest.fixture(autouse=True)
def live(old_stories, monkeypatch, setting):
    monkeypatch.setattr(S, "first_list", shipped)
    monkeypatch.setattr(S, "cast", cast_now)
    monkeypatch.setattr(P, "_FILM", {})
    setting("STORY_FILM_MAX_INR", "450")

def story(name):
    return next(s for s in shipped() if s["id"] == name)

def test_voice_queue(quick):
    C.store().append("Specials", [dict(kind="short", id="SHbad", slate="story:x",
        ts=C.iso(NOW-H(2)), status=Sh.VOICE_WAITING, draft='{"sc":')])
    blocked = []
    for d in (0, 1, 3):
        try:
            Sh.run(now=NOW+H(24*d))
        except json.JSONDecodeError:
            blocked.append(d)
    assert not blocked, f"blocked days {blocked}, starts={len(quick)}"

def test_rest(setting):
    setting("PAUSED", "FALSE")
    setting("STORY_ON", "TRUE")
    for i in (1, 2, 3):
        _seen(i, None, 10, days=[[3, 800, 500, 200, 0, 0]])
    assert [w for w, *_ in Cold.films()] == [""] * 3
    Cold.rest(T26)
    until = Cold.resting(T26)
    assert not until, f"rest={(until-T26).days} days"

def test_window(road, setting):
    setting("RELEASE_SHEET_ON", "TRUE")
    setting("LADDER_WINDOW_DAYS", "30")
    for i, sid in enumerate(("SH1", "SH2")):
        C.store().append("Specials", [dict(id=sid, kind="short", slate="story:x",
            made=C.iso(NOW-H((31+i)*24)), status="UPLOAD_WAITING (YouTube could not be asked)")])
        Rel.queue(sid, NOW-H(28*24))
        Rel._save(sid, "youtube", NOW-H(24), state=Rel.RETRY, note="waiting: sign-in")
    blocks = []
    for d in range(4):
        t = NOW+H(24*d)
        if not Rel.settle(t) and Rel.no_way_up(t):
            blocks.append(d)
    assert not blocks, f"expired rows block days {blocks}"

def test_month(orders, monkeypatch, tmp_path):
    OB.forget()
    cap(monkeypatch, 31)
    other = tmp_path / "second"
    other.mkdir()
    book = sellers.cost
    def preempt(*a, **kw):
        monkeypatch.setattr(sellers, "cost", book)
        try:
            P._all(lambda p: clip(p, "SH1"), [other])
        except G.NoRoom:
            pass
        return book(*a, **kw)
    monkeypatch.setattr(sellers, "cost", preempt)
    clip(tmp_path, "SH1")
    assert G.remaining_inr() >= 0, f"Rs {C.month_spend():.2f} booked against 31"

def test_batch(shop, monkeypatch):
    st, look, good = story("stop-time"), P.look, set()
    def one_down(path, s, k, sheet, ep):
        first = ep == "SHD1" and path.endswith(".mp4")
        if first and k == 14:
            raise P.Held("look unavailable")
        answer = look(path, s, k, sheet, ep)
        if first and not answer["faults"]:
            good.add(k)
        return answer
    monkeypatch.setattr(P, "look", one_down)
    with pytest.raises(P.Held, match="look unavailable"):
        shop(st)
    def stop(*args):
        raise P.Held("reached edit")
    monkeypatch.setattr(Cut, "shown", stop)
    with pytest.raises(P.Held, match="reached edit"):
        shop(st, 2)
    twice = good.intersection(k for _, k in shop.clips)
    assert not twice, f"{len(twice)} passed clips bought again"

def test_replacement(shop):
    st = story("stop-time")
    missing = S.filmed(st)[2:5]
    with pytest.raises(P.Held, match=Sh.WAITS):
        shop(st, no={HEY: missing})
    paid = set(shop.clips)
    with pytest.raises(P.Held):
        shop(st, 2, no={HEY: missing, H3: range(100)})
    twice = paid.intersection(shop.clips)
    assert not twice, f"{len(twice)} same-seller shots reordered"

def test_disk(orders, tmp_path, monkeypatch):
    cap(monkeypatch, 500)
    m = P.StandIn("SHdisk", str(tmp_path))
    P._counted([m], story("stop-time"), m.ep)
    P._count(m.ep)["by"] = HEY
    def full(*a, **kw):
        raise OSError("disk full")
    monkeypatch.setattr(sellers, "open", full, raising=False)
    def buy(m, want):
        return m.clips([(k,w,2) for k,w in want], {1:(b"x","image/png")})
    P._rounds("clip", [1], [m], buy, lambda *_: "turn", None, m.ep, {"looked":0}, gone={})
    booked, counted = C.month_spend(), P._count(m.ep)["spent"]
    assert 0 < booked <= counted+.01, f"booked={booked:.2f}, counted={counted:.2f}"

def test_early_spent(quick, monkeypatch, tmp_path):
    st, original = S.first(), P.make
    def make(st, secs, ep, wd):
        assert P.save(st, ep, wd)
        return original(st, secs, ep, wd)
    def crash(*args):
        raise OSError("master unreadable")
    monkeypatch.setattr(P, "make", make)
    monkeypatch.setattr(Rel, "sha", crash)
    r = go(now=NOW+H(11))
    assert "master unreadable" in r["why"] and S.first()["id"] == st["id"]
    P.back(st, str(tmp_path))
    assert P._waits(st, str(tmp_path)), f"archive pointer={S.rows('paid')[0]['short_id']!r}"

def test_shelf(quick, monkeypatch):
    st = dict(S.first(), id="fresh")
    monkeypatch.setattr(S, "first_list", list)
    monkeypatch.setattr(S, "write", lambda *a, **kw: (st, []))
    monkeypatch.setattr(Sh, "time_left_min", lambda: 1 if ("voice", st["title"]) in quick else 90)
    r = go(now=NOW+H(7))
    assert r.get("skipped") == "time" and S.rows("paid")[0]["short_id"]
    assert S.first(), f"paid={S.rows('paid')[0]['id']}, next={S.first()}"

def test_voice_crash(quick, monkeypatch, tmp_path):
    def crash(st, ep, wd):
        assert P._waits(st, wd)
        raise OSError("voice master failed")
    monkeypatch.setattr(V, "speak", crash)
    r = go(now=NOW+H(10))
    assert "voice master failed" in r["why"]
    st = S.first()
    P.back(st, str(tmp_path))
    assert P._waits(st, str(tmp_path)), f"retry={st['id']}, paid rows={len(S.rows('paid'))}"

def test_manual(manual, setting):
    sid, says, _ = manual
    setting("RELEASE_SHEET_ON", "TRUE")
    Rel.queue(sid, NOW)
    C.store().update("Specials", "id", sid, {"yt_id": VID})
    says("public")
    tracked = lambda: any(k == sid for k,*_ in Life._public())
    assert Sh.posted_by_hand(UP+H(1)) == 1 and tracked()
    Rel.settle(UP+H(2))
    Sh.posted_by_hand(UP+H(3))
    assert tracked(), f"{row(sid)['status']}, tracked={tracked()}"

def test_silent(tmp_path):
    lines = json.loads(Path("voice_samples/voice_A_timeline.json").read_text())["units"][:2]
    v, sr = sf.read("voice_samples/voice_A.mp3", frames=SR*10)
    assert sr == SR
    v[:int(SR*lines[0]["end"])+1] = 0
    film = _mux(tmp_path, "lost", v, v*0, _norm(v, .11), 10)
    bad, note = R.heard(film, lines)
    g = R.gate("SH1", "short_file", [("story_sound", bad, note, "voices heard")])
    assert not g["ok"], f"silent opener passed, {note}"

def test_dst(monkeypatch):
    t = C.parse_iso("2027-07-15T07:30:00Z")
    def get(*a, **kw):
        tail = [10,5,50,0,0] if kw["params"]["dimensions"] == "day" else ["SHORTS",10,5]
        return SimpleNamespace(json=lambda: {"rows":[["2027-07-15", *tail]]})
    monkeypatch.setattr(C, "FAKE", False)
    monkeypatch.setattr(Pub, "gheaders", dict)
    monkeypatch.setattr(requests, "get", get)
    d = Life._read(dict(yt_id=VID, kind="short"), {}, t, t+H(50), [])
    i = json.loads(d["sources"])["SHORTS"][0][0]
    assert i == 0 and d["covered"] == 1, f"day={i}, covered={d['covered']}"

def test_voice_cue():
    st = story("invisible")
    lines = [(k,l["who"],.6,l.get("shot",1))
             for k,b in enumerate(st["beats"],1) for l in b["lines"]]
    starts, clock, _ = V.lay(st, lines)
    i = next(i for i,line in enumerate(lines) if line[0] == 8)
    cue = [c["start"] for c in clock if c["beat"] == 8][lines[i][3]-1]
    assert starts[i] >= cue-.02, f"Hello {cue-starts[i]:.2f}s early"

def test_mood():
    st = story("fly-unseen")
    clock = Sound.plain_clock(st)
    t = next(c["start"] for c in clock if c["beat"] == 3)
    score = Sound.score(st, clock, clock[-1]["end"])
    actual = next(m for a,b,m,how in score["music"] if a <= t < b)
    shot = 1 + sum(len(b["shots"]) for b in st["beats"][:2])
    want, light = st["beats"][2]["mood"], P._mood(st, shot)
    assert actual == light == want, f"paper={want}, score={actual}, light={light}"
