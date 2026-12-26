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


# ------------------------------------------------------------------ BOARD row 18: a restored Sheet does not make spent money look unspent
@pytest.fixture
def job(monkeypatch, tmp_path):
    """One job of ours from its start to its end (cli.main), on a machine of its own; `pays` = what it buys. The dashboard's store outlives the Sheet."""
    kv = _FakeKV({"alarms": []}); monkeypatch.setattr(D, "_kv", lambda: kv); monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out.txt")); room = []
    def run(at, **pays):
        with core._clock: core._cost_buf.clear(); core._session.clear()
        core._base["v"] = None; core._settings_cache = None
        def tick():
            from whatifs import governor as G
            room.append((round(core.month_spend(), 2), G.remaining_inr() > 0, G.monthly_cap_reached()))
            for p, inr in pays.items(): core.cost("clip", p, 1, inr / core.S("USD_INR", float))
            return {"action": "none"}
        monkeypatch.setattr(MG, "tick", tick); monkeypatch.setattr(sys, "argv", ["cli", "tick"])
        with _at(at): cli.main()
        return room[-1]
    run.kv = kv; return run


def _copy_of_the_sheet(): return json.dumps(core.store().d)
def _restore(copy): core.store().d = json.loads(copy); core.store().save(); core._settings_cache = None


def _restored(): return [r for r in core.store().rows("Cost_Log") if r.get("basis") == "restored"]


def test_a_sheet_from_a_backup_gets_its_lost_cost_rows_back_once(job, setting):
    setting("BUDGET_FLOOR_INR", "1000"); setting("BUDGET_CEILING_INR", "1000")
    job(T0, fal=100); backup = _copy_of_the_sheet()
    job(T0 + 3 * DAY, fal=300, google=50); assert job(T0 + 4 * DAY)[0] == pytest.approx(450, abs=1)
    _restore(backup)
    assert job(T0 + 5 * DAY)[0] == pytest.approx(450, abs=1), "the rows of three days were lost with the old copy"
    assert {r["provider"]: round(float(r["inr"])) for r in _restored()} == {"fal": 300, "google": 50} and {r["ts"] for r in _restored()} == {_z(T0 + 3 * DAY)}, "each on its own day"
    assert job(T0 + 6 * DAY)[0] == pytest.approx(450, abs=1) and len(_restored()) == 2 and not _cards(), "counted once, and he is asked nothing"
    assert job(T0 + 30 * DAY)[0] == 0 and len(_restored()) == 2                # March starts at nothing


def test_a_cost_row_he_made_smaller_stays_so_is_told_once_and_the_stop_goes_by_the_larger(job, setting):
    setting("BUDGET_FLOOR_INR", "1000"); setting("BUDGET_CEILING_INR", "1000"); setting("TWO_SCREENS_ON", "TRUE")
    job(T0, fal=990); (row,) = [r for r in core.store().rows("Cost_Log") if r["provider"] == "fal"]
    def his(inr): core.store().update("Cost_Log", "cid", row["cid"], {"inr": inr})
    his(90)
    for d in (1, 2): spent, open_, shut = job(T0 + d * DAY); assert spent == pytest.approx(90, abs=1) and shut, "his figure stands; the stop goes by what was paid"
    assert not _restored() and float(next(r for r in core.store().rows("Cost_Log") if r["cid"] == row["cid"])["inr"]) == 90
    c, = _cards("advice"); assert "smaller by Rs 900" in c["text"] and c["text"].isascii()
    his(990); job(T0 + 3 * DAY); assert core.S("SPEND_LOWERED") == ""


def test_with_nothing_outside_to_compare_with_the_work_goes_on_and_it_is_said_once(job, setting):
    setting("BUDGET_FLOOR_INR", "1000"); setting("BUDGET_CEILING_INR", "1000"); setting("TWO_SCREENS_ON", "TRUE")
    job(T0, fal=100); backup = _copy_of_the_sheet(); job(T0 + 3 * DAY, fal=300); _restore(backup); job.kv.d.clear()
    assert job(T0 + 4 * DAY)[1:] == (True, False)
    job.kv.d.clear(); setting("SPEND_MARK_AT", _z(T0)); assert job(T0 + 5 * DAY)[1:] == (True, False)
    c, = _cards("advice"); assert "older copy" in c["text"] and "goes on" in c["text"]


