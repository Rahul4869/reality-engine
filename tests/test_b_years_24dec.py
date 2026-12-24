"""24 Dec 2026, the years without a session (GAP_C C1, C3, C11, C19; GAP_B 13, 15, 19; BOARD 17b, 18): what bites a pipeline that only its owner looks after."""
import datetime as dt, json, re, sys
import pytest, time_machine, yaml
from tests.test_v12_drift import _FakeKV
from whatifs import cli, core, dash as D, manage as MG, notify as NT, publish as PUB, wa as WA

T0 = dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)
H, DAY = dt.timedelta(hours=1), dt.timedelta(days=1)
def _z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def _at(t): return time_machine.travel(t, tick=False)
def _cards(kind=None, status=("OPEN", "QUEUED")): return [r for r in core.store().rows("Owner_Actions") if r.get("status") in status and kind in (None, r.get("kind"))]


# ------------------------------------------------------------------ C1: the alarm that needs neither Google nor WhatsApp
class _Hub:
    """GitHub's issues: who wrote one is the key's own robot; a comment or a change touches `updated_at`. It mails at an opening, a comment, a closing and a reopening (docs.github.com, "Email
    notification headers": assign, comment, state_change); a changed title or text is no reason for a mail there."""
    def __init__(self): self.issues, self.calls, self.mails, self.down = [], [], 0, 0
    def request(self, method, url, json=None, headers=None, timeout=None):
        path = url.split("/repos/someone/some-repo", 1)[1]; self.calls.append((method, path, json, headers["Authorization"])); now = _z(core.now_utc())
        def ans(code, body): return type("R", (), {"status_code": code, "json": lambda s: body, "text": ""})()
        if self.down: return ans(self.down, {})
        if method == "GET": return ans(200, sorted(self.issues, key=lambda i: i["updated_at"], reverse=True))
        self.mails += method == "POST" or "state" in json
        if method == "POST" and path == "/issues":
            self.issues.append(dict(json, number=len(self.issues) + 1, state="open", user={"login": NT.GH_BOT}, created_at=now, updated_at=now, comments=[])); return ans(201, self.issues[-1])
        i = self.issues[int(re.match(r"/issues/(\d+)", path).group(1)) - 1]; i["updated_at"] = now
        if method == "PATCH": i.update(json)
        else: i["comments"].append(json["body"])
        return ans(200, i)


@pytest.fixture
def hub(monkeypatch):
    import requests
    h = _Hub(); monkeypatch.setattr(requests, "request", h.request); monkeypatch.setattr(NT, "FAKE", False)
    for k, v in (("GH_REPO", "someone/some-repo"), ("GH_ACTIONS_TOKEN", "the-jobs-own"), ("GH_MERGE_TOKEN", "the-owners")): monkeypatch.setenv(k, v)
    return h


@pytest.fixture
def dead(hub, setting, monkeypatch, tmp_path):
    """The Google password was changed: the main sign-in and the mail are dead, and Meta takes nothing either. healthy[0] = he made the sign-in again; err[0] = what the job dies of."""
    err, healthy = [core.GoogleSignInDead('Google sign-in failed (400): {"error": "invalid_grant"}')], [False]; kv = _FakeKV({"alarms": [], "docket": []})
    monkeypatch.setattr(D, "_kv", lambda: kv); monkeypatch.setattr(NT, "_OOB_SENT", set()); monkeypatch.setattr(WA, "wire_raw", lambda *a: "")
    read = core.settings
    def settings(refresh=False):
        if refresh and not healthy[0]: raise err[0]
        return read(refresh)
    def tick():
        if not healthy[0]: raise err[0]
        return {"action": "none"}
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out.txt")); monkeypatch.setattr(core, "settings", settings)
    setting("DRIFT_ON", "TRUE"); monkeypatch.setattr(MG, "tick", tick); monkeypatch.setattr(sys, "argv", ["cli", "tick"]); hub.healthy, hub.err, hub.kv = healthy, err, kv; return hub


def _tick(hub):
    if hub.healthy[0]: cli.main()
    else:
        with pytest.raises(type(hub.err[0])): cli.main()


