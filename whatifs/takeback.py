"""A merged change that turns the tests of main red is taken back by a pull request; a repair of the Repair Bot is merged back by the machine, any other merge waits for his Merge, and he reads one line. See docs/CURRENT/SYSTEM.md."""
# The open rows, row 16 (23 Dec 2026); any merge (28 Dec 2026). OFF beside AUTO_MERGE_REPAIRS (cell REPAIR_TAKE_BACK). Asked at every tick (each half hour): the first tick that sees main red makes the pull request, a later one
# merges a bot repair once its own checks are green and never merges a person's change (one card: nothing happens without his Merge). Rs 0: GitHub's data calls and its free machines. It never guesses over a later change of the same file.
from __future__ import annotations
import datetime as dt, re
from whatifs.core import FAKE, S, env, iso, log, now_utc, parse_iso, scrub, set_setting

LOOK_BACK_H = 24      # a repair merged longer ago than this is not looked at: what turned red since has another cause
_OWNER_WAITS = ("owner", "person", "manual", "yours", "his_merge", "waits_his", "human")   # REPAIR_TAKEN_BACK states where the take-back pull request waits for his Merge and is never merged by the machine

def _api(method, path, body=None):
    """GitHub's answer; an answer of 300 or more raises, so it is never taken for "nothing there"."""
    if FAKE: raise RuntimeError("offline")
    import requests
    from whatifs import builds as BLD
    r = requests.request(method, f"{BLD.API}/repos/{env('GH_REPO')}/{path}", headers=BLD._h(), json=body, timeout=30)
    if r.status_code >= 300: raise RuntimeError(f"{path.split('?')[0]}: GitHub said {r.status_code}")
    return r.json()

def _tests(sha):
    """'red', 'green' or '' (not run, or still running) - of the suite's own jobs alone: a commit of main also carries every tick's run, and a red tick is no broken code."""
    from whatifs import builds as BLD
    runs = [r for r in _api("GET", f"commits/{sha}/check-runs?per_page=100").get("check_runs") or [] if str(r.get("name") or "").startswith((BLD.SUITE_JOB, BLD.BITTEN_JOB))]      # M11: either road
    if any(r.get("conclusion") == "failure" for r in runs): return "red"
    return "green" if runs and all(r.get("status") == "completed" and r.get("conclusion") in ("success", "skipped") for r in runs) else ""

def _files(sha):
    t = _api("GET", f"git/trees/{sha}?recursive=1")
    if t.get("truncated"): raise RuntimeError("GitHub did not list every file")
    return {e["path"]: (e["mode"], e["sha"]) for e in t["tree"] if e["type"] == "blob"}

def _tell(n, words, back=False):
    """One line; a card that asks him only when the repair could not be taken back (`back` = it was)."""
    from whatifs import notify as NT
    if back: NT.send("repair_back", words, tier="week", default="nothing for you to do", expires_h=24 * 3, dedupe_key=f"repair_waiting|back|{n}")
    else: NT.send("repair_waiting", words, tier="week", default="the fault stays as it is", expires_h=24 * 3, dedupe_key=f"repair_waiting|back|{n}")

def _find(now):
    """(number, title, commit, the commit before it, main's head) of the newest merge of the last day, whoever made it, whose tests are red while the commit before it was green, or None. A take-back pull request itself is never a candidate."""
    log_ = _api("GET", "commits?sha=main&per_page=30")
    for c in log_:
        top = str(c["commit"]["message"]).split("\n", 1)[0]; n = re.search(r"\(#(\d+)\)$", top); at = parse_iso(c["commit"]["committer"]["date"])
        if not at or now - at > dt.timedelta(hours=LOOK_BACK_H): return None
        if not n or top.startswith("Take back #"): continue
        before = c["parents"][0]["sha"]
        if _tests(c["sha"]) == "red" and _tests(before) == "green":
            return n.group(1), top, c["sha"], before, log_[0]["sha"]
    return None

def _make(n, top, sha, before, head, why="turned the tests of main red"):
    """The pull request that puts every file of the repair back as it was; '' when a later change touched one of them."""
    from whatifs import builds as BLD
    was, bad = _files(before), _files(sha); here = bad if head == sha else _files(head); mine = sorted(p for p in {*was, *bad} if was.get(p) != bad.get(p))
    if any(here.get(p) != bad.get(p) for p in mine): return ""
    entries = [{"path": p, "mode": (was.get(p) or bad[p])[0], "type": "blob", "sha": was[p][1] if p in was else None} for p in mine]
    title = f"Take back #{n}: {top[:80]}"; br = f"claude/take-back-{n}"
    tree = _api("POST", "git/trees", {"base_tree": _api("GET", f"git/commits/{head}")["tree"]["sha"], "tree": entries})["sha"]
    new = _api("POST", "git/commits", {"message": title, "tree": tree, "parents": [head]})["sha"]; _api("POST", "git/refs", {"ref": "refs/heads/" + br, "sha": new})
    pr = _api("POST", "pulls", {"title": title, "head": br, "base": "main", "body": f"The repair #{n} {why}. Every file it touched is as it was before. Rs 0. To undo: revert this pull request."})["number"]
    if not env("GH_MERGE_TOKEN"): BLD.dispatch("checks.yml", {}, ref=br)      # GitHub starts Checks by itself only for a pull request made with a person's key
    return str(pr)