def test_a_store_that_does_not_answer_says_nothing_while_the_sheet_is_fresh(job, setting):
    setting("TWO_SCREENS_ON", "TRUE"); job(T0, fal=100); job.kv.get = lambda key: None
    assert job(T0 + H)[1] and job(T0 + 20 * H)[1] and not _cards() and not _restored()


# ------------------------------------------------------------------ BOARD row 17b: the counted balance beside the seller's own
@pytest.fixture
def fal(setting, monkeypatch):
    """fal's own answer as its page shows it (https://fal.ai/docs/platform-apis/v1/account/billing); left[0] = the dollars, or the error it gives."""
    from whatifs import scout as SC
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("USD_INR", "100"), ("FAL_FUNDED_USD", "50")): setting(k, v)
    monkeypatch.setenv("FAL_KEY", "the-key"); left, asked = [50.0, "USD"], []
    def get(url, params=None, headers=None, **k):
        asked.append((url, params, headers))
        if isinstance(left[0], Exception): raise left[0]
        return {"username": "a-team", "credits": {"current_balance": left[0], "currency": left[1]}}
    monkeypatch.setattr(SC, "_get", get); return left, asked


def _look(day):
    from whatifs import unwatched as UNW
    with _at(T0 + day * DAY): return UNW.balances()


def test_fals_own_balance_becomes_the_count_and_a_tenth_that_went_unbooked_is_told_once(fal):
    left, asked = fal; left[0] = 46.0
    from whatifs import governor as G
    _look(0); _look(0); assert not _cards() and len(asked) == 1 and G._balance("fal") == pytest.approx(46), "8 percent apart is no news; asked once a day; the count is fal's (row 17b, 25 Dec 2026)"
    assert asked[0] == ("https://api.fal.ai/v1/account/billing", {"expand": "credits"}, {"Authorization": "Key the-key"})
    left[0] = 30.0; _look(1)
    c, = _cards("advice"); assert "USD 30.00" in c["text"] and "USD 46.00" in c["text"] and "Nothing for you to do" in c["text"] and c["text"].isascii() and G._balance("fal") == pytest.approx(30)
    left[0] = 20.0; _look(2); assert len(_cards("advice", ("OPEN", "QUEUED", "ANSWERED", "CLOSED"))) == 1 and G._balance("fal") == pytest.approx(20)
    _look(3); assert not _cards("advice"), "the two agree again: the line leaves"


@pytest.mark.parametrize("answer", [(RuntimeError("403 authorization_error"), "USD"), (30.0, "EUR"), (float("nan"), "USD"), (None, "USD")])
def test_an_answer_that_is_no_balance_says_nothing(fal, answer):
    fal[0][:] = answer; _look(0); assert len(fal[1]) == 1 and not _cards()


# ------------------------------------------------------------------ GAP_C C11: the free Claude credit ends by its own date
END = dt.datetime(2027, 1, 10, 6, 0, tzinfo=dt.timezone.utc)

@pytest.fixture
def line(setting):
    """USD 200 of free Claude credit from 13 December to 10 January; spent(usd, day) = what Claude cost on a day."""
    from whatifs.org import finance as FIN
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("STRATEGY_ON", "TRUE"), ("STORY_ON", "TRUE"), ("USD_INR", "100"), ("SHORTS_PER_MONTH", "20"), ("COMIC_STOCK_CREDIT", "30"), ("COMIC_STOCK_LAST", "60"),
                 ("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2026-12-13", "until": "2027-01-10"}]))): setting(k, v)
    def spent(usd, day):
        core.store().append("Cost_Log", [{"ts": f"{day}T06:00:00Z", "item": "claude", "provider": "anthropic", "units": 1, "inr": usd * 100, "basis": "measured", "cid": f"{day}-{usd}"}]); core._base["v"] = None; FIN.forget()
    FIN.forget(); return spent


def _end(at):
    from whatifs import unwatched as UNW
    from whatifs.org import finance as FIN
    FIN.forget()
    with _at(at): UNW.credit_end()