def test_a_dead_sign_in_is_one_mail_and_its_issue_settles_itself_without_a_second_one(dead):
    with _at(T0): _tick(dead)
    i, = dead.issues; assert i["assignees"] == ["someone"] and i["state"] == "open" and dead.mails == 1
    assert "Did you change your Google password? Then do the sign-in again" in i["body"] and "Google Sign-in (one time)" in i["body"] and "G_REFRESH" in i["body"]
    for h in (0.5, 5, 23):
        with _at(T0 + h * H): _tick(dead)
    assert dead.mails == 1, "never a second mail within 24 hours"
    with _at(T0 + 25 * H): _tick(dead)
    assert len(dead.issues) == 1 and len(i["comments"]) == 1 and dead.mails == 2, "the same matter is one issue"
    dead.healthy[0] = True
    with _at(T0 + 30 * H): _tick(dead); _tick(dead)
    assert i["title"].startswith("Settled, nothing to do") and "Did you change" not in i["body"] and dead.mails == 2, "healthy again is written there; GitHub mails nobody for it"
    dead.healthy[0] = False
    with _at(T0 + 32 * H): _tick(dead)
    assert dead.mails == 2 and i["title"].startswith("Settled"), "it ended again within a day of the last mail"
    with _at(T0 + 50 * H): _tick(dead); _tick(dead)
    assert len(dead.issues) == 1 and dead.mails == 3 and i["comments"][-1].startswith("It is back.") and i["title"] == NT.GH_SAYS[NT.SIGNIN][0], "the next fault: one mail, the same issue"
    assert {a for *_x, a in dead.calls} == {"Bearer the-jobs-own"}, "GitHub mails nobody about what he wrote himself: never his own key"


@pytest.mark.parametrize("why", ["Sheets 404: Requested entity was not found.", "Sheets 403: The caller does not have permission", "Sheets busy after retries"])
def test_a_sheet_that_cannot_be_read_for_six_hours_is_one_mail_whatever_the_reason(dead, why):
    dead.err[0] = RuntimeError(why)
    for h in (0, 2, 5.5):
        with _at(T0 + h * H): _tick(dead)
    assert dead.issues == [], "Google rests for an hour now and then"
    for h in (6.5, 8, 20):
        with _at(T0 + h * H): _tick(dead)
    i, = dead.issues; assert dead.mails == 1 and "cannot read its Google Sheet" in i["title"] and why not in str(i)
    dead.healthy[0] = True
    with _at(T0 + 21 * H): _tick(dead)
    assert i["title"].startswith("Settled") and dead.mails == 1
    dead.healthy[0] = False
    with _at(T0 + 50 * H): _tick(dead)
    assert dead.mails == 1, "the hours are counted anew"


def test_a_job_that_falls_with_a_readable_sheet_starts_no_clock(dead, monkeypatch):
    monkeypatch.setattr(core, "settings", lambda refresh=False: {}); dead.err[0] = KeyError("a fault of the code"); dead.kv.put(NT.SHEET_KEY, _z(T0 - 9 * H))      # a clock left from an earlier hour
    for h in (0, 7, 14):
        with _at(T0 + h * H): _tick(dead)
    assert dead.issues == [] and not dead.kv.get(NT.SHEET_KEY)


def test_the_sheet_is_not_told_again_when_the_dead_sign_in_has_just_been(dead):
    with _at(T0): _tick(dead)
    dead.err[0] = RuntimeError("Sheets 403: x")
    for h in (1, 8):
        with _at(T0 + h * H): _tick(dead)
    assert len(dead.issues) == 1 and dead.mails == 1


def test_nothing_of_his_and_no_money_stands_in_a_public_issue():
    for title, words in NT.GH_SAYS.values():
        t = title + words; assert t.isascii() and not re.search(r"\bRs\b|USD|\$|@|invalid_grant|https?://", t), t


def test_an_issue_somebody_else_wrote_never_silences_the_alarm(dead):
    dead.issues.append({"number": 1, "state": "open", "user": {"login": "a-stranger"}, "body": NT._gh_mark(NT.SIGNIN), "updated_at": _z(T0), "comments": []})
    with _at(T0 + H): _tick(dead)
    assert len(dead.issues) == 2


def test_a_list_that_cannot_be_read_opens_nothing_and_the_job_dies_of_its_own_error(dead):
    dead.down = 503
    with _at(T0): _tick(dead); _tick(dead)
    assert dead.issues == [] and {m for m, *_x in dead.calls} == {"GET"}


def test_the_card_of_the_channels_own_sign_in_asks_about_the_password_too(monkeypatch):
    from whatifs import preflight as PF
    said = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: said.append(text)); e = core.GoogleSignInDead("x"); e.kind = "yt"; PF.signin_dead(e)
    assert "Did you change your Google password? Then do the sign-in again, once: in GitHub" in said[0]


@pytest.fixture
def roads(hub, setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); w = type("W", (), {"mail": False, "wa": False, "hub": hub})()
    monkeypatch.setattr(PUB, "email", lambda *a, **k: w.mail); monkeypatch.setattr(WA, "configured", lambda: True); monkeypatch.setattr(D, "publish", lambda *a, **k: True)
    def push(what, row, now=None):
        if not w.wa: return ""
        for r in row if isinstance(row, list) else [row]: core.store().append("WA_Outbox", [{"ts": core.iso(), "action_id": r["id"], "wamid": "M1", "status": w.wa}])
        return "M1"
    monkeypatch.setattr(WA, "push", push); return w


