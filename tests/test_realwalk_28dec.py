"""THE REAL ROAD (28 Dec 2026): a usual painted long film goes through comicfilm.make with the film's own gates and price
functions; only the AI's answers, the seller and the rendering are faked. Every booked step is followed to its call:
red when a step is booked and never called, or left unpaid, in a usual film."""
import copy, datetime as dt, faulthandler, json, os, time
from pathlib import Path

import numpy as np
import pytest
import time_machine
import soundfile as sf

from whatifs import comiccheck as REAL_CC, core
from tests import test_paintfilm_28dec as PT
from tests.test_paintfilm_28dec import road, clean_paint      # noqa: F401 (fixtures)

LINE_S = 3.0


class Killed(BaseException):      # the job dies: nothing after the paid order runs
    pass


def _speak(st, ep, wd):
    beats = st["beats"]
    parts, units = [], []
    for k, b in enumerate(beats):
        say = b["lines"][0]["say"]
        t = np.arange(int(LINE_S * PT.RATE)) / PT.RATE
        voice = np.zeros(len(t), np.float32); on = int(2.4 * PT.RATE)
        voice[:on] = (0.3 * np.sin(2 * np.pi * (260 + 30 * (k % 3)) * t[:on])).astype(np.float32)
        parts.append(voice)
        units.append({"text": say, "start": k * LINE_S, "end": k * LINE_S + 2.4,
                      "words": [{"w": w, "s": round(k * LINE_S + j * 0.3, 3), "e": round(k * LINE_S + j * 0.3 + 0.25, 3)} for j, w in enumerate(say.split())]})
    os.makedirs(wd, exist_ok=True)
    wav = os.path.join(wd, "voice.wav")
    sf.write(wav, np.concatenate(parts), PT.RATE)
    return {"wav": wav, "seconds": len(beats) * LINE_S, "timeline": {"units": units}}


def _long_script(sec):
    base = PT.lines9()
    lines = [dict(base[i % 9], climax=False) for i in range(int(sec / LINE_S))]
    lines[len(lines) // 2]["climax"] = True
    return PT.script_of(lines)


def _retell_walk(p, kind, spent, setting, monkeypatch, wd):
    """The retell as the writing asks it, on the film's own room (comicfilm.retell_room), each call booked at its usual price."""
    from whatifs import comicfilm as CF, comicwrite as CW, retell as RT
    from tests import test_retell_29dec as RR
    setting("COMIC_DRAWER", "cutout")      # the retell tests' own people
    sp = RR.base_spine(); asked = RT.asked_of(RR.truth(sp)); base = [CW.read_line(dict(l)) for l in RR.good()]
    lost = kind == "lost"; first = RR.riddle(sp) if lost else RR.answer(sp)
    say = RR.ask({"retell_a": first, "retell_b": first, "retell_judge": lambda: RR.marks(set(asked) - ({"rule", "wait"} if lost else set()), 2, asked),
                  "retell_mend": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]}, "retell_c": RR.riddle(sp),
                  "retell_judge2": lambda: RR.marks2(set(asked) - {"rule", "wait"}, asked), "retell_mend2": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]}})

    def ask(role, prompt, **k):
        spent[0] += CW.inr(CW.usual(k["step"])); return say(role, prompt, **k)
    monkeypatch.setattr(RT, "ROOM", CF.retell_room(p))
    RT.make(RR.good(), sp, CW.Purse(p["id"], spent=lambda ep: spent[0], keep=0.0, stop=CF.stop(p)), ask, CW.Book(p["id"] + "R", str(Path(wd).parent / "retell")), title="The singing kettle")
    monkeypatch.setattr(RT, "ROOM", None)
    setting("COMIC_DRAWER", "stage")
    return [x for x, _p, _r in say.log]