def test_the_shelf_takes_its_higher_number_in_the_last_days_and_gets_its_own_back(line, setting):
    seen = {}
    for d in (-9, -3, -2, 0, 1): _end(END + d * DAY); seen[d] = core.S("COMIC_STOCK_CREDIT", int)
    assert seen == {-9: 30, -3: 30, -2: 60, 0: 60, 1: 30} and core.S("COMIC_STOCK_WAS") == ""
    setting("COMIC_STOCK_CREDIT", "0"); _end(END); assert core.S("COMIC_STOCK_CREDIT") == "0", "0 = he wants none"
    setting("COMIC_STOCK_CREDIT", "30"); _end(END); setting("COMIC_STOCK_CREDIT", "45"); _end(END + DAY); assert core.S("COMIC_STOCK_CREDIT") == "45", "a number typed meanwhile stays"


def test_the_end_of_the_free_credit_is_one_thing_on_his_screens_never_two(line, monkeypatch):
    """Row 17a counts the balance to the credit's last day, so in its last days it is LOW: beside the card that asks for the same money it is not said again."""
    monkeypatch.setattr(D, "low_rows", lambda: [{"id": "bal:claude", "kind": "balance_low", "status": "OPEN", "dedupe_key": "bal:claude", "text": "Claude is low.", "buttons": "[]"}, {"id": "bal:fal", "kind": "balance_low", "status": "OPEN", "dedupe_key": "bal:fal", "text": "fal is low.", "buttons": "[]"}])
    money = lambda: sorted(r["dedupe_key"].split("|2")[0] for r in NT.waiting() if r["kind"] in ("recharge", "balance_low"))
    with _at(END - 5 * DAY): assert money() == ["bal:claude", "bal:fal"]
    _end(END - 5 * DAY)
    with _at(END - 5 * DAY): assert money() == ["bal:fal", "recharge|claude_end"]


def test_one_recharge_card_from_ten_days_before_says_how_much_a_month_needs_and_why(line):
    _end(END - 11 * DAY); assert not _cards("recharge")
    for d in (-10, -5, 1): _end(END + d * DAY)
    c, = _cards("recharge"); need = int(re.search(r"Recharge Claude: USD (\d+) ", c["text"])[1])
    assert need >= 5 and "for a month" in c["text"] and "10 January" in c["text"] and "not on top" in c["text"] and c["text"].isascii() and not _cards("card_rule")
    with _at(END + DAY): D.funded("claude", str(need))
    _end(END + DAY); assert not _cards("recharge"), "he bought: the card leaves"


def test_the_sum_counts_the_films_the_months_money_pays_not_the_cell(line, setting, monkeypatch):
    """Board L114 (25 Dec 2026): the cell said 12 films while the money carried 18: the card asked for up to 40 percent too little."""
    from whatifs import costguard as CG, governor as G, storyrun as STR, unwatched as UNW
    with _at(END - 5 * DAY):      # one clock for all of it: a film costs more in January than in December
        one = CG.total(CG.lines("short", fmt=STR.FORM)); setting("SET_ON", "FALSE"); setting("MONTH_RESERVE_INR", "0"); setting("SHORTS_BESIDE_LONG", "40"); room = [18.5 * one]; monkeypatch.setattr(G, "month_room_inr", lambda: room[0])
        assert UNW.month_films() == 16; need = UNW.month_need_usd(); setting("SHORTS_PER_MONTH", "12"); assert UNW.month_films() == 16 and UNW.month_need_usd() == need      # JOB 65 part 7: a tenth of the money is kept for lost films
        _end(END - 5 * DAY); assert "16 films" in _cards("recharge")[0]["text"]
        room[0] = 99 * one; assert UNW.month_films() == 31      # one a day at most
        room[0] = 0.0; assert UNW.month_films() == 1
        setting("SET_ON", "TRUE"); setting("SET_FILMS_MONTH", "1"); setting("SET_COST_MAX_INR", str(3 * one)); room[0] = 18.5 * one; assert UNW.month_films() == 13      # a long film of a set takes its money first
        setting("SHORTS_BESIDE_LONG", "10"); assert UNW.month_films() == 10      # 25 Dec 2026: the month's top of Shorts (the test's money alone is held above, the top set high)


