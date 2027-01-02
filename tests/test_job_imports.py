"""A job whose pip line is written by hand (not requirements.txt) has only that line importable on GitHub, on any machine. For EVERY such job of
EVERY workflow file the test reads the job's pip line from the file, blocks every other third-party import in one sub-process a job (the attempt
raises ModuleNotFoundError there, as it does on GitHub, and is recorded with the line that asked), and runs the job's own command in fake mode:
the tick paused, un-paused with nothing to start, with a long video that may start and with a Short due; each kind of input he gives on the
dashboard and on WhatsApp (Resume, Pause, an Approve tap, a Hold tap, a Fix tap, typed words); the looks, the mails and the one-off commands;
and the dashboard snapshot a job publishes. Any blocked import - raised, or caught and only logged - is red. A job the test cannot run is named
in NOT_RUN with its reason; a new job with a hand-written line and neither is red.
6 Dec: the first un-paused tick on GitHub crashed on "No module named 'cv2'" (manage._produce_slot -> governor -> costguard.lines -> scenes ->
drawn), a path the paused tick never reached. 6 Dec 23:21 UTC: the Pre-production look crashed the same way once his Sheet armed the launch
flagship (preprod.due -> salvo.part2_fits -> governor.month_fit -> costguard.lines -> scenes -> drawn), so the looks also run armed, both ways."""
import glob, json, os, re, shlex, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the names a pip package is imported by (its own and those of the packages it brings); a package missing here makes the test red, never silent
PIP_IMPORTS = {"requests": ["requests", "urllib3", "certifi", "charset_normalizer", "idna"], "numpy": ["numpy"], "pillow": ["PIL"],
               "cryptography": ["cryptography", "cffi", "pycparser"], "opencv-python-headless": ["cv2"], "soundfile": ["soundfile", "cffi", "pycparser"],
               "pytest": ["pytest", "pluggy", "iniconfig", "packaging"], "pytest-xdist": ["xdist"], "pyyaml": ["yaml"], "python-docx": ["docx", "lxml", "typing_extensions"],
               "skia-python": ["skia"], "time-machine": ["time_machine"]}
SYSTEM = ["tzdata"]          # the system's time zones: Ubuntu has them; on Windows the tzdata package stands in for them
LOOK = ["look", "look_armed_this_month", "look_armed_next_month"]          # the flagship not armed; armed with Part 2's slot in this month / the next
SCENARIOS = {("pipeline.yml", "tick"): ["paused", "nothing_to_start", "video_may_start", "short_due", "snapshot"],
             ("pipeline.yml", "owner_inbox"): ["resume", "pause", "approve", "hold", "fix", "typed", "whatsapp", "snapshot"],
             ("dash.yml", "act"): ["resume", "pause", "approve", "hold", "fix", "typed", "snapshot"],
             ("whatsapp.yml", "inbound"): ["resume", "status", "approve", "typed", "snapshot"],
             ("preprod.yml", "due"): LOOK, ("preprod.yml", "preprod"): LOOK,
             ("learn.yml", "run"): ["learn", "snapshot"],      # BATTLE A1: the learning run under its own line (no torch, no speech or depth model)
             ("checks.yml", "ready_mail"): ["prready", "snapshot"], ("claude-build.yml", "report"): ["build_ready", "build_used", "check_road", "snapshot"],
             ("preview.yml", "decide"): ["previewdecide", "snapshot"], ("research.yml", "run"): ["research", "research_new_models", "snapshot"], ("sheets.yml", "sheets"): ["sheets", "snapshot"],
             ("upload_check.yml", "check"): ["upload_check", "snapshot"], ("wa_setup.yml", "setup"): ["wa_templates"],
             ("repair.yml", "repair"): ["plan_guard_imports", "repair_imports"], ("google_signin.yml", "signin"): ["signin_imports"],
             ("art_in.yml", "handin"): ["art_in_imports"],      # THE PAINTED HAND-IN (27 Dec 2026): tools/art_in.py under its own hand-written line (requests, pillow)
             ("pipeline.yml", "release"): ["release"],          # LONG L7 (G4): the long video's release step under its own line (no ffmpeg, no torch)
             ("sample.yml", "gate"): ["gate"], ("sample.yml", "send"): ["send"], ("sample.yml", "book"): ["book"],      # M0: main's whatifs.samples on the test card and ledger
             ("free_motion.yml", "proof"): ["free_proof"],      # FREE MOTION (22 Dec 2026): the hand-started proof over the stand-in of the free machine's client
             **{("stage.yml", j): ["stage_film"] for j in ("cloud", "draw", "done")},      # THE STAGE (26 Dec 2026): the three jobs that draw a film, on a film of two scenes; only the browser is a stand-in
             ("sample.yml", "buy"): ["buy"]}      # M0 v3 (T-D): BUY on main - GATE's copy of the test card bought through whatifs.samplekinds over a fake seller
