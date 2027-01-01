"""K37 (6): a day of the pipeline, offline, with each seller failing in turn: the painted film comes out, its record tells the truth, nothing loops and nothing is paid twice. See docs/CURRENT/SYSTEM.md."""
import collections
import datetime as dt
import json
import os

import pytest

from whatifs import core
from tests import test_paintfilm_28dec as PT
from tests.test_paintfilm_28dec import road, clean_paint      # noqa: F401 (fixtures)

VISITS_MOST = 12
NEVER = 10 ** 9


class Down:
    """A seller that does not answer for its first `times` calls that are its own (`mine`); it counts what it was asked."""

    def __init__(self, real, times, error, mine=lambda *a, **k: True):
        self.real, self.times, self.error, self.mine, self.failed, self.asked = real, times, error, mine, 0, []

    def __call__(self, *a, **k):
        if self.mine(*a, **k):
            self.asked.append(a)
            if self.failed < self.times:
                self.failed += 1
                raise self.error()
        return self.real(*a, **k)


def _claude(road, monkeypatch, setting):
    from whatifs import comicwrite as CW
    down = Down(road.ask, 2, lambda: RuntimeError("all models failed for story_reader: Claude 529: overloaded"), mine=lambda role, prompt, **k: str(k.get("step")).startswith("paint_"))
    monkeypatch.setattr(CW, "_door", down)
    return {"down": down, "lines": []}


def _google_painter(road, monkeypatch, setting):
    from whatifs import sellers as SL
    down = Down(road.seller, 2, lambda: RuntimeError("google 503"))
    monkeypatch.setattr(SL, "buy", down)
    return {"down": down, "lines": []}


def _google_looks(road, monkeypatch, setting):
    from whatifs import models as M
    down = Down(PT.fake_vision, 1, lambda: RuntimeError("gemini 503"))
    monkeypatch.setattr(M, "ask_vision", down)
    return {"down": down, "lines": []}


def _fal_painter(road, monkeypatch, setting):
    from whatifs import governor as G, paintbuy as PB, sellers as SL
    setting("PAINT_FINE_ON", "TRUE"); monkeypatch.setenv("FAL_KEY", "k"); monkeypatch.setattr(G, "_balance", lambda pr: 20.0); monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(PB, "_fine_fits", lambda *a, **k: True)
    down = Down(road.seller, NEVER, lambda: RuntimeError("fal 500"), mine=lambda kind, *a, **k: kind == PB.FINE_KIND)
    monkeypatch.setattr(SL, "buy", down)
    return {"down": down, "lines": ["by the second painter"]}


def _eleven_down(road, monkeypatch, setting):
    from whatifs import storyvoice as SV, voice as V
    down = Down(PT.fake_speak, 2, lambda: V.NewVoiceOnce("elevenlabs 503"))
    monkeypatch.setattr(SV, "speak", down)
    return {"down": down, "lines": []}


def _eleven_voice_refused(road, monkeypatch, setting):
    from whatifs import storyvoice as SV
    said = []
    def speak(st, ep, wd):
        said.append(os.path.basename(wd)); v = PT.fake_speak(st, ep, wd); v["timeline"]["eleven_notes"] = ["ElevenLabs refused voice Adam: Bill speaks"]; return v
    monkeypatch.setattr(SV, "speak", speak)
    return {"lines": ["another voice speaks in place of one the seller refused"], "voices": said}


def _modal(road, monkeypatch, setting):
    from whatifs import freemotion as FM, paintalive as PA
    setting("PAINT_ALIVE_ON", "TRUE")
    for k in FM.KEYS: monkeypatch.setenv(k, "k")
    monkeypatch.setattr(PA, "FAKE", False); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(FM, "_py", lambda: True)
    down = Down(lambda *a, **k: {}, NEVER, lambda: RuntimeError("modal is down"))
    monkeypatch.setattr(FM, "takes", down)
    return {"down": down}


def _covers(road, monkeypatch, setting):
    from whatifs import loudcover as LC
    setting("LOUD_COVER_ON", "TRUE")
    down = Down(lambda *a, **k: [], NEVER, lambda: RuntimeError("the story writer is away"))
    monkeypatch.setattr(LC, "make", down)
    return {"down": down, "lines": ["the thumbnail is a still of the film"], "asked_most": 2}


