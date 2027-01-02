"""Repair bot: on a crashed job, sends the traceback and the failing file to the model, checks the fixed file with Plan Guard and the offline rehearsal, and opens a pull request. See docs/CURRENT/SYSTEM.md."""
import html, os, re, sys, subprocess, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import prompts as P
from whatifs import machine_time as MT          # PR10 R5 (M3): outside the room check's try

SECRET_ENVS = ("G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH", "G_REFRESH_DRIVE", "G_REFRESH_YT", "G_REFRESH_MAIL", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "PEXELS_KEY", "META_PAGE_KEY",
               "SHEET_ID", "GH_TOKEN", "GITHUB_TOKEN", "OWNER_EMAIL",
               "WA_TOKEN", "WA_PHONE_ID", "WA_WABA_ID", "OWNER_WA", "GH_MERGE_TOKEN", "WA_RELAY_KEY", "CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN",
               "AA_API_KEY", "CC_OAUTH_TOKEN")      # AF-L7b (M6): every key the workflows hold stays out of the model-written code's tests
# v8.3: files that guard money, quality and publishing are NEVER merged automatically, whatever the setting says: the owner (or Claude, with the owner) reads the change first.
PROTECTED = ("whatifs/acting.py", "whatifs/calls.py", "whatifs/recipes.py", "whatifs/qc.py", "whatifs/reachhelps.py", "whatifs/storyclear.py", "whatifs/freepics.py", "whatifs/enddates.py", "whatifs/org/look.py", "whatifs/org/repairs.py", "whatifs/governor.py", "whatifs/handback.py", "whatifs/postpage.py", "whatifs/fixes.py", "whatifs/publish.py", "whatifs/episode.py", "whatifs/core.py", "whatifs/models.py",
             "whatifs/checkpoint.py", "whatifs/preflight.py", "whatifs/manage.py", "whatifs/cellmoves.py", "whatifs/dollar.py", "whatifs/takeback.py", "tools/plan_guard.py", "tools/repair.py", "whatifs/playbook.py",
             "whatifs/tts_gemini.py", "whatifs/premise.py", "whatifs/craft.py", "whatifs/preview.py",
             "whatifs/immersion.py", "whatifs/room.py", "whatifs/lookalike.py",
             "whatifs/org/palace.py", "whatifs/org/schemas.py", "whatifs/org/memos.py", "whatifs/org/registry.py", "whatifs/org/runner.py", "whatifs/org/wraps.py",
             "whatifs/org/levers.py", "whatifs/org/execute.py", "whatifs/builds.py", "whatifs/org/rnd.py", "whatifs/org/board.py", "whatifs/org/council.py", "whatifs/org/cite.py", "whatifs/org/canon.py", "whatifs/org/audience.py", "whatifs/org/inside.py", "whatifs/path.py", "whatifs/org/layman.py", "whatifs/org/floor.py", "whatifs/org/verdicts.py", "whatifs/maker.py", "whatifs/story.py", "whatifs/formats.py", "whatifs/org/shortseat.py", "whatifs/shorts2.py",
             "whatifs/contract.py", "whatifs/truth.py", "whatifs/ladder.py", "whatifs/release.py", "whatifs/opening.py", "whatifs/clips.py", "whatifs/costguard.py", "whatifs/motion.py", "whatifs/stock.py", "whatifs/scoreboard.py", "whatifs/org/finance.py", "whatifs/org/strategy.py", "whatifs/org/risk.py", "whatifs/org/desk.py", "whatifs/org/salvo.py", "whatifs/org/psyche.py", "whatifs/hdgate.py", "whatifs/drawn.py", "whatifs/scenes.py",      # v8.11: Kling placement and the model routing / ship-the-best gates      # v8.10: the new paid call (TTS) and the new quality gates
             "whatifs/machine_time.py", "tools/tree_seen.py", "tools/bitten.py",      # PR10 R2: the machine-time count and the tested-tree proof
             "whatifs/repairread.py", "whatifs/facts.py", "whatifs/lessons.py", "whatifs/levelexam.py", "whatifs/proof.py",      # K1 (30 Dec 2026): the second reader of a repair that would go live by itself (and builds.py, models.py, costguard.py, fakes.py above)
             # desk I1 (22 Dec 2026): what judges, buys and publishes a Short today - the door to the public and its judges, the text and file gates, the sellers and samples, the counts, his money tap
             "whatifs/publicdoor.py", "whatifs/filmjudge.py", "whatifs/stillsproof.py", "whatifs/topicgate.py", "whatifs/topickinds.py", "whatifs/longcold.py", "whatifs/stranger.py", "whatifs/shortab.py", "whatifs/shorthook.py", "whatifs/slop.py",
             "whatifs/similarity.py", "whatifs/launch.py", "whatifs/specials.py", "whatifs/spinoff.py", "whatifs/push.py", "whatifs/makeup.py", "whatifs/settle.py", "whatifs/allin.py", "whatifs/sellers.py", "whatifs/skins.py", "whatifs/daytwo.py", "whatifs/marketeye.py", "whatifs/loudcover.py", "whatifs/baitclip.py", "whatifs/besidehit.py", "whatifs/wave.py",
             "whatifs/meta_keys.py", "whatifs/enddates.py", "whatifs/samples.py", "whatifs/samplekinds.py", "whatifs/eleven.py", "whatifs/drift.py", "whatifs/judgenext.py", "whatifs/filmmodels.py", "whatifs/families.py",
             # Job 63 (24 Dec 2026): what tests/test_job63_repairs.py COMPUTES from the source (PAYS below): every file in whatifs/ that buys, holds a price or a ceiling,
             # writes to the public, deletes, judges a film or reads a key
             "whatifs/anim.py", "whatifs/badrule.py", "whatifs/bakeoff.py", "whatifs/beat.py", "whatifs/beside.py", "whatifs/breakout.py", "whatifs/caretaker.py", "whatifs/carousel.py", "whatifs/cli.py", "whatifs/clickrules.py", "whatifs/clipsound.py",
             "whatifs/cloud_motion.py", "whatifs/cloud_pictures.py", "whatifs/cloud_stage.py",
             # the long film of the stage (26 Dec 2026): who writes, draws, checks and sends it; every file of the drawer (whatifs/stage/) is one of them too: guards() below
             "whatifs/comiccheck.py", "whatifs/comicfig.py", "whatifs/comicfilm.py", "whatifs/kit3d.py", "whatifs/hourfilm.py", "whatifs/ideaproof.py", "whatifs/makingof.py", "whatifs/comicidea.py", "whatifs/comicshots.py", "whatifs/comicstage.py", "whatifs/comicwrite.py", "whatifs/ownscene.py", "whatifs/storylife.py", "whatifs/stagejob.py", "whatifs/stagerows.py", "whatifs/stagewrite.py",
             "whatifs/coldstart.py", "whatifs/community.py", "whatifs/dash.py", "whatifs/doctor.py", "whatifs/enforce.py",
             "whatifs/engage.py", "whatifs/facts_watch.py", "whatifs/fakes.py", "whatifs/feeling.py", "whatifs/firstrun.py", "whatifs/format_engine.py", "whatifs/freemotion.py", "whatifs/googleprices.py",
             "whatifs/hooks.py", "whatifs/hours.py", "whatifs/joinfilm.py", "whatifs/judgejob.py", "whatifs/leavelook.py", "whatifs/lifetime.py", "whatifs/living.py", "whatifs/lookfirst.py", "whatifs/looks.py", "whatifs/media.py", "whatifs/notdone.py",
             "whatifs/notify.py", "whatifs/observatory.py", "whatifs/occasions.py", "whatifs/org/appetite.py", "whatifs/org/audit.py", "whatifs/org/craftbook.py", "whatifs/org/duties.py",
             "whatifs/org/exam.py", "whatifs/org/learning.py", "whatifs/outbook.py", "whatifs/outlier_lab.py", "whatifs/owner_brief.py", "whatifs/packaging.py", "whatifs/reach.py",
             "whatifs/remake.py", "whatifs/render.py", "whatifs/replan.py", "whatifs/research.py", "whatifs/room2.py", "whatifs/scout.py", "whatifs/seedbook.py", "whatifs/seo.py", "whatifs/setfilm.py", "whatifs/setjudge.py", "whatifs/setplan.py",
             "whatifs/sheets.py", "whatifs/silence.py", "whatifs/smallproof.py", "whatifs/steward.py", "whatifs/storycold.py", "whatifs/storycover.py", "whatifs/storydraw.py",
             "whatifs/stagefilm.py", "whatifs/storydirect.py", "whatifs/storyfind.py", "whatifs/storylife.py", "whatifs/storymarks.py", "whatifs/storymask.py", "whatifs/storypics.py", "whatifs/storyrun.py", "whatifs/storyshort.py", "whatifs/storytake.py", "whatifs/storyview.py", "whatifs/storyvoice.py",
             "whatifs/storywords.py", "whatifs/topicroad.py", "whatifs/touches.py", "whatifs/turns.py", "whatifs/unwatched.py", "whatifs/paintbuy.py", "whatifs/earlylook.py", "whatifs/oldnew.py", "whatifs/eyemend.py", "whatifs/onestart.py", "whatifs/paintalive.py", "whatifs/paintplan.py", "whatifs/cloud_paint.py", "whatifs/paintcut.py", "whatifs/paintfilm.py", "whatifs/worlds.py", "whatifs/yardstick.py", "whatifs/viewer.py", "whatifs/viewers.py", "whatifs/voiceheard.py", "whatifs/voice.py",
             "whatifs/voice_lab.py", "whatifs/voice_trial.py", "whatifs/wa.py", "whatifs/storypiece.py",
             # 26 Dec 2026: the ten laws a film's paper is held to, and every drawing file of our own stage (it makes the film the public sees)
             "whatifs/musicmade.py", "whatifs/scenedirector.py", "whatifs/stagesound.py",      # K38 (31 Dec 2026): a film's own music is bought from Google; its scene director's money rule
             "whatifs/supervisor.py",      # K52 (31 Dec 2026): the script supervisor's one paid ask and its sum
             "whatifs/filmlaws.py", "whatifs/longlearn.py", "whatifs/scenecut.py", "whatifs/ownshort.py",
             # 29 Dec 2026, the last update: each asks or reads a price, a judge or the Sheet (test_job63_repairs computes it from PAYS): first-try book, what a thing costs today, the retelling ask, the viewers' names (one judge ask), the real bill, the sellers' prices, the seven-day follow
             "whatifs/firsttry.py", "whatifs/realprice.py", "whatifs/retell.py", "whatifs/names.py", "whatifs/realbill.py", "whatifs/sellerprices.py", "whatifs/follow7.py",
             # 30 Dec 2026: the story told whole and the flowing scenes ask a paid model (comicwrite.ask_read); the scenes buy the Short's paintings too
             "whatifs/telling.py", "whatifs/flowplan.py",
             # 1 Jan 2027, found by the wide run: each of today's files that asks, buys, prices or judges (test_job63_repairs computes it from PAYS): the repairer never lets one of them go live by itself
             "whatifs/beforevoice.py", "whatifs/coverquiet.py", "whatifs/falbill.py", "whatifs/filmteaser.py", "whatifs/handfilm.py", "whatifs/nextpaper.py", "whatifs/ownmove.py", "whatifs/scenemend.py", "whatifs/shotjump.py", "whatifs/voiceear.py", "whatifs/wholemove.py", "whatifs/whowatches.py", "whatifs/worse.py",
             "whatifs/kit3d.py", "whatifs/kitgrow.py",      # 2 Jan 2027: the 3D road asks a paid writer and a paid eye; the counter and the stops stand in them, and no repair of them goes in by itself
             "whatifs/filefix.py", "whatifs/newpainter.py",      # the last update: the one reads the finished file's judge, the other asks and prices a new painter
             "whatifs/flagged.py",      # a passage the voice would not say: it asks the writer for other words
             "whatifs/finish.py",      # the finishing look: it runs on the paid machines beside the drawing (test_job63_repairs computes it from PAYS)
             "whatifs/stage/actions.js", "whatifs/stage/face.js", "whatifs/stage/figure.js", "whatifs/stage/figure_batch.js", "whatifs/stage/figure_hair.js", "whatifs/stage/film.js",
             "whatifs/stage/ink.js", "whatifs/stage/insert.js", "whatifs/stage/kitchen.js", "whatifs/stage/look.js", "whatifs/stage/motion.js",
             "whatifs/stage/mouth.js", "whatifs/stage/paper.js", "whatifs/stage/people.js", "whatifs/stage/place_airport.js", "whatifs/stage/place_bedroom.js", "whatifs/stage/place_bus.js", "whatifs/stage/place_canteen.js",
             "whatifs/stage/place_coffee.js", "whatifs/stage/place_field.js", "whatifs/stage/place_hall.js", "whatifs/stage/place_hill.js", "whatifs/stage/place_kitchen.js",
             "whatifs/stage/place_mayor.js", "whatifs/stage/place_office.js", "whatifs/stage/place_park.js", "whatifs/stage/place_square.js", "whatifs/stage/place_street.js",
             "whatifs/stage/shapes.js", "whatifs/stage/sheet.js", "whatifs/stage/shot.js", "whatifs/stage/split.js", "whatifs/stage/stock.js", "whatifs/stage/things.js", "whatifs/stage/things_big.js", "whatifs/stage/things_mayor.js",
             "whatifs/stage/animals.js", "whatifs/stage/chroma.js", "whatifs/stage/duo.js", "whatifs/stage/law.js", "whatifs/stage/lawcheck.js", "whatifs/stage/moves_look.js", "whatifs/stage/people_crowd.js", "whatifs/stage/props.js", "whatifs/stage/things_look.js", "whatifs/stage/timing.js",
             "whatifs/stage/cover.js", "whatifs/stage/light.js", "whatifs/stage/lightcheck.js", "whatifs/stage/own.js", "whatifs/stage/own_example.js", "whatifs/stage/place_runway.js", "whatifs/stage/rope.js",
             "whatifs/stage/portrait.js", "whatifs/stage/things_film1.js", "whatifs/stage/wears_look.js", "whatifs/stage/alive.js", "whatifs/stage/skins.js", "whatifs/stage/skinplan.js", "whatifs/stage/headplan.js", "whatifs/stage/headbig.js", "whatifs/stage/painted.js", "whatifs/stage/own_rush.js", "whatifs/stage/own_shove.js")
