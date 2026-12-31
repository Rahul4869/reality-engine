"""JOB 15 (every outside service fails in every way): FAL (pictures and clips) - `media.fal_run`, `media.still`, `media.animate` on their REAL path
(media.FAKE off) against a planted network, and the asset step of a production (`episode._assets`) above them. One failure at a time: the key missing,
the key refused, the balance used up, the endpoint gone, a time-out, a reply of the wrong shape, a download cut half way. What is proven: the requests
and the purchases are counted (a job fal took is never bought twice), what the Model Steward makes of each failure, and what the owner is told."""
import json, os, pytest, requests
from whatifs import core, media as MD, steward as STW
from whatifs.core import S
from tests import duet_outage_kit as K

FAL = "fal.run"
QUEUED = {"status_url": "https://queue.fal.run/x/requests/1/status", "response_url": "https://queue.fal.run/x/requests/1"}
DONE_IMG = {"images": [{"url": "https://v3.fal.media/files/pic.jpg"}]}
DONE_CLIP = {"video": {"url": "https://v3.fal.media/files/clip.mp4"}}
KEY_REFUSED = K.Resp(401, {"detail": "Invalid API key"})
NO_BALANCE = K.Resp(403, {"detail": "User is locked. Reason: Exhausted balance. Top up your balance at fal.ai/dashboard/billing."})
GONE = K.Resp(404, {"detail": "Application 'flux' not found"})


@pytest.fixture
def live(monkeypatch, tmp_path):
    K.real(monkeypatch, MD)
    monkeypatch.setattr(MD, "fal_allowed", lambda: True)
    monkeypatch.setenv("FAL_KEY", "k-test")
    return tmp_path


def _fal(submit, status=None, result=None, file=None):
    """fal's queue: the submit (POST), the status (GET .../status), the result (GET the response_url), the file (GET v3.fal.media)."""
    def answer(method, url, kw):
        if method == "POST" and FAL in url: r = submit
        elif url.endswith("/status"): r = status or K.Resp(200, {"status": "COMPLETED"})
        elif "fal.media" in url: r = file or K.Resp(200, "PICTUREBYTES")
        elif FAL in url: r = result or K.Resp(200, DONE_IMG)
        else: raise AssertionError(f"JOB 15: a request to an unplanted address: {url}")
        return r() if callable(r) else r
    return answer


def _still(tmp, n=0):
    return MD.still("a quiet harbour at dawn", str(tmp / f"img{n}.jpg"), "EPOUT1", seed=f"s{n}")


def _paid(item="image"):
    return [r for r in K.cost_rows("fal") if r.get("item") == item]


# ---------------------------------------------------------------- a still, each failure once
@pytest.mark.parametrize("case,submit", [("key refused", KEY_REFUSED), ("balance used up", NO_BALANCE), ("endpoint gone", GONE)])
def test_a_refused_submit_buys_nothing_and_stops(live, monkeypatch, case, submit):
    """A submit fal refuses (401, 403, 404) is not billed: no cost row, one request (two where the Steward has a next model), then it raises."""
    net = K.install(monkeypatch, _fal(submit)); K.waits(monkeypatch, clock=True)
    with pytest.raises(RuntimeError):
        _still(live)
    assert net.count(FAL, "POST") <= 2 and not _paid(), (net.calls, _paid())


