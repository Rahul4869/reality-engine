"""K97: an own Short for at most Rs 90, begun and finished without anybody, never held for ever, ending on our newest film. One test a point, each through ownshort.run(). Offline: K92's world, its sellers, machines and looks are fakes."""
import inspect, json, os, subprocess

import cv2, numpy as np, pytest
from tests.test_k64_31dec import NOW, director, probe  # noqa: F401
from tests.test_k92 import _draw, new_machine, paid, world
from whatifs import builds as BLD, comicfilm as CF, core, filmteaser as TZ, manage as MG, ownmove as OM, ownshort as OWN, scenecut as SC, setfilm as SF, setplan as SPL


def ideas(n):
    for k in range(2, n + 1):
        SPL._row(CF.IDEA, f"IDEA{k}", NOW, json=SPL._js({"state": "waiting", "title": f"What if your voice could move mountain number {k}", "tell_kind": ""}))


def story(k, topic):
    power = "the " + " ".join(topic.lower().split()[-3:]) + " power"
    return {"topic": k, "title": f"{topic} tale"[:60], "hook": "It works right now", "power": power, "want": "one wants it now", "risk": "it costs something real", "people": [{"name": "Lead", "called": "the one in the red coat", "sex": "he"}],
            "lines": [{"who": "narrator", "say": f"Right now {power} works, line {n + 1}, and it changes everything.", "seen": "what is told", "place": "the hall", "hit": "now" if n == 3 else ""} for n in range(6)]}


def seller(asked):
    """The writer, the judge and the scenes' director offline; every call is noted."""
    def ask(role, prompt, system="", step="", max_tokens=0, most_inr=None, episode="", **k):
        asked.append({"step": step, "role": role, "most": most_inr, "ep": episode, "prompt": prompt, "tokens": max_tokens})
        if step == OWN.WRITE_STEP:
            topics = [line.split("TOPIC: ", 1)[1] for line in prompt.splitlines() if "TOPIC: " in line]
            return {"stories": [story(k, t) for k, t in enumerate(topics)]}
        if step == OWN.PICK_STEP: return {"order": [2, 0, 1, 3, 4, 5]}
        return director(prompt)
    return ask


def run(asked): return OWN.run(NOW, rehearse=True, ask=seller(asked), vision=lambda *a, **k: {"weak": [], "broken": False, "dangerous": False})
def steps(asked, step): return [a for a in asked if a["step"] == step]


def test_1_one_call_writes_six_and_one_short_costs_at_most_90(tmp_path, monkeypatch, setting):
    desk = world(tmp_path, monkeypatch, setting); desk.home = True; ideas(6); asked = []
    assert OWN.price_inr() <= 90.0, OWN.price_lines()
    first = run(asked)
    assert first["ok"] and os.path.isfile(first["path"]), first
    w, = steps(asked, OWN.WRITE_STEP); j, = steps(asked, OWN.PICK_STEP); d, = steps(asked, OWN.DIRECT_STEP)
    assert w["prompt"].count("TOPIC: ") == 6 and j["role"] == "flash" and d["role"] == "story_reader" and d["most"] <= 12 and w["most"] <= 40 and j["most"] <= 8
    assert len(OWN.stock()) == 6 and sum(x["state"] == "left" for _i, x in OWN.stock()) == 5
    rec = OWN.state()["made"][-1]; pages = [b for b in desk.bought if b["ep"] == first["id"]]
    assert 6 <= rec["about"]["scenes"] <= 10 and len(pages) == 1 + (rec["about"]["scenes"] > 6) and len(desk.looks) == len(pages)      # one look a page, no second one
    assert CF._spent(first["id"]) <= OWN.stop_inr()
    second = run(asked)
    assert second["ok"] and len(steps(asked, OWN.WRITE_STEP)) == 1 and len(steps(asked, OWN.PICK_STEP)) == 1      # from the stock: nothing written or judged again