RISKY = [r"\brequests\.", r"\burllib", r"\bsocket\b", r"\bhttp\.client", r"os\.environ", r"\benv\(", r"\bsubprocess\b", r"os\.system",
         r"\beval\(", r"\bexec\(", r"__import__", r"shutil\.rmtree", r"os\.remove", r"https?://", r"base64", r"pickle"]
# Job 63 (24 Dec 2026): what makes a file one that never goes live by itself - the same signs on a whole file (the list above) and on a repair's added lines
PAYS = {"buys": r"\bcost\(|\bfal_\w+\(|\bask\(|requests\.(?:post|put|patch|delete)\b|\bfal\.",
        "a price or a ceiling": r"\b[A-Z][A-Z0-9_]*(?:_INR|_USD|PRICE|BUDGET|CEILING|SPEND)[A-Z0-9_]*\b|\bPRICE_[A-Z0-9_]+",
        "writes to the public": r"youtube/v3|googleapis\.com/upload|commentThreads|videos\.insert|graph\.facebook|\bupload\w*\(|\bpublish\.\w+\(",
        "deletes": r"os\.remove|os\.unlink|\.unlink\(|rmtree|os\.rmdir|requests\.delete|\.delete\(|['\"]DELETE['\"]",
        "judges a film": r"\bfilmjudge\b|\b\w*judge\w*\s*\(",
        "reads a key": r"os\.environ|\bgetenv\(|['\"](?:" + "|".join(SECRET_ENVS) + r")['\"]"}
