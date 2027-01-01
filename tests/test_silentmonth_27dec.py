"""27 Dec 2026: owner away and WhatsApp dead. Offline, fake services only, ASCII."""
import csv
import datetime as dt
import io
import json
import os
import re
import zipfile

from whatifs import caretaker as CTK, core, dash as D, digests as DG, lastday as LD, manage as MG, notify as NT, publish as PUB, release as REL, wa as WA, ypp
from whatifs.org import risk as RISK

T0 = dt.datetime(2027, 1, 10, 12, 30, tzinfo=dt.timezone.utc)  # 18:00 IST


def _setup_screens(setting, monkeypatch):
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: False)      # job 107 (1): the cards are written at the machine's hour, days before T0: he answers here
    setting("MESSAGES_FEW_ON", "FALSE")      # these tests are of each kind's own roads; the law of few messages (1 Jan 2027, item 1882, it ships TRUE) has tests/test_messages_1jan.py: a page that is back stands on the dashboard alone, a stop still goes to him
    setting("TWO_SCREENS_ON", "TRUE")
    setting("NEEDS_LIST_ON", "TRUE")
    setting("CARDS_ONE_RULE_ON", "TRUE")
    setting("LASTDAY_ON", "TRUE")
    setting("QUIET_HOURS_IST", "00:00-00:00")
    setting("OPERATOR_EMAIL", "owner@example.com")
    setting("YT_CHANNEL_OURS", "UCours")
    monkeypatch.setenv("GH_REPO", "o/r")
    mails = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": mails.append((subj, html, kind)) or True)
    monkeypatch.setattr(WA, "push", lambda *a, **k: "")  # WhatsApp refuses every message
    return mails


# ------------------------------------------------------------------ 1. WhatsApp dead: mail carries the same buttons and never duplicates a recent digest
def test_needs_mail_carries_buttons_and_whole_words_when_whatsapp_is_dead(setting, monkeypatch):
    mails = _setup_screens(setting, monkeypatch)
    aid = NT.send(
        "api_drift",
        "A newer Claude API version is served: 2026-10-21 (in use: 2023-06-01). "
        "Please look at the change list in Expiry_Calendar before moving anything forward so nothing breaks unexpectedly.",
        [("Build the move", "BUILD ANTH_VERSION 2026-10-21"), ("Not now", "WAIT")],
        tier="week",
        default="it stays on 2023-06-01",
        expires_h=72,
        dedupe_key="drift|move|ANTH_VERSION|2026-10-21",
    )
    assert DG.needs_tick(now=T0) is True
    assert len(mails) == 1
    _subj, html, _kind = mails[0]
    assert f"ACT%20{aid}%20BUILD%20ANTH_VERSION%202026-10-21" in html and "Build the move" in html, html
    assert f"ACT%20{aid}%20WAIT" in html and "Not now" in html, html
    assert "Expiry_Calendar" in html, html
    snap = D.build_snapshot()
    item = next(n for n in snap["needs"] if n["id"] == aid)
    assert list(item["verbs"].keys()) == ["Build the move", "Not now"]


def test_needs_tick_does_not_send_a_second_mail_right_after_digest_when_whatsapp_is_dead(setting, monkeypatch):
    mails = _setup_screens(setting, monkeypatch)
    NT.send("expiry", "Anthropic key balance check expired.", [("Done", "RENEWED")], tier="week", default="stays expired", expires_h=72, dedupe_key="exp|1")
    NT.digest(now=T0, force=True)
    assert len(mails) == 1
    assert DG.needs_tick(now=T0 + dt.timedelta(minutes=5)) is True
    assert len(mails) == 1, mails


# ------------------------------------------------------------------ 2. Silent month doc + bounds
def test_silent_month_doc_is_ascii_and_at_most_60_lines():
    p = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs", "SILENT_MONTH.md")
    assert os.path.isfile(p), "docs/SILENT_MONTH.md missing"
    raw = open(p, "rb").read()
    assert b"\r" not in raw, "CRLF found"
    txt = raw.decode("ascii")
    assert len(txt.splitlines()) <= 60, f"{len(txt.splitlines())} lines"
    for term in ("POST_BY_HAND_H", "LONG_BY_HAND", "end screen", "Related video", "pin", "playlist", "Community", "Done"):
        assert term.lower() in txt.lower(), term


# ------------------------------------------------------------------ 3. Copyright claim (daily, 5-day last day) and YouTube strike (stop YT 7 days, IG/FB go on, resume day 8)
def test_claim_watch_runs_daily_and_states_five_day_last_day_once(setting, monkeypatch):
    _setup_screens(setting, monkeypatch)
    st = core.store()
    st.append("Episodes", [{"episode_id": "EP1", "title": "Music Test Film", "yt_id": "ytClaim1111", "status": "LIVE", "slot_et": "2027-01-01T12:00:00Z"}])

    def q(start, end, metrics, dims="creatorContentType"):
        if dims == "video":
            return {"rows": [["ytClaim1111", 1500, 0.0], ["ytEarn22222", 2000, 4.0]]}
        return {"rows": [["videoOnDemand", 4.0]]}

    monkeypatch.setattr(ypp, "_query", q)
    # Daily check must exist outside the Sunday-only block in manage.py
    src = open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "whatifs", "manage.py"), encoding="utf-8").read()
    sunday_pos = src.index('now_utc().strftime("%a") in ("Sun",)')
    claim_pos = src.index("YPPW.claim_watch()")
    assert claim_pos < sunday_pos, "ypp.claim_watch() must run daily, not only on Sundays"

    monkeypatch.setattr(core, "now_utc", lambda: T0)
    monkeypatch.setattr(NT, "now_utc", lambda: T0)
    got = ypp.claim_watch(T0)
    assert got == ["ytClaim1111"]
    cards = [r for r in st.rows("Owner_Actions") if r.get("kind") == "copyright_claim"]
    assert len(cards) == 1
    assert "15 January 2027" in cards[0]["text"], cards[0]["text"]
    assert "5 days" in cards[0]["text"], cards[0]["text"]
    exp = core.parse_iso(cards[0]["expires_at"])
    assert exp is not None and abs((exp - T0).total_seconds() - 5 * 86400) < 120
    # Calling again creates no second card
    assert ypp.claim_watch(T0 + dt.timedelta(days=1)) == []
    assert len([r for r in st.rows("Owner_Actions") if r.get("kind") == "copyright_claim"]) == 1