def ask(n):
    """His tap Take it back on a repair that went live by itself (builds.told_live): look makes the pull request, also while cell REPAIR_TAKE_BACK is FALSE. Returns what he reads."""
    from whatifs import builds as BLD
    had = (S("REPAIR_TAKEN_BACK").split("|") + ["", ""])[:2]
    if had[0] == str(n) and had[1]: return f"the repair #{n} is already taken back by change #{had[1]}"
    d = BLD._live(); d["back"].setdefault(str(n), iso()); BLD._live_put(d); look()
    return f"the repair #{n} is being taken back; you get one line when it is out, or when the pipeline cannot do it"

def _his(n, since, now):
    """The pull request his tap asked for. When code cannot make it - a later change touched the same file, the repair is not found, or GitHub refused for a day - he is told, once.
    Job 99: the same road for the bot's own merge that a job broke twice in (broke): its state is "own" in place of "his"."""
    from whatifs import builds as BLD
    own = bool((BLD._live()["broke"].get(str(n)) or {}).get("taken"))
    try:
        log_ = _api("GET", "commits?sha=main&per_page=100"); c = next((c for c in log_ if str(c["commit"]["message"]).split("\n", 1)[0].endswith(f"(#{n})")), None)
        pr = _make(n, str(c["commit"]["message"]).split("\n", 1)[0], c["sha"], c["parents"][0]["sha"], log_[0]["sha"], "broke a job twice in a function it changed, so it is taken back" if own else "is taken back by the owner's tap") if c else ""
    except Exception:
        if now - (parse_iso(since) or now) < dt.timedelta(hours=LOOK_BACK_H): raise
        pr = ""
    d = BLD._live(); d["back"].pop(n, None); BLD._live_put(d); set_setting("REPAIR_TAKEN_BACK", f"{n}|{pr}|{('own' if own else 'his') if pr else 'done'}")
    if not pr: _tell(n, f"The repair #{n} could not be taken back by the pipeline itself, because a later change touched the same file or GitHub refused it: give this number to a coding assistant.")
    return "made" if pr else "done"