REACH = r"importlib|import_module|__import__|sys\.modules|\bsetattr\(|\bdelattr\(|\bglobals\(\)|\bcompile\(|ctypes|write_text|write_bytes|os\.(?:rename|replace|chmod|link|symlink)|\bshutil\.|open\([^)]*['\"][wax]"

def code_only(src):
    """The source without its comments (a word in a comment buys nothing)."""
    import io, tokenize
    rows = str(src or "").split("\n")
    try:
        for t in tokenize.generate_tokens(io.StringIO(str(src or "")).readline):
            if t.type == tokenize.COMMENT: r, c = t.start; rows[r - 1] = rows[r - 1][:c]
    except Exception: return str(src or "")
    return "\n".join(rows)

def pays(src):
    """The kinds of PAYS this code shows ([] = none)."""
    c = code_only(src); return [k for k, rx in PAYS.items() if re.search(rx, c)]

def guards(rel, src=None):
    """Job 63: never live by itself - on PROTECTED, or a file of whatifs/ whose own source pays (a file of next year that nobody listed yet)."""
    rel = str(rel or "").replace("\\", "/")
    if rel in PROTECTED or rel.startswith("whatifs/stage/"): return True      # the stage's own files decide how a film looks
    if src is None and rel.startswith("whatifs/") and rel.endswith(".py"):
        try: src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        except OSError: return False
    return bool(src and rel.startswith("whatifs/") and pays(src))

# Job 99 (1 Jan 2027): the names on PROTECTED in two lists. LIST B: the files that write, paint, move, sound and cut a film, each with its reason. With cell REPAIR_FILM_FILES_H above 0, a green, clean repair of one
# of them may go in by itself after so many hours (whatifs/builds.py _film_look). LIST A: every other name on PROTECTED, and any file nobody sorted; it waits for his Merge for ever. No file that learns stands on
# list B: each of them asks a judge or reads a price. A file of list B whose own source buys, holds a price, publishes, reads a key or judges a film counts as list A (film_file).
LIST_B = {
    "whatifs/comicfig.py": "paints: a comic figure put together from drawn pieces and moved by code",
    "whatifs/comicshots.py": "cuts: the rows of shots on the voice's clock become the silent film",
    "whatifs/drawn.py": "paints: a scene drawn by code, laid out and timed",
    "whatifs/finish.py": "paints: the finishing light, colour and lines of a painted scene",
    "whatifs/motion.py": "moves: where a film's moving seconds stand (seconds, not money)",
    "whatifs/paintcut.py": "cuts: a painted film's upright Shorts, recomposed by code",
    "whatifs/path.py": "moves: the camera's path through an act",
    "whatifs/render.py": "cuts: the segments joined against the narration clock",
    "whatifs/stagerows.py": "writes: the one form of a shot row of our stage",
    "whatifs/storyvoice.py": "sounds: a story film's voices and its clock (the voice it buys is bought elsewhere)",
    "whatifs/opening.py": "cuts: a long film opens on its Short's kept footage",
}
LIST_A = tuple(p for p in PROTECTED if p not in LIST_B)
A_KINDS = ("buys", "a price or a ceiling", "writes to the public", "reads a key", "judges a film")