def test_2_the_tick_begins_it_and_carries_it_on_without_a_hand(tmp_path, monkeypatch, setting):
    desk = world(tmp_path, monkeypatch, setting); asked, jobs = [], []
    machines = BLD.dispatch
    def dispatch(workflow, inputs, ref="main"):
        if workflow != "special.yml": return machines(workflow, inputs, ref)
        jobs.append(inputs); return True
    monkeypatch.setattr(BLD, "dispatch", dispatch); monkeypatch.setattr(SF, "start", lambda now=None: False); monkeypatch.setattr(OWN, "now_utc", lambda: NOW)
    MG.tick()
    assert jobs.count({"kind": "ownshort"}) == 1      # at most one visit a tick
    first = run(asked)                                   # what that job does (cli special --kind ownshort)
    assert "waits" in first and OWN.start(NOW) is False      # not again at once
    later = NOW + __import__("datetime").timedelta(hours=SF.GAP_H + 1)
    assert OWN.start(later) is True and len(jobs) == 2      # it is carried on
    monkeypatch.setattr(OWN, "films_first", lambda now: "a long film waits to be made or paid")
    assert OWN.start(later + __import__("datetime").timedelta(hours=SF.GAP_H + 1)) is False


@pytest.mark.parametrize("bare, ends", [(1, False), (3, True)])
def test_3_after_the_third_visit_it_goes_on_or_ends(tmp_path, monkeypatch, setting, bare, ends):
    desk = world(tmp_path, monkeypatch, setting); desk.home = True; ideas(3); asked = []; broken = set()
    def draw(d, names):      # `bare` scenes come out as a camera over a still painting, however often they are drawn
        for name, report in _draw(desk, d, names):
            plan = json.load(open(os.path.join(d, name + ".json"), encoding="utf-8"))
            if plan["pic"] in broken or len(broken) < bare: broken.add(plan["pic"]); report["bare"] = True
            yield name, report
    real = OM.part
    monkeypatch.setattr(OM, "part", lambda film, k, draw=None, now=None, _d=draw: real(film, k, draw=_d))
    first = run(asked); ep = first["id"]; sheets, voices = len(desk.bought), paid(ep, "voice")
    assert "waits" in first
    new_machine(ep); assert "waits" in run(asked)
    new_machine(ep); third = run(asked)
    assert (len(desk.bought), paid(ep, "voice")) == (sheets, voices) and OWN.state()["now"] is None
    made = OWN.state()["made"][-1]
    if not ends: assert third["ok"] and os.path.isfile(third["path"]) and not made.get("failed"); return
    assert not third["ok"] and "would not move" in made["failed"]
    back = [x for _i, x in OWN.stock() if x.get("marks")]
    assert len(back) == 1 and back[0]["state"] == "left" and back[0]["kept"]["ep"] == ep      # back in the stock, marked once, with what was painted and spoken