def _film_walk(road, setting, monkeypatch, sec, first=False, at_most=False, dear=0, mended=False, held=False, retell="", kill="", paid=None, die_at=0, each_wait=None, fine=None, watcher=True):      # watcher=False: the stand-in check has no stranger
    from whatifs import besidehit as BH, comicfilm as CF, comicwrite as CW, models as M, paintfilm as PF, storyvoice as SV, viewer as VW
    monkeypatch.setattr(core, "WORK", os.path.join(road.wd, "work"))      # a walk of its own: the answers an earlier walk's film of the same name was given lie in its book and were not asked again
    stop = 500 if mended else 450      # 1 Jan 2027: Rs 450 was the stop of this resting road; the cell stands at Rs 1,500 and what ships stops at Rs 1,050 (comicfilm.cap_inr). A mended film with the reader of its changed scenes and the look beside a hit needs Rs 17 more
    orders, dead, gone = [], [], []      # gone = the job died before an order left (M4); dead = right after a loud order (M1)
    # the loud thumbnails' paid orders as they leave; kill = the job dies once, right after that one

    def paid_order(name):
        orders.append(name)
        if name == kill and not dead: dead.append(1); raise Killed()
    for k, v in [("STORY_HALF_PRICE_ON", "TRUE"), ("BATCH_ON", "TRUE"), ("PRICE_BATCH_DISCOUNT", "0.5"), ("PICTURE_HALF_PRICE_ON", "TRUE"),
                 ("MASTERS_ON", "TRUE"), ("FITS_ON", "TRUE"), ("BESIDE_HIT_ON", "TRUE"), ("REPEAT_JUDGES_ON", "TRUE"), ("VIEWER_ON", "TRUE"), ("VIEWER_MENDS_MOST", "2"),
                 ("LOUD_COVER_ON", "TRUE"), ("COVER_PAINTED_ON", "TRUE"), ("NO_DEAD_SECOND_ON", "TRUE"), ("PLACE_SKINS_ON", "FALSE"),
                 ("COMIC_FILM_MAX_INR", str(stop)), ("PAINT_SHEETS_MAX", "14"), ("COMIC_PICTURES_MOST", "14"), ("CAUSE_SEEN_ON", "TRUE")]:
        setting(k, v)
    setting("USD_INR", core.DEFAULTS["USD_INR"][0])
    from whatifs import googleprices as GP
    dearer = core.now_utc().date() >= GP.STEP      # Google's prices step up on 1 January 2027: from then on a usual film is a tight one
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0))
    Path("out").mkdir(exist_ok=True)
    faulthandler.dump_traceback_later(90, exit=True, file=open(f"out/hang{int(sec)}.txt", "w"))      # a walk that hangs says where
    monkeypatch.setattr(time, "sleep", lambda s: None)
    events, warns, spent = [], [], [0.0]
    visit, gate = [0], []      # gate = what the check's own look was booked at

    def called(name, bought=True):
        events.append((visit[0], "call", name))
        if paid is None or not bought or name.startswith("render"): return
        here = (name, paid.count(name) + 1)
        if die_at and die_at in (here, len(paid) + 1) and not gone:      # the job is killed: every order before this one is paid, this one never leaves
            gone.append(name)
            if name == "check" and gate: spent[0] -= gate.pop()      # a look that never left is on no bill: the real books count what was answered and the orders that are out (comicfilm._had)
            raise PT.Killed()
        paid.append(name)
    monkeypatch.setattr(CF, "log", lambda msg, level="INFO", *a, **k: warns.append(f"{level} {msg}"))
    from whatifs import paintplan as PPL
    monkeypatch.setattr(PPL, "log", lambda msg, level="INFO", *a, **k: warns.append(f"{level} {msg}"), raising=False)
    monkeypatch.setattr(PF, "log", lambda msg, level="INFO", *a, **k: warns.append(f"{level} {msg}"), raising=False)
    from whatifs import loudcover as LCL
    monkeypatch.setattr(LCL, "log", lambda msg, level="INFO", *a, **k: warns.append(f"{level} {msg}"), raising=False)
    monkeypatch.setattr(CF, "_had", lambda fid: spent[0])
    pays = CF._pays
    group = []      # fine: the loud thumbnails gated together and not yet bought, each at its booked price

    def booked(p, what, need, after):
        pays(p, what, need, after)
        n = float(need(p) if callable(need) else need)
        likely = n      # what the call is likely to cost; the at-most walk books its most
        if not at_most:
            if what == "a look of its check" and n > 10.0: likely = min(n, CF.look_inr(sec))      # never over the call's most: from 2027 a mended film's stills look alone costs over 10
            elif what == "the door's look": likely = CF.door_inr(sec)
            elif what == "the viewer's looks": likely = CF.VIEWER_USUAL_INR
        if fine is not None and what.endswith(" loud covers"):      # one gate for all of them: each is counted when it is bought (buy below), as the program books it
            k = int(what.split()[0]); group.extend([likely / k] * k); likely = 0.0
        if what == "a look of its check": gate[:] = [likely]
        spent[0] += 0.0 if what.startswith("the voices") else likely      # a voice piece is booked at its call
        events.append((visit[0], "book", f"{what} Rs {n:.2f} (spent {spent[0]:.2f})"))
    monkeypatch.setattr(CF, "_pays", booked)
    left = CF._left_out

    def fell(p_, name, *a, **k):
        from whatifs import paintfilm as PF2
        events.append((visit[0], "note", f"FELL {name} spent={spent[0]:.1f} later={CF.drawn_later_inr(p_, sec):.1f} sheets={PF2._sheet_purse(p_).all_usual:.1f}"))
        return left(p_, name, *a, **k)
    monkeypatch.setattr(CF, "_left_out", fell)
    from whatifs import comicwrite as CW2
    Held_ = CW2.Held

    class Told(Held_):      # every money refusal in full, for the table
        def __init__(self, *a):
            super().__init__(*a); warns.append(f"WARN HELD {a[0] if a else ''}"[:200])
    monkeypatch.setattr(CW2, "Held", Told)
    def speak(st, ep, wd):
        called("voice"); spent[0] += CF.voice_inr(len(st["beats"]) * LINE_S)
        return _speak(st, ep, wd)
    monkeypatch.setattr(SV, "speak", speak)
    paint = road.ask

    n_lines = len(_long_script(sec)["lines"])

    def master(step):      # the masters' answers as the masters read them
        if step == "master_acting":
            return {"lines": [{"line": i + 1, "feel": "Rage", "whose": "Ana", "eyes": "at the gate", "mouth": "thin", "body": "still"} for i in range(n_lines)]}
        if step == "master_light":
            return {"scenes": [{"scene": 1, "main": "warm from the gate", "against": "blue", "sky": "dark", "changes_at_line": 2, "changes_to": "flash"}]}
        if step == "master_sound":
            return {"shots": [{"n": n + 1, "hits": []} for n in range(n_lines)]}
        return {}

    part_no = [0]      # dear = the one shots part (1 = the first, -1 = the last) that costs its real most

    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        called(step or role)
        if "MEND THESE SHOTS" in prompt:
            f = prompt.split("MEND THESE SHOTS", 1)[1].split("\n", 1)[1].strip().splitlines()
            events.append((visit[0], "note", f"faults {len(f)}: " + " | ".join(x[:90] for x in f[:6])))
        if step.startswith("paint_"):
            top = at_most
            if step == "paint_shots" and dear and "MEND THESE SHOTS" not in prompt:
                part_no[0] += 1
                top = part_no[0] == (dear if dear > 0 else PF.shot_parts(n_lines))
            spent[0] += PF._ask_most(step) if top else PF.ask_usual(step)      # each ask at its measured size, or at its most
            if step == "paint_sheets":
                other_sheets()
                L = CW.LATER
                events.append((visit[0], "note", f"sheets asked direct: LATER={None if L is None else (L['paper'], L['urgent'])} wait={CF._masters_wait(p)}"))
            got = paint(role, prompt, system=system, max_tokens=max_tokens, episode=episode, step=step)
            if step == "paint_shots" and got.get("shots"):      # the fake writer's last shot ends where the next line begins, as the clock has it
                rows = json.JSONDecoder().raw_decode(prompt.split("\n", 1)[1])[0]
                before = "\nTHE LAST TWO SHOTS BEFORE\n"      # a later part goes on in number and in time
                n0 = json.JSONDecoder().raw_decode(prompt, prompt.index(before) + len(before))[0][-1]["n"] + 1 if before in prompt else 1
                head_ = got["shots"][0]
                head_["t0"] = rows[0]["t0"]; head_["secs"] = round(head_["t1"] - head_["t0"], 3)
                for k, x in enumerate(got["shots"]): x["n"] = n0 + k
                last = got["shots"][-1]
                nxt = 2 * rows[-1]["t0"] - rows[-2]["t0"]      # the next line's start; the film's last part ends with its last line
                last["t1"] = round(rows[-1]["t1"] if nxt >= n_lines * LINE_S - 0.5 else nxt, 3); last["secs"] = round(last["t1"] - last["t0"], 3)
            return got
        if step.startswith("master_"): spent[0] += CW.inr(CW.STEP_INR[step]); events.append((visit[0], "cost", f"{step} {CW.inr(CW.STEP_INR[step]):.2f}"))
        return master(step)
    monkeypatch.setattr(CW, "_door", ask)
    out = {}

    def ask_batch(role, system, prompt, later=False, slot="", gate=None, full=None, urgent=False, group=None, fake_key="", max_tokens=0, **k):
        step = str(fake_key)[len("comic_"):]
        if urgent: return full()
        if slot not in out:
            if gate: gate()
            out[slot] = step
            called("order " + step)
            if group is not None:
                group.append({"slot": slot})
            raise M.BatchLater("the order is out")
        called(step, bought=False)      # an order that is read: it was paid when it left
        if step.startswith("master_"): spent[0] += CW.inr(CW.STEP_INR[step]) * 0.5; events.append((visit[0], "cost", f"{step} {CW.inr(CW.STEP_INR[step]) * 0.5:.2f}"))
        if step.startswith("paint_"):
            spent[0] += CW.inr(18) * 0.5; events.append((visit[0], "cost", f"{step} {CW.inr(18) * 0.5:.2f}"))
            if step == "paint_sheets": other_sheets()
            return paint(role, prompt, system=system, step=step)
        return master(step)
    monkeypatch.setattr(M, "ask_batch", ask_batch)
    monkeypatch.setattr(M, "later_send", lambda group: "B1")
    monkeypatch.setattr(M, "later_known", lambda slot: False)

    def vision(system, prompt, images, episode=None, **k):
        from whatifs import direction as DIR      # V1 (29 Dec 2026): the direction stands at the head of these questions
        if system == DIR.head(VW.SYSTEM): called("viewer tired"); return {"swipe": [], "strongest": [200.0]}
        if system == VW.STRIP_SYSTEM:
            called("viewer strips")
            given = [int(x) for x in prompt.rsplit("numbered by their row: ", 1)[1].rstrip(".").split(", ")]      # a usual film: every row tells something
            return {"strips": [{"row": r, "want": "the gate open", "does": "pushes the gate", "changes": "it opens"} for r in given], "nothing": []}
        from whatifs import loudcover as LC
        if system == DIR.head(LC.LOOK_SYSTEM):
            called("loud cover look")
            return {"covers": [{"n": i + 1, "hero": "yes", "fingers": "yes", "words": "", "only_words": "yes", "mark": "no", "realistic": "no", "seen": "a gate flying", "tells": "yes", "scary": "no", "ugly": "no"} for i in range(5)]}
        called("sheet points look"); return PT.fake_vision(system, prompt, images)
    monkeypatch.setattr(M, "ask_vision", vision)

    def gemini(role, system, prompt, *a, **k):
        from whatifs import direction as DIR
        called("beside-hit" if BH.SYSTEM in system else f"gemini {role}")
        return "{}"
    monkeypatch.setattr(M, "_gemini", gemini)
    def plain_ask(role, prompt, *a, **k):
        called(f"ask {k.get('fake_key') or k.get('step') or role}")
        if k.get("fake_key") != "loud_cover": return {}
        paid_order("ideas")
        return {"ideas": [{"moment": f"the gate flies open {i}", "hero_does": "Ana throws the gate open", "hero_face": "Ana shouting", "thing_giant": "the gate",
                           "other": "", "sky_and_colours": "orange and blue", "word": "", "in_the_air": ["leaf", "nail", "hat", "key"], "from_line": i * 3} for i in range(5)]}
    monkeypatch.setattr(M, "ask", plain_ask)
    from whatifs import publicdoor as DOOR
    door = []
    monkeypatch.setattr(DOOR, "verdict", lambda fid: ("pass", {}) if door else ("void", ""))
    monkeypatch.setattr(DOOR, "sweep", lambda *a, **k: called("door") or door.append(1))
    seller = road.seller
    from whatifs import sellers as SL

    def buy(kind, text, ep, path, **k):
        called("picture " + os.path.basename(path).split(".")[0].rstrip("0123456789_"))
        loud = os.path.basename(path).startswith("loud")
        if fine is not None and kind == PB.FINE_KIND:      # the finer painter's bill comes in place of the plain picture: a sheet's gate has booked that one, a loud thumbnail's is still in its group
            fine.append(os.path.basename(path)); spent[0] += PB.fine_inr() - (0.0 if loud else 0.5 * PB.sheet_inr())
            if loud and group: group.pop()
        elif loud and group: spent[0] += group.pop()
        got = seller(kind, text, ep, path, **k)
        if os.path.basename(path).startswith("loud"): paid_order(os.path.basename(path))
        return got
    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(PF, "film", lambda p, script, v, wd, *a, **k: called("render"))

    def scenes(p, script, v, wd):      # the painter's own asks and sheets run for real; only the drawing is left out
        PF.prepare(p, script, v, wd)
        called(f"render, sheets ordered={any(e[2] == 'order paint_sheets' for e in events)} wait={CF._masters_wait(p)}")
        open(os.path.join(wd, "silent.mp4"), "ab").close()
        return os.path.join(wd, "silent.mp4")
    monkeypatch.setattr(CF, "scenes", scenes)
    monkeypatch.setattr(CF, "_move_mend", lambda *a, **k: None)
    import subprocess
    plain = str(Path(road.wd).parent / "plain.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=1", "-t", "700", "-c:v", "libx264", "-pix_fmt", "yuv420p", plain], check=True)
    monkeypatch.setattr(CF, "sound", lambda p, script, v, wd, under=0.0: __import__("shutil").copy(plain, os.path.join(wd, "film.mp4")) and {"path": os.path.join(wd, "film.mp4"), "missed": [], "sounds": []})
    monkeypatch.setattr(VW, "frames_of", lambda path: [np.full((135, 240, 3), 100 + (i * 37) % 80, np.uint8) for i in range(int(sec * VW.SAMPLE_FPS))])
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "hit12345678", "title": "A Long Hit", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400})
    monkeypatch.setattr(BH, "_clip", lambda film, parts, out: str(film))

    real_later = CF.drawn_later_inr

    def later(p_, sec_):      # what the gates keep for the steps after the shots, for the table
        got = real_later(p_, sec_)
        events.append((visit[0], "note", f"later={got:.1f} check={CF.look_inr(sec_):.1f} covers_door={CF.rest_inr(p_, 'check'):.1f} beside={BH.inr():.1f} spent={spent[0]:.1f} part_most={PF._ask_most('paint_shots'):.1f} parts={PF.shot_parts(int(sec_ / LINE_S))} lines={int(sec_ / LINE_S)}"))
        from whatifs import outbook as OB
        events.append((visit[0], "note", "OPEN " + " ".join(f"{r.get('item')}:{OB._inr(r):.1f}" for r in OB._open() if str(r.get("episode_id") or "").split("|")[0] == p["id"]) + f" booked={CF._spent(p['id']):.1f}"))
        return got
    monkeypatch.setattr(CF, "drawn_later_inr", later)
    from whatifs import paintbuy as PB
    pictures = PF.paint_asks_inr

    def other_sheets():      # the fake paper asks 4 sheets; a usual film buys PAINT_SHEETS_MAX: the others booked here at their half price
        spent[0] += 10 * PB.sheet_inr() * 0.5
    monkeypatch.setattr(PF, "film", lambda p, script, v, wd, *a, **k: called("render"))
    from whatifs import costguard as CG
    from whatifs import loudcover as LC, release as REL
    monkeypatch.setattr(LC, "measure", lambda path, **k: ([], {}))      # the fake seller's flat pictures are taken as good: a usual film's covers pass
    from whatifs import comiccheck as cc
    checks = []

    def verdict(rec, path=None):      # mended: our check says no once, naming a row; after the mend it sees the stills only and passes
        called("check"); checks.append(bool(rec.get("mended")))
        got = {"why": "", "faults": [], "mend": [], "not_checked": [], "digest": REL.sha(path) if path else ""}
        if mended and len(checks) == 1: return "fail", dict(got, why="a row is black", faults=["a row is black"], mend=[{"scene": 0, "why": "black"}])
        if rec.get("mended"): got["watched"] = False
        return "pass", got
    monkeypatch.setattr(cc, "verdict", verdict)
    # 1 Jan 2027 (4a44e2f0): the beside-hit look is asked in the stranger's one mend round (eyemend._beside), so the stand-in check has a stranger who stays and finds nothing wrong
    monkeypatch.setattr(cc, "viewer_inr", REAL_CC.viewer_inr, raising=False); monkeypatch.setattr(cc, "VOICE_NOTED", (), raising=False)
    if watcher and cc is not REAL_CC: monkeypatch.setattr(cc, "stranger", lambda *a, **k: {"viral": True, "moments": [], "leave": [], "gone": None}, raising=False)
    from whatifs import storyrun as STR      # this is the road before the flowing scenes (PAINT_FLOW_ON FALSE, it does not ship), reckoned at the look's size of its day: measured at 3,540 tokens out on 1 Jan 2027 (92be4deb) its 14 sheets no longer fit under Rs 450. What ships is walked in tests/test_walk_30dec.py
    monkeypatch.setattr(STR, "LOOK_TOK", (6000, 300)); monkeypatch.setattr(STR, "PAGE_TOK", {k: (6000, 300) for k in STR.PAGE_TOK})      # a page's look too, counted at its real length since 2 Jan 2027
    lines = CG.paid_steps("long", seconds=sec, two_plots=True, ahead=True, half=True)
    writing = sum(x["inr"] for x in lines if x["key"].startswith("writing_") and x["key"] != "writing_moments" and x["key"][8:] not in CW.MASTER_STEPS)
    spent[0] = 0.0 if first else writing      # a paper of the stock is written under its own credit id: none of it is in the film's rupees

    fid = f"SCREAL{int(sec)}" + ("F" if first else "") + ("M" if at_most else "") + {0: "", 1: "A", -1: "Z"}[dear] + ("R" if mended else "") + ("Y" if dearer else "") + retell[:1].upper() + ("K" + kill.split(".")[0] if kill else "")      # a film of its own: no answer of another case is picked up
    p = PT.seed(fid, road.wd, _long_script(sec))
    p.update(seconds=sec, ahead=True, slot_at=core.iso(core.now_utc() + dt.timedelta(days=3)))
    if first:      # an empty channel just after Resume: no slot yet, the paper written on the credit (so not "ahead")
        p.pop("slot_at"); p.update(ahead=False, step="ready")
        assert CF.half_picture_on(p)
    CF._keep(p, PT.NOW)
    if retell:
        asked_steps = _retell_walk(p, retell, spent, setting, monkeypatch, road.wd)
        assert asked_steps[:3] == ["retell_a", "retell_b", "retell_judge"] and (("retell_mend" in asked_steps) == (retell == "lost")), asked_steps
        if "retell_mend" in asked_steps: p["second_telling"] = True; CF._keep(p, PT.NOW)      # as the writing marks it (comicfilm.make: the mend's answer is in its book)
    from whatifs import setfilm as SF
    wd = road.wd
    if paid is not None: SF._store(p, "script", wd, ["script.json"])      # as the writing keeps it: a job that restarts finds it
    ended = None
    for _ in range(14):
        visit[0] += 1
        try:
            row = CF.make(p, wd, PT.NOW, have=None if gone else {"script": {}})
            ended = "film " + ("done" if row else "none"); break
        except Killed:      # the next job reads the paper as it was last kept
            p = next(d for _r, d in CF.papers() if d["id"] == fid)
        except PT.Killed:      # the next job: the paper as the Sheet holds it, an empty machine
            p = next(d for r, d in CF.papers() if d.get("id") == fid)
            wd = f"{road.wd}_after_kill"; os.makedirs(wd, exist_ok=True)
        except M.BatchLater as x:
            events.append((visit[0], "wait", "order out"))
        except CF.Waits as x:
            events.append((visit[0], "wait", str(x)[:80]))
            if each_wait: each_wait()
        except Exception as x:
            ended = f"{type(x).__name__}: {str(x)[:300]}"; break
    proof = Path("out/walk.txt"); proof.parent.mkdir(exist_ok=True)
    seen, lines = {}, []
    for e in events:
        key = (e[0], e[1], e[2].split(" Rs ")[0])
        if e[1] == "call" and lines and lines[-1][0] == key: lines[-1][2] += 1; continue
        lines.append([key, e, 1])
    with proof.open("a", encoding="utf-8") as f:
        f.write(f"== film {sec:.0f}s: {ended}; spent {spent[0]:.2f}; writing {writing:.2f}; left_out {p.get('left_out')}\n")
        for _k, e, n in lines: f.write(f"  v{e[0]} {e[1]} {e[2]}{' x%d' % n if n > 1 else ''}\n")
        for w in warns:
            if w.startswith("WARN"): f.write(f"  {w[:200]}\n")
    faulthandler.cancel_dump_traceback_later()
    if paid is not None: return ended
    if held:      # TODAY'S TRUTH of a film the month paid to write whose one part cost its most: with the two loud thumbnails held, its later shots have no money, and it is held before the drawing
        assert ended.startswith("GiveWay: its missing shots could not be asked in 3 days: money:") and checks == [], (ended, checks)      # RULES 12: it gives way, its idea goes back
        assert any("painted shots part" in w and "not asked: money:" in w for w in warns), warns      # the one count: M4 asks the missing shots part by part, the money refuses each and says so
        assert spent[0] <= stop, spent[0]
        assert not any(e[2].startswith("render") for e in events if e[1] == "call")      # nothing is drawn for a film that is held
        sent = []
        from whatifs import notify as NT
        monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append(text))
        CF._none(p, ended.split(": ", 1)[1][:194], core.now_utc())
        assert len(sent) == 1 and "was given up: its missing shots could not be asked in 3 days: money:" in sent[0] and "Nothing more is spent on it" in sent[0], sent
        return
    if at_most and not (ended or "").startswith("film done"):      # every ask at its most at once: it may be held, under the stop
        assert spent[0] <= stop, spent[0]
        return
    assert ended and ended.startswith("film done"), (ended, spent[0], [e[2] for e in events if e[1] == "wait"][-2:])
    calls = {e[2] for e in events if e[1] == "call"}
    left = set(p.get("left_out") or [])
    may = ({"third loud cover", "light master", "acting master"} if at_most else {"third loud cover"} if dear or mended else set())      # 29 Dec 2026: a mended film that also bought the cause re-ask may lose the third loud cover (paintfilm._never_falls names it as what a dear painter ask may eat), never the two below
    if dearer or retell: may = may | {"third loud cover", "acting master", "light master", "cause law's extra sheet"}      # 29 Dec 2026, what yields first in a tight film
    if sec > 510: may = may | {"light master"}      # 1 Jan 2027: a longer film under this old stop of Rs 450, with the reader of the changed scenes counted (supervisor.READ_INR)
    may = may | {"two more titles"}      # K40 (31 Dec 2026): two more titles for YouTube's own test are an addition on top: short of money they yield, the film keeps its one title
    assert left <= may, left
    assert spent[0] <= stop, spent[0]
    assert len(orders) == len(set(orders)), orders      # no order of a loud thumbnail leaves twice
    if kill:
        assert dead and p.get("covers_done"), (orders, p.get("loud_paid"))
        if kill == "ideas": assert orders == ["ideas"], orders      # paid and not kept: not asked again, the painted way goes
        else: assert {"loud1.jpg", "loud2.jpg"} <= set(orders), orders
        return
    if mended: assert checks == [False, True], checks
    assert len([x for x in p.get("loud_paid") or [] if not x.endswith("b")]) >= (1 if at_most else 2) and door, (p.get("loud_paid"), door)
    for name in ("door", "loud cover look", "voice", "master_acting", "master_light", "paint_sheets", "picture paint", "paint_shots", "master_sound", "viewer tired", "viewer strips", "beside-hit"):
        if name.replace("master_", "") + " master" in left: continue
        if name == "beside-hit" and (not watcher or stop == 450 and (sec > 510 or retell or fine is not None)): continue      # an addition of the stranger's round (eyemend._beside): under this old stop it yields to the film itself; a usual film has it
        assert any(c == name or c.startswith(name) for c in calls), (name, sorted(calls))
    assert not [w for w in warns if "not paid for" in w or ("is left out" in w and not any(f"the {x} is left out" in w for x in left))], warns