def film_file(rel, src=None):
    """Job 99: is rel a file of list B whose own source (src, else the file on disk) buys nothing, holds no price, publishes nothing, reads no key and judges no film? Every other file counts as list A."""
    rel = os.path.normpath(str(rel or "")).replace("\\", "/")
    if rel not in LIST_B: return False
    if src is None:
        try: src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        except OSError: return False
    return not set(pays(src)) & set(A_KINDS)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLL_S = 60          # PR10: seconds between two looks at the repair branch's Checks run (_suite_green)
# PR10 R8 (S3): the files this job itself runs after the model's file is written - Plan Guard, the truth registry it runs by path, and every repo file
# those import (tests/test_pr10_machine_time.py computes this list from the imports). The API route never repairs them: model-written code would run
# here beside the job's token. The Claude Code route builds in its own job and is not limited by this list.
RUN_BY_THE_JOB = ("tools/plan_guard.py", "whatifs/truth.py", "whatifs/core.py", "whatifs/__init__.py")

def _setting(key, default):
    """Read a Settings-tab cell (needs the Sheet keys); falls back to the env/default if the Sheet can't be read."""
    try:
        if os.environ.get("SHEET_ID"):
            from whatifs.core import S
            v = str(S(key)).strip()
            if v: return v
    except Exception as e: print("settings read failed:", str(e)[:120])
    return os.environ.get(key, default)

def _new_risky(old, new):
    """Patterns that appear more often in the fixed file than in the original = new reach to network/keys/shell."""
    return [p for p in RISKY if len(re.findall(p, new)) > len(re.findall(p, old))]

def _clean_env(**extra):
    e = {k: v for k, v in os.environ.items() if k not in SECRET_ENVS}
    e.update(extra); return e

DRILL = "tools/drill.py"          # REPAIR_PROOF: the one fault repaired in his pause - only Keep Alive's box runs that file, started by hand with a typed word
ATTEMPT = "repair attempt "          # AF-L7b (ruling H2, 'also true'): the Run_Log row written before each paid repair call

def _recent_repairs(days=7):
    """The week's repairs: the larger of the Repair pull requests and the paid repair calls (Run_Log's ATTEMPT rows) - a rewrite the tests
    discard opens no pull request, but its call was paid, so it counts toward the cap too."""
    return max(_recent_prs(days), _recent_attempts(days))

BOT_TITLE = re.compile(r"Repair (?:whatifs|tools)/|\[repair\]")      # desk I1: this bot's own pull requests and the builder's - GitHub's search also finds every other change with "repair" in its title

def _recent_prs(days=7):
    try:
        out = subprocess.run(["gh", "pr", "list", "--state", "all", "--search", "Repair in:title", "--json", "createdAt,title", "--limit", "50"],
                             capture_output=True, text=True).stdout
        import datetime as dt
        cut = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=days)
        return sum(1 for x in json.loads(out or "[]") if BOT_TITLE.match(str(x.get("title") or "")) and dt.datetime.strptime(x["createdAt"][:19], "%Y-%m-%dT%H:%M:%S") > cut)
    except Exception: return 0

def _recent_attempts(days=7, sig="", began=False):
    """Run_Log's ATTEMPT rows; began=True: without those whose builder never said a word (builds.never_began, by the bill the row ends with)."""
    try:
        from whatifs import core
        import datetime as dt
        cut = core.iso(core.now_utc() - dt.timedelta(days=days))
        from whatifs.builds import never_began
        return sum(1 for r in core.store().rows("Run_Log") if str(r.get("message", "")).startswith(ATTEMPT + sig) and str(r.get("ts", "")) > cut and not (began and never_began(str(r["message"]).partition(" bill ")[2])))
    except Exception: return 0

BACK_MOST, BACK_DAYS = 3, 90          # L66 (25 Dec 2026): so often the same fault may be repaired within so many days (builds.py holds the same two)

def _earlier(sig):
    """What was done about this very fault in BACK_DAYS days: {"tries": how many repairs, "fresh": one was started within 7 days, "prs": its pull requests, newest first}. Never raises."""
    import datetime as dt
    from whatifs import core
    now = core.now_utc(); tries = fresh = 0; prs = []
    try:
        core.store().rows("Run_Log"); tries, fresh = _recent_attempts(BACK_DAYS, sig), _recent_attempts(7, sig, began=True)          # desk I1: a repair already started for it - its pull request may be an hour away, or never come
    except Exception as e: print("the repairs started before were not read:", str(e)[:120])
    try:
        out = subprocess.run(["gh", "pr", "list", "--state", "all", "--search", sig + " in:body", "--json", "number,url,state,title,mergedAt,createdAt", "--limit", "5"], capture_output=True, text=True).stdout
        cut = core.iso(now - dt.timedelta(days=BACK_DAYS)); prs = sorted((p for p in json.loads(out or "[]") if str(p.get("createdAt") or core.iso(now)) > cut), key=lambda p: str(p.get("createdAt") or ""), reverse=True)
    except Exception as e: print("the earlier repairs were not read at GitHub:", str(e)[:120])
    harm = []
    try:
        from whatifs.repairread import harms; harm = harms(sig)          # K1: what the second reader found in its earlier repairs (the tick closed them)
    except Exception as e: print("what the second reader found was not read:", str(e)[:120])
    return {"tries": max(tries, len(prs)), "fresh": bool(fresh), "prs": prs, "harm": harm}