def test_strike_stops_youtube_for_seven_days_keeps_meta_going_and_resumes_by_itself(setting, monkeypatch, tmp_path):
    _setup_screens(setting, monkeypatch)
    setting("UPLOAD_LOCK", "off")
    setting("RELEASE_SHEET_ON", "TRUE")
    setting("META_ON", "TRUE")
    setting("IG_USER_ID", "2")
    setting("FB_PAGE_ID", "1")
    setting("ANTI_MYTH_ON", "FALSE")
    st = core.store()

    vid_path = tmp_path / "clip.mp4"
    vid_path.write_bytes(b"fake-mp4-bytes")
    st.append("Specials", [{"kind": "short", "id": "SH1", "title": "Strike Film", "status": "APPROVED", "file": str(vid_path), "made": core.iso(T0), "ts": core.iso(T0), "sec": "30"}])
    st.append("Feature_Ledger", [{"ts": core.iso(T0), "episode_id": "SH1", "stage": "public_door", "feature": "judge", "status": "pass", "evidence": "ok", "promise": ""}])

    sent = []
    real_yt_upload = PUB.yt_upload
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append("yt") or "ytNew111111")
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"privacy": "public", "processed": True, "ai_label": True, "category": "27"})
    monkeypatch.setattr(PUB, "ig_reel", lambda *a, **k: sent.append("ig") or "ig1")
    monkeypatch.setattr(PUB, "fb_reel", lambda *a, **k: sent.append("fb") or "fb1")
    monkeypatch.setattr(PUB, "ig_read", lambda mid: {"caption": "", "reel": True})
    monkeypatch.setattr(PUB, "fb_read", lambda mid: {"description": ""})
    monkeypatch.setattr(PUB, "yt_playlist", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "unheld_new", lambda since=None: [])
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="?": "")
    monkeypatch.setattr(REL, "SMALL", False)
    monkeypatch.setattr(REL, "probe", lambda p: {"w": 1080, "h": 1920, "sec": 30.0, "fps": 30.0, "codec": "h264", "pix": "yuv420p"})
    monkeypatch.setattr(REL, "cover", lambda row, c=None: None)
    monkeypatch.setattr(REL, "_look_for", lambda *a, **k: False)
    monkeypatch.setattr(REL, "_there", lambda *a, **k: {})
    monkeypatch.setattr(REL, "_door", lambda *a, **k: "")
    monkeypatch.setattr(REL, "rule", lambda sid: "")
    monkeypatch.setattr(REL, "master", lambda row, p=None: (str(vid_path), "strike-sha-27dec"))
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: True)
    monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "trial_ok", lambda *a, **k: False)

    aid = RISK.strike(T0, vid="ytBad111111", now=T0)
    assert aid
    strike_cards = [r for r in st.rows("Owner_Actions") if r.get("kind") == "risk_lock"]
    assert len(strike_cards) == 1
    assert "17 January 2027" in strike_cards[0]["text"], strike_cards[0]["text"]
    assert LD.strike_until(T0 + dt.timedelta(days=1)) is not None

    # During the 7-day strike: YouTube is paused, Instagram and Facebook go on
    res = REL.short("SH1", path=str(vid_path), now=T0 + dt.timedelta(days=1))
    assert "yt" not in sent, f"YouTube uploaded during strike: {sent}"
    assert "ig" in sent and "fb" in sent, f"IG/FB stopped during YouTube strike: {sent} {res}"
    assert res["states"]["youtube"] == REL.RETRY

    # Direct yt_upload is also blocked during the 7-day strike
    blocked = False
    try:
        real_yt_upload(str(vid_path), "Blocked", "desc", [], now=T0 + dt.timedelta(days=2))
    except RuntimeError as e:
        blocked = "strike" in str(e).lower()
    assert blocked, "publish.yt_upload did not refuse during active strike"

    # After 7 days: strike upload stop ends automatically and YouTube uploads resume
    after = T0 + dt.timedelta(days=7, hours=1)
    assert LD.strike_until(after) is None
    vid = real_yt_upload(str(vid_path), "Resumed", "desc", [], now=after)
    assert vid.startswith("FAKE_")


# ------------------------------------------------------------------ 4. Lost Sheet tab: emptied AND deleted/gone
class _FakeResp:
    def __init__(self, code, data=None, text=""):
        self.status_code = code
        self._data = data if data is not None else {}
        self.text = text or (json.dumps(self._data) if data is not None else "")

    def json(self):
        return self._data


