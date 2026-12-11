"""JOB 11, THE TOOLS SOAK - a whole month (January 2027) in fake mode with the three new tools ON (the ElevenLabs voice and a Short's
bought sound, the clips' own sound, the build money): 4 long videos (the Saturdays) and 12 Shorts, one fault put in at a time. For each
fault the walk PROVES: every video voiced in full and on time (the extra wait a fault adds is counted in the seconds the real call would
wait: eleven._call's fal_run timeout, CLIP_SOUND_WAIT_S); the stand-by whole (one engine a narration; a bed all bought or all code-made;
a clip with its own sound or the code's); nothing paid twice (the stand-in's calls counted against the Cost_Log rows); the month's total
inside its cap; and what the owner is told. Fake mode only: FAL_KEY is a dummy, the clip-sound call runs on its real (non-fake) road
with fal answered by a stand-in, nothing is bought, no network. Run against a local merge of week-10dec-tools-v / -s / -i (see
DUET/REPORT_JOB_11.md); on a head without the three tools the import of whatifs.eleven fails."""
import collections, datetime as dt, json, math, os, re, shutil, subprocess, types
import pytest
from whatifs import core
from whatifs.core import DEFAULTS, iso, set_setting

UTC = dt.timezone.utc
DUMMY = "dummy-fal-key-for-tests"
MONTH = (2027, 1)
LONG_DAYS = (2, 9, 16, 23)                                    # the four Saturdays of January 2027 (the long video's slot)
SHORT_DAYS = (1, 3, 5, 8, 10, 12, 15, 17, 19, 22, 24, 26)     # twelve Shorts (the live Sheet's SHORTS_PER_MONTH)
BUILD_DAYS = (4, 18)                                          # two builds of the month (a change of his, a repair)
EL_WAIT_S = 600                                               # whatifs/eleven.py _call: fal_run(mid, args, timeout=600) - one ElevenLabs request's longest wait
CLIP_WORKERS = 4                                              # whatifs/clipsound.py sounds(): up to four requests at once
LIVE_MONEY = ("CLIP_VALUE_ON", "SPLIT_ON", "FAL_HERO_MODEL", "PRICE_KLING_USD", "MOTION_LADDER_ON", "FAL_LIVING_MODEL", "PRICE_LIVING_USD")
TOOL_ITEMS = ("eleven_tts", "eleven_sound", "clip_sound", "gemini_tts")


def at(*a): return dt.datetime(*a, tzinfo=UTC)


@pytest.fixture
def clock():
    """The pipeline's one clock moved (the way tests/test_duet_year_clock.py does it on branch duet/year): every `from whatifs.core import
    now_utc` holds the SAME function object, so its code reads core._duet_clock while the test runs."""
    t = [at(*MONTH, 1, 9, 7)]
    was = core.now_utc.__code__
    core._duet_clock = lambda: t[0]
    core.now_utc.__code__ = (lambda: _duet_clock()).__code__      # noqa: F821 - resolved in core's globals, where the fixture put it
    yield t
    core.now_utc.__code__ = was
    del core._duet_clock


def _fresh_job():
    """A new GitHub job: no spend base read yet, nothing of the last job's session, the settings read again."""
    core.flush_costs(); core._base["v"] = None; core._session.clear(); core._settings_cache = None
    try:
        from whatifs.org import finance as FIN; FIN.forget()
    except Exception: pass


LONG1 = ("[DIRECTOR] Imagine the Moon is gone tonight. The tides fall quiet along every coast, and the sea simply waits.\n"
         "[SKEPTIC] Wait. Would anyone even notice by morning?\n"
         "[DIRECTOR] Fishermen would notice first. The water in the harbour would not rise at dawn. The boats would sit in the same mud, hour after "
         "hour, and the old men would stare at the posts and say nothing. Then the birds that feed on the tide line would circle and land again.\n\n"
         "[DIRECTOR] By the second night the sky is darker than any of us has ever seen it. The Milky Way pours across it like spilled milk, and "
         "people go outside just to look up. Some of them are frightened. Some of them are amazed. Most of them are both at once.\n"
         "[SKEPTIC] That sounds beautiful. What is the catch?\n"
         "[DIRECTOR] The catch is the spin. Without the Moon the Earth begins to wobble on its axis, slowly, over thousands of years.\n\n")
PARTS = ("Moon", "Sun", "ocean", "ice", "forest")


