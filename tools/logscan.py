"""Reads this repository's public job logs and stored files for keys and private details: prints file, line and the NAME of a pattern, never the match. See docs/CURRENT/SYSTEM.md."""
# The last rows, order 9 a (23 Dec 2026). By hand: python tools/logscan.py FILE... (texts and zips). Every month: python tools/logscan.py --month finds.json (.github/workflows/logscan.yml), which reads
# the last DAYS days of runs at its own slow pace and prints numbers only - its own log is public too; the places go into the file its next step makes his card from (caretaker.log_card).
# The words of his own name are no pattern here: they come from the secret LOGSCAN_WORDS (words with commas between them), and without it nobody looks for them.
import datetime as dt, io, json, os, re, sys, time, urllib.request, zipfile

DAYS, MOST, PACE_S = 31, 1900, 6          # days back; requests at most; seconds between two requests (GitHub gives the jobs of a repository 1,000 an hour together, and the hourly job needs its own)
BIG = 60 * 10 ** 6                        # a stored file over this is a film, not a text
PATTERNS = {k: re.compile(v) for k, v in {
    "google_api_key": r"AIza[0-9A-Za-z_-]{30,}", "google_token": r"ya29\.[0-9A-Za-z_-]{10,}", "google_refresh": r"1//0[0-9A-Za-z_-]{20,}",
    "openai_key": r"\bsk-(?!ant)[A-Za-z0-9_-]{20,}", "claude_key": r"sk-ant[0-9A-Za-z_-]{8,}", "voice_key": r"\bsk_[0-9a-f]{20,}",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}", "meta_token": r"\bEAA[A-Za-z0-9]{20,}", "modal_token": r"\ba[ks]-[A-Za-z0-9]{16,}",
    "private_key": r"BEGIN [A-Z ]*PRIVATE KEY", "bearer": r"Bearer\s+[A-Za-z0-9._-]{20,}",
    "email": r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "sheet": r"spreadsheets/d/[A-Za-z0-9_-]{20,}|(?<![A-Za-z0-9_/+-])1[A-Za-z0-9_-]{43}(?![A-Za-z0-9_/+=-])",
    "drive": r"(?:drive|docs)\.google\.com/(?!spreadsheets)[^\s\"'<>)]*[A-Za-z0-9_-]{19,}|(?:drive:|folders/|file/d/)[A-Za-z0-9_-]{19,}"
             r"|(?<![A-Za-z0-9_/+.-])(?=[A-Za-z0-9_-]*[a-z])(?=[A-Za-z0-9_-]*[A-Z])(?=[A-Za-z0-9_-]*[0-9])1[A-Za-z0-9_-]{27,32}(?![A-Za-z0-9_/+=.-])",
    "phone": r"(?<![0-9A-Za-z._-])(?:\+?91[ -]?)?[6-9]\d{9}(?![0-9A-Za-z_-])|(?<![0-9A-Za-z])\+\d{1,3}[ -]?\d{4,5}[ -]?\d{5,6}(?!\d)",
    "whatsapp": r"(?i)(?:wa_id|phone_number_id|display_phone_number|recipient_id|wamid)[\"']?\s*[:=.]\s*[\"']?[A-Za-z0-9+=_-]{8,}",
    "modal_account": r"https?://(?:www\.)?modal\.com/(?:apps|id|logs|settings)/[^\s\"'<>)]+|https?://[a-z0-9-]+--[a-z0-9-]+\.modal\.run",
    "tax_number": r"(?<![A-Za-z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9])"}.items()}
FINE = {"email": re.compile(r"(?i)@(?:[\w-]+\.)*example\.(?:com|org|net)$|noreply|^git@github\.com$")}      # no person's address
# the name on his card, and what kind of thing it is: a key is made new, a private detail only leaves the log
PLAIN = {"google_api_key": ("a Google key", "key"), "google_token": ("a Google sign-in", "key"), "google_refresh": ("a lasting Google sign-in", "key"), "openai_key": ("a key that begins with sk-", "key"),
         "claude_key": ("a Claude key", "key"), "voice_key": ("an ElevenLabs key", "key"), "github_token": ("a GitHub key", "key"), "meta_token": ("a Facebook or WhatsApp key", "key"),
         "modal_token": ("a Modal key", "key"), "private_key": ("a private key", "key"), "bearer": ("a sign-in key", "key"), "email": ("an e-mail address", "private"),
         "sheet": ("the link of a Google Sheet", "private"), "drive": ("the link of a Drive file", "private"), "phone": ("a phone number", "private"), "whatsapp": ("a WhatsApp number or message id", "private"),
         "modal_account": ("the name of the Modal account", "private"), "tax_number": ("a tax number", "private"), "his_word": ("one of your private words", "private")}