@pytest.mark.parametrize("case,submit", [("key missing", KEY_REFUSED), ("key refused", KEY_REFUSED), ("balance used up", NO_BALANCE)])
def test_a_key_or_balance_failure_never_marks_the_model_failing(live, monkeypatch, case, submit):
    """FAULT (a money or key problem read as a broken model): the Model Steward counts every failure of a picture as the MODEL's (media.py still ->
    steward.report_failure, steward.py:97-103). Three refusals for want of balance, or of a refused key, mark the still model 'failing' and send the
    owner a model_dead card ('choose a model', steward.py:110) - the wrong message for an empty balance; after he recharges the model is still marked
    failing (steward.usable) and the next run moves off it."""
    if case == "key missing": monkeypatch.delenv("FAL_KEY")
    K.install(monkeypatch, _fal(submit)); K.waits(monkeypatch, clock=True)
    for n in range(3):
        with pytest.raises(RuntimeError): _still(live, n)
    st = (STW.health().get(S("FAL_STILL_MODEL")) or {}).get("status")
    cards = [r.get("kind") for r in K.owner_rows()]
    print(f"JOB15 fal {case}: still model status {st!r}, cards {cards}")
    assert st not in ("dead", "failing"), f"{case}: the still model is marked {st} after 3 refusals that were not the model's"
    assert "model_dead" not in cards, f"{case}: he is told a model stopped working: {cards}"


def test_a_balance_used_up_tells_him_once_with_a_recharge_link(live, monkeypatch):
    """FAULT (no Recharge): fal says 'Exhausted balance'. He should get ONE note with the Recharge link of fal (dash.RECHARGE) - today no note
    carries it: the refusal is an error line, and at most a model_dead card (no Recharge)."""
    K.install(monkeypatch, _fal(NO_BALANCE)); K.waits(monkeypatch, clock=True)
    for n in range(5):
        with pytest.raises(RuntimeError): _still(live, n)
    told = [r for r in K.owner_rows() if "recharge" in (str(r.get("text")) + str(r.get("buttons"))).lower()]
    assert len(told) == 1, f"{len(told)} notes with a Recharge link after fal refused for want of balance"


def test_a_hero_clip_balance_used_up_never_switches_the_hero_model(live, monkeypatch, tmp_path):
    """FAULT (the hero model switched away for want of balance): a long video asks up to four hero clips, each tried 1 + KLING_RETRY_MAX times
    (episode.py get_clip). With fal's balance empty, three refusals mark the hero model 'failing' and the Steward SWITCHES FAL_HERO_MODEL to the next
    rung (media.py animate -> steward.report_failure -> steward.switch, steward.py:67); the rung after it fails the same way. After the recharge the
    channel's clips come from a lower rung: quality lost for a money problem."""
    K.install(monkeypatch, _fal(NO_BALANCE)); K.waits(monkeypatch, clock=True)
    pic = tmp_path / "start.jpg"; MD.fake_image(str(pic), 64, 36, "s")
    hero0 = S("FAL_HERO_MODEL")
    for n in range(8):
        with pytest.raises(RuntimeError):
            MD.animate("https://v3.fal.media/files/start.jpg", str(pic), "the camera moves", str(tmp_path / f"c{n}.mp4"), "EPOUT1", hero=True)
    print(f"JOB15 fal hero balance: {hero0} -> {S('FAL_HERO_MODEL')}; health {STW.health()}")
    assert S("FAL_HERO_MODEL") == hero0, f"the hero model was switched from {hero0} to {S('FAL_HERO_MODEL')} for want of balance"


def test_an_endpoint_gone_switches_once_and_tells_once(live, monkeypatch, tmp_path):
    """The endpoint gone (404): the hero model is marked dead at once and the Steward moves to the next rung - ONE switch card, and the clip is
    asked of the next model in the same call (media.py animate, `nxt`)."""
    hero0 = S("FAL_HERO_MODEL")
    def submit_():
        return GONE if hero0 in net.calls[-1][1] else K.Resp(200, QUEUED)
    net = K.install(monkeypatch, _fal(submit_, result=K.Resp(200, DONE_CLIP))); K.waits(monkeypatch, clock=True)
    pic = tmp_path / "start.jpg"; MD.fake_image(str(pic), 64, 36, "s")
    out = MD.animate("https://v3.fal.media/files/start.jpg", str(pic), "the camera moves", str(tmp_path / "c.mp4"), "EPOUT1", hero=True)
    assert out and S("FAL_HERO_MODEL") != hero0 and (STW.health().get(hero0) or {}).get("status") == "dead"
    assert [r.get("kind") for r in K.owner_rows()].count("model_switch") == 1
    assert len(_paid("hero_clip")) == 1