def _not_again(e):
    """Why this fault is not repaired now, "" = it is. "soon" = nothing is said: its change is on its way or has its own card."""
    from whatifs import core
    links = ", ".join(str(p.get("url")) for p in e["prs"] if p.get("url")); last = (e["prs"] or [{}])[0]; went = core.parse_iso(last.get("mergedAt")) if last.get("mergedAt") else None
    if last.get("state") == "OPEN": return "soon" if e["fresh"] else f"a fault is back whose repair waits for your Merge: {links}"
    if went and (core.now_utc() - went).total_seconds() < 6 * 3600: return "soon"          # no job runs longer than that: this one may have begun before the change was in
    if e["tries"] >= BACK_MOST:
        return "soon" if e["fresh"] and not went else (f"the same fault was repaired three times in {BACK_DAYS} days and is back, so the pipeline does not try again by itself: you are needed, to have its cause found by a coding assistant, "
                                                      "who has to see what was tried" + (f": {links}" if links else ""))
    if last.get("state") == "CLOSED" and [str(n) for n, _ in e.get("harm") or ()] == [str(last.get("number"))]: return ""      # K1: its one repair was found harmful and closed by the tick: it is repaired once more, told why (_shown)
    return "soon" if e["fresh"] and not went else ""

def _same_error_recently(sig): return bool(_not_again(_earlier(sig)))

def _shown(e):
    """The earlier repairs of this fault for the one who repairs it now, "" = there is none: where they are and what the newest two changed."""
    if not e["tries"]: return ""
    out = ["THIS FAULT CAME BACK: it was repaired before and the repair did not hold. Do not make the same change again; find why it did not hold and mend the cause."]
    for p in e["prs"]:
        d = ""
        if len(out) < 3:
            try: d = str(subprocess.run(["gh", "pr", "diff", str(p["number"])], capture_output=True, text=True).stdout or "")
            except Exception as x: print("an earlier repair was not read:", str(x)[:120])
        out.append(f"{str(p.get('url'))[:120]} ({str(p.get('state')).lower()}): {str(p.get('title') or '')[:80]}" + (f"\n{d[:600]}" if d else ""))
    out[1:1] = [f"A SECOND READER FOUND HARM in its repair #{n}, so that repair was not let in: {why[:300]}. Do not do that again." for n, why in (e.get("harm") or [])[-2:]]      # K1: what the second reader found, before the cut
    return "\n".join(out)[:1900] + "\n"

FILM_JOBS = ("Pipeline", "Films", "Stage", "Own movement", "3D kit")      # 24 Dec 2026: the tick, which starts and posts every film, the job that makes the Shorts, and (K45) the machines that draw them: a crash of one of them stops the films (builds.STOPS_FILMS)

# every other workflow, and why the bot does not hear it (repair.yml's list and this one hold all of them: tests/test_k45_stage_repair.py)
_BY_HAND = "a person starts it by hand and watches it; no film waits for it"
_TAP = "his tap's own job: what he tapped is kept and done again by the Pipeline's owner_inbox, which is heard"
_UNUSED = "no longer used; a person alone starts it"
NOT_HEARD = {
    "Repair Bot": "itself: a loop; its own last step tells him when it stops",
    "Claude build": "the builder the repair starts: a loop; its report job tells him",
    "Checks": "a red run is a verdict on a change, never a fault of the pipeline",
    "Calibrate the film judge": "a red run is the exam's verdict on a judge, which the pipeline tells him",
    "Dashboard action": _TAP, "WhatsApp": _TAP,
    "Merge change": "his own tap to merge: he sees its answer on the page he tapped",
    "Restore code": "runs on a person's own upload of code, who watches it",
    "Art in": _BY_HAND, "Model bake-off": _BY_HAND, "Floor kit": _BY_HAND, "Free motion proof": _BY_HAND, "Google Sign-in (one time)": _BY_HAND,
    "Research Brief": _BY_HAND, "Sample": _BY_HAND, "Upload check": _BY_HAND, "WhatsApp setup": _BY_HAND,
    "Script Preview (no longer used)": _UNUSED, "Cast sheets (no longer used)": _UNUSED, "Voice Lab (no longer used)": _UNUSED}

STAGE_SEEN = "stage fault seen "      # Run_Log: a fault of the drawing job met once

def _stage_calls(sig):
    """The drawing job is started again by the film itself (stagejob.STARTS), so a repair is asked only when this fault was met before in 7 days, or the
    last start left the film without its scenes (stagejob.LAST_START, 3 hours) and it is held for it. An unread log = asked, as for any job."""
    import datetime as dt
    try:
        from whatifs import core, stagejob as SJ
        now = core.now_utc(); rows = [(str(r.get("ts", "")), str(r.get("message", ""))) for r in core.store().rows("Run_Log")]
        seen = any(t > core.iso(now - dt.timedelta(days=7)) and m.startswith(STAGE_SEEN + sig) for t, m in rows)
        held = any(t > core.iso(now - dt.timedelta(hours=3)) and m.startswith(SJ.LAST_START) for t, m in rows)
        if not seen: core.log(STAGE_SEEN + sig); core.flush_log()
    except Exception as e: print("the drawing job's earlier faults were not read:", str(e)[:120]); return True
    return seen or held

DONE, LEFT = [("Done", "OK")], "nothing is changed"      # his card's one button and what his silence does (23 Dec 2026)

def main_failed(why, key=""):
    """desk I1: a repair that did not come off, or a repair job that broke itself, is told to him ONCE - one message a failed run (or a `key`) in 7 days.
    The words name the job, the reason and the page a coding assistant can read. Never raises."""
    try:
        from whatifs import core, notify as NT
        why = html.escape(core.scrub(why), quote=False)      # it can carry the builder's own last words (claude-build.yml, step why)
        run = os.environ.get("RUN_ID", ""); key = f"repair_failed|{key or run}"; repo = os.environ.get("GH_REPO", "")
        old = [core.parse_iso(r.get("created")) for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == key]
        if any(t and (core.now_utc() - t).total_seconds() < 7 * 86400 for t in old): return
        page = f"https://github.com/{repo}/actions/runs/{run}" if repo and run else ""
        NT.mail("repair_waiting", f"Not repaired: {os.environ.get('WF_NAME') or 'a job of the pipeline'}", f"<p>{why[:1].upper() + why[1:]}. Nothing was changed.</p>"
                + (f"<p>To have it mended, give this page to a coding assistant: <a href='{page}'>{page}</a></p>" if page else ""), buttons=DONE, default=LEFT, dedupe_key=key)
    except Exception as e: print("he was not told:", str(e)[:120])

