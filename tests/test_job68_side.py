"""Job 68 part 5 (26 Dec 2026): the three looks at a finished story film (storyrun.judged: the stranger, the four stills, the marks) do what they do on
a5cc4b02, where they run one after the other: the same calls and not one more (also when the first one raises or its answer is lost), the same
notes on the film's record in the same order, cost rows with the same marks, roles and film, and what a thread remembers of its last call
(models._CALL, _CUR: last_call, vision_down) is the last call of that same thread. A stand-in Google (tests/duet_outage_kit.py); no keys, no network."""
import json, threading, time
import pytest
import requests
from whatifs import core, models as M, storyrun as RUN
from whatifs.core import cost_mark
from tests import duet_outage_kit as K


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the stills and the marks are silent beside the one viewer; these tests are of the three looks side by side

EP = "SHSIDE1"
SAY = "A dragon eats the moon."
ST = {"title": "The dragon who ate the moon", "topic_words": ["dragon"], "beats": [{"lines": [{"say": SAY, "shot": 1}]}]}
V = {"timeline": {"units": [{"text": SAY, "start": 0.0, "end": 1.0}]}}


@pytest.fixture
def film(monkeypatch, tmp_path):
    """A real small film (cv2), the real models road (FAKE off) and the real three looks; the gates before them pass."""
    import cv2, numpy as np
    from whatifs import contract as CON, stranger as STRG
    path = str(tmp_path / f"{EP}.mp4"); w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 64))
    for i in range(20): w.write(np.full((64, 64, 3), 10 * i, np.uint8))
    w.release()
    K.real(monkeypatch, M)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known)); monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setenv("GEMINI_KEY", "k-test")
    for k, x in (("BATCH_ON", "FALSE"), ("FLEX_LOOKS_ON", "FALSE"), ("STORY_FRAMES_ON", "TRUE"), ("STORY_MARKS_ON", "TRUE"), ("STORY_VIEW_ON", "FALSE")): core.set_setting(k, x)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    monkeypatch.setattr(RUN, "seen", lambda *a, **k: ("", "ok")); monkeypatch.setattr(RUN, "heard", lambda *a, **k: ("", "ok"))
    monkeypatch.setattr(RUN, "gate", lambda *a, **k: {"ok": True, "failed": [], "rows": []})
    monkeypatch.setattr(CON, "run", lambda *a, **k: {"ok": True, "failed": [], "rows": []})
    eye = json.dumps(STRG.fake_answer(ST["title"], ST["title"], True))
    return {"path": path, "sound": {}, "eye": eye}


def _kind(kw):
    parts = ((kw.get("json") or {}).get("contents") or [{}])[0].get("parts") or []
    if any(str((p.get("inlineData") or {}).get("mimeType") or "").startswith("video") for p in parts): return "eye"
    text = " ".join(str(p.get("text") or "") for p in parts)
    return "marks" if "still 1:" in text else "frames" if "What is this film about" in text else "other"


def _google(made, lost_eye=False, slow_eye=0.4, refuse_marks=False):
    """The stand-in: every generateContent request by kind, the thread that sent it and the task it carried; the stranger's eye answers last when
    the looks run side by side (slow_eye), its answer is lost (lost_eye), or the marks are refused (refuse_marks)."""
    got = []
    def answer(method, url, kw):
        k = _kind(kw); got.append({"kind": k, "thread": threading.get_ident(), "task": getattr(M._CUR, "task", None)})
        if k == "eye":
            threading.Event().wait(slow_eye)
            if lost_eye: raise requests.exceptions.ReadTimeout("read timed out (planted)")
        if k == "marks" and refuse_marks: return K.Resp(503, {"error": {"message": "overloaded (planted)"}})
        text = made["eye"] if k == "eye" else json.dumps({"about": "a dragon eats the moon"}) if k == "frames" else json.dumps({"marks": [{"n": 1, "fit": 8, "words": 7, "why": ""}], "smile": [1]})
        return K.Resp(200, {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 100}})
    return got, answer


def _judge(made, rec=None):
    rec = rec if rec is not None else {"script": "hi", "stranger": ""}
    return RUN.judged({"path": made["path"], "sound": made["sound"]}, ST, V, {}, rec, EP, made["path"].rsplit("/", 1)[0]), rec