@pytest.mark.parametrize("paused", ["TRUE", "FALSE"])
def test_the_tick_itself_looks_at_the_end_in_a_pause_too(line, setting, monkeypatch, paused):
    setting("PAUSED", paused)
    with _at(END - 5 * DAY): MG.tick()
    assert [r["dedupe_key"] for r in _cards("recharge") if "claude_end" in r["dedupe_key"]] == ["recharge|claude_end|2027-01-10"]


def test_a_film_that_needs_claude_waits_with_the_card_and_a_story_that_lies_ready_is_filmed(line, monkeypatch):
    from whatifs import publicdoor as DOOR, storyshort as STY, unwatched as UNW
    from whatifs.org import finance as FIN
    ready = [0]; core.set_setting("STORY_STANDIN", ""); monkeypatch.setattr(STY, "ready_n", lambda now=None: ready[0]); monkeypatch.setattr(DOOR, "felt_lock", lambda: ""); monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready"))
    with _at(END): assert DOOR.may_start("short")[0], "the free credit still pays"
    FIN.forget()
    with _at(END + DAY):
        ok, why = DOOR.may_start("short"); assert not ok and "Claude's credit is used up" in why and len(_cards("recharge")) == 1
        ready[0] = 1; assert DOOR.may_start("short")[0]
        ready[0] = 0; D.funded("claude", "25"); assert DOOR.may_start("short")[0] and UNW.claude_waits() == ""


def test_what_he_buys_while_the_free_credit_pays_is_not_used_up_by_it(line):
    from whatifs import governor as G, unwatched as UNW
    line(40, "2026-12-20")
    with _at(END - 5 * DAY): D.funded("claude", "50"); assert UNW.bought_usd() == pytest.approx(50)
    line(60, "2027-01-06")
    with _at(END - 3 * DAY): assert UNW.bought_usd() == pytest.approx(50) and G._balance("anthropic") == pytest.approx(50 + 100)
    line(10, "2027-01-12")
    with _at(END + 3 * DAY): assert G._balance("anthropic") == pytest.approx(40), "after the end his own pays"


def test_a_recharge_told_before_this_change_keeps_its_old_reckoning_until_the_next_one(line, setting):
    from whatifs import governor as G
    line(40, "2026-12-20"); setting("ANTHROPIC_FUNDED_USD", "90"); line(10, "2027-01-06")      # written as "spent so far, the free credit's too, and 50"
    with _at(END + 3 * DAY):
        assert G._balance("anthropic") == pytest.approx(90 - 50), "not 90: that would be money nobody has"
        D.funded("claude", "70"); assert G._balance("anthropic") == pytest.approx(70)
        setting("ANTHROPIC_FUNDED_USD", "95"); assert G._balance("anthropic") == pytest.approx(95 - 50), "a figure typed by hand is counted as always"


def test_the_seller_that_refuses_sends_no_second_card_beside_it(line):
    from whatifs import steward as SW
    _end(END + DAY)
    with _at(END + DAY): assert SW.tell_account("claude", RuntimeError("claude 400: Your credit balance is too low to access the Anthropic API"))
    assert len(_cards("recharge")) == 1


# ------------------------------------------------------------------ GAP_B 15: a hit leads its viewers to a second film
def _short(sid, yt, title, views, published="2027-01-20T06:00:00Z", **more):
    core.store().append("Specials", [dict({"ts": published, "id": sid, "kind": "short", "title": title, "yt_id": yt, "status": "POSTED"}, **more)])
    core.store().append("Lifetime", [{"yt_id": yt, "video_key": sid, "kind": "short", "published": published, "marks": json.dumps({"48": [published, views]}), "days": "[]"}])


def _hits(live=()):
    from whatifs import unwatched as UNW
    with _at(T0): UNW.hit_cards(live)
    return [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith("linkpack|hit|")]


@pytest.fixture
def films(setting): setting("TWO_SCREENS_ON", "TRUE"); setting("HIT_VIEWS", "20000"); setting("JUDGE_FROM", "2027-01-10T00:00:00Z")


