"""Package: one command zips what a buyer may have, taken from git, and scans that zip for anything personal or secret. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, subprocess, sys, zipfile

if __package__ in (None, ""): sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import core, truth as TRU

ROOT = TRU.ROOT
# WHAT GOES IN: only tracked files (git ls-files) that start with one of these. A folder ends with "/", a file is named whole.
PACKED = ("whatifs/", "tools/", "tests/", ".github/workflows/", ".github/actions/", "mission_control/", "docs/CURRENT/", "requirements.txt", "constraints.txt", "README.md", "PRIVACY.md",
          "CLAUDE.md", ".gitignore", ".gitattributes", "LICENSE.txt")
# WHAT STAYS OUT, by name: a tracked top-level entry that is in neither list stops the build, so a new folder is a decision, never an accident.
NEVER = ("handoff_v12/", "voice_samples/", "docs/ARCHIVE/", "archive/", "last_error.txt", ".keepalive", "DUET/")      # DUET/: the builders' reports (join of 10 Dec)
LEDGER = "docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md"
LEDGER_STUB = ("your own requirements ledger starts here\n"
               "\n"
               "Write each requirement of your channel as one line: who asked, when, and what.\n"
               "The build keeps this file in place because the docs checker requires it.\n"
               "Nothing from the seller's ledger is packed.\n")
SEED_DIR = "whatifs/org/seed/"
SEED_SOURCE = "the channel owner's standing requirement"
HIS_FILE_RE = re.compile(r"OWNER_VERBATIM|handoff 02", re.I)     # an evidence entry whose source names his private file holds his words, whatever its type (REV3 25 (ii), 26 (b))
BUDGET_KEY = "owner.budget_all_in"
# REV3 25 (i): the packed summary of BUDGET_KEY is this constant - the tracked summary without its sentence on one month's override figure; the rule of that sentence (a one-month cap) stays, its number goes.
BUDGET_SUMMARY = ("Rs 20,000 a month for everything is the ceiling, no raise is put to him (his items 814, 830; 18 Dec 2026). From January 2027 Rs 13,500 of it is the pipeline's, the rest his. "
                  "A one-month cap the owner sets in MONTH_CAP_OVERRIDES replaces this figure for that month only. Until his tap the cap cells stand lower: obey them. Retries, buffers and research are inside. No new subscriptions.")
TEXT_EXT = (".py", ".md", ".yml", ".yaml", ".json", ".js", ".mjs", ".html", ".txt", ".toml", ".cfg", ".ini", ".gitignore", ".gitattributes", ".sh", ".csv")

# THE SECRETS THE WORKFLOWS READ (git grep -o "secrets\.[A-Z0-9_]+" -- .github/workflows) and the known shapes of their values.
SECRET_NAMES = ("AA_API_KEY", "ANTHROPIC_KEY", "CC_OAUTH_TOKEN", "CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN", "FAL_KEY", "GEMINI_KEY",
                "GH_MERGE_TOKEN", "G_CLIENT_ID", "G_CLIENT_KEY", "G_REFRESH", "G_REFRESH_DRIVE", "G_REFRESH_YT", "G_REFRESH_MAIL", "META_PAGE_APP_ACCESS", "META_PAGE_KEY", "OWNER_EMAIL", "OWNER_WA",
                "PEXELS_KEY", "SHEET_ID", "WA_APP_ACCESS", "WA_PHONE_ID", "WA_RELAY_KEY", "WA_TOKEN", "WA_WABA_ID")
KEY_PREFIXES = ("sk-ant-", "AIza", "GOCSPX-", "1//", "ghp_", "github_pat_", "gho_", "ghs_", "EAA")
OK_MAIL_DOMAINS = ("users.noreply.github.com", "example.com", "example.org")

KEY_RES = [("key", re.compile("(?<![A-Za-z0-9_-])(?:" + "|".join(re.escape(p) for p in KEY_PREFIXES) + r")[A-Za-z0-9_-]{20,}")),
           ("key", re.compile(r"[A-Za-z0-9-]{6,}\.apps\.googleusercontent\.com")),
           ("secret_name", re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(SECRET_NAMES) + r")[\"']?\s*[=:]\s*[\"']?(?!\$\{\{)[A-Za-z0-9_:./-]{16,}")),
           ("sheet_id", re.compile(r"spreadsheets/d/[A-Za-z0-9_-]{20,}")),
           ("channel_id", re.compile(r"(?<![A-Za-z0-9_-])UC[A-Za-z0-9_-]{22}(?![A-Za-z0-9_-])"))]
PATH_RES = [("path", re.compile(r"[C]:\\{1,2}[U]sers", re.I)), ("path", re.compile(r"/[U]sers/")), ("path", re.compile(r"[O]ne[D]rive", re.I))]
MAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
PHONE_RES = [("phone", re.compile(r"(?<![0-9A-Za-z])\+[1-9][0-9]{9,13}(?![0-9])")),
             ("phone", re.compile(r"(?<![0-9A-Za-z_.-])[6-9][0-9]{9}(?![0-9A-Za-z])"))]

class PackageError(Exception):
    """The build stops: a tracked top-level entry is in neither list, or the folder is not a git checkout."""

def _git(root, *args):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True)
    if r.returncode != 0: raise PackageError(f"git {' '.join(args)} failed in {root}: {r.stderr.decode('utf-8', 'ignore').strip()[:200]}")
    return r.stdout

def _in(path, names):
    return any(path.startswith(n) if n.endswith("/") else path == n for n in names)

def tracked(root=None, strict=True):
    """The files git names (the index). Without git and with strict False (a buyer's unpacked folder): the packed files found on disk."""
    root = root or ROOT
    if os.path.exists(os.path.join(root, ".git")): return sorted(p for p in _git(root, "ls-files", "-z").decode("utf-8").split("\0") if p)
    if strict: raise PackageError(f"{root} is not a git checkout: the package is built from git, never from the working folder")
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in (".git", "__pycache__", ".pytest_cache", "work", "node_modules", ".venv", ".ruff_cache", ".coverage", "demo", "package_out"))
        out += [os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/") for f in fn if not f.endswith(".pyc") and not (f == ".coverage" or f.startswith(".coverage."))]      # RULING_B10E (3): coverage.py writes FILES; the skip set above holds folders
    return sorted(out)

def unlisted(paths):
    """Tracked top-level entries that are in neither PACKED nor NEVER."""
    listed = {n.rstrip("/").split("/")[0] for n in PACKED + NEVER}
    return sorted({p.split("/")[0] for p in paths} - listed)

def seed_rewrite(raw: bytes) -> bytes:
    """A seed file without his sentences: every evidence entry that is an 'owner decision' or names his private file says its row's own summary (or title) and SEED_SOURCE; the budget row's summary is BUDGET_SUMMARY; the channel's name is CHANNEL_TOKEN."""
    data = json.loads(raw.decode("utf-8")); changed = []
    pat = re.compile("|".join(re.escape(n) for n in TRU.PERSONAL), re.I)           # v12 B10 step 12 (b): the seller's channel name never reaches a buyer's writer; the palace puts the buyer's name in
    def tok(s): t = pat.sub(core.CHANNEL_TOKEN, s); changed.extend([1] if t != s else []); return t
    def walk(x):
        if isinstance(x, dict):
            if x.get("key") == BUDGET_KEY and x.get("summary") != BUDGET_SUMMARY: x["summary"] = BUDGET_SUMMARY; changed.append(1)       # BEFORE the evidence below: an entry's finding is its row's summary
            ev = x.get("evidence")
            if isinstance(ev, list):
                for e in ev:
                    if isinstance(e, dict) and (e.get("type") == "owner decision" or HIS_FILE_RE.search(str(e.get("source", "")))):
                        e["finding"] = str(x.get("summary") or x.get("title") or ""); e["source"] = SEED_SOURCE; changed.append(1)
            ap = x.get("applied_in")
            if isinstance(ap, list):                    # a reference to a left-out folder (his build log) names code the buyer's folder does not hold: the palace calls the row invalid
                keep = [a for a in ap if not (_in(str(a).partition(":")[0], NEVER) or _in(str(a).partition(":")[0].rstrip("/") + "/", NEVER))]
                if len(keep) != len(ap): x["applied_in"] = keep; changed.append(1)
            for k, v in list(x.items()):
                if isinstance(v, str): x[k] = tok(v)
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for i, v in enumerate(x): x[i] = tok(v) if isinstance(v, str) else (walk(v) or v)
    walk(data)
    return json.dumps(data, indent=1, ensure_ascii=False).encode("utf-8") + b"\n" if changed else raw

def packed_files(root=None, strict=True):
    """{path: bytes} of what the zip holds: the tracked files of PACKED, the ledger replaced by its stub, the seed files without his sentences."""
    root = root or ROOT; paths = tracked(root, strict); bad = unlisted(paths)
    if bad: raise PackageError("a tracked top-level entry is in neither PACKED nor NEVER: " + ", ".join(bad))
    out = {}
    for p in paths:
        if not _in(p, PACKED): continue
        fp = os.path.join(root, *p.split("/"))
        if not os.path.isfile(fp): continue
        with open(fp, "rb") as f: raw = f.read()
        if p == LEDGER: raw = LEDGER_STUB.encode("utf-8")
        elif p.startswith(SEED_DIR) and p.endswith(".json"): raw = seed_rewrite(raw)
        out[p] = raw
    if LEDGER not in out and any(_in(p, ("docs/CURRENT/",)) for p in out): out[LEDGER] = LEDGER_STUB.encode("utf-8")
    return out

def texts_of(files):
    """{path: text} of the files a scan reads (text kinds only, no binary)."""
    out = {}
    for p, raw in files.items():
        if not p.lower().endswith(TEXT_EXT) or b"\0" in raw: continue
        out[p] = raw.decode("utf-8", "ignore")
    return out

def _found(texts, regexes, kind=None):
    out = []
    for p, t in texts.items():
        for i, ln in enumerate(t.splitlines(), 1):
            for k, rx in regexes:
                for m in rx.finditer(ln): out.append((p, i, kind or k, ln.strip()[:90]))
    return out

def _mail(texts):
    out = []
    for p, t in texts.items():
        for i, ln in enumerate(t.splitlines(), 1):
            for m in MAIL_RE.finditer(ln):
                if m.group(1).lower() not in OK_MAIL_DOMAINS: out.append((p, i, "email", ln.strip()[:90]))
    return out

def _names(texts):
    rx = [re.compile(re.escape(w), re.I) for w in TRU.PERSONAL]
    return _found(texts, [("name", r) for r in rx])

def _allowed():
    a = {(f, "name"): n for f, n in TRU.PERSONAL_BASELINE.items()}
    a.update({k: v[0] for k, v in TRU.SCAN_BASELINE.items()})
    return a

def _beyond(found, allowed):
    """Hits beyond the named baseline: per (file, kind) the first n hits in line order are the baseline, every one after is returned."""
    seen, out = {}, []
    for p, i, kind, text in sorted(found):
        seen[(p, kind)] = seen.get((p, kind), 0) + 1
        if seen[(p, kind)] > allowed.get((p, kind), 0): out.append(f"{p}:{i}: {kind} ({text})")
    return out

def private_words(path):
    if not path: return []
    with open(path, encoding="utf-8") as f: return [w.strip() for w in f.read().splitlines() if w.strip() and not w.lstrip().startswith("#")]

def personal_hits(texts, private=()):
    """Every personal thing in the packed texts beyond the named baseline: a path of a personal machine, an e-mail address outside the allowed
    domains, a telephone number, the channel's name and handle (truth.PERSONAL), and each word of the private file. -> ['file:line: kind (text)']"""
    found = _found(texts, PATH_RES) + _mail(texts) + _found(texts, PHONE_RES) + _names(texts)
    out = _beyond(found, _allowed())
    for k, w in enumerate(private, 1):
        rx = re.compile(re.escape(w), re.I)
        for p, t in sorted(texts.items()):
            for i, ln in enumerate(t.splitlines(), 1):
                if rx.search(ln): out.append(f"{p}:{i}: private word #{k}")
    return out

def secret_hits(texts):
    """Every text shaped like a key, a literal value beside a secret's name, a Sheet id or a channel id, beyond the named baseline."""
    return _beyond(_found(texts, KEY_RES), _allowed())

def baseline_slack(texts):
    """The baseline may only shrink: an entry that names more hits than the texts hold is stale and is returned (lower or delete it)."""
    found = _found(texts, PATH_RES) + _mail(texts) + _found(texts, PHONE_RES) + _names(texts) + _found(texts, KEY_RES)
    n = {}
    for p, _i, kind, _t in found: n[(p, kind)] = n.get((p, kind), 0) + 1
    return [f"{p}: baseline allows {a} {kind} hit(s) but {n.get((p, kind), 0)} found: lower the entry" for (p, kind), a in sorted(_allowed().items()) if n.get((p, kind), 0) < a]

def _dirty(root, paths):
    st = _git(root, "status", "--porcelain", "--untracked-files=no").decode("utf-8", "ignore").splitlines()
    return any(_in(ln[3:].strip().strip('"').split(" -> ")[-1], PACKED) for ln in st)

def build(out, private=None, root=None):
    """Write reality-engine-<short sha>[-dirty].zip into `out` and scan what it holds. -> {zip, hits, dirty, private, files}; never raises on a hit."""
    root = root or ROOT; files = packed_files(root)
    words = private_words(private)
    if private and not words: raise PackageError(f"{private} holds no word (only blank or # lines): the private scan would look at nothing")
    try: sha = _git(root, "rev-parse", "--short", "HEAD").decode().strip()
    except PackageError: sha = "nohead"
    dirty = _dirty(root, files); os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"reality-engine-{sha}{'-dirty' if dirty else ''}.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):
            zi = zipfile.ZipInfo(p, date_time=(1980, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16
            z.writestr(zi, files[p])
    texts = texts_of(files)
    hits_unscanned = [f"{p}: not scanned (binary or a kind outside TEXT_EXT): add its kind or leave it out" for p in sorted(set(files) - set(texts))]
    hits = personal_hits(texts, words) + secret_hits(texts) + hits_unscanned
    return {"zip": path, "hits": hits, "dirty": dirty, "private": len(words) if private else None, "files": len(files)}

def main(argv=None, root=None):
    a = list(sys.argv[1:] if argv is None else argv); priv = None
    if "--private" in a:
        i = a.index("--private")
        if i + 1 >= len(a): print("PACKAGE: RED - --private needs the path of the private words file"); return 1
        priv = a[i + 1]; del a[i:i + 2]
    out = a[0] if a else os.path.join(root or ROOT, "package_out")
    try: r = build(out, priv, root)
    except PackageError as e: print("PACKAGE: RED -", e); return 1
    print(f"{r['zip']} ({r['files']} files)" + ("  DIRTY: uncommitted changes in a packed path" if r["dirty"] else ""))
    for h in r["hits"]: print("  -", h)
    print("PACKAGE: " + ("GREEN" if not r["hits"] else "RED"))
    print(f"private words scanned: {r['private']}" if r["private"] is not None else "private words NOT scanned")
    return 1 if r["hits"] else 0

if __name__ == "__main__": sys.exit(main())