class _FakeSheetAPI:
    """In-memory Google Sheets REST backend that fails with 400 Unable to parse range when a tab is deleted."""
    def __init__(self):
        self.tabs = {}
        self.ids = {}
        self.calls = []

    def create(self, tab, rows=None):
        self.tabs[tab] = [list(core.TABS[tab])] + [[str(r.get(c, "")) for c in core.TABS[tab]] for r in (rows or [])]
        self.ids[tab] = len(self.ids) + 1

    def drop(self, tab):
        self.tabs.pop(tab, None)
        self.ids.pop(tab, None)

    def __call__(self, method, url, **kw):
        p = url.split("/spreadsheets/S1", 1)[1]
        self.calls.append((method, p))
        if method == "GET" and p.startswith("?fields="):
            return _FakeResp(200, {"sheets": [{"properties": {"sheetId": self.ids[t], "title": t, "gridProperties": {"columnCount": max(26, len(core.TABS[t]) + 2)}}} for t in self.tabs]})
        if method == "POST" and p == ":batchUpdate":
            for req in (kw.get("json") or {}).get("requests") or []:
                if "addSheet" in req:
                    t = req["addSheet"]["properties"]["title"]
                    self.tabs[t] = []
                    self.ids[t] = len(self.ids) + 1
            return _FakeResp(200, {})
        if method == "GET" and p.startswith("/values:batchGet"):
            ranges = (kw.get("params") or {}).get("ranges") or []
            vrs = []
            for rg in ranges:
                t = rg.split("!")[0].strip("'")
                if t not in self.tabs:
                    return _FakeResp(400, text=f"Unable to parse range: {t}")
                vals = self.tabs[t][:1] if rg.endswith("!1:1") else self.tabs[t]
                vrs.append({"range": rg, "values": vals})
            return _FakeResp(200, {"valueRanges": vrs})
        if "/values/" in p:
            rest = p.split("/values/", 1)[1].split("?", 1)[0]
            tab = re.split(r"[!:]", rest, maxsplit=1)[0]
            if tab not in self.tabs:
                return _FakeResp(400, text=f"Unable to parse range: {tab}")
            if method == "GET":
                return _FakeResp(200, {"values": self.tabs[tab]})
            if rest.endswith(":clear"):
                self.tabs[tab] = self.tabs[tab][:1]
                return _FakeResp(200, {})
            vals = (kw.get("json") or {}).get("values") or []
            if rest.endswith("!A1"):
                self.tabs[tab] = vals + self.tabs[tab][1:]
                return _FakeResp(200, {})
            if rest.endswith("!A2"):
                self.tabs[tab] = self.tabs[tab][:1] + vals
                return _FakeResp(200, {})
            if rest.endswith(":append"):
                if not self.tabs[tab]:
                    self.tabs[tab] = [list(core.TABS[tab])]
                self.tabs[tab].extend(vals)
                return _FakeResp(200, {})
        if method == "POST" and p == "/values:batchUpdate":
            for item in (kw.get("json") or {}).get("data") or []:
                rng = item["range"]
                tab, ref = rng.split("!", 1)
                tab = tab.strip("'")
                m = re.match(r"([A-Z]+)(\d+)", ref)
                col_s, row_i = m.group(1), int(m.group(2)) - 1
                col_i = 0
                for ch in col_s:
                    col_i = col_i * 26 + (ord(ch) - 64)
                col_i -= 1
                while len(self.tabs[tab]) <= row_i:
                    self.tabs[tab].append([])
                while len(self.tabs[tab][row_i]) <= col_i:
                    self.tabs[tab][row_i].append("")
                self.tabs[tab][row_i][col_i] = item["values"][0][0]
            return _FakeResp(200, {})
        raise AssertionError(f"Unhandled {method} {url}")


def test_lost_and_emptied_tabs_are_restored_with_loss_and_said_once(setting, monkeypatch):
    _setup_screens(setting, monkeypatch)
    setting("SHEET_BACKUP_ON", "TRUE")
    api = _FakeSheetAPI()
    for t in core.TABS:
        api.create(t)
    monkeypatch.setattr(core.requests, "request", api)
    monkeypatch.setattr(core, "gheaders", lambda: {})
    monkeypatch.setattr(core, "gmain_headers", lambda: {})
    monkeypatch.setattr(core, "SHEET_PER_MIN", 10000)
    st = core.SheetStore("S1")
    monkeypatch.setattr(core, "store", lambda: st)
    monkeypatch.setattr(CTK, "store", lambda: st)
    monkeypatch.setattr(NT, "store", lambda: st)

    st.append("Lessons", [{"ts": "2027-01-03T00:00:00Z", "lesson": "keep it tight", "evidence": "e1", "applies_to": "writer"}])
    st.append("Viewer_Questions", [{"ts": "2027-01-03T00:00:00Z", "video_id": "v1", "comment_id": "c1", "author": "a", "text": "why?", "used": ""}])

    held = {}
    def up(path, name, public=False):
        fid = "f_" + name
        held[fid] = open(path, "rb").read()
        return fid, f"https://drive.google.com/{fid}"
    def down(fid, out):
        open(out, "wb").write(held[fid])
        return out
    monkeypatch.setattr(CTK, "FAKE", False)
    monkeypatch.setattr(PUB, "drive_upload", up)
    monkeypatch.setattr(PUB, "drive_download", down)

    bname = CTK.backup(T0)
    assert bname
    # Add rows AFTER backup (this represents what would be lost on restore)
    st.append("Lessons", [{"ts": "2027-01-12T00:00:00Z", "lesson": "lost after backup", "evidence": "e2", "applies_to": "writer"}])
    # 1. Empty one tab; 2. Delete (drop) the other tab completely
    api.tabs["Lessons"] = []
    api.drop("Viewer_Questions")

    # Dry run must not crash on the deleted tab
    plan = CTK.restore(tab="Viewer_Questions", now=T0 + dt.timedelta(days=2), st=st)
    assert plan["mode"] == "dry run" and plan["ok"]
    assert "missing" in " ".join(plan["lines"]).lower()

    # Restore both emptied and deleted tabs
    r1 = CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, now=T0 + dt.timedelta(days=2), st=st)
    assert r1["ok"] and [r["lesson"] for r in st.rows("Lessons")] == ["keep it tight"]
    r2 = CTK.restore(tab="Viewer_Questions", word=CTK.RESTORE_WORD, now=T0 + dt.timedelta(days=2), st=st)
    assert r2["ok"] and [r["text"] for r in st.rows("Viewer_Questions")] == ["why?"]

    # Said once per restored tab, naming the backup (so the owner sees what was lost)
    notes = [r for r in st.rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("tab_restored|")]
    assert len(notes) == 2, notes
    assert any("Lessons" in n["text"] and bname in n["text"] and "after" in n["text"].lower() for n in notes)
    assert any("Viewer_Questions" in n["text"] and bname in n["text"] and "after" in n["text"].lower() for n in notes)

    # Repeating the same restore sends no duplicate notice
    api.tabs["Lessons"] = []
    CTK.restore(tab="Lessons", word=CTK.RESTORE_WORD, now=T0 + dt.timedelta(days=2), st=st)
    notes2 = [r for r in st.rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("tab_restored|")]
    assert len(notes2) == 2