def long_script(n):
    """A long video's dialogue: five parts of the scene above, each about its own subject (about 6,500 characters, 30 speaker runs)."""
    return "".join(LONG1.replace("Moon", PARTS[(n + k) % len(PARTS)]).replace("tonight", f"on night {k + 1}") for k in range(5))


def long_blends():
    from whatifs import voice as VO
    d = VO.Blend("director", {"am_puck": 1.0}, gvoice="Charon", gstyle="warm host")
    s = VO.Blend("skeptic", {"am_puck": 1.0}, gvoice="Kore", gstyle="dry skeptic")
    return d, {"DIRECTOR": d, "SKEPTIC": s}


def short_script(fmt, n):
    from whatifs import fakes as FK
    return json.loads(FK.fake_reply("short_script", f"PREMISE: What if the {PARTS[n % len(PARTS)]} stopped for day {n}?\nSHORT FORMAT: {fmt}\n"))


def _clip(path, n):
    """A two-second clip of its own colour (its own bytes, so its own hash) - the stand-in of a clip bought from fal."""
    c = f"0x{(n * 2654435761) % 0xFFFFFF:06x}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={c}:s=96x160:d=2:r=12", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", path], check=True, timeout=120)
    return path


_REPLY = {}
def _reply(sec, silent, d):
    """fal's documented reply of the clip-sound model, made once a length: a clip WITH a sound track (a tone, or silence)."""
    k = (round(float(sec), 2), silent)
    if k not in _REPLY or not os.path.exists(_REPLY[k]):
        p = os.path.join(d, f"reply_{k[0]}_{int(silent)}.mp4")
        a = "anullsrc=r=48000:cl=stereo" if silent else "sine=frequency=330:sample_rate=48000"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=96x160:r=12", "-f", "lavfi", "-i", a, "-t", f"{k[0]:.2f}",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p], check=True, timeout=120)
        _REPLY[k] = p
    return _REPLY[k]