def look(text):
    """[(line, name)] of a text, each name once a line."""
    pats = dict(PATTERNS); words = [w.strip() for w in str(os.environ.get("LOGSCAN_WORDS") or "").split(",") if len(w.strip()) > 2]
    if words: pats["his_word"] = re.compile(r"(?i)(?<![A-Za-z0-9])(?:" + "|".join(re.escape(w) for w in words) + r")(?![A-Za-z0-9])")
    return [(n, k) for n, line in enumerate(text.splitlines(), 1) for k, c in pats.items() if any(not (k in FINE and FINE[k].search(m.group(0))) for m in c.finditer(line))]


def scan(name, data):
    """[(file, line, name)] of one file's bytes; a zip is opened (its films and pictures are passed over), anything with a zero byte is no text. Raises when a zip cannot be read."""
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return [x for i in z.infolist() if not i.is_dir() and i.file_size <= BIG for x in scan(os.path.basename(i.filename), z.read(i))]
    return [] if b"\0" in data[:4096] else [(name, n, k) for n, k in look(data.decode("utf-8-sig", "replace"))]


class Hub:
    """This repository at GitHub, read with the job's own token."""
    def __init__(self): self.base = "https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"]
    def get(self, path):
        class NoKey(urllib.request.HTTPRedirectHandler):          # a log is handed over by a storage server: the token never goes there
            def redirect_request(self, req, fp, code, msg, headers, url): return urllib.request.Request(url)
        r = urllib.request.Request(self.base + path, headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"})
        with urllib.request.build_opener(NoKey).open(r, timeout=60) as a: return a.read()
    def _pages(self, path, key):
        for page in range(1, 11):
            got = json.loads(self.get(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}"))[key]; yield from got
            if len(got) < 100: return
    def private(self): return bool(json.loads(self.get(""))["private"])
    def runs(self, since):                                        # day by day: GitHub lists no more than 1,000 runs to one question
        day = dt.datetime.now(dt.timezone.utc).date()
        while day >= since: yield from self._pages(f"/actions/runs?status=completed&created={day}", "workflow_runs"); day -= dt.timedelta(days=1)
    def artifacts(self, since):
        return [{"id": a["id"], "run": (a.get("workflow_run") or {}).get("id"), "name": a["name"], "size": a["size_in_bytes"]} for a in self._pages("/actions/artifacts", "artifacts") if not a.get("expired") and a["created_at"][:10] >= str(since)]


def month(out, hub=None, pace=PACE_S):
    """The last DAYS days: every stored file, then every run's log, the newest first, MOST at most. Writes {month, read, unread, finds} to `out`; prints numbers only."""
    hub = hub or Hub(); today = dt.datetime.now(dt.timezone.utc).date(); since = today - dt.timedelta(days=DAYS); finds, read, unread = {}, 0, 0
    todo = [] if hub.private() else [(f"/actions/artifacts/{a['id']}/zip", a["run"], a["name"]) for a in hub.artifacts(since) if a["size"] <= BIG] + [(f"/actions/runs/{r['id']}/logs", r["id"], "log") for r in hub.runs(since)]
    for path, run, name in todo[:MOST]:
        time.sleep(pace)
        try:
            data = hub.get(path)
            if data[:2] != b"PK": raise ValueError("no zip")
            for f, n, k in scan(name, data): finds.setdefault((run, k, f), n)          # the first place of each kind in a file
            read += 1
        except Exception: unread += 1                                                  # a log GitHub has deleted, or one that is broken; its name is not printed
    with open(out, "w", encoding="utf-8") as f: json.dump({"month": f"{today:%Y-%m}", "read": read, "unread": unread + max(0, len(todo) - MOST), "finds": [{"run": r, "file": f_, "line": n, "name": k} for (r, k, f_), n in finds.items()]}, f)
    print(f"logscan: {read} read, {unread} not readable, {max(0, len(todo) - MOST)} not reached, {len(finds)} places found"); return 0


def main(argv):
    if argv[:1] == ["--month"]: return month(argv[1])
    n = 0
    for p in argv:
        with open(p, "rb") as f: got = scan(os.path.basename(p), f.read())
        for name, line, k in got: print(f"{name}:{line}: {k}"); n += 1
    print(f"logscan: {len(argv)} files, {n} places found"); return 1 if n else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