# ------------------------------------------------------------------ 5. risk_gone auto-reopen (7 d -> 1 film -> 48 h -> clear; 14 d on repeat; owner lock untouched)
def test_risk_gone_lock_reopens_after_7_days_posts_one_film_waits_48h_and_clears(setting, monkeypatch):
    mails = _setup_screens(setting, monkeypatch)
    setting("UPLOAD_LOCK", "off")
    setting("UPLOAD_LOCK_META", "{}")
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="?": "")
    monkeypatch.setattr(RISK, "platform_flag", lambda now=None, st=None: [])
    RISK.lock("ytGone1", "gone", now=T0, title="Gone Film")
    assert core.S("UPLOAD_LOCK") == "on"
    meta = RISK.lock_meta()
    assert meta["reason"] == "gone" and meta["wait_days"] == 7 and meta["stage"] == "locked"

    # Too soon (day 6): stays locked
    assert RISK.lock_step(T0 + dt.timedelta(days=6)) == "waiting"
    assert core.S("UPLOAD_LOCK") == "on"

    # Day 7 + 1 h, clean: opens for ONE test film, tells owner (mail + dash, no buttons)
    t_open = T0 + dt.timedelta(days=7, hours=1)
    assert RISK.lock_step(t_open) == "opened_probe"
    assert core.S("UPLOAD_LOCK") == "off"
    assert RISK.lock_meta()["stage"] == "probe"
    assert not RISK.probe_full("SH1")
    RISK.mark_probe_sent("ytProbe1", t_open + dt.timedelta(minutes=10))
    assert RISK.probe_full("SH2") is True

    # Before 48 h: stays in probe
    assert RISK.lock_step(t_open + dt.timedelta(hours=47)) == "probing"
    assert RISK.probe_full("SH2") is True

    # After 48 h, clean: clears back to normal
    t_clear = t_open + dt.timedelta(hours=49)
    assert RISK.lock_step(t_clear) == "cleared"
    assert RISK.lock_meta() == {}
    assert RISK.probe_full("SH2") is False
    # Each step sent one no-answer line to mail and dashboard
    assert len(mails) >= 3
    notes = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("risk_auto|")]
    assert len(notes) == 3 and all(json.loads(r.get("buttons") or "[]") == [] for r in notes)


def test_risk_gone_lock_extends_to_14_days_if_another_film_vanishes(setting, monkeypatch):
    mails = _setup_screens(setting, monkeypatch)
    setting("UPLOAD_LOCK", "off")
    setting("UPLOAD_LOCK_META", "{}")
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="?": "")
    RISK.lock("ytGone1", "gone", now=T0, title="Gone 1")
    # Another film vanished during the 7-day wait
    monkeypatch.setattr(RISK, "platform_flag", lambda now=None, st=None: [{"fires": True, "point": "ytGone2", "kind": "gone", "title": "Gone 2"}])
    t7 = T0 + dt.timedelta(days=7, hours=1)
    assert RISK.lock_step(t7) == "extended_14d"
    assert core.S("UPLOAD_LOCK") == "on"
    assert RISK.lock_meta()["wait_days"] == 14
    assert mails

    # Still locked after 10 days; opens cleanly after 14 days once nothing more vanishes
    monkeypatch.setattr(RISK, "platform_flag", lambda now=None, st=None: [])
    assert RISK.lock_step(t7 + dt.timedelta(days=10)) == "waiting"
    assert RISK.lock_step(t7 + dt.timedelta(days=14, hours=1)) == "opened_probe"
    assert core.S("UPLOAD_LOCK") == "off"


def test_owner_manual_lock_is_never_opened_by_code(setting, monkeypatch):
    _setup_screens(setting, monkeypatch)
    setting("UPLOAD_LOCK", "off")
    setting("UPLOAD_LOCK_META", "{}")
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="?": "")
    monkeypatch.setattr(RISK, "platform_flag", lambda now=None, st=None: [])
    ok, _note = D.route("SET|upload_lock|on")
    assert ok and core.S("UPLOAD_LOCK") == "on"
    assert RISK.lock_meta()["stage"] == "manual"
    assert RISK.lock_step(T0 + dt.timedelta(days=30)) == ""
    assert core.S("UPLOAD_LOCK") == "on"


# ------------------------------------------------------------------ 6. Auto-restore of lost tabs (2 checks >= 30m, 1/day, never fewer rows / RESTORE_NEVER / manual running, money tab spend floor)
def _fake_sheet_with_backup(setting, monkeypatch):
    mails = _setup_screens(setting, monkeypatch)
    setting("SHEET_BACKUP_ON", "TRUE")
    setting("TAB_LOST_SEEN", "{}")
    setting("RESTORE_RUNNING", "")
    setting("SPEND_FLOOR", "")
    prior_settings = core.store().rows("Settings")
    api = _FakeSheetAPI()
    for t in core.TABS:
        api.create(t)
    monkeypatch.setattr(core.requests, "request", api)
    monkeypatch.setattr(core, "gheaders", lambda: {})
    monkeypatch.setattr(core, "gmain_headers", lambda: {})
    monkeypatch.setattr(core, "SHEET_PER_MIN", 10000)
    st = core.SheetStore("S1")
    if prior_settings:
        st.append("Settings", prior_settings)
    monkeypatch.setattr(core, "store", lambda: st)
    monkeypatch.setattr(CTK, "store", lambda: st)
    monkeypatch.setattr(NT, "store", lambda: st)
    held = {}
    monkeypatch.setattr(CTK, "FAKE", False)
    monkeypatch.setattr(PUB, "drive_upload", lambda p, n, public=False: (held.__setitem__("f_" + n, open(p, "rb").read()) or ("f_" + n, "u")))
    monkeypatch.setattr(PUB, "drive_download", lambda f, o: (open(o, "wb").write(held[f]) and o))
    return st, api, mails


