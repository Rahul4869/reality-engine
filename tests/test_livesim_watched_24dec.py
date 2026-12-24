"""THE WATCHED LIVES (24 Dec 2026, WATCHED_RUNS.md part E): what tools/livesim.py had to learn before a life can be read by an observer. Fake mode, no keys. The longer lives here run on Linux in GitHub's strict run (WI_NO_SKIPS=1) or with LIVESIM_SHORT=1."""
import json, os, pickle, sys, types
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ G5. the simulated sellers bill a voice by its seconds, as Google's page does
@pytest.mark.parametrize("at, rate", [("2026-12-29T06:00:00Z", 9.0), ("2027-01-12T06:00:00Z", 18.0)])
def test_the_simulated_google_bills_a_voice_as_its_own_reply_says(at, rate):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import livesim_world as W
    assert W.voice_usd(core.parse_iso(at).timestamp(), 250) == pytest.approx((250 * rate + 100 * rate / 18) / 1e6)      # ten seconds: 250 tokens of sound, 100 of text at half a dollar, one from January
    src = open(os.path.join(ROOT, "tools", "livesim_world.py"), encoding="utf-8").read(); assert 'self.pay(t, "google", 0.02)' not in src

def test_the_life_calls_a_hundredth_that_is_billed_and_not_booked_a_fault():
    src = open(os.path.join(ROOT, "tools", "livesim_checks.py"), encoding="utf-8").read(); assert "month * 1.25 + 150" not in src and "month * 1.01 + 10" in src


# ------------------------------------------------------------------ what every test below uses: a world with no life behind it, asked at its wire
NOW = core.parse_iso("2026-12-28T18:00:00Z").timestamp(); JOB = types.SimpleNamespace(id=7, name="special", run={"id": 5000001, "wf": "special.yml"}); SH = "SH202612281733"

def _world(tmp_path, **k):
    from tools import livesim_world as W
    life = types.SimpleNamespace(**dict(dict(dir=str(tmp_path), seed="1", special={}, total=lambda w, v, t: 15), **k)); return W.World(life, W.Kit(str(tmp_path / "kit")))

def _post(w, url, body, hint, t=NOW, job=JOB):
    code, _h, data, _wait = w.handle(t, job, "POST", url, {}, json.dumps(body).encode(), hint); assert code == 200, data[:300]
    return json.loads(data)

def _claude(w, system, question, answer, role="story_writer", ep=SH, t=NOW, fam="opus"):
    mid = next(x["id"] for x in w.anthropic_models() if fam in x["id"])
    return _post(w, "https://api.anthropic.com/v1/messages", {"model": mid, "max_tokens": 9000, "system": [{"type": "text", "text": system}], "messages": [{"role": "user", "content": question}]}, {"role": role, "text": answer, "ep": ep}, t)

def _picture(w, words, ep=SH):
    mid = next(x["name"].split("/")[1] for x in w.google_models() if "banana" in x["name"])
    return _post(w, "https://generativelanguage.googleapis.com/v1beta/interactions", {"model": mid, "input": [{"type": "image", "mime_type": "image/png", "data": "QUJD" * 5000}, {"type": "text", "text": words}], "response_format": {"type": "image"}}, {"ep": ep})

def _clip(w, words, ep=SH, sec=5):
    return _post(w, "https://queue.fal.run/heygen/heygen-video/image-to-video", {"prompt": words, "image_url": "data:image/png;base64," + "QUJD" * 5000, "duration": sec, "resolution": "768p"}, {"ep": ep})

def _texts(d):
    with open(os.path.join(str(d), "texts.jsonl"), encoding="utf-8") as f: rows = [json.loads(x) for x in f]
    assert len({r["h"] for r in rows}) == len(rows); return {r["h"]: r["text"] for r in rows}      # each text stands there once


# ------------------------------------------------------------------ row 1: what was asked and what was answered, and the observer's sheet
def test_every_question_and_its_answer_are_kept_with_role_film_and_job(tmp_path):
    w = _world(tmp_path); _claude(w, "THE BOOK", "Write the first story.", '{"title": "One"}'); _claude(w, "THE BOOK", "Write the second story. Nobody was shown the first.", '{"title": "Two"}', t=NOW + 60)
    _picture(w, "a boy pours water over his curls"); _clip(w, "he looks up"); T = _texts(tmp_path)
    assert [(a["role"], a["ep"], a["job"], a["wf"]) for a in w.asks] == [("story_writer", SH, 7, "special.yml")] * 2 + [("picture", SH, 7, "special.yml"), ("clip", SH, 7, "special.yml")]
    assert [T[a["s"]] for a in w.asks[:2]] == ["THE BOOK"] * 2 and [T[a["q"]] for a in w.asks] == ["Write the first story.", "Write the second story. Nobody was shown the first.", "a boy pours water over his curls", "he looks up"]
    assert [json.loads(T[a["a"]])["title"] for a in w.asks[:2]] == ["One", "Two"] and w.asks[2]["a"] and w.asks[1]["t"] == NOW + 60
    assert "QUJDQUJD" not in open(tmp_path / "texts.jsonl", encoding="utf-8").read()      # the words, never the pictures