# ---------------------------------------------------------------- time-outs: a job fal took
def test_a_status_that_never_completes_is_bounded_and_on_record_once(live, monkeypatch):
    """fal took the job and its status never says COMPLETED: fal_run asks until its own time limit (900 s for a still), then raises FalUnsettled; the
    still leaves ONE row marked unsettled (it may be billed) - never a second row for the same job."""
    net = K.install(monkeypatch, _fal(K.Resp(200, QUEUED), status=K.Resp(200, {"status": "IN_QUEUE"}))); K.waits(monkeypatch, clock=True)
    with pytest.raises(MD.FalUnsettled):
        _still(live)
    rows = _paid()
    print(f"JOB15 fal status time-out: {net.count('/status')} status reads, {len(rows)} rows {[r.get('basis') for r in rows]}")
    assert net.count(FAL, "POST") == 1 and len(rows) == 1 and rows[0].get("basis") == "unsettled"
    assert net.count("/status") <= 900 / 3 + 1


def test_a_submit_timeout_is_on_record_once(live, monkeypatch):
    """The submit's answer is lost (a read time-out): the job may be queued and billed - one row marked unsettled, one request."""
    net = K.install(monkeypatch, _fal(K.timeout)); K.waits(monkeypatch, clock=True)
    with pytest.raises(MD.FalUnsettled):
        _still(live)
    assert net.count(FAL, "POST") == 1 and [r.get("basis") for r in _paid()] == ["unsettled"]


def test_a_submit_answer_of_the_wrong_shape_does_not_poll_for_fifteen_minutes(live, monkeypatch):
    """FAULT (a slow storm): a 2xx submit whose JSON names no status address (the wrong shape) is read as a job: fal_run then asks the status of
    `None` (requests raises at once) every 5 s until its time limit (media.py:20-26, `except (requests.RequestException, ValueError)` ... continue) -
    about 180 failed reads and 15 minutes of the job's clock for a still, 25 for a clip, before it gives up."""
    def answer(method, url, kw):
        if method == "POST": return K.Resp(200, {"request_id": "1"})
        if url in ("None", "", None): raise requests.exceptions.MissingSchema("Invalid URL 'None': No scheme supplied")
        raise AssertionError(url)
    net = K.install(monkeypatch, answer); slept = K.waits(monkeypatch, clock=True)
    with pytest.raises(RuntimeError):
        _still(live)
    print(f"JOB15 fal wrong-shape submit: {len(net.calls)} requests, {sum(slept):.0f} s of waits")
    assert len(net.calls) <= 5 and sum(slept) <= 60, f"{len(net.calls)} requests and {sum(slept):.0f} s of waits on a submit answer with no status address"


def test_a_result_of_the_wrong_shape_is_paid_once_and_raises(live, monkeypatch):
    """A COMPLETED job whose result holds no picture: one paid row (it was billed), then an error - the picture is not taken from nowhere."""
    net = K.install(monkeypatch, _fal(K.Resp(200, QUEUED), result=K.Resp(200, {"images": []}))); K.waits(monkeypatch, clock=True)
    with pytest.raises((IndexError, KeyError, RuntimeError)):
        _still(live)
    assert net.count(FAL, "POST") == 1 and len(_paid()) == 1


def test_a_download_cut_half_way_is_fetched_again_never_bought_again(live, monkeypatch):
    """The paid file's download is cut half way: it is fetched again (three tries, media._paid_dl), never bought again - one submit, one row."""
    tries = {"n": 0}
    def file_():
        tries["n"] += 1
        if tries["n"] < 3: raise requests.exceptions.ChunkedEncodingError("connection broken: IncompleteRead(512 bytes read)")
        return K.Resp(200, "PICTUREBYTES")
    net = K.install(monkeypatch, _fal(K.Resp(200, QUEUED), file=file_)); K.waits(monkeypatch, clock=True)
    path, url = _still(live)
    assert os.path.getsize(path) > 0 and net.count(FAL, "POST") == 1 and len(_paid()) == 1 and tries["n"] == 3