def _sounds(road, monkeypatch, setting):
    from whatifs import storysound as SS
    real = SS._rec
    monkeypatch.setattr(SS, "_rec", lambda name: None if name == "thud" else real(name))
    return {"lines": ["sound"]}


def _story():
    s = PT.script_of(PT.lines9()); s["paper"]["tell_kind"] = "POWER"      # a film of today has its kind (K37 (2))
    return s


SELLERS = {f.__name__[1:]: f for f in (_claude, _google_painter, _google_looks, _fal_painter, _eleven_down, _eleven_voice_refused, _covers, _sounds)}


@pytest.mark.parametrize("seller", sorted(SELLERS))
def test_the_film_comes_out_and_its_record_tells_the_truth(road, setting, monkeypatch, clean_paint, seller):
    from whatifs import comicfilm as CF, setfilm as SF
    monkeypatch.setattr(core, "WORK", road.wd + "_books")
    how = SELLERS[seller](road, monkeypatch, setting)
    p = PT.seed(f"SCK37{seller}".replace("_", "").upper(), road.wd, _story())
    SF._store(p, "script", road.wd, ["script.json"])
    row, visits, waits = None, 0, []
    while row is None and visits < VISITS_MOST:
        visits += 1
        try:
            row = CF.make(p, road.wd, PT.NOW + dt.timedelta(hours=visits))
        except CF.Waits as x:
            waits.append(str(x)[:90])
            p = next(d for _r, d in CF.papers() if d["id"] == p["id"])      # the next job reads the paper as the Sheet holds it
    assert row, (visits, waits)      # the film comes out, in bounded visits
    with open(os.path.join(road.wd, "comic.json"), encoding="utf-8") as f: rec = json.load(f)
    worse = rec.get("worse") or []
    p = next(d for _r, d in CF.papers() if d["id"] == p["id"])
    assert worse == (p.get("worse") or []), (worse, p.get("worse"))
    said = " | ".join(worse)
    for want in how["lines"]: assert want in said, (want, worse, waits)
    if not how["lines"]: assert not [x for x in worse if not x.startswith("the thumbnail is a still")], worse      # a seller that came back leaves no line (this road has the loud covers off)
    if "down" in how: assert how["down"].failed and len(how["down"].asked) <= how.get("asked_most", 40), (how["down"].failed, len(how["down"].asked))
    if "voices" in how: assert collections.Counter(how["voices"]).most_common(1)[0][1] == 1, how["voices"]      # each piece once, and once more: never the same take twice
    painted = collections.Counter(road.seller.calls)      # the whole order: every page opens with the same style sentence
    assert all(n <= 2 for n in painted.values()), painted      # a page at most once, and once more where it failed its look
    bought = [r for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").split("|")[0] == p["id"] and r.get("item") == "voice"]
    assert len(bought) <= 3 * 2, len(bought)
    before = (len(road.seller.calls), len(road.ask.calls) if hasattr(road.ask, "calls") else 0)
    again = CF.make(p, road.wd, PT.NOW + dt.timedelta(hours=visits + 1))      # one more visit of the finished film buys nothing
    assert again["id"] == row["id"] and (len(road.seller.calls), len(road.ask.calls) if hasattr(road.ask, "calls") else 0) == before


def test_a_film_whose_machine_never_answers_waits_with_all_it_has_and_gives_its_place_free(road, setting, monkeypatch, clean_paint):
    """Since 1 January 2027 a silent machine is no ask (paintalive._enough): the film comes out neither as a slideshow nor locked. Its asks grow rare, nothing is bought twice, and after its days the next film begins."""
    from whatifs import comicfilm as CF, paintalive as PA, setfilm as SF
    monkeypatch.setattr(core, "WORK", road.wd + "_books")
    down = _modal(road, monkeypatch, setting)["down"]
    p = PT.seed("SCK37MODAL", road.wd, _story())
    SF._store(p, "script", road.wd, ["script.json"])
    bought, rests, visits = [], [], PA.DAYS_MOST + 2
    for k in range(visits):
        with pytest.raises(CF.Waits) as x: CF.make(p, road.wd, PT.NOW + dt.timedelta(hours=k))
        assert "do not move yet" in str(x.value), str(x.value)
        p = next(d for _r, d in CF.papers() if d["id"] == p["id"])
        bought.append((len(road.seller.calls), sum(1 for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").split("|")[0] == p["id"])))
        rests.append(round((core.parse_iso(p["after"]) - core.now_utc()).total_seconds() / 3600))
    assert len(down.asked) == visits + 1 and p["alive_again"] and bought[0] == bought[-1], (len(down.asked), bought)      # one ask a visit, and once a film its standing pictures once more (paintalive._again_standing); the paintings and the voices are bought once
    assert rests[0] == PA.ASK_REST_H and rests[-1] == PA.SHUT_REST_H, rests
    assert not p.get("still") and not p.get("alive_asks"), p
    end = next((day for day in range(3 * CF.WAIT_D) if CF._waited_out(p, str(x.value), PT.NOW + dt.timedelta(days=day))), None)      # a film of the kind before the flowing ones is given up; a flowing one with its voice paid is laid aside (test_alive_asks_1jan)
    assert end is not None and end <= 2 * CF.WAIT_D, end


def test_a_page_google_never_paints_stops_the_film_as_today_and_nothing_is_bought_again(road, setting, monkeypatch, clean_paint):
    """Five of its nine shots need the page: over the allowed share of stand-ins the film stays stopped, waits for its working day and buys nothing meanwhile."""
    from whatifs import comicfilm as CF, sellers as SL, setfilm as SF
    monkeypatch.setattr(core, "WORK", road.wd + "_books")
    down = Down(road.seller, NEVER, lambda: RuntimeError("google 500"), mine=lambda kind, text, *a, **k: "faces of ana" in str(text))
    monkeypatch.setattr(SL, "buy", down)
    p = PT.seed("SCK37ONEPAGE", road.wd, _story())
    SF._store(p, "script", road.wd, ["script.json"])
    waits, counts = [], []
    for k in range(4):
        with pytest.raises(CF.Waits) as x: CF.make(p, road.wd, PT.NOW + dt.timedelta(hours=k))
        waits.append(str(x.value)); counts.append((len(down.asked), len(road.seller.calls)))
        p = next(d for _r, d in CF.papers() if d["id"] == p["id"])
    assert all("safe shot" in w or "missing ones" in w for w in waits), waits
    assert counts[0] == counts[-1] and counts[0][0] <= 4, counts      # asked in the first visit only: two painters, and once more


def test_youtube_refusing_the_subtitles_stands_on_the_record_and_no_second_film_goes_up(road, setting, monkeypatch, clean_paint, tmp_path):
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF
    monkeypatch.setattr(core, "WORK", road.wd + "_books")
    up = []
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: up.append(1) or "vidK37")
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_captions", lambda *a, **k: "refused")
    monkeypatch.setattr(PUB, "by_person", lambda vid: False)
    p = PT.seed("SCK37YOUTUBE", road.wd, _story())
    SF._store(p, "script", road.wd, ["script.json"])
    row = None
    for k in range(VISITS_MOST):
        try: row = CF.make(p, road.wd, PT.NOW + dt.timedelta(hours=k)); break
        except CF.Waits: p = next(d for _r, d in CF.papers() if d["id"] == p["id"])
    assert row
    CF._close(p, f"made: {p['id']}", PT.NOW)
    CF.send(row, True, PT.NOW); CF.send(row, True, PT.NOW + dt.timedelta(hours=1))
    d = next(d for _r, d in CF.papers() if d["id"] == p["id"])
    assert up == [1] and "its subtitles did not upload to YouTube" in d["worse"], (up, d.get("worse"))
    monkeypatch.setattr(PUB, "yt_captions", lambda *a, **k: True)
    for h in (7, 30, 60): CF.owed_tick(core.now_utc() + dt.timedelta(hours=h))      # the retry's hour is the real clock's
    d = next(d for _r, d in CF.papers() if d["id"] == p["id"])
    assert not [x for x in d.get("worse") or [] if "upload" in x], d.get("worse")      # it came after all: the line goes