def test_auto_restore_waits_for_two_checks_30_min_apart_and_restores_once_a_day(setting, monkeypatch):
    st, api, mails = _fake_sheet_with_backup(setting, monkeypatch)
    st.append("Lessons", [{"ts": "2027-01-03T00:00:00Z", "lesson": "keep it tight", "evidence": "e1", "applies_to": "writer"}])
    st.append("Viewer_Questions", [{"ts": "2027-01-03T00:00:00Z", "video_id": "v1", "comment_id": "c1", "author": "a", "text": "why?", "used": ""}])
    st.append("Hook_Candidates", [{"ts": "2027-01-03T00:00:00Z", "hook": "h1"}])
    bname = CTK.backup(T0)
    assert bname
    # Header kept with 0 data rows -> merely fewer rows, must NOT restore
    api.tabs["Lessons"] = [list(core.TABS["Lessons"])]
    # Wholly missing tab
    api.drop("Viewer_Questions")

    r1 = CTK.auto_restore(now=T0 + dt.timedelta(hours=1), st=st)
    assert r1["restored"] == []
    assert "Viewer_Questions" not in api.tabs
    # Too soon (< 30 min)
    r2 = CTK.auto_restore(now=T0 + dt.timedelta(hours=1, minutes=15), st=st)
    assert r2["restored"] == []
    assert "Viewer_Questions" not in api.tabs
    # >= 30 min apart: restores Viewer_Questions, leaves Lessons alone
    r3 = CTK.auto_restore(now=T0 + dt.timedelta(hours=1, minutes=35), st=st)
    assert r3["restored"] == ["Viewer_Questions"]
    assert [r["text"] for r in st.rows("Viewer_Questions")] == ["why?"]
    assert st.rows("Lessons") == []  # merely fewer rows: untouched
    assert any("Viewer_Questions" in m[1] and bname in m[1] for m in mails)

    # Second lost tab on the same day: skipped (once a day at most)
    api.drop("Hook_Candidates")
    CTK.auto_restore(now=T0 + dt.timedelta(hours=2), st=st)
    r4 = CTK.auto_restore(now=T0 + dt.timedelta(hours=3), st=st)
    assert r4["restored"] == [] and "Hook_Candidates" not in api.tabs


def test_auto_restore_skips_restore_never_and_manual_restore_in_progress(setting, monkeypatch):
    st, api, _mails = _fake_sheet_with_backup(setting, monkeypatch)
    st.append("Episodes", [{"episode_id": "EP1", "title": "Keep Me", "status": "LIVE"}])
    st.append("Viewer_Questions", [{"ts": "2027-01-03T00:00:00Z", "video_id": "v1", "comment_id": "c1", "author": "a", "text": "why?", "used": ""}])
    CTK.backup(T0)
    api.drop("Episodes")  # RESTORE_NEVER, non-money tab
    api.drop("Viewer_Questions")

    # Manual restore running -> skips everything
    setting("RESTORE_RUNNING", core.iso(T0 + dt.timedelta(hours=1)))
    r_man = CTK.auto_restore(now=T0 + dt.timedelta(hours=1, minutes=5), st=st)
    assert r_man["restored"] == [] and "manual" in r_man.get("skipped", "").lower()

    # Clear manual restore flag; Episodes is RESTORE_NEVER so stays untouched, Viewer_Questions restores
    setting("RESTORE_RUNNING", "")
    CTK.auto_restore(now=T0 + dt.timedelta(hours=2), st=st)
    r_ok = CTK.auto_restore(now=T0 + dt.timedelta(hours=2, minutes=35), st=st)
    assert r_ok["restored"] == ["Viewer_Questions"]
    assert "Episodes" not in api.tabs


def test_auto_restore_money_tab_uses_higher_of_copy_and_seller_bills_or_usual_spend(setting, monkeypatch):
    from whatifs import governor as G
    st, api, mails = _fake_sheet_with_backup(setting, monkeypatch)
    t_bak = dt.datetime(2027, 1, 3, 12, 0, tzinfo=dt.timezone.utc)
    st.append("Cost_Log", [
        {"ts": "2027-01-01T10:00:00Z", "provider": "fal", "item": "clip", "inr": "100", "basis": "measured", "usd": "1"},
        {"ts": "2027-01-02T10:00:00Z", "provider": "fal", "item": "clip", "inr": "100", "basis": "measured", "usd": "1"},
        {"ts": "2027-01-03T10:00:00Z", "provider": "fal", "item": "clip", "inr": "100", "basis": "measured", "usd": "1"},
    ])
    bname = CTK.backup(t_bak)
    assert bname
    # Wipe Cost_Log header AND all rows
    api.tabs["Cost_Log"] = []

    # Case A: sellers' bills readable and higher (Rs 520)
    monkeypatch.setattr(CTK, "seller_bills_inr", lambda now=None: 520.0)
    t_now = t_bak + dt.timedelta(days=2)
    monkeypatch.setattr(core, "now_utc", lambda: t_now)
    monkeypatch.setattr(G, "now_utc", lambda: t_now)
    CTK.auto_restore(now=t_now, st=st)
    r_a = CTK.auto_restore(now=t_now + dt.timedelta(minutes=35), st=st)
    assert r_a["restored"] == ["Cost_Log"]
    assert G.own_spend_inr(t_now) >= 520.0
    assert any("Cost_Log" in m[1] and bname in m[1] for m in mails)

    # Case B: sellers' bills unreadable -> copy (300) + usual daily (100/day) * 2 days = 500
    setting("TAB_LOST_SEEN", "{}")
    setting("SPEND_FLOOR", "")
    api.tabs["Cost_Log"] = []
    monkeypatch.setattr(CTK, "seller_bills_inr", lambda now=None: None)
    CTK.auto_restore(now=t_now, st=st)
    r_b = CTK.auto_restore(now=t_now + dt.timedelta(minutes=35), st=st)
    assert r_b["restored"] == ["Cost_Log"]
    assert G.own_spend_inr(t_now) >= 500.0


