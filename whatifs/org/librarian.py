"""The Librarian (L): once a week, by code alone, the Palace's duplicates are folded, its limits are fitted into every playbook, its tool facts are spread and renewed. See docs/CURRENT/SYSTEM.md."""
import hashlib, json, re, datetime as dt
from whatifs.core import S, store, iso, now_utc, parse_iso, log, scrub
from whatifs.org import memos as MEM, registry as REG

DIGEST = "librarian.limits."                     # the key of a department's digest of the limits its playbook had no room for
DIGEST_KINDS = ("policy_rule", "failure_lesson")   # palace.LIMIT_KINDS less "owner_preference": that kind is his own words, and a digest never copies owner_input


def on():
    return S("LIBRARIAN_ON", bool)


def last_run_days(st=None, now=None):
    """(days since L's newest takeaway, days since the oldest takeaway of the store) - tab Takeaways; None where there is no row."""
    st = st or store(); now = now or now_utc(); newest = oldest = None
    for r in st.rows("Takeaways"):
        try: t = parse_iso(r.get("ts"))
        except Exception: t = None
        if t is None: continue
        if oldest is None or t < oldest: oldest = t
        if r.get("dept") == "L" and (newest is None or t > newest): newest = t
    age = lambda t: None if t is None else (now - t).total_seconds() / 86400.0
    return age(newest), age(oldest)


def _clause(text):
    return re.split(r"(?<=[.;:])\s|\s-\s", re.sub(r"\s+", " ", str(text or "")).strip(), maxsplit=1)[0][:90]


def digest_limits(st=None, now=None):
    """MISS 198: for each department whose playbook leaves limits out, ONE accepted item quotes each of them by title and first clause; it rides on
    its own budget in palace.playbook and is rewritten only when the list of left-out limits changes. Returns the number written."""
    from whatifs.org import palace as PAL
    st = st or store(); now = now or now_utc(); n = 0
    rs = PAL.rows(st)      # CR-MU2fix 12: read once, again only after an add_many
    for dept in sorted(REG.DEPTS):
        by = {r["id"]: r for r in rs}
        try: pb = PAL.playbook(dept, rs=rs, record=False, now=now, st=st)
        except Exception as x:
            log(f"the Librarian could not read {dept}'s playbook: {type(x).__name__}: {scrub(str(x))[:160]}", "WARN"); continue
        left = [by[i] for i in pb["limits_left_out"] if i in by]
        if not left: continue
        key = f"{DIGEST}{dept}"; old = by.get(PAL.item_id(key))
        ids_hash = hashlib.sha1(json.dumps(sorted(r["id"] for r in left)).encode("utf-8")).hexdigest()[:12]
        old_hash = hashlib.sha1(json.dumps(sorted(old["derived_from"])).encode("utf-8")).hexdigest()[:12] if old else ""
        if ids_hash != old_hash:
            kinds = [r["kind"] for r in left if r["kind"] in DIGEST_KINDS]
            kind = max(sorted(set(kinds)), key=kinds.count) if kinds else "policy_rule"
            item = {"key": key, "kind": kind, "title": f"Limits {dept}'s playbook had no room for (the Librarian's digest)",
                    "summary": PAL._fit([f"{r['title']}: {_clause(r['summary'])}" for r in left]), "departments": [dept], "stages": ["all"],
                    "evidence": [{"source": "Palace limits left out: " + ", ".join(r["id"] for r in left)[:180], "date": iso(now)[:10], "type": "own data"}],
                    "derived_from": [r["id"] for r in left], "topic_tags": ["librarian", "digest"]}
            PAL.add_many([item], "librarian", status="accepted", st=st, now=now); n += 1; rs = PAL.rows(st)
    return n


def fold(st=None, now=None):
    """Two served items of one kind and one set of departments that share most of their words: the older is superseded into the newer (a proven one
    always stays). Never a limit, never his own words, never an item on test. Returns the number folded."""
    from whatifs.org import palace as PAL
    st = st or store(); now = now or now_utc(); gone, n = set(), 0
    rs = sorted(PAL.rows(st), key=lambda r: (str(r.get("created") or ""), r["id"]))
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            if a["id"] in gone or b["id"] in gone: continue
            if a["status"] not in ("accepted", "proven") or b["status"] not in ("accepted", "proven"): continue
            if PAL.is_limit(a) or PAL.is_limit(b) or a["kind"] != b["kind"]: continue
            if set(a["departments"]) != set(b["departments"]): continue
            if a["id"] in b["derived_from"] or b["id"] in a["derived_from"]: continue
            ta, tb = PAL._terms(a["title"] + " " + a["summary"]), PAL._terms(b["title"] + " " + b["summary"])
            if not ta or not tb: continue
            if a["status"] == "proven" and b["status"] == "proven": continue      # CR-MU2fix 7: a proven one always stays
            if len(ta & tb) / len(ta | tb) >= S("LIBRARIAN_DUP_SHARE", float):
                old, new = (b, a) if a["status"] == "proven" and b["status"] != "proven" else (a, b)
                try:
                    PAL.fold_into(old["id"], new["id"], "librarian", f"folded into {new['id']}", st=st, now=now); gone.add(old["id"]); n += 1
                except PAL.PalaceError as x: log(f"the Librarian could not fold {old['id']}: {scrub(str(x))[:160]}", "WARN")
    return n


def week(brief=None, st=None, now=None):
    """L's weekly run (whatifs/cli.py `librarian_round`, under the runner): the fold (point 1), then the digest (point 2); point 3 waits for
    V4c (TYPED_B8). Its counts are the run's measures."""
    if not on(): return {}
    st = st or store(); now = now or now_utc()
    return {"folded": fold(st, now), "digests": digest_limits(st, now)}
