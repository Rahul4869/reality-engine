"""JOB 15 (every outside service fails in every way): THE SHEET (core.SheetStore), DRIVE (publish.drive_upload / drive_download), E-MAIL
(publish.email and notify.mail), WHATSAPP (wa.wire_raw, notify's alarm road), THE DASHBOARD'S STORE (dash.publish, Cloudflare KV) and GITHUB'S OWN
DISPATCH (builds.dispatch, the tick's Short) - each on its REAL path against a planted network, one failure at a time. What is proven: the
requests and waits are bounded, nothing written is lost or doubled, and what the owner is told - once, not on every tick."""
import json, pytest, requests
from whatifs import core, publish as PUB, notify as NT, wa as WA, dash as DS, builds as BLD
from whatifs.core import S
from tests import duet_outage_kit as K


# ---------------------------------------------------------------- the Sheet
@pytest.fixture
def sheet(monkeypatch):
    monkeypatch.setattr(core, "gheaders", lambda: {"Authorization": "Bearer t-test"})
    return core.SheetStore("SHEETID")


@pytest.mark.parametrize("case,ans,most,raises", [
    ("quota used up", K.Resp(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}), 7, RuntimeError),
    ("Google busy", K.Resp(503, {"error": {"code": 503}}), 5, RuntimeError),
    ("key refused", K.Resp(403, {"error": {"code": 403, "status": "PERMISSION_DENIED"}}), 1, RuntimeError),
    ("sheet gone", K.Resp(404, {"error": {"code": 404, "status": "NOT_FOUND"}}), 1, RuntimeError),
    ("time-out", K.timeout, 1, requests.exceptions.ReadTimeout),
    ("wrong shape", K.Resp(200, "<html>bad gateway</html>"), 1, ValueError)])
def test_one_sheet_request_is_bounded(sheet, monkeypatch, case, ans, most, raises):
    """One Sheet request that fails: at most 7 requests and 180 s of waits for a quota answer (SHEET_QUOTA_WAIT_S), 5 for Google busy, one for the rest."""
    net = K.install(monkeypatch, lambda m, u, kw: ans() if callable(ans) else ans); slept = K.waits(monkeypatch)
    with pytest.raises(raises):
        sheet.rows("Episodes")
    print(f"JOB15 sheet {case}: {len(net.calls)} requests, {sum(slept):.0f} s of waits")
    assert len(net.calls) <= most and sum(slept) <= core.SHEET_QUOTA_WAIT_S + 60


def test_cost_rows_survive_a_failed_flush(monkeypatch):
    """The Sheet refuses the Cost_Log write: the rows stay in memory and go with the next flush - nothing paid is lost from the books."""
    st = core._store; real = st.append; state = {"down": True}
    def append(tab, rows):
        if tab == "Cost_Log" and state["down"]: raise RuntimeError("Sheets 503")
        return real(tab, rows)
    monkeypatch.setattr(st, "append", append)
    core.cost("image", "fal", 1, 0.003, "EPOUT3"); core.flush_costs()
    assert not [r for r in st.rows("Cost_Log") if r.get("episode_id") == "EPOUT3"]
    state["down"] = False; core.flush_costs()
    assert len([r for r in st.rows("Cost_Log") if r.get("episode_id") == "EPOUT3"]) == 1


def test_a_cost_write_whose_answer_is_lost_is_written_twice(monkeypatch):
    """FAULT (the month's money counted twice): Google APPLIED the Cost_Log append but the answer was lost (a time-out after the write). The rows are
    put back (core.py flush_costs, `_cost_buf[:0] = rows`) and appended again at the next flush: the same purchase twice in the books - the month's
    cap (governor.monthly_cap_reached) is reached early and videos are not started."""
    st = core._store; real = st.append; state = {"lose": True}
    def append(tab, rows):
        out = real(tab, rows)
        if tab == "Cost_Log" and state["lose"]: state["lose"] = False; raise requests.exceptions.ReadTimeout("the answer was lost after Google wrote the rows")
        return out
    monkeypatch.setattr(st, "append", append)
    core.cost("hero_clip", "fal", 5, 0.42, "EPOUT3"); core.flush_costs(); core.flush_costs()
    n = len([r for r in st.rows("Cost_Log") if r.get("episode_id") == "EPOUT3"])
    assert n == 1, f"one purchase is {n} rows in Cost_Log"