def test_three_calls_as_today_one_after_the_other(film, monkeypatch):
    got, answer = _google(film); net = K.install(monkeypatch, answer)
    res, rec = _judge(film)
    assert res["ok"] is True
    assert [g["kind"] for g in got] == ["eye", "frames", "marks"]                 # a5cc4b02: the stranger, then the four stills, then the marks
    assert net.count("generateContent") == 3


def test_first_raises_then_no_more_calls(film, monkeypatch):
    from whatifs import storyshort as STY
    got, answer = _google(film); K.install(monkeypatch, answer)
    def broke(*a, **k): raise RuntimeError("the Sheet did not answer (planted)")
    monkeypatch.setattr(STY, "told", broke)                                       # the stranger's own first read raises: on a5cc4b02 nothing after it is asked
    with pytest.raises(RuntimeError): _judge(film)
    assert got == []


def test_first_lost_same_calls_and_rows(film, monkeypatch):
    got, answer = _google(film, lost_eye=True); K.install(monkeypatch, answer)
    from whatifs import governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 10000.0)
    res, rec = _judge(film)
    assert [g["kind"] for g in got] == ["eye", "eye", "eye", "frames", "marks"]   # three tries of the stranger (stranger.RETRY_WAIT_S), then the two notes
    rows = K.cost_rows("google")
    assert len(rows) == 5 and sorted(r.get("basis") for r in rows).count("measured") == 2
    assert json.loads(rec["stranger"])["eye"]["status"] == "unread"


def test_cost_rows_carry_the_same_marks_roles_and_film(film, monkeypatch):
    got, answer = _google(film); K.install(monkeypatch, answer)
    M._CUR.task = "story_draft"; M._CALL.task = "story_draft"                     # what the film's last text call left on this thread (models.ask)
    try:
        with cost_mark("storymk"): _judge(film)
    finally: M._CUR.task = ""; M._CALL.task = ""
    rows = K.cost_rows("google")
    assert len(rows) == 3
    assert {r.get("role") for r in rows} == {"storymk:story_draft"}
    assert {r.get("episode_id") for r in rows} == {EP}
    assert {g["task"] for g in got} == {"story_draft"} and len({g["thread"] for g in got}) == 1


def test_record_same_notes_in_the_same_order(film, monkeypatch):
    got, answer = _google(film); K.install(monkeypatch, answer)
    old = json.dumps({"ear": {"status": "pass", "why": "", "answer": None}, "marks": {"status": "unread", "why": "old", "answer": None}}, separators=(",", ":"))
    _res, rec = _judge(film, {"script": "hi", "stranger": old})
    d = json.loads(rec["stranger"])
    assert list(d) == ["ear", "marks", "eye", "frames"]                           # a key it had keeps its place; new ones follow in the order they are written
    assert d["frames"] == {"status": "pass", "why": "", "answer": {"about": "a dragon eats the moon"}}
    assert d["marks"]["status"] == "marked" and d["marks"]["answer"]["fit"] == 8.0
    assert d["eye"]["status"] != "unread"


def test_thread_remembers_its_own_last_call(film, monkeypatch):
    got, answer = _google(film, refuse_marks=True); K.install(monkeypatch, answer)
    M._CALL.down = "Gemini 429: an older look of this film (planted)"; M._CALL.last = {"provider": "gemini", "role": "older", "model": "m-older", "usd": 9.0}
    me = threading.get_ident()
    _judge(film)
    assert {g["thread"] for g in got} == {me}
    assert M.vision_down().startswith("Gemini 503")                               # the film's last look (the marks) was refused: that is what this thread says, never an older one
    assert M.last_call().get("model") == "m-gem_flash" and M.last_call().get("role") != "older"
    assert [g["kind"] for g in got] == ["eye", "frames", "marks"]                 # the marks ask one model (roles gem_flash): one request


def test_judges_keep_their_version():
    from whatifs import filmjudge as FJ, stillsproof as SP
    assert FJ.version() == "6c6385c10ac3"                                         # a5cc4b02
    assert SP.version() == "08c469298573"                                         # a5cc4b02