def look(now=None):
    """Asked at every tick, in a pause too. REPAIR_TAKEN_BACK keeps "repair | pull request | waits, his (he tapped Take it back: ask), owner (a person's merge: his Merge) or done". Never raises."""
    from whatifs import builds as BLD
    try:
        n, pr, st = (S("REPAIR_TAKEN_BACK").split("|") + ["", "", ""])[:3]
        his = next(iter(BLD._live()["back"].items()), None) if st not in ("waits", "his", "own") and st not in _OWNER_WAITS else None
        if his: return _his(*his, now or now_utc())
        if not S("REPAIR_TAKE_BACK", bool) and st not in ("his", "own"): return ""
        if st in ("waits", "his", "own"):
            ok, why = BLD.merge_pr(pr, "a repair that broke the tests is taken back" if st == "waits" else "his tap: Take it back")
            if ok and st == "own": words = f"A job broke twice in a function that the repair #{n} had changed, so it was taken back by change #{pr}: every file is as it was before it. You need do nothing."
            elif st == "own" and "pending" not in why: words = f"A job broke twice in a function that the repair #{n} had changed, and the change #{pr} that takes it back could not go in ({BLD._plain(why)}): give both numbers to a coding assistant."
            elif ok and st == "his": words = f"As you asked, the repair #{n} was taken back by change #{pr}: every file is as it was before it."
            elif st == "his" and "pending" not in why: words = f"You asked to take the repair #{n} back, and the change #{pr} that does it could not go in ({BLD._plain(why)}): give both numbers to a coding assistant."
            elif ok: words = f"The repair #{n} broke the pipeline's own tests, so it was taken back by change #{pr}: every file is as it was before it."
            elif "pending" in why: return "waits"
            else: words = f"The repair #{n} broke the pipeline's own tests, and the change #{pr} that takes it back could not go in ({BLD._plain(why)}): give both numbers to a coding assistant."
            set_setting("REPAIR_TAKEN_BACK", f"{n}|{pr}|done"); _tell(n, words, back=ok); return "done"
        f = _find(now or now_utc())
        if st in _OWNER_WAITS and not f:
            set_setting("REPAIR_TAKEN_BACK", f"{n}|{pr}|done"); return ""          # the look-back window has passed: the way back waits on GitHub still, and a queued tap is asked next tick
        if not f or f[0] == n: return "waits" if st in _OWNER_WAITS else ""
        from tools.repair import BOT_TITLE
        if BOT_TITLE.match(f[1]):      # the bot's own repair: exactly as before, merged back by the machine when its own checks are green
            pr = _make(*f); set_setting("REPAIR_TAKEN_BACK", f"{f[0]}|{pr}|{'waits' if pr else 'done'}")
            if not pr: _tell(f[0], f"The repair #{f[0]} broke the pipeline's own tests, and a later change touched the same file, so it has to be taken back by hand: give this number to a coding assistant.")
            log(f"the repair #{f[0]} turned main's tests red: " + (f"change #{pr} takes it back" if pr else "a later change touched its files")); return "made" if pr else "done"
        repo = env("GH_REPO"); pr = _make(*f); addr = f"https://github.com/{repo}/pull/{pr}" if repo else f"/pull/{pr}"
        if pr:
            set_setting("REPAIR_TAKEN_BACK", f"{f[0]}|{pr}|owner")
            _tell(f[0], f"The change #{f[0]} ({f[1]}) turned the tests of main red (they were green before it), and a way back is ready as change #{pr}: {addr}. Nothing happens without your Merge.")
        else:
            set_setting("REPAIR_TAKEN_BACK", f"{f[0]}|{pr}|done")
            _tell(f[0], f"The change #{f[0]} ({f[1]}) turned the tests of main red, and a later change touched the same file, so it has to be taken back by hand: give this number to a coding assistant.")
        log(f"the change #{f[0]} turned main's tests red: " + (f"change #{pr} takes it back and waits for your Merge" if pr else "a later change touched its files")); return "made" if pr else "done"
    except Exception as e: log(f"the last repair was not looked at: {scrub(e)[:140]}", "WARN"); return ""


# ------------------------------------------------------------------ Job 99 (1 Jan 2027): the bot's own last merge, when a job then breaks twice in a function it changed (only while REPAIR_FILM_FILES_H is above 0)
TWICE = 2      # so many breaks of a job in a function the bot's own last merge changed take that merge back, once for each merge
_TB = re.compile(r'File "[^"]*?((?:whatifs|tools)/[\w/]+\.py)", line \d+, in (\w+)')

def _last_own(d):
    """The bot's own newest merge (REPAIRS_LIVE went: only repairs that went in by themselves stand there; a merge of his never does), or ""."""
    from whatifs import builds as BLD
    for _when, n in sorted(((str(v[0]), str(v[1])) for v in d["went"].values() if isinstance(v, (list, tuple)) and len(v) > 1), reverse=True):
        if BLD.pr_state(n).get("merged"): return n
    return ""

def changed_in(n):
    """{(file, top-level name)} that the merge n changed: its diff on GitHub, the names read on the file of today."""
    from whatifs import builds as BLD
    out = set()
    for f in BLD.pr_files(n) or []:
        p = BLD._norm_path((f or {}).get("filename")); patch = (f or {}).get("patch")
        if p and p.endswith(".py") and isinstance(patch, str): out |= {(p, x) for x in (BLD._changed_defs(BLD._disk(p), patch) or ())}
    return out

def broke(err, now=None):
    """Asked by tools/repair.py for every job that broke: a traceback through a function the bot's own last merge changed counts once for that merge; at TWICE the merge
    is taken back by the road of his tap (look, _his), once for each merge. Returns "taken", "counted" or "". With REPAIR_FILM_FILES_H at 0 nothing is read or written. Never raises."""
    from whatifs import builds as BLD
    try:
        if BLD.film_h() <= 0: return ""
        where = set(_TB.findall(str(err or "")))
        if not where: return ""
        d = BLD._live(); n = _last_own(d)
        if not n or not where & changed_in(n): return ""
        b = d["broke"].setdefault(n, {"n": 0})
        if b.get("taken"): return ""
        b["n"] = int(b.get("n") or 0) + 1; at = iso(now or now_utc())
        if b["n"] >= TWICE: b["taken"] = at; d["back"].setdefault(n, at)
        BLD._live_put(d); return "taken" if b.get("taken") else "counted"
    except Exception as e: log(f"a break after the bot's own merge was not counted: {scrub(e)[:140]}", "WARN"); return ""