@pytest.mark.parametrize("sec", [500.0, 525.0])
def test_a_usual_film_calls_every_step_it_books(road, setting, monkeypatch, sec):
    _film_walk(road, setting, monkeypatch, sec)


def _fine_on(monkeypatch, setting, left=20.0):
    from whatifs import governor as G, sellers as SL
    setting("PAINT_FINE_ON", "TRUE"); monkeypatch.setenv("FAL_KEY", "k"); monkeypatch.setattr(G, "_balance", lambda pr: left)
    monkeypatch.setattr(SL, "door", lambda kind: (True, ""))


BOTH_DAYS = ["2026-12-31T06:00:00Z", "2027-01-04T06:00:00Z"]      # Google's prices step on 1 January 2027 (googleprices.STEP): each walk below is proven on both sides of it


@pytest.mark.parametrize("day", BOTH_DAYS)
@pytest.mark.parametrize("sec, how", [(500.0, {}), (525.0, {}), (525.0, {"first": True}), (525.0, {"mended": True})])
def test_the_finer_painter_paints_out_of_the_leftover_and_the_film_is_finished_under_the_stop(road, setting, monkeypatch, sec, how, day):
    """One finer painting is counted at USD 0.10 (K30 N1, a ruled price): Rs 11.70. The walk booked the loud thumbnails at their one common gate, so at the finer painter's own gate they stood twice,
    as spent and as still to come; the program books a picture only when it is bought. Counted so, the 525 s first film has Rs 48 left before its thumbnails and one of them is painted finer."""
    _fine_on(monkeypatch, setting); got = []
    with time_machine.travel(day, tick=True): _film_walk(road, setting, monkeypatch, sec, fine=got, **how)
    room = bool(how.get("first"))      # a film the month paid to write has no leftover at all under this old stop (since 1 Jan 2027 on no day: the reader of its changed scenes is paid too): only the first after Resume, its paper written on the credit, keeps one
    assert how.get("mended") or any(x.startswith("loud") for x in got) == room, got      # a film that needed its mend has no leftover: Google paints it