def test_an_alarm_no_road_took_goes_to_github_without_its_own_words(roads):
    with _at(T0):
        NT.send("pipeline_stop", "The film 'His Secret Title' cost Rs 512 and was not saved", dedupe_key="pipeline_stop|x"); NT.third_road(); NT.third_road()
    i, = roads.hub.issues; assert roads.hub.mails == 1 and "dashboard" in i["body"] and "Secret" not in str(i) and "512" not in str(i)
    roads.wa = "sent"
    with _at(T0 + H): NT.alarm_retry(); NT.third_road()
    assert i["title"].startswith("Settled") and roads.hub.mails == 1, "WhatsApp took it at last"


@pytest.mark.parametrize("mail,wa,lost", [(True, False, 0), (False, "sent", 0), (False, "failed", 1), (True, "failed", 0)])
def test_one_road_is_enough_and_a_message_meta_could_not_deliver_is_none(roads, mail, wa, lost):
    roads.mail, roads.wa = mail, wa
    with _at(T0): NT.send("pipeline_stop", "Something stopped", dedupe_key="pipeline_stop|x"); NT.third_road()
    assert len(roads.hub.issues) == lost


def test_a_closed_channel_told_on_no_road_stays_open_at_github_until_the_channel_is_back(roads, setting, monkeypatch):
    monkeypatch.setattr(D, "_kv", lambda: None); monkeypatch.setattr(NT, "_OOB_SENT", set()); monkeypatch.setattr(WA, "wire_raw", lambda *a: "")
    with _at(T0): NT.out_of_band("channel_shut", "YouTube says that our channel is closed"); setting("CHANNEL_SHUT_AT", _z(T0) + "|closed|"); NT.third_road()
    i, = roads.hub.issues; assert i["title"] == NT.GH_SAYS[NT.NO_ROAD][0]
    setting("CHANNEL_SHUT_AT", "")
    with _at(T0 + DAY): NT.third_road()
    assert i["title"].startswith("Settled")


def test_only_the_tick_may_write_issues_in_the_pipelines_file():
    jobs = yaml.safe_load(open(".github/workflows/pipeline.yml", encoding="utf-8"))["jobs"]
    assert {n: (j.get("permissions") or {}).get("issues") for n, j in jobs.items() if (j.get("permissions") or {}).get("issues")} == {"tick": "write"}
    assert "GH_ACTIONS_TOKEN" in jobs["tick"]["env"] and "GH_REPO" in jobs["tick"]["env"]


# ------------------------------------------------------------------ C3: the card of the silence names the road that is alive
def test_the_card_of_the_silence_sends_him_to_his_dashboard():
    from whatifs import silence as SIL
    src = open("whatifs/silence.py", encoding="utf-8").read(); said = " ".join(x for p in SIL.STOPS.values() for x in p) + SIL.MEND
    assert "On your dashboard" in SIL.MEND and "Build it" in SIL.MEND and "WhatsApp" not in said and "Or s\"" not in src


# ------------------------------------------------------------------ C19: what no code can see in Studio
def _public(sid, t):
    core.store().append("Specials", [{"ts": _z(t), "id": sid, "kind": "short", "title": "What if you stopped time?", "format": "D", "yt_id": f"V{sid}", "status": "POSTED", "made": _z(t)}])
    core.store().append("Ladder", [{"ts": _z(t), "id": sid, "yt_id": f"V{sid}", "posted": _z(t), "state": "POSTED"}])


def test_once_a_week_one_card_asks_him_to_look_into_studio(setting):
    from whatifs.org import duties as DUT
    setting("TWO_SCREENS_ON", "TRUE"); setting("DUTIES_ON", "TRUE")
    look = lambda status=("OPEN",): [r for r in _cards("duty", status) if r["dedupe_key"] == DUT.STUDIO_KEY]
    with _at(T0): DUT.sweep()
    assert not look(), "no film is public: nothing to claim"
    _public("SH202702010600", T0)
    for h in (1, 2, 24 * 9):                                                    # he does not answer for nine days: still the one card
        with _at(T0 + h * H): DUT.sweep()
    r, = look(); assert "any warning, claim or message?" in r["text"] and "https://studio.youtube.com" in r["text"] and NT.asks_him(r)
    with _at(T0 + 9 * DAY + H): NT.answer(r["id"], "DONE")
    for d in (10, 15):
        with _at(T0 + d * DAY): DUT.sweep()
    assert not look(), "not twice within a week of his Done"
    with _at(T0 + 17 * DAY): DUT.sweep(); DUT.sweep()
    assert len(look()) == 1 and len(look(("OPEN", "ANSWERED"))) == 2
    setting("DUTIES_ON", "FALSE"); NT.answer(look()[0]["id"], "DONE")
    with _at(T0 + 40 * DAY): DUT.sweep()
    assert not look()
