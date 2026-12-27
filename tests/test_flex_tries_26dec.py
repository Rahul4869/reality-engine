"""JOB 68 part 2 (26 Dec 2026): never more requests than today. A half-price try is one of the tries a look has today, not one more: after a refusal or a
wait that ran out, every further try of the same look asks at the normal price, and after two refusals in a row the whole job asks at the normal price for
30 minutes. Counted for ask_vision, ask_video, ask_watch and the film judge's own call against the same row of answers with the cell FALSE (today's road).
A scripted stand-in for Google (tests/duet_outage_kit.py); no keys, no network."""
import json
import pytest
import requests
from whatifs import core, models as M, governor as G, filmjudge as FJ
from tests import duet_outage_kit as K

VERSIONS = ("6c6385c10ac3", "08c469298573")      # filmjudge.version(), stillsproof.version() of 69bf4087: the judges are the same before and after


@pytest.fixture
def live(monkeypatch, tmp_path):
    K.real(monkeypatch, M, FJ)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known))
    monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setenv("ANTHROPIC_KEY", "k-test")
    core.set_setting("BATCH_ON", "FALSE")
    K.waits(monkeypatch)
    M._CUR.task = ""; M._CALL.task = ""; M._CALL.last = {}
    pic = tmp_path / "a.png"; pic.write_bytes(b"\x89PNG0000")
    yield {"views": [{"label": "A", "frames": [str(pic)]}]}
    M._CUR.task = ""; M._CALL.task = ""      # a look's task never reaches the next test of this thread


def _ok(text='{"ok": 1}', finish="STOP"):
    return K.Resp(200, {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}], "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 200}})

ANSWERS = {"ok": lambda: _ok(), "busy": lambda: K.Resp(503, {"error": {"code": 503, "message": "The service is currently unavailable.", "status": "UNAVAILABLE"}}),
           "cut": lambda: _ok("{", "MAX_TOKENS")}

def _row(monkeypatch, row):
    """Google answers the i-th request with row[i] (past its end: ok), whatever its tier; 'lost' = the connection broke after sending."""
    seen = []
    def net(method, url, kw):
        seen.append(dict(kw.get("json") or {})); a = row[len(seen) - 1] if len(seen) <= len(row) else "ok"
        if a == "lost": raise requests.exceptions.ReadTimeout("read timed out (planted)")
        return ANSWERS[a]()
    K.install(monkeypatch, net)
    return seen

def _vision(c): return M.ask_vision("You judge pictures.", "Describe.", [("image/png", "AAAA")], episode="SHTRY")
def _video(c): return M.ask_video("You watch.", "Say.", "https://www.youtube.com/watch?v=abc", episode="SHTRY", role="gem_pro")
def _watch(c):
    try: return M.ask_watch("floor_gemini", "s", "p", c["views"], waits=(0, 0), episode="SHTRY")
    except RuntimeError: return None
def _judge(c): return FJ.look("https://www.youtube.com/watch?v=abc", episode="SHTRY")

LOOKS = {"vision": _vision, "video": _video, "watch": _watch, "judge": _judge}
ROWS = [["ok"], ["busy", "ok"], ["busy", "busy", "ok"], ["busy"] * 6, ["lost", "ok"], ["cut", "ok"], ["busy", "cut", "ok"], ["cut", "cut", "ok"], ["busy", "lost", "busy", "ok"]]


@pytest.mark.parametrize("look", sorted(LOOKS))
@pytest.mark.parametrize("row", ROWS, ids=["-".join(r) for r in ROWS])
def test_never_more_requests_than_today_for_the_same_row_of_answers(live, monkeypatch, look, row):
    core.set_setting("FLEX_LOOKS_ON", "FALSE"); today = _row(monkeypatch, row); LOOKS[look](live)
    M._REFUSED.clear()
    core.set_setting("FLEX_LOOKS_ON", "TRUE"); now = _row(monkeypatch, row); LOOKS[look](live)
    assert len(now) <= len(today), (look, row, len(now), len(today))
    assert now[0].get("serviceTier") == "flex"                                           # the first try of a look asks at half price
    assert all("serviceTier" not in b for b in now[1:]) or row[0] in ("ok", "cut")      # after a refusal or a lost answer every further try is normal