NOT_RUN = {("checks.yml", "reader"): "it runs tests/test_lock_1jan.py, which imports and uses every library of its line: the run is the proof",
           ("kit3d.yml", "draw"): "its packages are stage.yml's own line; tests/test_kit3d_2jan.py runs its command with a stand-in for the browser",
           ("kit3d.yml", "done"): "its packages are stage.yml's own line; tests/test_kit3d_2jan.py runs its command",
           ("ownmove.yml", "move"): "the sharpener (torch) stands only there; tests/test_ownmove_1jan.py runs its program with stand-ins and its store, and the run on the side branch is its proof",
           ("checks.yml", "guard_and_rehearsal"): "it runs the unit suite and the rehearsal themselves under this line: every test it runs is its proof",
           ("checks.yml", "bitten"): "M11: the private road - it runs tests and the rehearsal themselves under this line",
           ("lookahead.yml", "ahead"): "it runs the unit suite itself under this line, on a day still to come: every test it runs is its proof",
           ("lookahead.yml", "renew"): "it installs all of requirements.txt first and then runs the free rehearsal under it: the run is the proof",
           ("claude-build.yml", "build"): "Claude Code works there; whatifs runs only in the commands it types (gen_docs, Plan Guard, tests), under repair.yml's own list",
           ("restore.yml", "restore"): "an inline script of its own (python-docx and the standard library); no repo module runs there",
           ("sample.yml", "assemble"): "the branch's assembler (tools/sample_maker.py: no key, no whatifs) lives on the samples branch, pinned by its own tests there"}
COMMAND = {"look": None, "prready": ["prready"], "build_ready": ["build_ready", "41", "tweak", "build-41", "", "12", "0"], "build_used": ["build_used", "BR-1", "12", "0"], "check_road": ["check_road"],
           "previewdecide": ["previewdecide", "APPROVE DRAFT20261206"], "research": ["research"], "sheets": ["sheets"], "upload_check": ["upload_check", "--force"],
           "wa_templates": ["wa_templates"], "learn": ["learn"]}