# ---------------------------------------------------------------- the asset step above them: a job fal took is never bought twice
def _assets(monkeypatch, tmp_path, shots, have=None):
    from whatifs import episode as EP
    units = [{"text": "one two three four", "start": float(2 * i), "speaker": "NARRATOR"} for i in range(len(shots))]
    out = tmp_path / "EPOUT1"; out.mkdir(exist_ok=True)
    return EP._assets(shots, units, str(out), "EPOUT1", have=have)


def test_an_unsettled_picture_is_bought_a_second_time(monkeypatch, tmp_path):
    """FAULT (paid twice): a picture fal took and may bill (FalUnsettled: a time-out with the job queued, or a finished job whose result could not be
    read) is bought AGAIN by the asset step - episode.py get_img (`for attempt in range(2)` ... `except Exception`) treats it like a refusal. Two
    pictures, four purchases on record."""
    from whatifs import episode as EP
    bought = []
    def still(prompt, path, ep, **k):
        bought.append(prompt); core.cost("image", "fal", 1, 0.003, ep, basis="unsettled")
        raise MD.FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes")
    monkeypatch.setattr(EP.M, "still", still); K.waits(monkeypatch)
    files = _assets(monkeypatch, tmp_path, [{"type": "still", "prompt": "a"}, {"type": "still", "prompt": "b"}])
    print(f"JOB15 fal unsettled pictures: {len(bought)} purchases for 2 pictures; missing {files.get('missing')}")
    assert len(bought) == 2, f"{len(bought)} purchases of 2 pictures whose first purchase fal may bill"


def test_an_unsettled_hero_clip_is_bought_again(monkeypatch, tmp_path):
    """FAULT (paid twice, the costliest item): a hero clip fal took and may bill (FalUnsettled) is bought again 1 + KLING_RETRY_MAX times by the
    asset step - episode.py get_clip (`for attempt in range(tries)` ... `except Exception`)."""
    from whatifs import episode as EP
    pic = tmp_path / "p.jpg"; MD.fake_image(str(pic), 64, 36, "s")
    bought = []
    def animate(url, path, prompt, out, ep, **k):
        bought.append(k.get("hero")); core.cost("hero_clip", "fal", 5, 0.42, ep, basis="unsettled")
        raise MD.FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes")
    monkeypatch.setattr(EP.M, "animate", animate); K.waits(monkeypatch)
    monkeypatch.setattr(EP, "fits", lambda stage: True)
    _assets(monkeypatch, tmp_path, [{"type": "kling", "prompt": "a"}], have={"img": {0: str(pic)}, "clips": {}, "urls": {0: "https://v3.fal.media/files/p.jpg"}})
    print(f"JOB15 fal unsettled hero clip: {len(bought)} purchases (KLING_RETRY_MAX={S('KLING_RETRY_MAX', int)})")
    assert len(bought) == 1, f"{len(bought)} purchases of one hero clip whose first purchase fal may bill"


def test_a_refused_picture_is_tried_twice_then_left_to_the_checks(monkeypatch, tmp_path):
    """A picture fal refuses (not billed) is tried twice and then reported missing - the final checks judge the film; no storm."""
    from whatifs import episode as EP
    n = []
    def still(prompt, path, ep, **k): n.append(1); raise RuntimeError("fal submit 401: Invalid API key")
    monkeypatch.setattr(EP.M, "still", still); K.waits(monkeypatch)
    files = _assets(monkeypatch, tmp_path, [{"type": "still", "prompt": "a"}])
    assert len(n) == 2 and files.get("missing") == [0]