def a_public_film(tmp_path):
    """A long film of ours on tab Specials with its script, voices and file kept."""
    wd = str(tmp_path / "longfilm"); os.makedirs(wd, exist_ok=True); say = ["The city stops when she whistles.", "Who taught her the second note?", "The bridge begins to shake and fall.", "Nobody can stop the water now."] * 3
    units, t = [], 0.0
    for n, line in enumerate(say):
        words = line.split(); units.append({"line": n, "who": "", "start": t, "end": t + .4 * len(words), "words": [{"w": w, "s": round(t + .4 * i, 2), "e": round(t + .4 * i + .3, 2)} for i, w in enumerate(words)]}); t += .4 * len(words) + .6
    for name, data in (("script.json", {"lines": [{"who": "narrator", "say": s} for s in say], "painted": {}}), ("voice.json", {"units": units, "seconds": t})):
        with open(os.path.join(wd, name), "w", encoding="utf-8") as f: json.dump(data, f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size=640x360:rate=30:duration={t:.2f}", "-f", "lavfi", "-i", f"sine=frequency=300:duration={t:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", os.path.join(wd, "film.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=500:duration={t:.2f}", os.path.join(wd, "voice.wav")], check=True)
    for what, names in (("script", ["script.json"]), ("voice", ["voice.json", "voice.wav"]), ("film", ["film.mp4"])): SF._store({"id": "SCF1"}, what, wd, names)
    return {"id": "SCF1", "kind": "setfilm", "format": "comic", "title": "What if a whistle could stop a city", "yt_id": "ytF", "status": "POSTED", "ts": core.iso(NOW)}


@pytest.mark.parametrize("film", [True, False])
def test_4_its_end_leads_to_our_newest_film_else_to_the_channel(tmp_path, monkeypatch, setting, film):
    desk = world(tmp_path, monkeypatch, setting); desk.home = True; asked = []
    for k, x in {"CHANNEL_NAME": "Our Channel", "SCENE_TEASER_ON": "TRUE", "RELATED_LINK_SURE": "TRUE"}.items(): setting(k, x)      # the pointer stands only where a hand set the Related video, as on a film's own Short
    row = a_public_film(tmp_path) if film else None
    monkeypatch.setattr(SC, "films", lambda now=None: [row] if row else [])
    out = run(asked)
    assert out["ok"], out
    text = open(os.path.join(os.path.dirname(out["path"]), "captions.ass"), encoding="utf-8").read(); longer = float(probe(out["path"], "format=duration")) - float(out["seconds"])
    assert abs(longer) < .3
    if film: assert "ONE TAP DOWN" in text and "Our Channel" not in text and ";tease=" in next(r["turns"] for r in core.store().rows("Specials") if r.get("id") == out["id"])
    else: assert "Our Channel" in text and "ONE TAP DOWN" not in text


def test_5_as_shipped_it_is_off_and_nothing_starts(tmp_path, monkeypatch, setting):
    assert core.DEFAULTS["OWN_SHORTS_ON"][0] == "FALSE" and core.DEFAULTS["OWN_SHORTS_INR_MONTH"][0] == "0"
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: pytest.fail("a job was started"))
    assert OWN.start(NOW) is False and OWN.run(NOW) == {"ok": False, "skipped": "off"}
    setting("OWN_SHORTS_ON", "TRUE")      # the switch alone, with no money line: still nothing
    assert OWN.start(NOW) is False and "OWN_SHORTS_INR_MONTH is 0" in OWN.may_begin(NOW)[1]


def test_6_the_call_for_six_counts_in_the_own_line_and_is_asked_once_a_day(tmp_path, monkeypatch, setting):
    desk = world(tmp_path, monkeypatch, setting); desk.home = True; ideas(6); asked = []
    def bad(role, prompt, step="", episode="", **k):
        asked.append(step); core.store().append("Cost_Log", [{"ts": core.iso(NOW), "episode_id": episode, "provider": "google", "item": step, "inr": 20.0, "usd": 0.2, "basis": "exact"}]); return {"stories": []}
    OWN.run(NOW, rehearse=True, ask=bad)
    assert asked == [OWN.WRITE_STEP] and OWN.state()["now"] is None and OWN.month_inr(NOW) >= 20.0      # booked on OSSTOCK..., counted in OWN_SHORTS_INR_MONTH
    again = OWN.run(NOW, rehearse=True, ask=bad)
    assert asked == [OWN.WRITE_STEP] and not again["ok"] and "asked today" in again["why"]
    OWN.run(NOW + __import__("datetime").timedelta(days=1), rehearse=True, ask=bad); assert len(asked) == 2
    setting("OWN_SHORTS_INR_MONTH", str(OWN.month_inr(NOW + __import__("datetime").timedelta(days=2)) + OWN.price_inr())); got = OWN.run(NOW + __import__("datetime").timedelta(days=2), rehearse=True, ask=bad)
    assert len(asked) == 2 and "do not fit" in got["why"]