# ---------------------------------------------------------------- Drive
@pytest.fixture
def drive(monkeypatch, tmp_path):
    K.real(monkeypatch, PUB); monkeypatch.setattr(PUB, "gdrive_headers", lambda: {"Authorization": "Bearer t-test"})
    f = tmp_path / "plan.json"; f.write_text("{}"); return str(f)


def _drive(put):
    def answer(method, url, kw):
        if method == "POST" and "upload/drive" in url: return K.Resp(200, {}, {"Location": "https://www.googleapis.com/upload/drive/v3/files?upload_id=D1"})
        if method == "PUT" and "upload_id=D1" in url: return put()
        raise AssertionError(f"JOB 15: a request to an unplanted address: {method} {url}")
    return answer


@pytest.mark.parametrize("case,put", [("key refused", lambda: K.Resp(401, {"error": {"code": 401}})), ("storage full", lambda: K.Resp(403, {"error": {"code": 403, "message": "The user's Drive storage quota has been exceeded."}})),
                                      ("time-out", K.timeout), ("upload cut half way", K.cut)])
def test_a_drive_upload_that_fails_is_bounded(drive, monkeypatch, case, put):
    """A Drive upload that fails: three tries (core.retry), then it raises to its caller (a checkpoint not saved is said; the video goes on)."""
    net = K.install(monkeypatch, _drive(put)); slept = K.waits(monkeypatch)
    with pytest.raises(Exception): PUB.drive_upload(drive, "plan.json")
    assert net.count("upload/drive", "POST") == 3 and sum(slept) <= 60


def test_a_drive_answer_of_the_wrong_shape_stores_the_file_again(drive, monkeypatch):
    """FAULT (a file stored twice, small): Drive answered 200 (the file is stored) with no id: the whole upload is started again
    (publish.py drive_upload `go`, retried by core.retry) - three copies of the file in his 15 GB."""
    net = K.install(monkeypatch, _drive(lambda: K.Resp(200, {"kind": "drive#file"}))); K.waits(monkeypatch)
    with pytest.raises(Exception): PUB.drive_upload(drive, "plan.json")
    assert net.count("upload/drive", "PUT") == 1, f"{net.count('upload/drive', 'PUT')} copies of one file were sent to Drive after it answered 200"


def test_a_drive_download_failing_is_one_request_and_raises(drive, monkeypatch, tmp_path):
    """A checkpoint that cannot be fetched: ONE request, then it raises (the resume road decides; no storm)."""
    net = K.install(monkeypatch, lambda m, u, kw: K.Resp(403, {"error": {"code": 403}})); K.waits(monkeypatch)
    with pytest.raises(requests.HTTPError): PUB.drive_download("F1", str(tmp_path / "x"))
    assert len(net.calls) == 1


# ---------------------------------------------------------------- e-mail
@pytest.mark.parametrize("case,ans", [("key refused", K.Resp(401, {"error": {"code": 401}})), ("scope missing", K.Resp(403, {"error": {"code": 403, "message": "Request had insufficient authentication scopes."}})),
                                      ("quota used up", K.Resp(429, {"error": {"code": 429}})), ("wrong shape", K.Resp(500, "<html>500</html>"))])
def test_an_email_refused_is_one_request_and_answers_false(monkeypatch, case, ans):
    """Gmail refuses: ONE request, False to the caller (notify.mail sends the row all the same; the alarm road tries WhatsApp)."""
    K.real(monkeypatch, PUB); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "Bearer t-test"}); core.set_setting("OPERATOR_EMAIL", "owner@example.invalid")
    net = K.install(monkeypatch, lambda m, u, kw: ans)
    assert PUB.email("A test", "<p>x</p>") is False and len(net.calls) == 1