def main_moved(how, sha):
    """The read of 22 Dec (R2): code reached main while a build was at work, and no person's Merge put it there (`how` "moved"), or GitHub did not say who
    did ("unread"). An ALARM of his, never a quiet line; claude-build.yml's job `report` runs this from the code main had BEFORE the builder. Never raises."""
    try:
        from whatifs import notify as NT
        page = f"https://github.com/{os.environ.get('GH_REPO', '')}/commit/{sha}"
        what = ("The pipeline's code was changed without your Merge: the change reached main while a repair or a build was being made, and GitHub names no person who put it there. " if how == "moved" else
                "The pipeline's code changed while a repair or a build was being made, and GitHub did not say who changed it. If you tapped Merge in that time, nothing is wrong. If you did not, act on it. ")
        NT.send("pipeline_stop", what + f"The next run uses it; nothing was taken back by itself. Tap Pause, then give this page to a coding assistant, to keep the change or take it back: {page}",
                tier="now", urgent=True, dedupe_key=f"pipeline_stop|main|{sha}")
    except Exception as e: print("he was not told:", str(e)[:120])

def _paused():
    """The read of 22 Dec (R1): why no repair is bought now, or "" when he has it running. Read fresh from his Sheet; a pause that cannot be read counts as paused."""
    try:
        from whatifs import core
        if not (core.FAKE or core.env("SHEET_ID")): raise RuntimeError("no Sheet to read")
        core.settings(refresh=True)
        held, bad = core.pause_state()
        if bad: raise ValueError(f"{bad[0]} cannot be read")
        return "the pipeline is paused, so no repair is paid for now; if the fault is still there after your Resume, it is repaired then" if held else ""
    except Exception as e: print("the pause was not read:", str(e)[:120]); return "it could not be read whether the pipeline is paused, so no repair is paid for now"

def _red_before():
    """desk I1: was the run of the same job before this one red too? Unread = no."""
    try:
        out = subprocess.run(["gh", "run", "list", "--workflow", os.environ.get("WF_NAME", ""), "--branch", "main", "--status", "completed", "--limit", "2", "--json", "conclusion"], capture_output=True, text=True).stdout
        return [x.get("conclusion") for x in json.loads(out or "[]")] == ["failure", "failure"]
    except Exception: return False

def _ahead(err):
    """THE CALENDAR (22 Dec 2026): the monthly look (lookahead.yml) found a day still to come on which our own checks fail. He is told, once for each day and
    find, and nothing is bought: a repair is proven on today's clock, which does not show this fault. A look that could not be made is told the second time."""
    job = os.environ.get("WF_NAME", ""); day = re.search(r"^LOOK AHEAD (\d{4})-(\d\d)-(\d\d)$", err, re.M); bad = re.findall(r"^(?:FAILED|ERROR) (.+)$", err, re.M)
    if bad and (gone := [b for b in bad if b.startswith("a library of constraints.txt")]):      # 1 Jan 2027: nothing stands still, the machines take the newest one inside our bounds meanwhile
        main_failed(f"{gone[0]}. The machines take the newest one in its place meanwhile, which nobody has proven. tools/lock.py make writes the list anew", key=f"ahead|{gone[0]}"); bad = [b for b in bad if b not in gone]
        if not bad: return
    if day and bad:
        import calendar
        main_failed(f"the pipeline tried its own checks on a day still to come, {int(day[3])} {calendar.month_name[int(day[2])]} {day[1]}, and {len(bad)} of them failed there (first: {bad[0]}). "
                    "From that day its own repairs would stop. It should be mended before; the videos of today go on", key=f"ahead|{day[1]}-{day[2]}|{bad[0]}")
    elif _red_before(): main_failed("the monthly look at the days to come could not be made, two times in a row", key=job)