DRIVER = r'''
import base64, importlib, importlib.abc, json, os, runpy, sys, traceback
ALLOWED, WF, JOB, OUT, SCEN = set(json.loads(sys.argv[1])), sys.argv[2], sys.argv[3], sys.argv[4], json.loads(sys.argv[5])
BLOCKED = []
class _Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        top = name.split(".")[0]
        if top in sys.stdlib_module_names or top in ALLOWED or top in ("whatifs", "tools") or top.startswith("_"): return None
        asker = [f for f in traceback.extract_stack()[:-1] if not f.filename.startswith("<frozen")][-1]      # the line whose import statement asked
        where = asker.filename.replace(os.sep, "/")
        if "/whatifs/" in where or "/tools/" in where:   # our code asked; a library's own optional import (PIL asks for defusedxml) is its business
            BLOCKED.append(f"{name} ({where.split('/')[-2]}/{where.split('/')[-1]}:{asker.lineno})")
        raise ModuleNotFoundError(f"No module named '{name}'", name=name)
sys.meta_path.insert(0, _Block())
sys.path.insert(0, os.getcwd())
from whatifs import core
GH = OUT + ".gh"; os.environ["GITHUB_OUTPUT"] = GH
results = []

def _record(scenario, fn):
    open(GH, "w").close(); n = len(BLOCKED); err = ""
    try: fn()
    except SystemExit as e:
        if e.code not in (None, 0): err = f"SystemExit: {e.code}"
    except BaseException as e: err = f"{type(e).__name__}: {e}"
    out = dict(l.split("=", 1) for l in open(GH).read().splitlines() if "=" in l)
    results.append({"scenario": scenario, "error": err, "blocked": BLOCKED[n:], "action": out.get("action", "")})

def cli(scenario, *args):
    def go(): sys.argv = ["whatifs.cli", *args]; runpy.run_module("whatifs.cli", run_name="__main__")
    _record(scenario, go)

def snapshot():
    def go():
        from whatifs import dash as DS; DS.build_snapshot()
    _record("snapshot", go)

st = core.store(); now = core.now_utc(); ms = now.timestamp() * 1000
core.set_setting("VOICE", "A")
key = os.urandom(32); os.environ["WA_RELAY_KEY"] = base64.b64encode(key).decode()      # a key made for this run only
def sealed(item):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(12)
    return json.dumps({"n": base64.b64encode(nonce).decode(), "c": base64.b64encode(AESGCM(key).encrypt(nonce, json.dumps(item).encode(), None)).decode()})
def cards():
    from whatifs import notify as NT
    st.append("Episodes", [{"episode_id": "EP1", "status": "AWAITING_APPROVAL", "yt_id": "FAKE_EP1", "title": "A test film", "slot_et": core.iso(now)}])
    review = NT.send("creative_review", "A test film is ready for your review.", [("Approve", "APPROVE EP1"), ("Hold", "HOLDREVIEW EP1")], tier="now")
    hold = NT.send("contract_hold", "A test film is held by its checks.", [("Fix", "CONTRACT FIX EP1")], tier="now")
    return {"resume": "RESUME", "pause": "PAUSE", "approve": f"ACT|{review}|0", "hold": f"ACT|{review}|1", "fix": f"ACT|{hold}|0"}
PRICED = []
def armed_look(scenario, look):
    """His Sheet since 6 Dec: the launch flagship ARMED (salvo._ready() true), so the look prices Part 2 (salvo.part2_fits) on a clock in the
    scenario's month - the 1st at noon (Part 2's Saturday slot in this month) or the last day at noon (in the next). PRICED names the branch run."""
    import datetime as dt
    from whatifs import governor as G
    from whatifs.org import salvo as SAL
    for k, v in (("SALVO_ON", "TRUE"), ("SALVO_FLAGSHIP", "ARMED"), ("FORMATS_ON", "TRUE"), ("FORMAT_FORCE", ""), ("HOOKS_ON", "TRUE"), ("ENDINGS_ON", "TRUE"),
                 ("TWO_SCREENS_ON", "TRUE"), ("CONTRACT_OFF", "")): core.set_setting(k, v)
    os.environ.pop("WI_FORMAT", None)
    first = now.replace(day=1, hour=12, minute=0, second=0, microsecond=0); last = (first + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
    t = first if scenario == "look_armed_this_month" else last
    fit, clock = G.month_fit, SAL.now_utc
    SAL.now_utc = lambda: t; G.month_fit = lambda *a, **k: (PRICED.append("next month" if "extra_inr" in k else "this month"), fit(*a, **k))[1]
    try: sys.argv = ["whatifs.cli", *look]; runpy.run_module("whatifs.cli", run_name="__main__")
    finally: G.month_fit, SAL.now_utc = fit, clock

for scenario in SCEN:
    if scenario == "snapshot" and (WF, JOB) not in (("pipeline.yml", "tick"), ("pipeline.yml", "owner_inbox"), ("dash.yml", "act"), ("whatsapp.yml", "inbound")):
        snapshot(); continue                                # finish-7dec 11: a job that writes a card that asks publishes the snapshot in its own run
    if (WF, JOB) == ("pipeline.yml", "tick"):
        core.set_setting("TICK_LIGHT_ON", "FALSE")          # BATTLE A1: five passes a moment apart - each is the full one
        if scenario == "paused": core.set_setting("PAUSED", "TRUE")
        if scenario == "nothing_to_start":
            core.set_setting("PAUSED", "FALSE")
            st.append("Episodes", [{"episode_id": "EPBUSY", "status": "VISUALS", "updated": core.iso(now), "slot_et": core.iso(now)}])
        if scenario == "video_may_start":
            st.update("Episodes", "episode_id", "EPBUSY", {"status": "FAILED"})
            core.set_setting("STORY_ON", "FALSE")                # 24 Dec 2026: while the story road runs no long video of the older road starts; this path is the older road's
            core.set_setting("PRODUCE_AHEAD_HOURS", "10000"); core.set_setting("OWNER_NEXT_PREMISE", "What if the Moon were twice as close?")      # the next slot in reach; his topic passes the ladder
            from whatifs import publicdoor as D                 # JOB 26 T12: a paid start asks if the film judge is calibrated; this job runs in its own process, where conftest cannot mark it - so its Sheet holds a calibration row, as the rehearsal's does (tools/rehearsal.py)
            D._put("JUDGE-JOBS", D.CALIBRATED, "pass", {"form": "stand-in", "version": D._judge_version() or "stand-in", "mark": 0, "marks": [], "rupees": 0, "run": "test_job_imports"})      # JOB 30 E10: the row names the judge's CURRENT version, as the rehearsal's does - the door counts a pass for that version alone, and the film judge is in this code since main's merge
            D.JUDGED_KINDS = D.JUDGED_KINDS + ("long",)         # C2 (22 Dec): the scenario is a tick that may start a long video - its Sheet's stand-in judge passes the kind (tests/test_c2_long_stop.py: today none does)
            from whatifs import filmjudge as FJ_D; D._put("JUDGE-JOBS-design", FJ_D.DESIGN_FEATURE, "pass", {"form": "JOBS", "door_version": D._judge_version(), "design_version": FJ_D.design_version(), "marks": "test", "rupees": 0, "run": "test_job_imports"})      # JOB 39: the M4 caller patch - the door also needs a passing design row beside it (filmjudge.design_ready)
            from whatifs import stillsproof as SPF_J; D._put(D.STILLS_EP, D.STILLS_PROOF, "pass", {"version": SPF_J.version(), "marks": "test", "rupees": 0, "run": "t"})      # MOVED BY JOB 45: the door also needs a passing stills proof row
        if scenario == "short_due":
            for k, v in (("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_NEED_MASTERS", "FALSE"), ("SHORTS_START_HOUR_IST", "0"), ("SHORTS_LAST_DISPATCH", ""), ("SCENE_FELT_OK", "TRUE"), ("GEMINI_FUNDED_USD", "1000")): core.set_setting(k, v)      # G2 (22 Dec 2026): Google's balance is told, else no Short starts
            from whatifs import shorts2 as SH2
            SH2.due = lambda now=None: True                 # a Short is due (its own rules have their tests); the tick starts it
        if scenario == "snapshot": snapshot(); continue
        cli(scenario, "tick")
        if scenario == "short_due": results[-1]["action"] = "short started" if core.S("SHORTS_LAST_DISPATCH") else "no Short started"
    elif (WF, JOB) in (("pipeline.yml", "owner_inbox"), ("dash.yml", "act")):
        if scenario == "snapshot": snapshot(); continue
        verbs = globals().setdefault("VERBS", cards())
        item = {"id": f"t-{scenario}", "verb": "INPUT", "text": "More wonder in the first minute, please.", "ts": ms} if scenario == "typed" else {"id": f"t-{scenario}", "verb": verbs.get(scenario), "ts": ms}
        if scenario == "whatsapp": item = {"messages": [{"id": "wamid.w1", "text": "resume", "ts": int(now.timestamp())}]}
        if JOB == "owner_inbox":
            class KV:
                def __init__(s, items): s.d = dict(items)
                def keys(s, prefix): return [k for k in s.d if k.startswith(prefix)]
                def get(s, k): return s.d.get(k)
                def delete(s, k): s.d.pop(k, None)
            from whatifs import dash as DS
            k = "inbox:wa:w1" if scenario == "whatsapp" else f"inbox:t-{scenario}"
            DS._kv = lambda k=k, v=sealed(item): KV({k: v}); cli(scenario, "dash_drain")
        else:
            os.environ["DASH_PAYLOAD"] = sealed(item); cli(scenario, "dash_action")
    elif (WF, JOB) == ("whatsapp.yml", "inbound"):
        if scenario == "snapshot": snapshot(); continue
        verbs = globals().setdefault("VERBS", cards())
        m = {"resume": {"text": "resume"}, "status": {"text": "status"}, "approve": {"payload": verbs["approve"]}, "typed": {"text": "More wonder in the first minute, please."}}[scenario]
        os.environ["WA_PAYLOAD"] = sealed({"messages": [dict(m, id=f"wamid.{scenario}", ts=int(now.timestamp()))]}); cli(scenario, "wa_inbound")
    elif scenario.startswith("look"):
        look = ["preprod", "--check"]
        from whatifs import preprod; preprod.OLD_SHELF = True      # 26 Dec 2026: off as it ships; the old road's look keeps its imports proven
        if scenario == "look": cli(scenario, *look)
        else: del PRICED[:]; _record(scenario, lambda s=scenario, lk=look: armed_look(s, lk)); results[-1]["action"] = ",".join(PRICED)
    elif scenario == "research_new_models":                 # finish-7dec 6: the brief's model call meets a 'not found' - models.ask then runs _refresh_models
        from whatifs import models as M                      # (models.py: discover_models(dead=...)), and an older picture and voice model on tab Models
        st.replace("Models", [{"role": r, "provider": "google", "model": f"fake-{w}-0", "chosen_at": "t"} for r, w in (("gem_image", "image"), ("gem_tts", "tts"))])
        def go(): M._models = None; M._refresh_models("sonnet")      # drift.propose gives the new picture model its mechanical test (mechanical_only -> _draw: PIL)
        _record(scenario, go)
        results[-1]["action"] = ",".join(sorted({r["role"] for r in st.rows("Model_Changes") if r.get("kind") == "candidate"}))
    elif scenario == "plan_guard_imports":                  # the guard loads whatifs/truth.py by path, as tools/plan_guard.py does (a whole run takes a minute)
        def go():
            import importlib.util
            importlib.import_module("tools.plan_guard"); spec = importlib.util.spec_from_file_location("truth_registry", "whatifs/truth.py")
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
        _record(scenario, go)
    elif scenario == "repair_imports": _record(scenario, lambda: importlib.import_module("tools.repair")._paused())      # the read of 22 Dec: + his pause (whatifs.manage)
    elif scenario == "free_proof":                          # FREE MOTION: the client (a stand-in here) runs in a process of its own, with its own packages; everything else runs under the job's line
        from whatifs import freemotion as FM
        d = OUT + ".fm"; os.makedirs(d); real = FM._env; os.environ.update(MODAL_TOKEN_ID="made-up-id", MODAL_TOKEN_SECRET="made-up-secret"); FM._py = lambda: sys.executable
        stand_in = {"PYTHONPATH": os.path.join(os.getcwd(), "tests", "fake_modal"), "FAKE_MODAL_LOG": os.path.join(d, "log"), "FREE_MOTION_WEIGHTS": d}
        FM._env = lambda: dict(real(), **stand_in); os.chdir(d); _record(scenario, lambda: FM.main(["proof", "clips"])); results[-1]["action"] = core.S("FREE_MOTION_PROOF").split()[1]
    elif scenario == "stage_film":
        def go():
            from whatifs import comicfilm as CF, comicstage as CG, manage as MG, setfilm as SF, stagejob as SJ
            p = {"id": "SCJOB", "step": "scenes"}; d = OUT + ".film"; os.makedirs(d); CF.current = lambda: p; SJ._keep = lambda q: None; MG.paused = lambda: False
            rows = [{"line": i, "word": 0, "kind": "scene", "place": x} for i, x in enumerate(("kitchen", "street"))]
            clock = {"words": [{"w": "a", "t0": 2.0 * i, "t1": 2.0 * i + 2} for i in range(2)], "lines": [{"first": i, "last": i, "who": ""} for i in range(2)]}
            for n, v in (("script", {"rows": rows}), ("voice", {"clock": clock})):
                with open(os.path.join(d, n + ".json"), "w") as f: json.dump(v, f)
                SF._store(p, n, d, [n + ".json"])
            def drawn(q, path, procs, size=()):
                for x in (path, path[:-4] + ".json"): open(x, "w").write("{}")
            CG._draw_scene = drawn; assert SJ.cloud("SCJOB")["why"] == "key"; assert [SJ.part("SCJOB", k)["ok"] for k in range(4)] == [True] * 4; SJ.done("SCJOB"); assert SJ._shape("no.mp4") == (0, 0, 0)
        _record(scenario, go)
    elif scenario == "signin_imports": _record(scenario, lambda: importlib.import_module("tools.google_signin"))
    elif scenario == "art_in_imports": _record(scenario, lambda: importlib.import_module("tools.art_in"))
    elif scenario == "release":                             # LONG L7 (G4): a SCHEDULED long video that YouTube shows public is released (comment, carousel, LIVE);
        import subprocess as _sp                            # a program the release job does not install (ffmpeg, ffprobe, espeak) is red like a blocked import
        from whatifs import publish as PUB
        os.makedirs(os.environ["WI_WORK"], exist_ok=True); rj = os.path.join(os.environ["WI_WORK"], "release.json"); json.dump({"pinned": "A test comment"}, open(rj, "w"))
        fid, _ = PUB.drive_upload(rj, "EPREL_release.json")
        st.append("Episodes", [{"episode_id": "EPREL", "status": "SCHEDULED", "yt_id": "FAKE_EPREL", "slot_et": core.iso(now), "assets": json.dumps({"release.json": fid})}])
        real_init = _sp.Popen.__init__
        def spy(self, args, *a, **k):
            if any(x in str(args) for x in ("ffmpeg", "ffprobe", "espeak")): BLOCKED.append(f"{str(args)[:80]} (a program the release job does not install)")
            return real_init(self, args, *a, **k)
        _sp.Popen.__init__ = spy
        cli(scenario, "release1", "EPREL")
        results[-1]["action"] = next(e["status"] for e in st.rows("Episodes") if e["episode_id"] == "EPREL")
    elif WF == "sample.yml":                                # M0: GATE, SEND and BOOK run main's whatifs.samples on the test card and ledger (fake mode: no GitHub call)
        import shutil
        from whatifs import samples as SMP
        d = os.path.join(os.environ["WI_WORK"], "smp"); fx = os.path.join("tests", "fixtures")
        for sub in ("branch/samples", "branch/.github/workflows", "full"): os.makedirs(os.path.join(d, sub), exist_ok=True)
        shutil.copy(os.path.join(fx, "sample_items_test.json"), os.path.join(d, "branch", "samples", "card.json"))
        shutil.copy(os.path.join(".github", "workflows", "sample.yml"), os.path.join(d, "branch", ".github", "workflows", "sample.yml"))
        open(os.path.join(d, "full", "V1.mp4"), "wb").write(b"x"); open(os.path.join(d, "full", "for_owner.json"), "w").write('["V1.mp4"]')
        if JOB == "buy":                                    # M0 v3: GATE first (it copies the card), then BUY over a fake seller under HTTPAdapter.send (no socket)
            import io, requests
            from PIL import Image
            jpg, png = io.BytesIO(), io.BytesIO(); Image.new("RGB", (8, 8)).save(jpg, "JPEG"); Image.new("RGB", (8, 8)).save(png, "PNG")
            fal, gem = "https://queue.fal.run/", "https://generativelanguage.googleapis.com/v1beta/interactions"
            def seller(self, req, **kw):
                r = requests.models.Response(); r.status_code, r.url, r.request = 200, req.url, req; u = req.url
                if u == gem: body = {"steps": [{"type": "model_output", "content": [{"type": "image", "data": base64.b64encode(png.getvalue()).decode()}]}]}
                elif req.method == "POST" and u.startswith(fal): body = {"request_id": "r1", "status_url": fal + "m/requests/r1/status", "response_url": fal + "m/requests/r1"}
                elif u.startswith(fal): body = {"status": "COMPLETED"} if u.endswith("/status") else {"images": [{"url": "https://v3.fal.media/files/x.jpg"}]}
                elif u == "https://v3.fal.media/files/x.jpg": r._content = jpg.getvalue(); return r
                else: raise requests.ConnectionError("no such seller in this test")
                r._content = json.dumps(body).encode(); return r
            requests.adapters.HTTPAdapter.send = seller; os.environ.update(FAL_KEY="test-only-fal", GEMINI_KEY="test-only-gem")
            def go():
                if SMP.main(["gate", os.path.join(d, "branch"), os.path.join(d, "out")]) != 0: sys.exit("the gate refused the test card")
                sys.exit(SMP.main(["buy", os.path.join(d, "out"), os.path.join(d, "out", "prev"), os.path.join(d, "buy")]))
            _record(scenario, go)
            led = os.path.join(d, "buy", "ledger", "ledger.json")
            results[-1]["action"] = ",".join(r["state"] for r in json.load(open(led, encoding="utf-8"))["rows"]) if os.path.exists(led) else "no ledger"
        else:
            arg = {"gate": ["gate", os.path.join(d, "branch"), os.path.join(d, "out")], "send": ["send", os.path.join(d, "full")],
                   "book": ["book", os.path.join(fx, "sample_ledger.json")]}[JOB]
            _record(scenario, lambda: sys.exit(SMP.main(arg)))
            results[-1]["action"] = {"gate": lambda: str(os.path.exists(os.path.join(d, "out", "gate.json"))), "send": lambda: str(len(os.listdir(os.path.join(os.environ["WI_WORK"], "_drive")))),
                                     "book": lambda: str(len([r for r in st.rows("Cost_Log") if r.get("episode_id") == "SMP1001"]))}[JOB]()
    else:
        if scenario == "previewdecide": st.append("Script_Previews", [{"draft_id": "DRAFT20261206", "status": "DRAFT"}])      # his tap on an open draft
        if scenario == "prready":                           # a pull request run, as Checks passes it (the mail itself is fake)
            os.environ.update(GH_REPO="o/r", PR_NUMBER="41", PR_TITLE="A test change", PR_URL="https://github.com/o/r/pull/41")
        cli(scenario, *json.loads(os.environ["JOB_COMMANDS"])[scenario])
json.dump(results, open(OUT, "w"))
'''