# ------------------------------------------------------------------ 7. Five review mends (red first)
def test_lost_tab_recreated_by_learn_is_still_restored_and_new_row_is_kept(setting, monkeypatch, tmp_path):
    st, api, mails = _fake_sheet_with_backup(setting, monkeypatch)
    monkeypatch.setattr(core, "now_utc", lambda: T0)
    monkeypatch.setattr(CTK, "now_utc", lambda: T0)
    st.append("Viewer_Questions", [{"ts": "2027-01-03T00:00:00Z", "video_id": "v1", "comment_id": "c1", "author": "a", "text": "old question", "used": ""}])
    bname = CTK.backup(T0)
    assert bname

    # Tab is dropped, then ensure_tabs() runs (as manage.learn() does first) and one new row is written
    api.drop("Viewer_Questions")
    st.ensure_tabs()
    assert "Viewer_Questions" in api.tabs
    seen = json.loads(core.S("TAB_LOST_SEEN") or "{}")
    assert "Viewer_Questions" in seen
    st.append("Viewer_Questions", [{"ts": "2027-01-10T12:40:00Z", "video_id": "v2", "comment_id": "c2", "author": "b", "text": "new question", "used": ""}])

    # Next daily step brings old rows back FIRST and keeps the new row
    r = CTK.auto_restore(now=T0 + dt.timedelta(minutes=35), st=st)
    assert r["restored"] == ["Viewer_Questions"]
    texts = [row["text"] for row in st.rows("Viewer_Questions")]
    assert texts == ["old question", "new question"], texts
    assert any("Your Sheet lost the page Viewer_Questions" in m[1] and bname in m[1] for m in mails)
    assert not any(w in mails[-1][1] for w in ("UPLOAD_LOCK", "TAB_LOST_SEEN", "SPEND_FLOOR", "auto_restore", "lock_step"))

    # A brand-new tab not in the backup leaves the note without restoring
    seen2 = json.loads(core.S("TAB_LOST_SEEN") or "{}")
    seen2["Hook_Candidates"] = f"recreated|{core.iso(T0)}"
    setting("TAB_LOST_SEEN", json.dumps(seen2))
    r2 = CTK.auto_restore(now=T0 + dt.timedelta(days=1, hours=1), st=st)
    assert r2["restored"] == []
    assert "Hook_Candidates" not in json.loads(core.S("TAB_LOST_SEEN") or "{}")

    # First-time setup on an empty spreadsheet must NOT record tabs in TAB_LOST_SEEN
    fresh_api = _FakeSheetAPI()
    monkeypatch.setattr(core.requests, "request", fresh_api)
    fresh_st = core.SheetStore("S1")
    fresh_st.ensure_tabs()
    assert fresh_st.rows("Settings") == [] or not any(r.get("key") == "TAB_LOST_SEEN" for r in fresh_st.rows("Settings"))

    # LocalStore.ensure_tabs() notes a dropped tab when other tabs existed
    monkeypatch.setattr(core.requests, "request", api)
    ls = core.LocalStore(str(tmp_path / "local.json"))
    ls.ensure_tabs()
    ls.append("Settings", [{"key": "PAUSED", "value": "FALSE"}])
    ls.d.pop("Viewer_Questions", None)
    ls.ensure_tabs()
    ls_seen = json.loads(next((r["value"] for r in ls.rows("Settings") if r["key"] == "TAB_LOST_SEEN"), "{}"))
    assert "Viewer_Questions" in ls_seen


def test_auto_restore_quiet_day_uses_at_most_two_requests(setting, monkeypatch):
    st, api, _mails = _fake_sheet_with_backup(setting, monkeypatch)
    # Prime settings cache as a real job already has
    core.settings(refresh=True)
    api.calls.clear()
    res = CTK.auto_restore(now=T0, st=st)
    assert res["restored"] == []
    assert len(api.calls) <= 2, f"expected <= 2 requests on quiet day, got {len(api.calls)}: {api.calls}"


def test_spend_gap_adds_to_new_spending_and_never_uses_fal_bill_alone(setting, monkeypatch):
    from whatifs import governor as G, scout as SC
    st, api, _mails = _fake_sheet_with_backup(setting, monkeypatch)
    t_bak = dt.datetime(2027, 1, 4, 12, 0, tzinfo=dt.timezone.utc)
    st.append("Cost_Log", [
        {"ts": "2026-12-20T10:00:00Z", "provider": "fal", "item": "old", "inr": "500", "basis": "measured", "usd": "5"},
        {"ts": "2027-01-01T10:00:00Z", "provider": "fal", "item": "clip", "inr": "1000", "basis": "measured", "usd": "10"},
        {"ts": "2027-01-02T10:00:00Z", "provider": "fal", "item": "clip", "inr": "1000", "basis": "measured", "usd": "10"},
        {"ts": "2027-01-03T10:00:00Z", "provider": "fal", "item": "clip", "inr": "1000", "basis": "measured", "usd": "10"},
        {"ts": "2027-01-04T10:00:00Z", "provider": "fal", "item": "clip", "inr": "1000", "basis": "measured", "usd": "10"},
    ])
    assert CTK.backup(t_bak)
    api.tabs["Cost_Log"] = []

    # Copy = 4000, usual = 1000/day, days_since = 1 => usual_est = 5000.
    # fal bill this month = 4100 (LOWER than usual_est) -> must NOT use 4100 alone!
    monkeypatch.setattr(CTK, "seller_bills_inr", lambda now=None: 4100.0)
    t_now = t_bak + dt.timedelta(days=1)
    monkeypatch.setattr(core, "now_utc", lambda: t_now)
    monkeypatch.setattr(G, "now_utc", lambda: t_now)
    CTK.auto_restore(now=t_now, st=st)
    r = CTK.auto_restore(now=t_now + dt.timedelta(minutes=35), st=st)
    assert r["restored"] == ["Cost_Log"]
    assert abs(G.own_spend_inr(t_now) - 5000.0) < 25.0
    # Now spend 300 more: must count 5300, NOT max(4300, 5000) == 5000!
    st.append("Cost_Log", [{"ts": "2027-01-05T13:00:00Z", "provider": "fal", "item": "clip", "inr": "300", "basis": "measured", "usd": "3"}])
    core.refresh_spend()
    assert abs(G.own_spend_inr(t_now) - 5300.0) < 25.0


