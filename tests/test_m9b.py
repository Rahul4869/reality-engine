"""M9b: a lost phone, what a pause really does, the true place of the money ceiling, the dashboard paper's paths, and one card for an upload
YouTube refuses for a reason nothing else tells him. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os, re
import pytest
from whatifs import core, cellmoves, manage, notify, publish as PUB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CEILING = "The ceiling stands in the Sheet, cell `BUDGET_CEILING_INR`"
SAID = "Open YouTube Studio on your phone, it says what it needs."


def _read(rel):
    with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as f: return f.read()

def _day(n, hour=6): return dt.datetime(2027, 1, n, hour, 0, tzinfo=dt.timezone.utc)


# ---------------------------------------------------------------- 1. the lost phone, on the page
def test_the_page_offers_a_new_pin_and_says_what_it_does():
    page = _read("mission_control/mission_control.html")
    assert ">New PIN</button>" in page and 'fetch("api/pin"' in page
    note = re.search(r'id="pinNote"[^>]*>([^<]+)<', page)
    assert note and "signs out every phone" in note.group(1)
    owner = _read("docs/CURRENT/OWNER_HELP.md")
    parts = re.split(r"(?m)^## ", owner)
    assert "**New PIN**" in parts[1] and "every phone" in parts[1].lower() and "every phone" in parts[4].lower()


# ---------------------------------------------------------------- 2. what a pause really does
def test_a_pause_holds_the_long_videos_of_the_plan_and_the_drawn_long_films(monkeypatch):
    """M9c: hold_scheduled reads both tabs - a drawn long film stands on tab Specials, its date on tab Stories."""
    asked = []
    monkeypatch.setattr(PUB, "yt_set_privacy", lambda vid, p: asked.append(vid) or True)
    soon = core.iso(core.now_utc() + dt.timedelta(hours=5))
    core.store().append("Episodes", [{"episode_id": "EP1", "status": "SCHEDULED", "yt_id": "plan1", "slot_et": soon}])
    core.store().append("Specials", [{"id": "SF1", "kind": "setfilm", "status": "POSTED", "yt_id": "drawn1"}])
    from whatifs import comicfilm as CF
    CF._try("SF1", {"at": soon}, core.now_utc())
    assert manage.hold_scheduled("paused") == 2 and asked == ["plan1", "drawn1"]

def test_the_cell_and_the_page_say_what_a_pause_does_and_when():
    note = core.DEFAULTS["PAUSED"][1]
    assert "stops everything" not in note
    for word in ("next run", "30 minutes", "55", "every film that is not public yet"): assert word in note, word
    worker = _read("mission_control/worker.js")
    assert "env.WATCHDOG_STALE_MIN || 45" in worker and "7,37 * * * *" in _read(".github/workflows/pipeline.yml")      # the 30 and the 55 (45 + the outside clock's 10)
    page = _read("mission_control/mission_control.html")
    for old in ("anything not yet released", "Nothing new is made or released until you resume", "nothing new is made or released until you resume"):
        assert old not in page, old
    assert page.lower().count("every film that is not public yet") >= 4

def test_the_true_note_reaches_his_sheet_and_leaves_his_own_words_alone():
    st = core.store()
    st.append("Settings", [{"key": "PAUSED", "value": "FALSE", "note": "TRUE stops everything"}])
    cellmoves.true_notes(st)
    row = next(r for r in st.rows("Settings") if r["key"] == "PAUSED")
    assert row["note"] == core.DEFAULTS["PAUSED"][1] and row["value"] == "FALSE"
    st.update("Settings", "key", "PAUSED", {"note": "my own note"})
    cellmoves.true_notes(st)
    assert next(r for r in st.rows("Settings") if r["key"] == "PAUSED")["note"] == "my own note"
    assert "true_notes(st)" in _read("whatifs/cellmoves.py").split("def first_job")[1]


# ---------------------------------------------------------------- 3. money, 4. paths
def test_claude_md_and_system_md_say_where_the_ceiling_stands():
    assert CEILING in _read("CLAUDE.md") and CEILING in _read("docs/CURRENT/SYSTEM.md")
    assert "Rs 5,000" not in _read("CLAUDE.md")
    line = next(ln for ln in _read("docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md").splitlines() if "Rs 5,000/month all-in" in ln)
    assert "replaced" in line, line

def test_the_dashboard_paper_names_only_paths_that_exist():
    doc = _read("mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md")
    assert not re.findall(r"(?<![\w/])(?:relay|dashboard)/[\w.]*", doc)
    named = re.findall(r"mission_control/[\w./-]+\.\w+", doc)
    assert named and all(os.path.isfile(os.path.join(ROOT, *p.split("/"))) for p in named), named


# ---------------------------------------------------------------- 5. an upload YouTube refuses
class _Reply:
    def __init__(self, code, body=None, headers=None):
        self.status_code, self.body, self.headers = code, body or {}, headers or {}; self.text = json.dumps(self.body)
    def json(self): return self.body

def _no(code, reason, words): return _Reply(code, {"error": {"code": code, "message": words, "errors": [{"reason": reason, "message": words}]}})

def _youtube(monkeypatch, start, put=None):
    """The real upload road (not the offline stand-in) against a made-up YouTube. -> the list of requests sent."""
    sent = []
    monkeypatch.setattr(PUB, "FAKE", False)
    monkeypatch.setattr(PUB, "gheaders", lambda *a, **k: {"Authorization": "none"})
    monkeypatch.setattr(core.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB.requests, "post", lambda *a, **k: sent.append("start") or start)
    monkeypatch.setattr(PUB.requests, "put", lambda *a, **k: sent.append("chunk") or put)
    return sent

def _send(tmp_path, now):
    path = tmp_path / "film.mp4"; path.write_bytes(b"0" * 10)
    return PUB.yt_upload(str(path), "A title", "Words.", [], guard=False, ledger=False, verify=False, hd_gate=False, now=now)

def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "pipeline_stop|yt_refused"]

PROOF = "Verify your identity to keep uploading. <a href='https://example.invalid'>Learn more</a>"

def test_a_refusal_on_two_upload_days_in_a_row_is_one_card_in_youtubes_words(monkeypatch, tmp_path, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    sent = _youtube(monkeypatch, _no(403, "forbidden", PROOF))
    for when in (_day(5, 6), _day(5, 9)):
        with pytest.raises(RuntimeError): _send(tmp_path, when)
    assert _cards() == []
    for when in (_day(6), _day(6, 9), _day(8)):
        before = len(sent)
        with pytest.raises(RuntimeError): _send(tmp_path, when)
        assert len(sent) > before      # the card stops nothing: the upload is still tried
    card = _cards()
    assert len(card) == 1 and card[0]["kind"] == "pipeline_stop"
    text = card[0]["text"]
    assert SAID in text and "Verify your identity to keep uploading." in text and "forbidden" in text and "<" not in text and len(text) <= 300, text
    assert not manage.paused()

def test_an_upload_youtube_takes_ends_the_count_and_closes_the_card(monkeypatch, tmp_path):
    _youtube(monkeypatch, _no(401, "youtubeSignupRequired", "Unauthorized"))
    for n in (5, 6):
        with pytest.raises(RuntimeError): _send(tmp_path, _day(n))
    assert [r["status"] for r in _cards()] == ["OPEN"]
    _youtube(monkeypatch, _Reply(200, headers={"Location": "https://upload.invalid/1"}), put=_Reply(200, {"id": "vid1"}))
    assert _send(tmp_path, _day(7)) == "vid1"
    assert [r["status"] for r in _cards()] != ["OPEN"] and not core.S("YT_REFUSED_ON")

@pytest.mark.parametrize("reply", [_no(403, "quotaExceeded", "The quota is used up."), _no(503, "backendError", "Try later."), _no(429, "rateLimitExceeded", "Slow down.")])
def test_a_known_or_passing_answer_is_not_counted(monkeypatch, tmp_path, reply):
    _youtube(monkeypatch, reply)
    for n in (5, 6, 7):
        with pytest.raises(RuntimeError): _send(tmp_path, _day(n))
    assert _cards() == [] and not core.S("YT_REFUSED_ON")

def test_the_upload_limit_and_a_refused_piece_of_the_file_are_counted(monkeypatch, tmp_path):
    from whatifs import drift as DR
    _youtube(monkeypatch, _no(400, "uploadLimitExceeded", "The user has exceeded the number of videos they may upload."))
    with pytest.raises(DR.QuotaHeld): _send(tmp_path, _day(5))
    assert core.S("YT_REFUSED_ON") == "2027-01-05"
    _youtube(monkeypatch, _Reply(200, headers={"Location": "https://upload.invalid/1"}), put=_no(403, "forbidden", "This channel may not upload."))
    with pytest.raises(RuntimeError): _send(tmp_path, _day(9))
    assert len(_cards()) == 1 and "This channel may not upload." in _cards()[0]["text"]