def main():
    err = open("last_error.txt").read() if os.path.exists("last_error.txt") else sys.stdin.read()
    from whatifs.core import scrub, machine_fault
    err = scrub(err)
    try:
        from whatifs import takeback as TB; TB.broke(err)      # Job 99: a job that breaks twice in a function the bot's own last merge changed takes it back (only while REPAIR_FILM_FILES_H is above 0)
    except Exception as e: print("the break was not counted:", str(e)[:120])
    if os.environ.get("WF_NAME") == "Look Ahead": _ahead(err); return 0
    from whatifs.silence import NO_FILM
    if err.startswith(NO_FILM): print("no repair is bought, and he has his line:", err[:300]); return 0          # row 4 (24 Dec 2026): no film was made, and no fault of the code made it so
    ff = machine_fault(err)          # MEND 5: a failure of ffmpeg (a time-out, a kill, a broken file) is no fault of the code: the job stays red, nothing is bought
    if ff:
        if _red_before(): main_failed(f"this job stopped twice in a row, and the last time {ff}, which no repair of the code mends", key=os.environ.get("WF_NAME", ""))
        print("no repair is bought:", ff); return 0
    import hashlib
    sig = "sig" + hashlib.md5(re.sub(r"\d+", "", err[-600:]).encode()).hexdigest()[:10]
    if os.environ.get("WF_NAME") in ("Stage", "Own movement", "3D kit") and not _stage_calls(sig): print("the film starts its drawing again by itself: a repair is asked when this fault comes again or the film is held for it"); return 0
    try: cap = int(float(_setting("MAX_REPAIRS_PER_WEEK", os.environ.get("MAX_REPAIRS", "3"))))
    except Exception: cap = 3
    if _same_error_recently(sig):
        why = _not_again(_earlier(sig))
        if why not in ("", "soon"): main_failed(why, key=sig)
        print("this exact error was already attempted - skipping to avoid loops"); return 0
    if _recent_repairs() >= cap:
        main_failed(f"the week's {cap} repairs are used, so a new fault waits until the week has a place again", key="cap"); print(f"repair cap reached ({cap}/week) - skipping; he is told once a week"); return 0
    files = re.findall(r'File "([^"]*?/(?:whatifs|tools)/[^"]+\.py)"', err)
    if not files:
        if _red_before(): main_failed("this job stopped twice in a row before the pipeline's own code ran, which no repair of the code mends", key=os.environ.get("WF_NAME", ""))
        print("no repo file in traceback"); return 0
    rel = files[-1].split("/repo/")[-1] if "/repo/" in files[-1] else re.sub(r"^.*?/((?:whatifs|tools)/.*)$", r"\1", files[-1])
    rel = os.path.normpath(rel).replace("\\", "/")          # AF-L7b (H2 fix 2): 'whatifs/../whatifs/core.py' is whatifs/core.py - the PROTECTED test below sees the true name
    if not re.fullmatch(r"(?:whatifs|tools)/[\w/]+\.py", rel): print("not a repo file name, refused:", rel[:120]); return 0
    if not os.path.exists(rel): print("file not found", rel); return 0
    held = "" if rel == DRILL and (os.environ.get("WF_NAME"), os.environ.get("RUN_EVENT")) == ("Keep Alive", "workflow_dispatch") else _paused()
    if held: main_failed(held, key=sig); print("no repair is bought:", held); return 0          # no ATTEMPT row: the fault stays open, the first failure after his Resume is repaired
    try:
        from whatifs import unwatched as UNW
        _empty = UNW.claude_empty()
    except Exception as _x: print("Claude's credit could not be read, so no repair is bought:", str(_x)[:120]); return 0
    if _empty: print("no repair is bought: Claude's credit is used up - it waits and is tried again when there is money"); return 0          # no ATTEMPT row: the fault keeps all its tries for when there is money
    src = open(rel).read(); before = _shown(_earlier(sig))
    try: ok_m, why_m = MT.room("repair")                                                        # PR10: a repair starts only when the month's machine time carries it
    except Exception: ok_m, why_m = True, ""                                                    # a room check that fails never holds anything
    if not ok_m: print("no machine time for a repair this month:", why_m); MT.held("repair", why_m); return 0
    if str(_setting("REPAIR_ENGINE", "claude_code")).strip().lower() == "claude_code":          # v9.4a (WP3): Claude Code repairs (item 630: on the pipeline's own pay-per-use key, inside the build money door)
        from whatifs.builds import REPAIR_SPEC, STOPS_FILMS, request_build
        spec = (f"{STOPS_FILMS if os.environ.get('WF_NAME') in FILM_JOBS else REPAIR_SPEC} The workflow failed with this traceback (its end):\n{err[-(4000 - len(before)):]}\n{before}File most likely at fault: {rel}. Fix the root cause, keep every "
                f"K-rule, add a test that would have caught it. Put this tag in the pull request body so that this fault is known again: {sig}")
        if request_build(spec, "repair"):
            from whatifs.core import log, flush_log
            from whatifs.builds import LAST; bill = LAST.get("bill") or ""
            log(ATTEMPT + sig + " " + rel + (" bill " + bill if bill else "")); flush_log()          # desk I1: paid from here on, whether or not a pull request comes of it: it counts toward the week and is never started twice
            from whatifs.repairread import FAULT; log(FAULT + sig + ": " + err[-1300:]); flush_log()          # K1: the error its repair answers, for the second reader (repairread.fault)
            print("repair handed to Claude Code (claude-build.yml)"); return 0
        from whatifs import builds as BLD
        if BLD.LAST.get("held"):                                                                # item 630 (TOOLS I2, AMENDMENT 1): the month's build money does not hold it - it waits for
            print("the repair waits for the 1st (the month's build money); its card tells the owner"); return 0      # the 1st with its card; the API repair would spend money a video needs
        print("Claude Code repair could not be started; falling back to the API repair")
    if rel in RUN_BY_THE_JOB: print("a file this job runs itself after the repair is written, refused on the API route:", rel); return 0      # PR10 R8 (S3)
    from whatifs.models import ask
    from whatifs.core import log, flush_log
    log(ATTEMPT + sig + " " + rel); flush_log()          # AF-L7b: counted by _recent_attempts - on the Sheet BEFORE the paid call (a job killed mid-call still counts)
    while "<<<ERROR_LOG" in err or "ERROR_LOG>>>" in err: err = err.replace("<<<ERROR_LOG", "").replace("ERROR_LOG>>>", "")          # AF-L7b (H2 fix 4): the log cannot close its own fence in the prompt (repeated: a nested marker never re-forms)
    try:
        fixed = ask("repair", P.fill(P.REPAIR, path=rel, error=err[-6000:] + ("\n" + before if before else ""), file=src), "Return the full corrected file only.", want_json=False, max_tokens=32000, temperature=0)
    finally:
        try:
            from whatifs.core import flush_costs, flush_log; flush_costs(); flush_log()        # v8.3: the repair's own spend is written to Cost_Log
        except Exception as e: print("cost flush failed:", str(e)[:120])
    fixed = re.sub(r"^```(?:python)?\s*|\s*```$", "", fixed.strip(), flags=re.S) + "\n"
    if len(fixed) < len(src) * 0.6: main_failed("the repair came back cut short; it is not tried again by itself"); print("repair too short, refused"); return 1
    br = f"repair-{int(time.time())}"
    subprocess.run(["git", "checkout", "-b", br], check=True)
    held = _api_held(rel, src, fixed)                                                           # row L82: judged before the file is written over, against the code that runs, as the tick judges it
    open(rel, "w").write(fixed)
    g = subprocess.run([sys.executable, "tools/plan_guard.py"], env=_clean_env()).returncode
    if g: main_failed("the repair did not pass its tests; it is not tried again by itself"); print("repair did not pass tests; discarded"); return 1
    subprocess.run(["git", "-c", "user.name=repair-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-am", f"repair: {rel}"], check=True)
    subprocess.run(["git", "push", "origin", br], check=True)
    if not _suite_green(br):                                                                    # PR10: the unit tests and the rehearsal run on Checks' machines (18 parts), which hold no key
        subprocess.run(["git", "push", "origin", "--delete", br], check=False); main_failed("the repair did not pass its tests; it is not tried again by itself"); print("repair did not pass tests; discarded"); return 1
    pr = subprocess.run(["gh", "pr", "create", "--title", f"Repair {rel}", "--body", "Automatic repair. Plan Guard + unit tests + rehearsal passed. " + sig + "\n\nLast error line: `" + (err.strip().splitlines() or [""])[-1][:160].replace("`", "'") + "`", "--head", br], check=True, stdout=subprocess.PIPE, text=True)
    url = ((pr.stdout or "").strip().splitlines() or [""])[-1]; print("pull request:", url)      # FINISHED BY FABLE (CA2-5, CA3-2): its own page, for his two screens (only stdout is taken: gh's errors stay in the job's log)
    risky = _new_risky(src, fixed)
    auto = _setting("AUTO_MERGE_REPAIRS", os.environ.get("AUTO_MERGE", "FALSE")).upper() in ("TRUE", "YES", "1", "ON")
    protected = rel.replace("\\", "/") in PROTECTED or guards(rel, src) or guards(rel, fixed)          # Job 63: a file whose own source pays, before or after the repair
    head = (getattr(subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False), "stdout", "") or "").strip()
    if auto and not risky and not protected and not held: held = _second_mind(rel, src, fixed, sig, url, head, err)          # K1: the last question on this route too
    if auto and not risky and not protected and not held:
        if subprocess.run(["gh", "pr", "merge", br, "--squash", "--delete-branch"] + (["--match-head-commit", head] if re.fullmatch(r"[0-9a-f]{40}", head) else []), check=False).returncode: _tell_owner(rel, "GitHub did not take the merge", url if url.startswith("https://") else "")      # it waits for him after all
        elif re.search(r"/pull/\d+$", url):      # 24 Dec 2026: he is told after, with the way back
            try: from whatifs.builds import told_live; told_live(url.rsplit("/", 1)[-1])
            except Exception as e: print("he was not told:", str(e)[:120])
    else:
        why = ("the fix adds new network/key/shell code: " + ", ".join(risky)) if risky else ("this file guards money, quality or publishing, so it is never merged automatically" if protected else (held if held else "AUTO_MERGE_REPAIRS is FALSE"))
        print("not auto-merged:", why)
        subprocess.run(["gh", "pr", "comment", br, "--body", "Waiting for the owner: " + why + ". Open Files changed, then Merge when all checks have passed."], check=False)
        _tell_owner(rel, why, url if url.startswith("https://") else "")
    return 0