def test_seller_bills_counts_this_month_only(setting, monkeypatch):
    from whatifs import governor as G, scout as SC
    st = core.store()
    st.append("Cost_Log", [
        {"ts": "2026-12-20T10:00:00Z", "provider": "fal", "item": "old", "inr": "500", "basis": "measured", "usd": "5"},
        {"ts": "2027-01-02T10:00:00Z", "provider": "fal", "item": "new", "inr": "1000", "basis": "measured", "usd": "10"},
    ])
    setting("FAL_FUNDED_USD", "100")
    setting("USD_INR", "100")
    monkeypatch.setattr(G, "fund_told", lambda cell: True)
    monkeypatch.setattr(SC, "fal_balance", lambda: 50.0)  # 50 USD lifetime - 5 USD prior month = 45 USD this month = Rs 4500
    assert abs(CTK.seller_bills_inr(dt.datetime(2027, 1, 5, 12, 0, tzinfo=dt.timezone.utc)) - 4500.0) < 1.0


def test_rejected_film_auto_reopens_after_14_days_and_second_rejection_stays_closed_with_weekly_note(setting, monkeypatch):
    mails = _setup_screens(setting, monkeypatch)
    setting("UPLOAD_LOCK", "off")
    setting("UPLOAD_LOCK_META", "{}")
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="?": "")
    monkeypatch.setattr(RISK, "platform_flag", lambda now=None, st=None: [])

    RISK.lock("ytRej1", "YouTube rejected Bad Film (terms)", now=T0, title="Bad Film")
    assert core.S("UPLOAD_LOCK") == "on"
    meta = RISK.lock_meta()
    assert meta["reason"] == "rejected" and meta["wait_days"] == 14 and meta["stage"] == "locked"

    assert RISK.lock_step(T0 + dt.timedelta(days=13)) == "waiting"
    assert core.S("UPLOAD_LOCK") == "on"

    t_open = T0 + dt.timedelta(days=14, hours=1)
    assert RISK.lock_step(t_open) == "opened_probe"
    assert core.S("UPLOAD_LOCK") == "off"
    assert RISK.mark_probe_sent("ytProbeR1", t_open + dt.timedelta(minutes=5)) is True
    assert RISK.probe_full("SH2") is True
    assert RISK.lock_step(t_open + dt.timedelta(hours=47)) == "probing"
    assert RISK.lock_step(t_open + dt.timedelta(hours=49)) == "cleared"
    assert RISK.probe_full("SH2") is False

    # Plain words only in every message
    for _subj, html, _kind in mails:
        assert not any(bad in html for bad in ("UPLOAD_LOCK", "lock_step", "auto_restore", "TAB_LOST_SEEN", "SPEND_FLOOR")), html

    # Second rejection within 90 days -> closed until owner taps, reminded once a week
    t2 = T0 + dt.timedelta(days=30)
    RISK.lock("ytRej2", "YouTube rejected Bad Film 2 (terms)", now=t2, title="Bad Film 2")
    assert core.S("UPLOAD_LOCK") == "on"
    assert RISK.lock_meta()["stage"] == "manual_repeat"
    assert RISK.lock_step(t2 + dt.timedelta(days=6)) == "manual_repeat"
    assert RISK.lock_step(t2 + dt.timedelta(days=8)) == "reminded_repeat"
    assert RISK.lock_step(t2 + dt.timedelta(days=10)) == "manual_repeat"
    assert RISK.lock_step(t2 + dt.timedelta(days=20)) == "reminded_repeat"
    assert core.S("UPLOAD_LOCK") == "on"


def test_lost_settings_tab_stops_work_restores_after_two_checks_and_tells_owner_once(setting, monkeypatch):
    import time as _t
    st, api, mails = _fake_sheet_with_backup(setting, monkeypatch)
    setting("CHANNEL_NAME", "My Real Channel")
    setting("PAUSED", "TRUE")
    bname = CTK.backup(T0)
    assert bname
    sleeps = []
    monkeypatch.setattr(_t, "sleep", lambda s: sleeps.append(s))
    oob = []
    monkeypatch.setattr(NT, "out_of_band", lambda kind, text: oob.append((kind, text)))

    # Case 1: Settings tab wiped (empty)
    api.tabs["Settings"] = []
    core._settings_cache = None
    res1 = CTK.guard_settings(st=st, now=T0 + dt.timedelta(hours=1), wait_s=60)
    assert res1["restored"] is True and res1["state"] == "empty"
    assert sleeps == [60]
    assert core.settings(refresh=True)["CHANNEL_NAME"] == "My Real Channel"
    assert core.S("PAUSED", bool) is True
    assert any("Your Sheet lost the page Settings" in m[1] and bname in m[1] for m in mails)

    # Case 2: Settings tab missing completely
    sleeps.clear()
    mails.clear()
    api.drop("Settings")
    core._settings_cache = None
    res2 = CTK.guard_settings(st=st, now=T0 + dt.timedelta(hours=2), wait_s=60)
    assert res2["restored"] is True and res2["state"] == "missing"
    assert sleeps == [60]
    assert core.settings(refresh=True)["CHANNEL_NAME"] == "My Real Channel"
    assert any("Your Sheet lost the page Settings" in m[1] for m in mails)

    # Case 3: Settings lost with NO good backup -> stops work (raises RuntimeError) and alerts
    api.drop("Settings")
    api.tabs["Backups"] = [list(core.TABS["Backups"])]
    core._settings_cache = None
    import pytest
    with pytest.raises(RuntimeError, match="Settings"):
        CTK.guard_settings(st=st, now=T0 + dt.timedelta(hours=3), wait_s=60)
    assert oob and oob[-1][0] == "settings_lost"