def test_an_email_timeout_never_stops_the_note_reaching_the_screens(monkeypatch):
    """Gmail times out (publish.email does not catch it): notify.mail catches, and the note is still a row for WhatsApp and the dashboard."""
    K.real(monkeypatch, PUB); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "Bearer t-test"}); core.set_setting("OPERATOR_EMAIL", "owner@example.invalid")
    core.set_setting("TWO_SCREENS_ON", "TRUE")
    K.install(monkeypatch, lambda m, u, kw: K.timeout())
    aid = NT.mail("pipeline_stop", "Needs a look", "<p>A test.</p>", dedupe_key="pipeline_stop|job15")
    assert aid and [r for r in K.owner_rows() if r.get("id") == aid]


# ---------------------------------------------------------------- WhatsApp
@pytest.fixture
def whatsapp(monkeypatch):
    K.real(monkeypatch, WA); K.real(monkeypatch, NT)
    for k in ("WA_TOKEN", "WA_PHONE_ID", "OWNER_WA"): monkeypatch.setenv(k, "x")
    core.set_setting("WA_ON", "TRUE"); core.set_setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: False)          # e-mail down too: WhatsApp is the alarm's only road in this test
    monkeypatch.setattr(DS, "publish", lambda: False)


@pytest.mark.parametrize("case,ans", [("token refused", K.Resp(401, {"error": {"code": 190, "message": "Error validating access token: Session has expired"}})),
                                      ("number blocked", K.Resp(400, {"error": {"code": 131026, "message": "Message undeliverable"}})),
                                      ("time-out", K.timeout), ("wrong shape", K.Resp(200, {"messages": []}))])
def test_one_whatsapp_send_is_one_request(whatsapp, monkeypatch, case, ans):
    """One WhatsApp send that fails: ONE request (no retry inside), '' or an error to its caller."""
    net = K.install(monkeypatch, lambda m, u, kw: ans() if callable(ans) else ans)
    try: got = WA.wire_raw("v21.0", {"type": "text", "text": {"body": "x"}})
    except requests.RequestException: got = ""
    assert got == "" and len(net.calls) == 1


def test_an_alarm_whatsapp_refuses_is_pushed_again_on_every_tick_without_end(whatsapp, monkeypatch):
    """FAULT (a call that repeats without end): an alarm WhatsApp did not take is pushed again at EVERY tick (notify.alarm_retry). Its cap - three
    pushes in 24 hours (notify.py alarm_retry, `recent ... >= 3`) - counts only pushes that WENT (a WA_Outbox row with a message id); a push Meta
    refuses (an expired token) leaves no row, so the alarm is sent again every 30 minutes for as long as the token is dead: 48 refused requests a
    day for each open alarm, and no note that WhatsApp itself is down."""
    net = K.install(monkeypatch, lambda m, u, kw: K.Resp(401, {"error": {"code": 190, "message": "Error validating access token: Session has expired"}}))
    NT.send("pipeline_stop", "A test alarm.", tier="now", urgent=True, dedupe_key="pipeline_stop|job15")
    for _ in range(12): NT.alarm_retry()
    print(f"JOB15 whatsapp dead token: {len(net.calls)} refused requests for one alarm over 12 ticks")
    assert len(net.calls) <= 3, f"{len(net.calls)} refused WhatsApp requests for one alarm over 12 ticks"


# ---------------------------------------------------------------- the dashboard's store
@pytest.fixture
def board(monkeypatch):
    K.real(monkeypatch, DS)
    for k in ("CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN"): monkeypatch.setenv(k, "x")
    core.set_setting("DASH_ON", "TRUE")
    monkeypatch.setattr(DS, "build_snapshot", lambda: {"at": "now"})


@pytest.mark.parametrize("case,ans", [("token refused", K.Resp(401, {"success": False})), ("quota used up", K.Resp(429, {"success": False})),
                                      ("store gone", K.Resp(404, {"success": False}))])
def test_a_dashboard_write_refused_is_bounded_a_tick(board, monkeypatch, case, ans):
    """The dashboard's store refuses: at most two writes a tick (the page when it changed, the snapshot), False - never a storm."""
    net = K.install(monkeypatch, lambda m, u, kw: ans)
    for _ in range(5): assert DS.publish() is False
    assert len(net.calls) <= 2 * 5