def test_after_a_refusal_the_same_look_asked_again_by_its_caller_is_normal(live, monkeypatch):
    core.set_setting("FLEX_LOOKS_ON", "TRUE"); seen = _row(monkeypatch, ["busy", "ok"])
    assert _video(live) is None and len(seen) == 1                                       # ONE request: the refused try is the look's try, as a 503 is today
    assert _video(live) == {"ok": 1} and len(seen) == 2 and "serviceTier" not in seen[1]      # the caller's next try of the SAME look: normal
    assert _vision(live) == {"ok": 1} and seen[2].get("serviceTier") == "flex"            # another look still asks at half price


def test_a_refused_text_judgement_asks_its_next_try_normally_and_holds_no_provider(live, monkeypatch):
    core.set_setting("FLEX_LOOKS_ON", "TRUE"); seen = []
    def net(method, url, kw):
        seen.append((url, dict(kw.get("json") or {})))
        return K.Resp(429, {"error": {"code": 429, "message": "Resource exhausted: too many flex requests", "status": "RESOURCE_EXHAUSTED"}}) if len(seen) == 1 else _ok()
    K.install(monkeypatch, net)
    assert M.ask("critic", "You are a critic.", "Judge this.", want_json=True, max_tokens=200, episode="SHTXT") == {"ok": 1}
    assert len(seen) == 2 and seen[0][0] == seen[1][0] and seen[0][1].get("serviceTier") == "flex" and "serviceTier" not in seen[1][1]
    assert not M._held("g", "gem_pro") and not M._held("g")                                # a full half-price queue is no quota of the model


def test_two_refusals_in_a_row_and_the_whole_job_asks_normally_for_30_minutes(live, monkeypatch):
    core.set_setting("FLEX_LOOKS_ON", "TRUE"); clock = [1000.0]; monkeypatch.setattr(M, "_flex_now", lambda: clock[0])
    seen = _row(monkeypatch, ["busy", "ok", "busy", "ok"])
    assert _video(live) is None and _video(live) == {"ok": 1}                             # refusal 1, then that look's normal try
    assert M.ask_vision("Other.", "Look.", [("image/png", "BBBB")], episode="SHTRY2") == {"ok": 1}      # refusal 2 (in a row: a normal answer is no half-price answer), then normal
    assert [b.get("serviceTier") for b in seen] == ["flex", None, "flex", None]
    _row(monkeypatch, []); seen = _row(monkeypatch, [])
    M.ask_vision("Third.", "Look.", [("image/png", "CCCC")], episode="SHTRY3"); assert "serviceTier" not in seen[-1]      # a new look in the 30 minutes: normal
    clock[0] += 29 * 60; M.ask_video("Fourth.", "Say.", "https://www.youtube.com/watch?v=d", episode="SHTRY4"); assert "serviceTier" not in seen[-1]
    clock[0] += 2 * 60; M.ask_video("Fifth.", "Say.", "https://www.youtube.com/watch?v=e", episode="SHTRY5"); assert seen[-1].get("serviceTier") == "flex"


def test_a_half_price_answer_ends_a_row_of_refusals(live, monkeypatch):
    core.set_setting("FLEX_LOOKS_ON", "TRUE"); seen = _row(monkeypatch, ["busy", "ok", "ok", "busy", "ok"])
    _video(live); _video(live)                                                           # refused, then normal
    M.ask_video("B.", "Say.", "https://www.youtube.com/watch?v=b", episode="SHB")        # answered at half price: the row starts again
    M.ask_video("C.", "Say.", "https://www.youtube.com/watch?v=c", episode="SHC")        # refused: one in a row
    M.ask_video("D.", "Say.", "https://www.youtube.com/watch?v=d", episode="SHD")
    assert [b.get("serviceTier") for b in seen] == ["flex", None, "flex", "flex", "flex"]


def test_the_judges_versions_stand():
    from whatifs import stillsproof as SP
    assert (FJ.version(), SP.version()) == VERSIONS