def test_a_hit_is_one_card_with_its_own_studio_page_and_the_film_to_choose(films):
    _short("SH1", "AAAAAAAAAAA", "The first film", 25000); assert not _hits(), "no other film is public: nothing to link yet"
    _short("SH2", "BBBBBBBBBBB", "The second film", 3000); _short("SH3", "CCCCCCCCCCC", "The third film", 900)
    c, = _hits(); assert "https://studio.youtube.com/video/AAAAAAAAAAA/edit" in c["text"] and "Related video" in c["text"] and "'The second film' (https://youtu.be/BBBBBBBBBBB)" in c["text"] and c["text"].isascii()
    assert NT.asks_him(c); _hits()
    with _at(T0): NT.answer(c["id"], "LINKED")
    assert len(_hits()) == 1, "once for ever"


def test_its_own_follow_up_goes_before_a_long_film_and_that_before_another_short(films):
    _short("SH1", "AAAAAAAAAAA", "The hit", 100); _short("SH2", "BBBBBBBBBBB", "Another Short", 9000)
    core.store().append("Episodes", [{"episode_id": "E1", "slot_et": "2027-01-23 10:00", "title": "The long film", "status": "LIVE", "yt_id": "LLLLLLLLLLL"}])
    c, = _hits([("SH1", "AAAAAAAAAAA")]); assert "'The long film'" in c["text"], "this tick's own views are enough"
    core.store().d["Owner_Actions"] = []; _short("SH3", "DDDDDDDDDDD", "The follow-up", 10, follow_of="SH1")
    c, = _hits([("SH1", "AAAAAAAAAAA")]); assert "'The follow-up'" in c["text"]


def test_a_film_of_the_old_channel_is_neither_a_hit_nor_the_second_film(films):
    _short("SH0", "OOOOOOOOOOO", "An old film", 90000, "2026-11-01T06:00:00Z"); _short("SH1", "AAAAAAAAAAA", "The hit", 25000)
    assert not _hits()


def test_the_tick_sends_the_card_of_a_hit(films, setting, monkeypatch):
    from whatifs import breakout as BR
    setting("BREAKOUT_MONITOR_ON", "TRUE"); _short("SH1", "AAAAAAAAAAA", "The hit", 100); _short("SH2", "BBBBBBBBBBB", "Another Short", 900)
    monkeypatch.setattr(BR, "_recent_videos", lambda now: [("SH1", "AAAAAAAAAAA", _z(T0 - DAY), "short")]); monkeypatch.setattr(BR, "_views", lambda ids: {"AAAAAAAAAAA": 21000}); monkeypatch.setattr(BR, "hits", lambda *a: [])
    with _at(T0): BR.monitor(T0)
    assert [r["dedupe_key"] for r in _cards("hit_lead")] == ["linkpack|hit|AAAAAAAAAAA"]      # JOB 65 part 5: the hit's card has a kind of its own


# ------------------------------------------------------------------ GAP_B 13 and 19: a restored Sheet does not bring the old channel back
def test_the_shipped_values_are_the_new_channels():
    from whatifs import truth
    off = ("JURY_COMMENT_ON", "CTA_JURY_ON", "VIEWER_QUESTIONS_ON", "MAKER_LINE_ON", "WEEK_PICK_ON", "IG_TRIAL_REELS_ON", "VOICE_TRIAL_ON")
    assert {k: core.DEFAULTS[k][0] for k in off} == dict.fromkeys(off, "FALSE") and core.DEFAULTS["STORY_ON"][0] == "TRUE"
    assert core.DEFAULTS["CHANNEL_NAME"][0] == truth.PERSONAL[-1] and "Trial" not in core.DEFAULTS["CHANNEL_NAME"][0]


def test_what_the_departments_remember_is_the_new_kind_of_film(setting):
    from whatifs.org import palace as PAL
    setting("STORY_ON", "TRUE"); setting("CHANNEL_NAME", core.DEFAULTS["CHANNEL_NAME"][0]); d = PAL.seed_items()[0]
    c = next(r for r in d if r["seed_key"] == "owner.concept"); said = core.channel_text(c["title"] + c["summary"]); assert "flat stage" in said and "one impossible thing" in said and core.DEFAULTS["CHANNEL_NAME"][0] in said
    assert "Reality on " + "Trial" not in json.dumps(d), "the old show is named nowhere in it"
    assert PAL.seed_issues() == [], "an item its own check refuses reaches no department"