def test_the_first_film_after_resume_is_finished_under_the_stop(road, setting, monkeypatch):
    _film_walk(road, setting, monkeypatch, 525.0, first=True)


@pytest.mark.parametrize("sec", [500.0, 525.0])
def test_with_every_painter_ask_at_its_most_only_additions_fall(road, setting, monkeypatch, sec):
    _film_walk(road, setting, monkeypatch, sec, at_most=True)


@pytest.mark.parametrize("dear", [1, -1])
def test_one_shots_part_at_its_most_still_finishes_the_film(road, setting, monkeypatch, dear):
    # a paper of the stock, written on the credit (every paper to the 10th of January)
    _film_walk(road, setting, monkeypatch, 525.0, first=True, dear=dear)


def test_a_month_paid_film_with_a_dear_part_is_held_cleanly_before_the_drawing(road, setting, monkeypatch):
    # RULES 12 (M15b): a film of safe shots waits for the next working day and then gives way: the walk's clock moves a day at each wait
    with time_machine.travel(core.now_utc(), tick=True) as t:
        _film_walk(road, setting, monkeypatch, 525.0, dear=1, held=True, each_wait=lambda: t.shift(dt.timedelta(days=1)))


@pytest.mark.parametrize("sec", [500.0, 525.0])
def test_a_film_that_fails_its_check_once_is_mended_and_finished(road, setting, monkeypatch, sec):
    _film_walk(road, setting, monkeypatch, sec, mended=True)