def test_a_dashboard_store_down_for_a_day_is_told_once(board, monkeypatch):
    """FAULT (silent): the dashboard's store refuses every write (a revoked or expired Cloudflare token) - his dashboard, where he answers his cards,
    stays frozen at the last good snapshot, and nothing tells him: each tick logs 'dashboard snapshot not written' (dash.py:465) and that is all."""
    K.install(monkeypatch, lambda m, u, kw: K.Resp(401, {"success": False, "errors": [{"code": 10000, "message": "Authentication error"}]}))
    for _ in range(48): DS.publish()
    told = [r for r in K.owner_rows() if "dashboard" in str(r.get("text")).lower()]
    assert len(told) == 1, f"{len(told)} notes after 48 ticks of a dashboard that cannot be written"


def test_a_dashboard_timeout_raises_to_the_tick_which_goes_on(board, monkeypatch):
    """A time-out of the store raises out of dash.publish; the tick's own try catches it (manage.py tick, 'dashboard snapshot skipped')."""
    K.install(monkeypatch, lambda m, u, kw: K.timeout())
    with pytest.raises(requests.exceptions.ReadTimeout): DS.publish()


# ---------------------------------------------------------------- GitHub's own dispatch
@pytest.mark.parametrize("case,ans", [("token refused", K.Resp(401, {"message": "Bad credentials"})), ("workflow gone", K.Resp(404, {"message": "Not Found"})),
                                      ("rate limit", K.Resp(403, {"message": "API rate limit exceeded"}))])
def test_a_dispatch_refused_is_one_request_and_false(monkeypatch, case, ans):
    """GitHub refuses the dispatch: ONE request, False - the Short's clock (SHORTS_LAST_DISPATCH) is not moved, so the next tick asks again."""
    K.real(monkeypatch, BLD); monkeypatch.setenv("GH_REPO", "owner/repo"); monkeypatch.setenv("GH_TOKEN", "x")
    net = K.install(monkeypatch, lambda m, u, kw: ans)
    assert BLD.dispatch("special.yml", {"kind": "short"}) is False and len(net.calls) == 1


def test_a_dispatch_refused_tick_after_tick_is_told_once(monkeypatch):
    """FAULT (silent, and the month misses its Shorts): GitHub refuses every dispatch (a revoked token). Six ticks with a Short due: the tick asks
    again every time (manage.py tick, the Shorts dispatch: `if BLD.dispatch(...)` - SHORTS_LAST_DISPATCH moves only on success), each refusal is a
    WARN line (builds.py:18) and nothing tells him that no Short can start."""
    from whatifs import manage as MG, shorts2 as SH2, machine_time as MT
    K.real(monkeypatch, BLD); monkeypatch.setenv("GH_REPO", "owner/repo"); monkeypatch.setenv("GH_TOKEN", "x")
    monkeypatch.setattr(SH2, "due", lambda *a, **k: True); monkeypatch.setattr(MT, "room", lambda what: (True, ""))
    def answer(method, url, kw):
        if "api.github.com" in url and url.endswith("/dispatches"): return K.Resp(401, {"message": "Bad credentials"})
        if "api.github.com" in url: return K.Resp(401, {"message": "Bad credentials"})
        raise AssertionError(f"JOB 15: a request to an unplanted address: {method} {url}")
    net = K.install(monkeypatch, answer); K.waits(monkeypatch)
    before = {r.get("id") for r in K.owner_rows()}
    for _ in range(6): MG.tick()
    new = [r for r in K.owner_rows() if r.get("id") not in before]
    print(f"JOB15 github dispatch refused: {net.count('/dispatches')} refused dispatches over 6 ticks; new notes {[r.get('kind') for r in new]}")
    assert net.count("/dispatches") == 6
    told = [r for r in new if "short" in str(r.get("text")).lower() or "github" in str(r.get("text")).lower()]
    assert len(told) == 1, f"{len(told)} notes after 6 ticks whose Short could not be started"