class Month:
    """The month's walk: the videos in date order, each in its own job; what every tool call did, as the stand-ins saw it."""

    def __init__(self, fault, tmp, monkeypatch, clock):
        from whatifs import eleven as EL, clipsound as CS, media as MD, governor as G, voice as VO
        self.fault, self.tmp, self.mp, self.clock = fault, str(tmp), monkeypatch, clock
        self.calls = []                         # (tool, endpoint, size, answered)
        self.wait = collections.Counter()       # episode -> extra seconds a fault made it wait
        self.videos, self.clips = [], {}        # rows of the table; clip path -> (episode, sound or None)
        self.ep = ""
        monkeypatch.setenv("FAL_KEY", DUMMY); self.machine("first_machine")      # nothing of an earlier test's caches
        for k in LIVE_MONEY: set_setting(k, DEFAULTS[k][0])        # the clip market and the moving seconds as they run live (tests/conftest.py pins older prices)
        for k, v in (("SHORTS_PER_MONTH", "12"), ("TTS_CACHE_ON", "TRUE"), ("SHORT_SIGHTS_ON", "TRUE"), ("FAL_FUNDED_USD", "1000"), ("CLIP_SOUND_ON", "TRUE")): set_setting(k, v)      # fal's balance funded: the month's cap is the one limit
        monkeypatch.setattr(VO, "_master", lambda src, dst: shutil.copyfile(src, dst))      # the master chain (unchanged by the tools) only adds room tone
        real_el = EL._fake

        def el(mid, args):
            size = len(str(args.get("text") or args.get("prompt") or ""))
            if self.fault == "voice_down":
                self.calls.append(("eleven", mid, size, False)); raise RuntimeError("fal result 503: service unavailable (fake)")
            if self.fault == "voice_slow":
                side = core.S("ELEVEN_WORKERS", int) if "/tts/" in mid and self.ep.startswith("EP") else 1      # a long narration's requests wait side by side
                self.calls.append(("eleven", mid, size, False)); self.wait[self.ep] += EL_WAIT_S / max(1, side)
                raise MD.FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes")
            self.calls.append(("eleven", mid, size, True)); r = real_el(mid, args)
            return dict(r, timestamps=None) if self.fault == "voice_no_timings" and "/tts/" in mid else r
        monkeypatch.setattr(EL, "_fake", el)

        monkeypatch.setattr(CS, "FAKE", False)                     # the clip sound walks its REAL road: the money door, fal_run, the paid download
        os.makedirs(os.path.join(self.tmp, "fal"), exist_ok=True)

        def fal_run(model, args, timeout=900):
            sec = float(args.get("duration") or 1.0)
            if self.fault == "sound_fail":
                self.calls.append(("clip_sound", model, sec, False)); raise RuntimeError("fal result 500: internal error (fake)")
            if self.fault == "sound_timeout":
                self.calls.append(("clip_sound", model, sec, False)); self.wait[self.ep] += timeout / CLIP_WORKERS      # four requests wait side by side
                raise MD.FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes")
            self.calls.append(("clip_sound", model, sec, True))
            return {"video": {"url": _reply(sec, self.fault == "sound_silent", os.path.join(self.tmp, "fal")), "content_type": "video/mp4"}}
        monkeypatch.setattr(MD, "fal_run", fal_run)
        monkeypatch.setattr(MD, "_paid_dl", lambda url, dst: shutil.copyfile(url, dst))
        if fault == "door_refuses":                                # every door of the three tools says no: fal's (voice, sound, clip sound) and the build money
            monkeypatch.setattr(G, "fal_allowed", lambda: False)
            monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: 0.0)
        if fault == "voice_stop":                                  # the month's ElevenLabs stop, set so that it is reached in mid-month
            set_setting("ELEVEN_MONTH_USD", "1.2")
        from whatifs import costguard as CG
        self.rest = {}
        for kind, ls in (("long", CG.lines("long")), ("short", CG.lines("short", fmt="A"))):      # what each video pays besides the tools (the one cost model's other lines)
            self.rest[kind] = CG.total(ls) - sum(float(l.get("inr") or 0) for l in ls if str(l.get("item") or "").startswith(TOOL_ITEMS))
        self.owner0 = len(core.store().rows("Owner_Actions"))
        sp = G.split(); self.plan = {k: sp.get(k) for k in ("plan", "fit", "free_inr", "short_inr")}; self.plan["need_offer"] = EL.month_need_inr()

    # ------------------------------------------------------------------ one video
    def _clips(self, n, k):
        d = os.path.join(self.tmp, self.ep); os.makedirs(d, exist_ok=True)
        return [_clip(os.path.join(d, f"clip{i}.mp4"), n * 10 + i) for i in range(k)]

    def short(self, day, n):
        from whatifs import formats as FMT, shorts2 as SH, voice as VO, shortab as AB, eleven as EL, clipsound as CS
        self.clock[0] = at(*MONTH, day, 9, 7); _fresh_job(); fmt = "AB"[n % 2]
        self.ep = ep = f"SH2027{MONTH[1]:02d}{day:02d}0907"; wd = os.path.join(self.tmp, ep); os.makedirs(wd, exist_ok=True)
        sc = short_script(fmt, n); row = {"ep": ep, "kind": "short " + fmt, "day": day}
        try:
            with FMT.short_using(fmt):
                v = SH.voice(sc, ep, wd); tl = v["timeline"]
                bought = {}
                real_bed = EL.short_bed
                def bed(*a, **k): r = real_bed(*a, **k); bought["eleven"] = bool(r); return r
                self.mp.setattr(EL, "short_bed", bed)
                AB.music_bed(31.0, [4.0, 9.5, 15.0], ep, os.path.join(wd, "bed.wav"),
                             sounds={"textures": [], "rise": [26.0, 28.0], "hits": [{"at": 28.3, "why": "verdict"}], "skip": []})
                self.mp.setattr(EL, "short_bed", real_bed)
            row.update(engine=tl["engine"], note=tl.get("engine_note") or "", units=len(tl["units"]), want=len(VO.parse_script(FMT.short_text(sc))),
                       seconds=round(float(v["seconds"]), 1), bed="eleven" if bought.get("eleven") else "code", gemini=bool(tl.get("gemini_voices")))
            got = CS.sounds([(c, f"the {PARTS[n % 5]} at dawn") for c in self._clips(n, 3)], ep)
            for c, s in got.items(): self.clips.setdefault(c, []).append((ep, s))
            row["clip_sounds"] = sum(1 for s in got.values() if s)
            core.store().append("Specials", [{"id": ep, "kind": "short", "ts": iso(), "made": iso(), "status": "POSTED"}])
            core.cost("duet_rest_short", "fal", 1, self.rest["short"] / core.S("USD_INR", float), ep)
        except Exception as e:
            row["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        row["wait_s"] = round(self.wait[ep]); self.videos.append(row); return row

    def machine(self, name):
        """A new runner: its own work folder (the voice cache lives in it, and so do the clip-sound cache and the sound library's files)."""
        from whatifs import clipsound as CS, eleven as EL
        w = os.path.join(self.tmp, name); os.makedirs(w, exist_ok=True)
        for mod in (core, CS, EL): self.mp.setattr(mod, "WORK", w)

    def long(self, day, n, resume=False):
        from whatifs import voice as VO, clipsound as CS
        self.clock[0] = at(*MONTH, day, 8, 7); _fresh_job()
        self.ep = ep = f"EP2027{MONTH[1]:02d}{day:02d}0807"; out = os.path.join(self.tmp, ep); os.makedirs(out, exist_ok=True)
        text = long_script(n); d, sb = long_blends(); row = {"ep": ep, "kind": "long", "day": day}
        core.store().append("Episodes", [{"episode_id": ep, "slot_et": f"2027-{MONTH[1]:02d}-{day:02d}T14:00:00Z", "status": "PLANNING", "updated": iso()}])
        try:
            r = VO.narrate(text, d, os.path.join(out, "voice"), seed=ep, speaker_blends=sb)
            if resume:                                             # the job stops after its narration, before the plan's checkpoint: the retry is a new job on a new machine
                self.first_try = json.load(open(r.timeline_path, encoding="utf-8"))
                _fresh_job(); self.machine("second_machine")
                r = VO.narrate(text, d, os.path.join(out, "voice"), seed=ep, speaker_blends=sb)
            tl = json.load(open(r.timeline_path, encoding="utf-8"))
            row.update(engine=tl["engine"], note=tl.get("engine_note") or "", units=len(tl["units"]), want=len(VO.parse_script(text)),
                       seconds=round(float(r.duration), 1), gemini=bool(tl.get("gemini_voices")), bed="-")
            clips = self._clips(n + 100, 4); units = tl["units"]
            shots = [{"type": "living", "prompt": f"the {PARTS[n % 5]} over the sea, part {i}"} for i in range(4)]
            files = {"clips": {i: c for i, c in enumerate(clips)}}
            pre = CS.prefetch(shots, units, files, ep)            # after the asset step, before its checkpoint
            if resume:                                             # stopped after the assets checkpoint: the clips and their sounds come back from it
                out2 = os.path.join(self.tmp, ep + "_resumed"); os.makedirs(out2, exist_ok=True)
                for f in os.listdir(out):
                    if re.match(r"^(clip\d+\.mp4|csnd_[0-9a-f]{24}\.flac)$", f): shutil.copyfile(os.path.join(out, f), os.path.join(out2, f))
                files = {"clips": {i: os.path.join(out2, os.path.basename(c)) for i, c in enumerate(clips)}}
                _fresh_job(); self.machine("third_machine")
                CS.prefetch(shots, units, files, ep)
            job = types.SimpleNamespace(files=files, shots=shots, units=units, ep=ep, segmeta=[{"i": i, "clip": True, "f0": 48 * i, "nf": 48} for i in range(4)])
            laid = CS.long_pieces(job) or []                       # the render lays them where it played the clips
            for c in clips: self.clips.setdefault(c, []).append((ep, pre.get(c)))
            row["clip_sounds"] = len(laid)
            core.cost("duet_rest_long", "fal", 1, self.rest["long"] / core.S("USD_INR", float), ep)
        except Exception as e:
            row["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        row["wait_s"] = round(self.wait[ep]); self.videos.append(row); return row

    def build(self, day, n):
        from whatifs import builds as BD
        self.clock[0] = at(*MONTH, day, 11, 7); _fresh_job(); self.ep = f"BUILD{day}"
        ok = BD.dispatch(BD.BUILD_WF, {"spec": f"change number {n} of the month", "kind": "repair" if n % 2 else "tweak", "request": ""})
        self.videos.append({"ep": self.ep, "kind": "build", "day": day, "started": ok, "said": BD.said(ok)})

    def run(self, resume_long=None):
        plan = sorted([(d, "short", i) for i, d in enumerate(SHORT_DAYS)] + [(d, "long", i) for i, d in enumerate(LONG_DAYS)] +
                      [(d, "build", i) for i, d in enumerate(BUILD_DAYS)])
        for day, kind, i in plan:
            if kind == "short": self.short(day, i)
            elif kind == "long": self.long(day, i, resume=(resume_long == i))
            else: self.build(day, i)
        core.flush_costs(); self.clock[0] = at(*MONTH, 28, 23, 7); _fresh_job()
        return self

    # ------------------------------------------------------------------ what the month shows
    def rows(self, prefix):
        core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if str(r.get("item") or "").startswith(prefix) and str(r.get("ts", "")).startswith("2027-01")]

    def owner(self):
        return [(r.get("kind"), str(r.get("text") or "")) for r in core.store().rows("Owner_Actions")[self.owner0:]]

    def made(self): return [v for v in self.videos if v["kind"] != "build"]

    def summary(self):
        from whatifs import governor as G
        el = [c for c in self.calls if c[0] == "eleven"]; cs = [c for c in self.calls if c[0] == "clip_sound"]
        return {"fault": self.fault, "split_at_start": self.plan,
                "videos": len(self.made()), "failed": [v["ep"] for v in self.made() if v.get("error") or v.get("units") != v.get("want")],
                "engines": collections.Counter(v.get("engine") for v in self.made()),
                "beds": collections.Counter(v.get("bed") for v in self.made() if v["kind"].startswith("short")),
                "max_wait_min": round(max([v.get("wait_s", 0) for v in self.made()] or [0]) / 60, 1),
                "eleven_calls": len(el), "eleven_answered": sum(1 for c in el if c[3]), "eleven_rows": len(self.rows("eleven_")),
                "eleven_usd": round(sum(float(r["inr"]) for r in self.rows("eleven_")) / core.S("USD_INR", float), 3),
                "eleven_unsettled": sum(1 for r in self.rows("eleven_") if r.get("basis") == "unsettled"),
                "clip_unsettled": sum(1 for r in self.rows("clip_sound") if r.get("basis") == "unsettled"),
                "clip_calls": len(cs), "clip_rows": len(self.rows("clip_sound")), "gemini_rows": len(self.rows("gemini_tts")),
                "builds": [v["said"] for v in self.videos if v["kind"] == "build"],
                "spent_inr": round(G.own_spend_inr()), "cap_inr": round(G.cap_inr()),
                "owner": self.owner()}


def walk(fault, tmp_path, monkeypatch, clock, **kw):
    m = Month(fault, tmp_path, monkeypatch, clock).run(**kw)
    s = m.summary()
    print(f"\nJOB11 MONTH {fault}: " + json.dumps({k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in s.items()}, default=str))
    for v in m.videos: print("  ", json.dumps(v, default=str))
    return m, s


def breaches(m, s):
    """The laws of the soak, each broken case in words: (1) every video made, whole; (2) not delayed past ONE wait of each tool (one voice
    request, one sound piece of a Short, one round of clip sounds - after a tool fails, the stand-by takes over at once); (3) nothing paid twice
    (a narration Google speaks carries at most the one ElevenLabs request that failed; a clip's sound is booked at most once); (4) the month's
    total inside its cap."""
    out = []
    if s["videos"] != 16 or s["failed"]: out.append(f"videos not made whole: {s['failed']}")
    one_round = core.S("CLIP_SOUND_WAIT_S", float)
    for v in m.made():
        bound = EL_WAIT_S + (EL_WAIT_S if v["kind"].startswith("short") else 0) + one_round
        if v.get("wait_s", 0) > bound: out.append(f"{v['ep']} ({v['kind']}) waited {v['wait_s'] / 60:.0f} min for the tools (one wait of each: {bound / 60:.0f} min)")
        tts = [r for r in m.rows("eleven_tts") if r.get("episode_id") == v["ep"]]
        if v.get("engine") == "gemini" and len(tts) > 1:
            out.append(f"{v['ep']} ({v['kind']}) is voiced by Google, and {len(tts)} ElevenLabs requests were booked for it "
                       f"(Rs {sum(float(r['inr']) for r in tts):.2f}, {collections.Counter(r.get('basis') for r in tts)})")
        cs = [r for r in m.rows("clip_sound") if r.get("episode_id") == v["ep"]]
        n = 4 if v["kind"] == "long" else 3
        if len(cs) > n: out.append(f"{v['ep']} ({v['kind']}): {len(cs)} clip-sound requests booked for its {n} clips ({collections.Counter(r.get('basis') or 'paid' for r in cs)})")
    if s["spent_inr"] > s["cap_inr"]: out.append(f"the month spent Rs {s['spent_inr']} of its cap Rs {s['cap_inr']}")
    return out


# ------------------------------------------------------------------ the month as it should run: the control
def test_duet_toolsoak_the_control_month_every_video_on_elevenlabs_inside_the_cap(tmp_path, monkeypatch, clock):
    m, s = walk("none", tmp_path, monkeypatch, clock)
    assert breaches(m, s) == []
    assert s["engines"] == {"eleven": 16} and s["beds"] == {"eleven": 12} and s["max_wait_min"] == 0
    assert s["eleven_rows"] == s["eleven_answered"] and s["clip_rows"] == s["clip_calls"] == len(m.clips) == 12 * 3 + 4 * 4, (s["clip_rows"], s["clip_calls"], len(m.clips))


TOLD = {"voice_down": "voice", "voice_slow": "voice", "sound_fail": "sound", "sound_timeout": "sound", "sound_silent": "sound"}      # a refusing door is fal's empty credit or the month's cap: told elsewhere


@pytest.mark.parametrize("fault", ["voice_down", "voice_slow", "voice_no_timings", "voice_stop", "sound_fail", "sound_timeout", "sound_silent", "door_refuses"])
def test_duet_toolsoak_one_fault_a_month_no_video_lost_late_or_paid_twice_inside_the_cap(fault, tmp_path, monkeypatch, clock):
    m, s = walk(fault, tmp_path, monkeypatch, clock)
    bad = breaches(m, s)
    if fault == "voice_no_timings":                           # the voice still speaks: the lines are cut by the pauses
        if s["engines"] != {"eleven": 16}: bad.append(f"engines {dict(s['engines'])}")
    if fault == "voice_stop":                                 # the stop is reached in mid-month: Google's voice from then on, ONE plain note
        days = [v["day"] for v in m.made() if v.get("engine") == "gemini"]
        later = [v["ep"] for v in m.made() if days and v["day"] > min(days) and v.get("engine") != "gemini"]
        notes = [t for k, t in s["owner"] if k == "voice_month"]
        if not days or not 8 <= min(days) <= 24: bad.append(f"the stop was reached on day {min(days) if days else None}")
        if later: bad.append(f"the note says Google's voice speaks until the 1st (day {min(days)}), but these later videos are voiced by ElevenLabs: {later}")
        if len(notes) != 1: bad.append(f"{len(notes)} notes of the month's stop")
        if s["eleven_usd"] > core.S("ELEVEN_MONTH_USD", float) + 1e-9: bad.append(f"ElevenLabs USD {s['eleven_usd']} past its stop")
    assert bad == [], "\n".join(bad)


@pytest.mark.parametrize("fault", sorted(TOLD))
def test_duet_toolsoak_a_month_the_tool_never_worked_is_told_to_him_in_plain_words(fault, tmp_path, monkeypatch, clock):
    """A whole month in which the new voice (or the clips' own sound) never once reached a video: the owner chose it, the doctor row still
    names it, and every video fell back to the stand-by. The law of the job: the message the owner gets says in plain words what happened."""
    m, s = walk(fault, tmp_path, monkeypatch, clock)
    word = TOLD[fault]
    told = [t for _k, t in s["owner"] if word in t.lower() and ("google" in t.lower() or "code" in t.lower() or "not" in t.lower() or "fail" in t.lower())]
    missed = (s["engines"].get("gemini", 0) if word == "voice" else sum(1 for v in m.made() if not v.get("clip_sounds")))
    assert missed and told, (f"{missed} of 16 videos went without the new {word} this month; the owner's messages: {s['owner'] or 'none'}; "
                             f"what the code wrote instead: {sorted({v.get('note', '')[:120] for v in m.made() if v.get('note')}) or 'a log line only'}")


def test_duet_toolsoak_a_film_stopped_after_its_narration_and_resumed_pays_the_voice_once(tmp_path, monkeypatch, clock):
    """The first long video's job stops after its narration and before the plan's checkpoint (a model call of the plan stage fails, or the job
    is cut); the retry is a new job on a new machine. Its clips' sounds come back from the assets checkpoint. Nothing may be bought twice."""
    m, s = walk("none", tmp_path, monkeypatch, clock, resume_long=0)
    ep = "EP202701020807"
    once = int((m.first_try.get("tts_stats") or {}).get("requests") or 0)
    tts = [r for r in m.rows("eleven_tts") if r.get("episode_id") == ep]
    cs = [r for r in m.rows("clip_sound") if r.get("episode_id") == ep]
    assert breaches(m, s) == [] and len(cs) == 4, (breaches(m, s), len(cs))
    assert once and len(tts) == once, (f"{ep}: the narration is {once} ElevenLabs requests; the resumed film booked {len(tts)} "
                                       f"(Rs {sum(float(r['inr']) for r in tts):.2f}, Rs {sum(float(r['inr']) for r in tts[:once]):.2f} of it the first time)")