def test_manage_tick_runs_auto_restore_even_if_lock_step_raises(setting, monkeypatch):
    _setup_screens(setting, monkeypatch)
    src = open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "whatifs", "manage.py"), encoding="utf-8").read()
    pos_lock = src.index("RK27.lock_step()")
    pos_rest = src.index("CTK27.auto_restore(quick=True)")
    between = src[pos_lock:pos_rest]
    assert "except Exception" in between and "try:" in between, "lock_step() and auto_restore() must be in separate try blocks"



def _lost_settings(setting, monkeypatch, run_log=(), decisions=()):
    st, _api, mails = _fake_sheet_with_backup(setting, monkeypatch)
    for k, v in (("PAUSED", "FALSE"), ("BUDGET_CEILING_INR", "15000"), ("MONTH_CAP_OVERRIDES", "2027-01=9000")):
        core.set_setting(k, v)
    assert CTK.backup(T0)
    later = lambda h: (T0 + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for h, msg in run_log:
        st.append("Run_Log", [{"ts": later(h), "job": "tick", "episode_id": "", "level": "INFO", "message": msg}])
    for h, key, new in decisions:
        st.append("Decisions", [{"id": f"d{h}", "ts": later(h), "key": key, "new": new}])
    _api.drop("Settings")
    assert CTK.guard_settings(st=st, now=T0 + dt.timedelta(days=1), wait_s=0)["restored"]
    return {r["key"]: r["value"] for r in st.rows("Settings")}, mails


def test_restored_settings_stay_paused_as_he_left_it(setting, monkeypatch):
    cells, mails = _lost_settings(setting, monkeypatch, run_log=[(1, "paused - nothing to do (0 scheduled video(s) held)")])
    assert cells["PAUSED"] == "TRUE" and any("paused as you left it" in m[1] for m in mails)


def test_restored_settings_stay_resumed_after_a_later_resume(setting, monkeypatch):
    cells, mails = _lost_settings(setting, monkeypatch, run_log=[(1, "paused by the owner"), (2, "resumed by the owner")])
    assert cells["PAUSED"] == "FALSE" and not any("paused as you left it" in m[1] for m in mails)


def test_restored_money_cells_keep_a_later_lowering_and_never_go_up(setting, monkeypatch):
    cells, _ = _lost_settings(setting, monkeypatch, decisions=[(1, "BUDGET_CEILING_INR", "12000"), (2, "MONTH_CAP_OVERRIDES", "2027-01=20000")])
    assert cells["BUDGET_CEILING_INR"] == "12000" and cells["MONTH_CAP_OVERRIDES"] == "2027-01=9000"
    cells, _ = _lost_settings(setting, monkeypatch, decisions=[(3, "MONTH_CAP_OVERRIDES", "2027-01=4000")])
    assert cells["MONTH_CAP_OVERRIDES"] == "2027-01=4000"


def test_the_lock_of_a_gone_and_of_a_rejected_film_warns_of_the_strike(setting, monkeypatch):
    from whatifs import notify as NT
    from whatifs.org import risk as RISK
    mails = _setup_screens(setting, monkeypatch)
    for vid, why in (("vg", "gone from YouTube"), ("vr", "rejected (spam)")):
        setting("UPLOAD_LOCK_META", "")
        RISK.lock(vid, why, T0, "A film")
        card = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "risk_lock" and r["dedupe_key"] == f"risk_lock|{vid}")
        assert "the next violation inside 90 days is a strike" in card["text"], card["text"]
    assert sum("the next violation inside 90 days is a strike" in str(m[1]) + str(m[2]) for m in mails) >= 1, mails


def test_a_quiet_tick_asks_nothing_for_the_lost_page_check(setting, monkeypatch):
    st, _api, _mails = _fake_sheet_with_backup(setting, monkeypatch)
    asked = []
    real = st._req
    monkeypatch.setattr(st, "_req", lambda method, url, *a, **k: (asked.append((method, url)), real(method, url, *a, **k))[1])
    st.hold(["Episodes", "Settings"], 60); n = len(asked); core.S("TAB_LOST_SEEN")
    n = len(asked)
    assert CTK.auto_restore(now=T0 + dt.timedelta(hours=1), st=st, quick=True)["restored"] == [] and asked[n:] == [], asked[n:]


def test_the_free_rehearsal_starts_on_an_empty_sheet(monkeypatch):
    """The rehearsal (checks.yml, fake mode) builds its own Sheet: the guard of a lost Settings page took the empty one for a lost one and stopped it (28 Dec 2026). Every other job still meets the guard."""
    import sys as _s, types, pytest
    from whatifs import caretaker as CTK, cli, core
    ran = []
    monkeypatch.setitem(_s.modules, "tools.rehearsal", types.SimpleNamespace(run=lambda *a, **k: ran.append(1)))
    def lost(*a, **k): raise RuntimeError("lost")
    monkeypatch.setattr(CTK, "guard_settings", lost); monkeypatch.setattr(core, "FAKE", True)
    monkeypatch.setattr(_s, "argv", ["cli", "rehearsal"]); cli.main(); assert ran == [1]
    monkeypatch.setattr(_s, "argv", ["cli", "tick"])
    with pytest.raises(RuntimeError, match="lost"): cli.main()
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(_s, "argv", ["cli", "rehearsal"])
    with pytest.raises(RuntimeError, match="lost"): cli.main()