def _jobs():
    """{(file, job): job} of every job with a pip line written by hand (a requirements.txt line and the torch index line are not hand-written lines)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        for n, j in (yaml.safe_load(open(f, encoding="utf-8")).get("jobs") or {}).items():
            if _lines(j): out[(os.path.basename(f), n)] = j
    return out


def _lines(job):
    found = []
    for s in job.get("steps", []):
        for seg in re.findall(r"pip install([^&;|\n#]*)", str(s.get("run", ""))):
            if "requirements" not in seg and "--index-url" not in seg: found.append(seg)
    return found


def _pip_line(job):
    """The packages of the job's FIRST hand-written pip line: the one its first commands run under (preprod's look runs before requirements.txt)."""
    return [re.match(r"[A-Za-z0-9_.\-]+", t).group(0).lower() for t in shlex.split(_lines(job)[0]) if not t.startswith("-") and t != ":all:"]


def _allowed(packages):
    missing = [p for p in packages if p not in PIP_IMPORTS]
    assert not missing, f"name the import names of {missing} in PIP_IMPORTS"
    return sorted({m for p in packages for m in PIP_IMPORTS[p]} | set(SYSTEM))


def _run(wf_job, packages, tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k not in ("SHEET_ID", "G_REFRESH", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "WI_CRASH_FILE", "GITHUB_OUTPUT",
                                                             "DASH_PAYLOAD", "WA_PAYLOAD", "GH_REPO", "PR_NUMBER")}
    env.update(WI_FAKE="1", WI_SMALL="1", WI_WORK=str(tmp_path / "work"), PYTHONUTF8="1", JOB_COMMANDS=json.dumps(COMMAND))
    out = tmp_path / "out.json"
    p = subprocess.run([sys.executable, "-c", DRIVER, json.dumps(_allowed(packages)), wf_job[0], wf_job[1], str(out), json.dumps(SCENARIOS[wf_job])], cwd=ROOT,
                       env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert out.exists(), p.stdout[-3000:] + p.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8")), p.stdout + p.stderr


def _red(results, log):
    bad = [f"{r['scenario']}: {r['blocked'] or r['error']}" for r in results if r["blocked"] or "No module named" in r["error"]]
    bad += [line.strip()[:200] for line in log.splitlines() if "No module named" in line]
    return bad


def test_every_job_with_a_hand_written_pip_line_is_run_or_named():
    jobs = set(_jobs())
    assert jobs == set(SCENARIOS) | set(NOT_RUN), f"each job with a hand-written pip line is run here or named in NOT_RUN: {sorted(jobs ^ (set(SCENARIOS) | set(NOT_RUN)))}"
    assert not set(SCENARIOS) & set(NOT_RUN)


def test_every_job_imports_only_its_own_pip_line(tmp_path):
    jobs = _jobs(); red = {}
    for wf_job in sorted(SCENARIOS):
        results, log = _run(wf_job, _pip_line(jobs[wf_job]), tmp_path / "_".join(wf_job))
        assert [r["scenario"] for r in results] == SCENARIOS[wf_job], (wf_job, results)
        if _red(results, log): red[wf_job] = _red(results, log)
        errors = [r for r in results if r["error"]]
        assert not errors, (wf_job, errors)
        if wf_job == ("pipeline.yml", "tick"):
            acts = {r["scenario"]: r["action"] for r in results}
            assert acts["paused"] == "paused" and acts["nothing_to_start"] == "busy" and acts["video_may_start"] == "produce", acts      # each path was really run
            assert acts["short_due"] == "short started", acts
        if wf_job[0] == "preprod.yml":                      # the armed looks really priced Part 2, both ways (salvo.part2_fits -> governor.month_fit)
            acts = {r["scenario"]: r["action"] for r in results}
            assert acts["look_armed_this_month"] == "this month" and acts["look_armed_next_month"] == "next month", (wf_job, acts)
        if wf_job == ("pipeline.yml", "release"):           # LONG L7: the release really ran to its end
            assert [r["action"] for r in results] == ["LIVE"], results
        if wf_job[0] == "free_motion.yml": assert [r["action"] for r in results] == ["pass"], results      # the three clips really came home
        if wf_job[0] == "sample.yml":                       # M0: each sample job really ran to its end (gate.json written, one private file, four cost rows, three items paid)
            assert [r["action"] for r in results] == [{"gate": "True", "send": "1", "book": "4", "buy": "paid,paid,paid"}[wf_job[1]]], (wf_job, results)
        if wf_job == ("research.yml", "run"):               # finish-7dec 6: the new picture model's test really ran (drift._draw imports PIL)
            assert "gem_image" in {r["scenario"]: r["action"] for r in results}["research_new_models"].split(","), results
    assert not red, red


def test_a_package_taken_out_of_the_tick_line_is_caught(tmp_path):
    """The guard's own broken form: the tick's line without the package its un-paused path needs is red, naming the module and the line."""
    line = [p for p in _pip_line(_jobs()[("pipeline.yml", "tick")]) if p != "opencv-python-headless"]
    results, log = _run(("pipeline.yml", "tick"), line, tmp_path)
    bad = _red(results, log)
    assert bad and any("cv2" in b for b in bad), bad