def _api_patch(src, fixed):
    import difflib
    return "\n".join(list(difflib.unified_diff(src.split("\n"), fixed.split("\n"), lineterm="", n=1))[2:])

def _second_mind(rel, src, fixed, sig, url, head, err):
    """K1: the API route's repair (Claude wrote it) is read by the same second maker as the tick's (repairread.read) before it goes live by itself: "" = it may, else
    why it waits for his tap - harm found, no answer, no pull request to name: never a yes. The reader is shown the file as it runs now, so it lies there while it reads."""
    if _setting("REPAIR_READ_ON", "TRUE").upper() not in ("TRUE", "YES", "1", "ON"): return ""
    m = re.search(r"/pull/(\d+)$", url or "")
    if not m: return "GitHub did not name its pull request, so no second reader could read it"
    try:
        from whatifs import repairread as RR
        from whatifs.core import log, flush_log
        log(RR.FAULT + sig + ": " + err[-1300:]); flush_log()
        try:
            open(rel, "w").write(src); v, said = RR.read(m[1], [{"filename": rel, "status": "modified", "patch": _api_patch(src, fixed)}], sig, head=head)
        finally: open(rel, "w").write(fixed)
    except Exception as e: return f"its second reader could not be asked ({str(e)[:80]})"
    return "" if v == "ok" else ("a second reader, a model of another maker, found that it does harm: " if v == "harm" else "") + said

def _api_held(rel, src, fixed):
    """Job 63: the API route's one file, judged as the tick judges a repair's diff (builds._repair_held): "" = it may go in."""
    from whatifs import builds as BLD
    patch = _api_patch(src, fixed)
    try: return BLD._repair_held([{"filename": rel, "status": "modified", "patch": patch, "deletions": patch.count("\n-")}]) if patch else ""
    except Exception as e: return f"its change could not be judged ({str(e)[:80]})"

def _suite_green(br, wait_min=120):
    """The whole suite and the rehearsal, run by Checks in its six parts on the pushed branch. True only on a success read from GitHub."""
    if subprocess.run(["gh", "workflow", "run", "checks.yml", "--ref", br], check=False).returncode: return False
    end = time.time() + wait_min * 60
    while time.time() < end:
        time.sleep(POLL_S)
        out = subprocess.run(["gh", "run", "list", "--workflow", "checks.yml", "--branch", br, "--event", "workflow_dispatch", "--limit", "1",
                              "--json", "status,conclusion"], capture_output=True, text=True, check=False).stdout
        try: run = (json.loads(out or "[]") or [{}])[0]
        except (ValueError, LookupError, TypeError): run = {}
        run = run if isinstance(run, dict) else {}                                              # an answer it cannot read is no verdict: it waits, then discards
        if run.get("status") == "completed": return run.get("conclusion") == "success"
    return False

def _tell_owner(rel, why, url=""):
    """The owner's one message when a repair waits for his Merge (v12 B-OWNER: the one road - e-mail is the copy, both screens get the row). Never raises."""
    try:
        from whatifs import notify as NT
        NT.mail("repair_waiting", "A code repair is waiting for you", f"<p>The Repair Bot fixed <b>{rel}</b> and all tests passed, but it was not merged automatically because {why}.</p>"
                + (f"<p><a href='{url}'>Open the change</a>. If the page says that all checks have passed, press Merge. Nothing else is needed.</p>" if url else "<p>Open the repo, tab Pull requests, and the change. If the page says that all checks have passed, press Merge. Nothing else is needed.</p>"), buttons=DONE, default=LEFT, dedupe_key=NT.said_key("repair_waiting", f"{rel}|{NT._india_day()}", f"{why} {url}".strip()))
    except Exception as e: print("email failed:", str(e)[:120])

if __name__ == "__main__":
    if sys.argv[1:2] == ["--failed"]: main_failed(" ".join(sys.argv[2:]) or "the repair stopped"); sys.exit(0)
    if sys.argv[1:2] == ["--main-moved"]: main_moved(*sys.argv[2:4]); sys.exit(0)
    sys.exit(main())