def test_the_film_of_a_question_is_read_from_the_pipelines_own_frames(monkeypatch):
    """The wire knows no film: it is named by the variable (ep, episode, sid ...) of the pipeline's own function that asked, the innermost first, else by the job's own film."""
    from tools import livesim_film as F
    g = {"__name__": "whatifs.storypics", "wire": lambda: F.film_of(sys._getframe(1))}
    exec("def buy(kind, ep):\n    return look(kind)\ndef look(kind):\n    episode = 'the next one'\n    return wire()\ndef bare():\n    return wire()", g)
    monkeypatch.setitem(core.JOB, "episode", ""); assert g["buy"]("picture", SH) == SH and g["bare"]() == ""
    monkeypatch.setitem(core.JOB, "episode", "SH202612290101"); assert g["bare"]() == "SH202612290101" and g["buy"]("picture", SH) == SH


def _memory(tmp_path, w, **tabs):
    """A life's folder as Life.save leaves it, with a few rows."""
    keep = {k: getattr(w, k) for k in ("tabs", "videos", "mails", "wa", "runs", "public_log", "paid", "unknown", "looks", "asks")}; keep["tabs"] = {k: [list(v[0])] + [[str(r.get(c, "")) for c in v[0]] for r in v] for k, v in tabs.items()}
    keep.update(name="g", said="a test", days=4, breaks={}, lines=[], jobs={}, seen={}, resume=NOW - 86400, end=NOW + 3 * 86400)
    with open(tmp_path / "world.pkl", "wb") as f: pickle.dump(keep, f)
    return str(tmp_path)

def test_the_sheet_says_five_things_of_every_made_film_and_names_an_empty_one(tmp_path):
    from tools import livesim_sheet as O
    w = _world(tmp_path); _claude(w, "THE BOOK", "Write the first story.", '{"title": "One"}'); _picture(w, "a boy"); _clip(w, "he looks up"); bare = "SH202612291733"; row = {"kind": "short", "title": "What If You Could Read Minds?", "status": "POSTED", "made": "2026-12-28T18:20:00Z", "ts": "2026-12-28T17:33:00Z", "slate": "story:read-minds"}
    d = _memory(tmp_path, w, Specials=[dict(row, id=SH), dict(row, id=bare, title="")], Stories=[{"kind": "story", "id": "read-minds", "short_id": SH, "title": "What If You Could Read Minds?", "well": "secret"}],
                Cost_Log=[{"ts": "2026-12-28T18:00:00Z", "episode_id": SH, "item": "image", "provider": "google", "inr": "5.9"}], Feature_Ledger=[{"ts": "2026-12-28T18:30:00Z", "episode_id": SH, "stage": "public_door", "feature": "film_verdict", "status": "pass", "evidence": '{"digest": "ab12"}'}])
    full, empty = O.films(O.load(d)); assert [full[k] != "" for k in O.FIVE] == [True] * 5 and len(O.FIVE) == 5 and [empty[k] for k in O.FIVE] == [""] * 5
    assert "read-minds" in full["what"] and "google" in full["cost"] and "heygen" in full["maker"] and "pass" in full["judge"] and "story_writer" in full["asked"]
    s = O.sheet(d); assert s.isascii() and all(f"## {n}. " in s for n in range(1, 25)) and f"FAULT: {bare}" in s and "Write the first story." in s
    assert "Write the first story." in O.ask(O.load(d), 1) and '"title": "One"' in O.ask(O.load(d), 1)


class _Life:
    """A life with no jobs, for the checks of one day (tools/livesim_checks.day): what it finds comes back in .breaks."""
    def __init__(self, w, **k): self.world, self.seen, self.lines, self.breaks, self.special, self.busy_s = w, {}, [], {}, {}, 12.0; self.__dict__.update(k)
    def brk(self, kind, what, job=None, why="", own=False): self.breaks.setdefault(kind, []).append(what)

def _day(f, d=0, **pr):
    from tools import livesim_checks as C
    C.day(f, d, dict(dict(cap=20000, planned=1, usd=117.0, judge=True), **pr)); return f.breaks

def test_a_day_keeps_the_cells_that_changed_the_rows_and_the_work_of_the_day(tmp_path):
    w = _world(tmp_path); f = _Life(w); w.tabs["Settings"] = [["key", "value", "note"], ["POSTING_RESTS_UNTIL", "", ""], ["SOME_STATE", '{"a": 1}', ""]]; _day(f, 0)
    w.set_cell("POSTING_RESTS_UNTIL", "2027-01-03T10:00:00Z"); w.set_cell("SOME_STATE", '{"a": 2}'); _day(f, 1); _day(f, 2)
    assert f.seen["cells"] == {"POSTING_RESTS_UNTIL": [("2026-12-27", "", "2027-01-03T10:00:00Z")]}      # the machine's own notes ({...}) change every day and say nothing to a reader
    assert f.lines[-1]["rows"]["Settings"] == 2 and [x["real"] for x in f.lines] == [12.0, 0, 0]


def test_every_reel_that_goes_out_is_on_the_list(tmp_path):
    w = _world(tmp_path); g = "https://graph.facebook.com/v23.0/"; i = _post(w, g + "2/media", {"media_type": "REELS", "video_url": "https://x.invalid/v.mp4", "caption": "He reads minds"}, {})["id"]; _post(w, g + "2/media_publish", {"creation_id": i}, {})
    v = _post(w, g + "1/video_reels", {"upload_phase": "start"}, {})["video_id"]; assert [p["to"] for p in w.posts] == ["Instagram"]; _post(w, g + "1/video_reels", {"upload_phase": "finish", "video_id": v, "video_state": "PUBLISHED", "description": "He reads minds"}, {})
    assert [(p["to"], p["text"]) for p in w.posts] == [("Instagram", "He reads minds"), ("Facebook", "He reads minds")]