# ------------------------------------------------------------------ 29 Dec 2026: two loud thumbnails are never optional
# Google's prices step up on 1 January 2027 (googleprices.STEP): every film from then on is walked at those prices.
@pytest.fixture
def in_2027():
    import time_machine
    with time_machine.travel(dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc), tick=True):
        yield


@pytest.mark.parametrize("sec", [500.0, 525.0])
def test_in_2027_a_usual_film_keeps_two_loud_thumbnails(in_2027, road, setting, monkeypatch, sec):
    _film_walk(road, setting, monkeypatch, sec)


@pytest.mark.parametrize("sec", [500.0, 525.0])
def test_in_2027_a_mended_film_keeps_two_loud_thumbnails(in_2027, road, setting, monkeypatch, sec):
    _film_walk(road, setting, monkeypatch, sec, mended=True)


@pytest.mark.parametrize("day", BOTH_DAYS)
@pytest.mark.parametrize("kind", ["clear", "lost"])
def test_with_the_retell_two_loud_thumbnails_are_bought(road, setting, monkeypatch, kind, day):
    with time_machine.travel(day, tick=True): _film_walk(road, setting, monkeypatch, 525.0, retell=kind)      # it asserts the film is done, under Rs 450


@pytest.mark.parametrize("day", BOTH_DAYS)
def test_a_film_whose_story_was_told_twice_is_finished_and_only_the_extras_give_way(road, setting, monkeypatch, day):
    """The desk's ruling (31 Dec 2026): finished, not thrown away after Rs 340. First the finer painter gives way, then the bought great scenes, then the second thumbnail's extra tries; the painted shots never."""
    from whatifs import comicfilm as CF, paintbuy as PB
    _fine_on(monkeypatch, setting); got, films, real = [], [], PB.fine

    def fine(p, slot, part, text, path, refs=(), cover=False):
        films.append(p); return real(p, slot, part, text, path, refs, cover)
    monkeypatch.setattr(PB, "fine", fine)
    ended = []
    with time_machine.travel(day, tick=True): ended = _film_walk(road, setting, monkeypatch, 525.0, retell="lost", fine=got, paid=ended)
    assert str(ended).startswith("film done"), ended
    assert got == [] and films and CF.second_telling(films[-1]) and not PB.fine_room(films[-1], "a new slot", True), (got, len(films))      # 1: no finer painting at all
    assert not films[-1].get("loud_paid") or not [x for x in films[-1]["loud_paid"] if x == "loudcover2b"], films[-1].get("loud_paid")      # 3: no second try for the second thumbnail



@pytest.mark.parametrize("kill", ["ideas", "loud1.jpg", "loud2.jpg", "loud3.jpg"])
def test_a_job_killed_after_a_loud_order_pays_it_once_and_finishes_the_film(road, setting, monkeypatch, kill):
    _film_walk(road, setting, monkeypatch, 500.0, kill=kill)
