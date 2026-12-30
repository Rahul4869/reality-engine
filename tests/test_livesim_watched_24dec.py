"""THE WATCHED LIVES (24 Dec 2026, WATCHED_RUNS.md part E): what tools/livesim.py had to learn before a life can be read by an observer. Fake mode, no keys. The longer lives here run on Linux in GitHub's strict run (WI_NO_SKIPS=1) or with LIVESIM_SHORT=1."""
import json, os, pickle, sys, types
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ G5. the simulated sellers bill a voice by its seconds, as Google's page does
@pytest.mark.parametrize("at, rate", [("2026-12-29T06:00:00Z", 9.0), ("2027-01-12T06:00:00Z", 18.0)])
def test_the_simulated_google_bills_a_voice_as_its_own_reply_says(at, rate):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from tools import livesim_world as W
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
    keep = {k: getattr(w, k) for k in ("tabs", "videos", "mails", "wa", "runs", "public_log", "paid", "unknown", "looks", "asks", "bill", "no_price", "machine")}; keep["tabs"] = {k: [list(v[0])] + [[str(r.get(c, "")) for c in v[0]] for r in v] for k, v in tabs.items()}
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
    """A life with no jobs, for the checks of one day (tools/livesim_checks.day): what it finds comes back in .found."""
    def __init__(self, w, **k): self.world, self.seen, self.lines, self.breaks, self.found, self.special, self.busy_s = w, {}, [], {}, {}, {}, 12.0; self.__dict__.update(k)
    def brk(self, kind, what, job=None, why="", own=False): self.found.setdefault(kind, []).append(what)

def _day(f, d=0, **pr):
    from tools import livesim_checks as C
    C.day(f, d, dict(dict(cap=20000, planned=1, usd=117.0, judge=True), **pr)); return f.found

def test_a_day_keeps_the_cells_that_changed_the_rows_and_the_work_of_the_day(tmp_path):
    w = _world(tmp_path); f = _Life(w); w.tabs["Settings"] = [["key", "value", "note"], ["POSTING_RESTS_UNTIL", "", ""], ["SOME_STATE", '{"a": 1}', ""]]; _day(f, 0)
    w.set_cell("POSTING_RESTS_UNTIL", "2027-01-03T10:00:00Z"); w.set_cell("SOME_STATE", '{"a": 2}'); _day(f, 1); _day(f, 2)
    assert f.seen["cells"] == {"POSTING_RESTS_UNTIL": [("2026-12-27", "", "2027-01-03T10:00:00Z")]}      # the machine's own notes ({...}) change every day and say nothing to a reader
    assert f.lines[-1]["rows"]["Settings"] == 2 and [x["real"] for x in f.lines] == [12.0, 0, 0]


def test_a_standing_line_with_its_last_day_ahead_is_no_open_question(tmp_path):
    """27 Dec 2026: the panel's line of the push stands until the push ends; the practice called it a question to him left open."""
    row = lambda kind, end: [kind, "OPEN", "2026-12-26T01:00:00Z", end]; far, past = "2027-02-20T00:00:00Z", "2027-01-05T00:00:00Z"
    for kind, end, n in (("push_on", far, 0), ("push_on", past, 1), ("push", far, 1)):
        w = _world(tmp_path); w.tabs["Owner_Actions"] = [["kind", "status", "created", "expires_at"], row(kind, end)]
        assert len([x for x in _day(_Life(w), 17).get("waits", []) if "stays open" in x]) == n, (kind, end)


def test_every_reel_that_goes_out_is_on_the_list(tmp_path):
    w = _world(tmp_path); g = "https://graph.facebook.com/v23.0/"; i = _post(w, g + "2/media", {"media_type": "REELS", "video_url": "https://x.invalid/v.mp4", "caption": "He reads minds"}, {})["id"]; _post(w, g + "2/media_publish", {"creation_id": i}, {})
    v = _post(w, g + "1/video_reels", {"upload_phase": "start"}, {})["video_id"]; assert [p["to"] for p in w.posts] == ["Instagram"]; _post(w, g + "1/video_reels", {"upload_phase": "finish", "video_id": v, "video_state": "PUBLISHED", "description": "He reads minds"}, {})
    assert [(p["to"], p["text"]) for p in w.posts] == [("Instagram", "He reads minds"), ("Facebook", "He reads minds")]


# ------------------------------------------------------------------ row 2: one line a payment, by the world's OWN price list; a price that is a fifth wrong is seen
def _fal(w, mid, **args): return _post(w, "https://queue.fal.run/" + mid, args, {"ep": SH})

def test_the_world_bills_each_order_by_its_own_price_list(tmp_path, monkeypatch):
    """The sellers' pages of 24 Dec 2026, worked out by hand; the pipeline's own cells and tables are spoiled first: they change nothing."""
    from whatifs import samplekinds as SK
    for k in [k for k in core.DEFAULTS if k.startswith("PRICE_")]: monkeypatch.setitem(core.DEFAULTS, k, ("77",) + tuple(core.DEFAULTS[k][1:]))
    for k in SK.KINDS: monkeypatch.setitem(SK.KINDS[k], "bound", 9.0)
    w = _world(tmp_path); _clip(w, "he looks up"); _picture(w, "a boy")
    _fal(w, "minimax/h3-max-turbo/image-to-video", prompt="x", duration=3.0, resolution="768P"); _fal(w, "minimax/h3-max/reference-to-video", prompt="x", duration=3.0, resolution="768P", reference_image_urls=["a", "b"]); _fal(w, "elevenlabs/tts/eleven-v4", text="x" * 500); _fal(w, "elevenlabs/tts/eleven-v4-turbo", text="x" * 500)
    _fal(w, "elevenlabs/music/v2.5", prompt="x", music_length_ms=61000); _fal(w, "fal-ai/flux/schnell", prompt="x", image_size={"width": 1080, "height": 1920}); _fal(w, "fal-ai/mmaudio-v2", prompt="x", duration=5, seed=1); _fal(w, "elevenlabs/sound-effects/v3", text="a door", duration_seconds=4)
    got = [round(p["usd"], 6) for p in w.bill]; assert got == pytest.approx([5 * 0.035, 1500 * 1.5e-6 + 1120 * 30e-6 + 480 * 7.5e-6, 3 * 0.04, 3 * 0.08 + (3 * 1824 - 4096) * 0.02 / 1000, 0.04, 0.02, 1.2, 3 * 0.003, 0.005, 0.008], abs=1e-6)
    assert {(p["ep"], p["job"], p["wf"]) for p in w.bill} == {(SH, 7, "special.yml")} and [p["what"] for p in w.bill[:2]] == ["clip", "picture"] and not w.no_price and sum(got) == pytest.approx(sum(w.paid["2026-12"].values()), abs=1e-5)
    n = len(w.bill); _claude(w, "", "x" * 4000, "y" * 400); u = w.bill[n]; assert u["usd"] == pytest.approx((1000 * 4 + (100 + 900) * 20) / 1e6, rel=0.02)      # Opus: 4 dollars a million in, 20 out; about four letters a token, 900 of thought
    _fal(w, "somebody/new-maker/image-to-video", prompt="x", duration=5); assert list(w.no_price) == ["somebody/new-maker/image-to-video"]      # a maker with no price here is said, never billed in silence
    src = open(os.path.join(ROOT, "tools", "livesim_world.py"), encoding="utf-8").read(); assert "DEFAULTS" not in src and "samplekinds" not in src


def test_a_long_prompt_and_the_new_year_have_their_own_price(tmp_path):
    from tools import livesim_world as W
    jan = core.parse_iso("2027-01-02T00:00:00Z").timestamp(); f = lambda **k: dict({"input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}, **k)
    assert W.claude_usd("haiku", f(input_tokens=100000, output_tokens=1000)) == pytest.approx(0.0105) and W.claude_usd("haiku", f(input_tokens=60000, cache_read_input_tokens=60000)) == pytest.approx(0.033)      # over 100,000 tokens of prompt: five times
    assert W.claude_usd("opus", f(cache_read_input_tokens=1000000, cache_creation={"ephemeral_5m_input_tokens": 1000000, "ephemeral_1h_input_tokens": 1000000})) == pytest.approx(0.2 + 5 + 8)
    FL, PR = "gemini-" + "3.8-flash", "gemini-" + "3.1-pro-preview"; assert W.google_usd(NOW, FL, 1000000, 1000000) == pytest.approx(4.5) and W.google_usd(jan, FL, 1000000, 1000000) == pytest.approx(9.0) and W.google_usd(jan, PR, 100000, 1000) == pytest.approx(0.212) and W.google_usd(jan, PR, 300000, 0) == pytest.approx(1.2)


@pytest.mark.parametrize("share, kind", [(0.8, "money"), (1.2, "books"), (1.005, None), (0.995, None)])
def test_a_price_that_is_a_fifth_wrong_turns_the_day_red(tmp_path, share, kind):
    """The bill is turned into rupees by the world's own card rate: a wrong dollar in the pipeline would be seen as well."""
    w = _world(tmp_path); w.paid = {"2026-12": {"claude": 20.0, "fal": 10.0}}; w.tabs["Cost_Log"] = [["ts", "episode_id", "item", "provider", "inr", "basis"], ["2026-12-26T09:00:00Z", SH, "x", "anthropic", str(20 * 117 * share), ""], ["2026-12-26T09:00:00Z", SH, "x", "fal", str(10 * 117 * share), ""]]
    got = _day(_Life(w), 0, usd=140.0); assert set(got) == ({kind} if kind else set()), got
    if kind: assert "Rs 3510 billed" in got[kind][0]

def test_a_picture_booked_too_high_never_covers_a_clip_that_is_in_no_book(tmp_path):
    """Seen in the lives of run 51515541984: Google's pictures stood a quarter too high in the books, and the sum hid what a killed job had bought at fal."""
    from tools import livesim_sheet as O
    head = ["ts", "episode_id", "item", "provider", "inr", "basis"]; w = _world(tmp_path); w.paid = {"2026-12": {"fal": 10.0, "google": 10.0}}; w.bill = [{"t": NOW, "who": x, "usd": 10.0, "what": "x", "role": "x", "ep": SH} for x in ("fal", "google")]
    w.tabs["Cost_Log"] = [head, ["2026-12-26T09:00:00Z", SH, "x", "fal", "1070", ""], ["2026-12-26T09:00:00Z", SH, "x", "google", "1270", ""]]
    got = _day(_Life(w), 0, usd=140.0); assert [x[:3] for x in got["money"]] == ["fal"] and [x[:6] for x in got["books"]] == ["google"], got
    words = O.sheet(_memory(tmp_path, w, Cost_Log=[dict(zip(head, r)) for r in w.tabs["Cost_Log"][1:]])); assert "FAULT: 2026-12: fal: Rs 100 were billed and stand in no book" in words and "FAULT: 2026-12: google: the books say Rs 100 more than was billed" in words, words

def test_what_the_world_never_bills_is_neither_a_hole_nor_a_cover(tmp_path):
    """WhatsApp's messages and the rented machine over its free credit are booked by the pipeline and billed by nobody here: they make no wrong book, and they hide none."""
    from tools import livesim_sheet as O
    row = lambda who, inr: ["2026-12-26T09:00:00Z", SH, "x", who, str(inr), ""]; head = ["ts", "episode_id", "item", "provider", "inr", "basis"]
    for claude, kind in ((1170, None), (900, "money")):
        w = _world(tmp_path); w.paid = {"2026-12": {"claude": 10.0}}; w.bill = [{"t": NOW, "who": "claude", "usd": 10.0, "what": "words", "role": "x", "ep": SH}]; w.tabs["Cost_Log"] = [head, row("anthropic", claude), row("modal", 250), row("meta", 20)]
        got = _day(_Life(w), 0, usd=140.0); assert set(got) == ({kind} if kind else set()), got
        words = O.sheet(_memory(tmp_path, w, Cost_Log=[dict(zip(head, r)) for r in w.tabs["Cost_Log"][1:]])); assert ("were billed and stand in no book" in words) is bool(kind) and "more than was billed" not in words, words


def test_the_banks_answer_the_worlds_own_rate(tmp_path, monkeypatch):
    from whatifs import dollar as DL
    from tools import livesim_world as W
    w = _world(tmp_path); monkeypatch.setattr(DL, "FAKE", False); class_ = types.SimpleNamespace
    def get(url, timeout=0): _c, _h, d, _w = w.handle(NOW, JOB, "GET", url, {}, b"", {}); return class_(text=d.decode(), json=lambda: json.loads(d))
    monkeypatch.setattr(DL.requests, "get", get); assert DL._ecb() == pytest.approx(W.BANK, abs=0.01) and DL._second() == W.BANK and W.RUPEE == 117.0 and not w.unknown


# ------------------------------------------------------------------ two keys, two channels: since 24 Dec 2026 (71e7d152) no film goes out while the channel's own key opens the old channel
def test_the_channels_own_key_opens_another_channel_than_the_old_one(tmp_path, monkeypatch):
    """The world gave both keys one channel: in the first lives on that code every film was made and none became public (run 51512834408: "The new YouTube key opens the same channel as the old one")."""
    from whatifs import publish as PUB
    w = _world(tmp_path); monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(core, "FAKE", False); H = types.SimpleNamespace
    def ask(m, url, headers=None, data=b"", **k):
        b = data if isinstance(data, bytes) else "&".join(f"{a}={v}" for a, v in dict(data or {}).items()).encode(); c, _h, d, _w = w.handle(NOW, JOB, m, url, headers or {}, b, {}); return H(status_code=c, json=lambda: json.loads(d), text=d.decode(), headers={})
    monkeypatch.setattr(PUB.requests, "get", lambda url, **k: ask("GET", url, **k)); monkeypatch.setattr(core.requests, "post", lambda url, **k: ask("POST", url, **k)); monkeypatch.setattr(core, "_gtok", {k: {"v": "", "exp": 0} for k in core._gtok})
    for k in ("G_REFRESH", "G_REFRESH_YT", "G_CLIENT_ID", "G_CLIENT_KEY"): monkeypatch.setenv(k, "stand-in-" + k.lower().replace("_", "-"))
    new, old = PUB.channel_print(), PUB.channel_print(old=True); assert new and old and new != old


# ------------------------------------------------------------------ row 3: how many views a film gets is a script; a curve of 100 points; comments
class _Clock:
    """One world asked by the pipeline's own functions through requests, at the hour the test sets."""
    def __init__(self, monkeypatch, w):
        import requests, socket
        from tools import livesim_world as W
        self.t = NOW
        for o, k in ((requests.sessions.Session, "send"), (socket.socket, "connect"), (socket, "create_connection"), (socket, "getaddrinfo")): monkeypatch.setattr(o, k, getattr(o, k))      # given back when the test ends
        W.install_wire(lambda m, url, h, b, **k: w.handle(self.t, JOB, m, url, h, b, {})); monkeypatch.setattr(core, "_store", core.store()); monkeypatch.setattr(core, "FAKE", False)
        for k in ("G_REFRESH", "G_REFRESH_YT", "G_CLIENT_ID", "G_CLIENT_KEY"): monkeypatch.setenv(k, "stand-in-" + k.lower().replace("_", "-"))
        monkeypatch.setattr(core, "_gtok", {k: {"v": "", "exp": 0} for k in core._gtok})

def _public(w, k, t, sec=44):
    """A film of ours that went public at t, as an upload leaves it in the world."""
    w.videos[k] = {"at": t, "snippet": {"title": k}, "status": {"privacyStatus": "public"}, "film": k, "ch": "UCours", "sec": sec, "sha": k}; w.went_public(k, t); return w.videos[k]

def _views(tmp_path, words):
    from tools import livesim as L
    f = L.scripted(words); return _world(tmp_path, total=lambda w, v, t: f(None, w, v, t))

def test_a_view_script_gives_each_film_its_own_views_and_a_late_jump(tmp_path):
    from tools import livesim as L
    w = _views(tmp_path, "0,15,850,1600,25000/1,300+12:25000"); D = 86400; v = [_public(w, f"f{i}", NOW + i * D) for i in range(7)]; at = lambda i, d: w.views_at(v[i], v[i]["public_at"] + d * D)
    assert [at(i, 2) for i in range(5)] == [0, 15, 850, 1600, 25000] and [at(i, 60) for i in range(4)] == [0, 15, 850, 1600]      # the number of the script stands at 48 hours, where the pipeline judges its step, and then nobody comes any more
    assert at(4, 1) == 25000 and at(1, 0.2) < 15 and at(1, -1) == 0
    assert at(5, 11.9) == 300 and at(5, 14) == 25300 and at(6, 14) == 25300                                                   # day 12: 25,000 more come; films after the last entry get the last one
    assert set(L.SCRIPTS) == {"cold", "early-hit", "late-hit"} and L.scripted("cold")                                              # the three of the watched run 3
    with pytest.raises(SystemExit): L.scripted("many")

def test_five_films_at_15_views_are_read_as_15_by_the_pipeline(tmp_path, monkeypatch):
    import datetime as dt
    from whatifs import lifetime as LIFE, storycold as SC
    w = _views(tmp_path, "15"); c = _Clock(monkeypatch, w); D = 86400
    for i in range(5): _public(w, f"f{i}", NOW + i * D)
    for i in range(5):
        c.t = NOW + (i + 6) * D; t = dt.datetime.fromtimestamp(NOW + i * D, dt.timezone.utc); now = t + dt.timedelta(days=6); row = {"yt_id": f"f{i}", "kind": "short"}
        row.update(LIFE._read(row, {"2": [2.1, w.views_at(w.videos[f"f{i}"], c.t)]}, t, now, []))
        assert sum(d[1] for d in json.loads(row["sources"])["SHORTS"]) == 15 and SC.feed(row) == "never", row      # under STORY_UNSHOWN_UNDER (100) feed views it was shown to nobody (24 Dec 2026)

def test_a_film_nobody_opened_has_no_source_and_is_read_as_never_shown(tmp_path, monkeypatch):
    import datetime as dt
    from whatifs import lifetime as LIFE, storycold as SC
    w = _views(tmp_path, "0"); c = _Clock(monkeypatch, w); _public(w, "f0", NOW); c.t = NOW + 6 * 86400; t = dt.datetime.fromtimestamp(NOW, dt.timezone.utc); row = {"yt_id": "f0", "kind": "short", "marks": '{"2": [2.1, 0]}'}
    row.update(LIFE._read(row, {"2": [2.1, 0]}, t, t + dt.timedelta(days=6), [])); assert json.loads(row["sources"]) == {} and SC.feed(row) == "never", row

def test_the_curve_has_a_hundred_points_and_the_lesson_names_the_line_where_the_viewers_left(tmp_path, monkeypatch):
    import datetime as dt
    from whatifs import manage as MG
    from whatifs.org import learning as LN
    w = _views(tmp_path, "1600,15"); c = _Clock(monkeypatch, w); monkeypatch.setattr(MG, "FAKE", False)
    st = core.LocalStore(); lines = [[round(i * 2.2, 2), round(i * 2.2 + 2.2, 2), i, "kling", False, f"line {i}"] for i in range(20)]
    monkeypatch.setattr(st, "rows", lambda tab, **k: {"Specials": [{"id": x, "kind": "short", "sec": "44", "line_map": json.dumps(lines)} for x in ("f0", "f1")]}.get(tab, [])); kept = []; monkeypatch.setattr(st, "append", lambda tab, rows, **k: kept.extend((tab, r) for r in rows))
    for i in (0, 1):
        v = _public(w, f"f{i}", NOW); c.t = NOW + 10 * 86400; t = dt.datetime.fromtimestamp(NOW, dt.timezone.utc)
        rows = LN._short_teach({"yt_id": f"f{i}", "video_key": f"f{i}", "published": t}, 7, st, t + dt.timedelta(days=10))
        if i: assert rows == []; break                                                # 15 viewers teach nothing
        lost = [r for r in rows if r["mark"] == "lost"]; leave = w.leave(v) * 44; assert lost and lost[0]["start"] <= leave <= lost[0]["end"] + 1.4, (leave, lost)
    a = MG._analytics("f0", t, 44.0, end=t + dt.timedelta(days=7)); C = [y for _x, y in a["curve"]]
    assert len(C) == 100 and [x for x, _y in a["curve"]][:2] == [0.01, 0.02] and all(p >= q for p, q in zip(C, C[1:])) and abs(sum(C) - a["avg_view_pct"]) < 1.5 and C[0] > 0.95

def test_a_film_with_views_has_a_few_comments_and_not_only_kind_ones(tmp_path, monkeypatch):
    from whatifs import community as CM
    w = _views(tmp_path, "4000,15"); c = _Clock(monkeypatch, w); monkeypatch.setattr(CM, "FAKE", False)
    for i in (0, 1): _public(w, f"f{i}", NOW)
    c.t = NOW + 5 * 86400; got = CM.fetch_comments("f0"); assert CM.fetch_comments("f1") == []
    code, _h, d, _w = w.handle(c.t, JOB, "GET", "https://www.googleapis.com/youtube/v3/videos?part=statistics&id=f0", {}, b"", {}); assert int(json.loads(d)["items"][0]["statistics"]["commentCount"]) == len(got) == 20
    kinds = {CM.triage(x["text"]) for x in got}; assert {"spam_risk", "question", "feedback"} <= kinds and all(NOW < core.parse_iso(x["published"]).timestamp() <= c.t for x in got) and len({x["id"] for x in got}) == 20
    assert got == CM.fetch_comments("f0") and [x["published"] for x in got] == sorted((x["published"] for x in got), reverse=True)

def test_the_sheet_says_when_the_lesson_blames_another_second_than_the_one_where_they_left(tmp_path):
    from tools import livesim_sheet as O
    w = _views(tmp_path, "1600"); v = _public(w, "f0", NOW - 86400 * 9); v["film"] = SH; w.public_log = [(v["public_at"], "f0")]; w.closing(NOW); assert v["views_end"] == v["views_seen"] == 1600 and "hit_at" not in v
    row = lambda a, b, mark="lost": {"episode_id": SH, "yt_id": "f0", "ts": "2026-12-28T10:00:00Z", "start": a, "end": b, "mark": mark, "text": "the line"}; ok = v["leave"]
    for rows, fault in (([row(ok - 1, ok + 1)], False), ([row(ok - 9, ok - 6), row(ok - 1, ok + 1, "")], True), ([], False)):
        words = O.sheet(_memory(tmp_path, w, **({"Line_Marks": rows} if rows else {}))); assert ("FAULT: " + SH + ": the viewers left at" in words) is fault, rows
    assert "and the lesson says so: 'the line'" in O.sheet(_memory(tmp_path, w, Line_Marks=[row(ok + 0.02, ok + 2)]))      # the world's second is rounded: 16.1 for a line from 16.12 on was passed over in silence (life g of run 51516935668)


# ------------------------------------------------------------------ row 4: another first day; what is lived and what is not
def _life(tmp_path, monkeypatch, name="g", start="", days=12, **k):
    """A life with its calendar and no job run: START, RESUME and the clock are the tool's own and are given back."""
    from tools import livesim as L
    for x in ("START", "RESUME"): monkeypatch.setattr(L, x, getattr(L, x))
    monkeypatch.setattr(L, "CLOCK", L.Clock(L.START))
    if start: L.begin_on(start)
    life = L.Life(name, ROOT, days, keep=str(tmp_path / "life")); [setattr(life, a, b) for a, b in k.items()]; return L, life

def _calendar(L, life):
    life.plan(); return sorted((L.clock_of(t), a[0], a[1]) for t, _n, fn, a in life.heap if fn == life.start_run)

def test_a_life_can_begin_on_another_day_and_sees_that_days_calendar(tmp_path, monkeypatch):
    L, life = _life(tmp_path, monkeypatch, start="2028-02-20"); assert L.clock_of(L.START) == "2028-02-20 00:00" and L.clock_of(L.RESUME) == "2028-02-20 05:30" and L.clock_of(L.CLOCK.now()) == "2028-02-20 00:00" and L.clock_of(life.end) == "2028-03-03 00:00"
    L.begin(life); assert min(t for t, *_x in life.heap) == L.at("2028-02-18T10:00") and life.t == L.at("2028-02-18T09:00")
    C = _calendar(L, life); assert {x[0][:10] for x in C} == {f"2028-02-{d}" for d in range(20, 30)} | {"2028-03-01", "2028-03-02", "2028-03-03"}      # the 29th is there
    assert [x[0][:10] for x in C if x[1] == "brief.yml"] == ["2028-03-01"] == [x[0][:10] for x in C if x[1] == "keepalive.yml"] and [x[0][:10] for x in C if x[1] == "lookahead.yml"] == ["2028-03-03"]

def test_the_usual_life_begins_on_the_26th(tmp_path, monkeypatch):
    L, life = _life(tmp_path, monkeypatch); L.begin(life); assert L.clock_of(L.START) == "2026-12-26 00:00" and min(t for t, *_x in life.heap) == L.at("2026-12-24T10:00")

def test_keep_alive_keeps_the_public_codes_schedules_and_without_it_they_end(tmp_path, monkeypatch):
    L, life = _life(tmp_path, monkeypatch); w = life.world; life.t = L.START + 6 * 86400; life.start_run("keepalive.yml", "schedule", {})
    r = w.runs[-1]; assert (r["wf"], r["concl"]) == ("keepalive.yml", "success") and 5 <= r["end"] - r["start"] <= 60 and life.jobs_run["keepalive/keep"] == 1 and not life.seen.get("not_lived")
    life.t = r["end"] + 59 * 86400; life.start_run("pipeline.yml", "schedule", {}); assert w.runs[-1]["wf"] == "pipeline.yml"; n = len(w.runs)
    life.t = r["end"] + 61 * 86400; life.start_run("pipeline.yml", "schedule", {}); assert len(w.runs) == n and any("60 days" in b["what"] for b in life.breaks.values())      # GitHub's rule for a public repository
    life.start_run("pipeline.yml", "repository_dispatch", {}); assert len(w.runs) == n + 1                                                                                          # the backup clock is no schedule
    w.private_from = L.START; life.start_run("pipeline.yml", "schedule", {}); assert len(w.runs) == n + 2                                                                         # and the rule is for public code only

@pytest.mark.parametrize("wf", ["repair.yml", "dash.yml", "lookahead.yml"])
def test_a_job_that_is_not_lived_is_listed_and_never_a_success(tmp_path, monkeypatch, wf):
    from tools import livesim_sheet as O
    L, life = _life(tmp_path, monkeypatch); w = life.world; code, _h, _d, _w = w.handle(L.START, JOB, "POST", f"https://api.github.com/repos/o/r/actions/workflows/{wf}/dispatches", {}, b'{"ref": "main", "inputs": {"a": "1"}}', {}); assert code == 204
    t, f, inputs, _j = w.dispatched.pop(); life.t = t; life.start_run(f, "workflow_dispatch", inputs); r = w.runs[-1]; assert r["concl"] == "skipped" and r["end"] and not life.jobs_run
    code, _h, d, _w = w.handle(L.START + 900, JOB, "GET", f"https://api.github.com/repos/o/r/actions/workflows/{wf}/runs", {}, b"", {}); assert [x["conclusion"] for x in json.loads(d)["workflow_runs"]] == ["skipped"]
    life.save(); assert f"NOT LIVED: {wf}" in O.sheet(life.dir)

def test_a_red_job_calls_the_repair_bot_as_on_github(tmp_path, monkeypatch):
    """repair.yml hears ten workflows; a red dashboard tap is not one of them, a red tick is."""
    L, life = _life(tmp_path, monkeypatch); life.t = L.START + 60
    for wf in ("pipeline.yml", "dash.yml"):
        r = {"id": 5, "wf": wf, "event": "schedule", "inputs": {}, "at": life.t, "start": life.t, "end": None, "concl": None, "open": 1}; life.finish_run(L.Job(r, "tick", ["tick"]), "failure")
    assert [(a[0], a[1]) for _t, _n, fn, a in life.heap if fn == life.start_run] == [("repair.yml", "workflow_run")]


# ------------------------------------------------------------------ row 5: the private repository, and an address nobody wrote
def test_an_unknown_host_is_answered_404_and_stands_on_the_sheet(tmp_path):
    from tools import livesim_sheet as O
    w = _world(tmp_path); ask = lambda u: w.handle(NOW, JOB, "GET", u, {}, b"", {})[0]
    assert ask("https://api.nobody-wrote.example/v1/x") == 404 and ask("https://support.google.com/youtube/answer/1") == 200
    assert w.unknown == {"GET api.nobody-wrote.example/v1/x": 1} and "UNKNOWN ADDRESS (answered 404): GET api.nobody-wrote.example/v1/x, 1 times" in O.sheet(_memory(tmp_path, w))

def _ran(w, wf, name, t, sec, slim=False, concl="success"):
    r = {"id": 5000000 + len(w.runs), "wf": wf, "title": {"pipeline.yml": "Pipeline", "special.yml": "Special reel"}[wf], "event": "schedule", "inputs": {}, "at": t, "start": t, "end": t + sec, "concl": concl, "open": 0}; w.runs.append(r)
    j = w.machine_on(r, name, t, slim); w.machine_off(j, t + sec, concl)

def test_private_code_pays_for_each_begun_minute_and_public_code_does_not(tmp_path):
    D = 86400; w = _world(tmp_path); w.private_from = NOW; get = lambda t: json.loads(w.handle(t, JOB, "GET", "https://api.github.com/repos/o/r", {}, b"", {})[2])
    assert (get(NOW - 1)["visibility"], get(NOW - 1)["private"]) == ("public", False) and (get(NOW)["visibility"], get(NOW)["private"]) == ("private", True)
    _ran(w, "special.yml", "special", NOW - D, 3000); assert w.machine == {"2026-12": {"min": 0, "usd": 0.0, "free": 50, "shut": 0}}
    _ran(w, "special.yml", "special", NOW + 60, 61); _ran(w, "pipeline.yml", "tick", NOW + 600, 20, True); m = w.machine["2026-12"]; assert m["min"] == 3 and m["usd"] == pytest.approx(2 * 0.006 + 0.002)
    bill = lambda t: json.loads(w.handle(t, JOB, "GET", "https://api.github.com/users/o/settings/billing/usage?year=2026&month=12", {}, b"", {})[2])["usageItems"]
    assert sum(x["netAmount"] for x in bill(NOW + D)) == 0 and not w.shut(NOW + D)
    _ran(w, "special.yml", "special", NOW + D, 2000 * 60); assert w.shut(NOW + 3 * D) and not w.shut(NOW + 4 * D)      # the USD 12 of the plan are used; the 1st of January brings new ones

def test_the_pipelines_own_count_of_machine_time_meets_the_worlds(tmp_path, monkeypatch):
    """Its count reads GitHub's job lists: the simulated ones had no machine's name, so it counted 0 in every life."""
    from whatifs import machine_time as MT
    w = _world(tmp_path); w.private_from = NOW - 86400; c = _Clock(monkeypatch, w); monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "_VIS", []); monkeypatch.setenv("GH_REPO", "o/r"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "stand-in")
    _ran(w, "special.yml", "special", NOW + 60, 3000); _ran(w, "pipeline.yml", "tick", NOW + 7200, 50, True); _ran(w, "pipeline.yml", "tick", NOW + 9000, 70, True, "failure"); c.t = NOW + 10800
    st = MT.count(core.parse_iso("2026-12-28T21:00:00Z")); assert sum(st["usd"].values()) == pytest.approx(w.machine["2026-12"]["usd"]) == pytest.approx(50 * 0.006 + 3 * 0.002) and st["usd"]["prod"] == pytest.approx(0.3)

def test_when_the_included_minutes_are_used_github_starts_nothing(tmp_path, monkeypatch):
    L, life = _life(tmp_path, monkeypatch); w = life.world; w.private_from = L.START; w.gh_budget = 0; _ran(w, "special.yml", "special", L.START, 2000 * 60); life.t = L.START + 2 * 86400
    life.start_run("pipeline.yml", "schedule", {}); r = w.runs[-1]; assert r["concl"] == "failure" and r["end"] and not life.procs and w.machine["2026-12"]["shut"] == life.t and any("machine money" in b["what"] for b in life.breaks.values())
    w.gh_budget = 5; life.start_run("pipeline.yml", "schedule", {}); assert w.runs[-1]["concl"] is None

def test_every_schedule_of_the_repository_is_in_the_calendar_of_a_life(tmp_path, monkeypatch):
    L, life = _life(tmp_path, monkeypatch, days=12); d = os.path.join(ROOT, ".github", "workflows")
    clocked = {f for f in os.listdir(d) if f.endswith(".yml") and "cron:" in open(os.path.join(d, f), encoding="utf-8").read()}; assert clocked == {x[1] for x in _calendar(L, life)}


# ------------------------------------------------------------------ his messages are compared by their words, not by the wrapping of a template
def _wa(first, words): return json.dumps({"name": "re_open_v1", "language": {"code": "en"}, "components": [{"type": "body", "parameters": [{"type": "text", "text": first}, {"type": "text", "text": words}]}, {"type": "button", "sub_type": "quick_reply", "index": "0", "parameters": [{"type": "payload", "payload": "OPEN|needs"}]}]})

def test_two_different_alarms_in_one_template_are_two_messages_and_a_daily_brief_is_no_repeat(tmp_path):
    from tools import livesim_checks as C, livesim_sheet as O
    w = _world(tmp_path); D = 86400; w.wa = [(NOW, "template", _wa("ALARM", "The key of the mail is dead.")), (NOW + D, "template", _wa("ALARM", "The judge is silent.")), (NOW + 2 * D, "text", "The judge is silent.")]
    w.wa += [(NOW + i * D, "template", _wa("Morning message", f"Morning message, day {i} - Scoreboard: {i} subscribers")) for i in range(3)]; w.mails = [(NOW + i * D, "[Reality Engine] No action needed: daily brief", "<p>all is well</p>") for i in range(3)]
    assert [x for _t, r, x in C.to_him(types.SimpleNamespace(world=w), NOW + D / 2, NOW + 1.5 * D) if "judge" in x] == ["ALARM: The judge is silent."] and C.plain("plain words") == "plain words"
    words = O.sheet(_memory(tmp_path, w)); q21 = words.split("## 21. ")[1].split("## 22. ")[0]; assert "FAULT" not in q21 and "6 daily or weekly messages" in q21, q21
    w.wa.append((NOW + 3 * D, "template", _wa("ALARM", "The judge is silent."))); assert "FAULT: 2 times within 7 days by whatsapp" in O.sheet(_memory(tmp_path, w))

def test_github_lists_the_runs_of_the_day_that_was_asked(tmp_path):
    """created=2026-12-28 is that day alone. The world gave every later run too: the pipeline's count met all of them on its first day, was behind for ever and never came to today (life of run 51515541984)."""
    w = _world(tmp_path); D = 86400; [_ran(w, "pipeline.yml", "tick", NOW + i * D, 60, True) for i in range(4)]
    ask = lambda c: [x["created_at"][:10] for x in json.loads(w.handle(NOW + 9 * D, JOB, "GET", "https://api.github.com/repos/o/r/actions/runs?created=" + c, {}, b"", {})[2])["workflow_runs"]]
    assert ask("2026-12-29") == ["2026-12-29"] and ask("%3E%3D2026-12-29") == ["2026-12-31", "2026-12-30", "2026-12-29"] and ask("%3E2026-12-29") == ["2026-12-31", "2026-12-30"] and ask("2026-12-28..2026-12-29") == ["2026-12-29", "2026-12-28"] and ask("%3C%3D2026-12-28T23:00:00Z") == ["2026-12-28"]

def test_a_film_held_in_the_lifes_last_hours_is_not_yet_lost(tmp_path):
    """He hears of a held film in the next day's message: a life that ends before it says nothing about silence."""
    from tools import livesim as L, livesim_sheet as O
    w = _world(tmp_path); end = NOW + 3 * 86400; at = lambda h: L.iso(end - h * 3600); row = lambda i, h: {"ts": at(h), "id": i, "kind": "short", "status": "FILE_HELD (film_verdict)", "made": at(h), "title": i, "slate": "story:" + i}
    q5 = O.sheet(_memory(tmp_path, w, Specials=[row("SH1", 60), row("SH2", 10)])).split("## 5. ")[1].split("## 6. ")[0]; assert "FAULT: SH1 cost Rs 0 and was lost in silence" in q5 and "FAULT: SH2" not in q5 and "SH2: the life ends 10 h later, too soon to say" in q5, q5

def test_a_month_that_was_not_lived_from_its_first_day_owes_no_films(tmp_path):
    """A life of 27 Feb to 2 Mar said "February ended with 95 percent of its money and 13 films owed": the plan is a whole month's."""
    from tools import livesim_sheet as O
    w = _world(tmp_path); M = {"2026-12": {"cap": 15203, "spent": 600, "planned": 14, "public": 1}, "2027-01": {"cap": 13250, "spent": 600, "planned": 27, "public": 1}}
    d = _memory(tmp_path, w)
    with open(os.path.join(d, "world.pkl"), "rb") as f: k = pickle.load(f)
    k.update(seen={"months": M}, resume=core.parse_iso("2026-12-26T05:30:00Z").timestamp(), end=core.parse_iso("2027-02-02T00:00:00Z").timestamp())
    with open(os.path.join(d, "world.pkl"), "wb") as f: pickle.dump(k, f)
    q = O.sheet(d).split("## 16. ")[1].split("## 17. ")[0]; assert "FAULT: 2026-12" not in q and "2026-12: Rs 14603 of Rs 15203 left; 1 public of 14 planned (the life began inside this month)" in q and "FAULT: 2027-01 ended with 95 percent of its money and 26 films owed" in q, q

def test_a_days_figures_are_asked_before_its_midnight(monkeypatch, capsys):
    """The observer began a second before midnight and read December's cap in January (13,250 for 15,203, run 51516935668): its own waiting must not carry it into the next day."""
    from tools import livesim as L, livesim_checks as C
    from whatifs import governor as G, makeup as MU, publicdoor as D, manage as M
    UTC = L.UTC; monkeypatch.setattr(L, "CLOCK", L.Clock(core.parse_iso("2026-12-31T23:59:59Z").timestamp())); now = lambda: L.REAL["datetime"].fromtimestamp(L.CLOCK.now(), UTC); monkeypatch.setattr(core, "now_utc", now)
    monkeypatch.setattr(G, "cap_inr", lambda: (L.CLOCK.go(20), now().strftime("%Y-%m"))[1]); monkeypatch.setattr(M, "paused", lambda: False)
    for o, k in ((G, "own_spend_inr"), (MU, "month_count"), (D, "_shorts_public"), (MU, "short_made"), (MU, "carried"), (D, "judge_ready"), (D, "may_start")): monkeypatch.setattr(o, k, lambda *a: [L.CLOCK.go(20), 1])
    C.probe(); out = json.loads(capsys.readouterr().out.split("PROBE ")[1]); assert out["mk"] == "2026-12" and out["cap"] == "2026-12" and now().day == 31

def test_every_source_the_simulated_research_names_has_a_page(tmp_path):
    """whatifs/fakes.py hands the pipeline its own made-up sources and the pipeline looks whether they are there: 404 would throw good research away (life s of run 51516935668)."""
    import re
    from tools import livesim_world as W
    from whatifs import drift, fakes
    with open(fakes.__file__, encoding="utf-8") as f: named = set(re.findall(r"https://([A-Za-z0-9.-]+)/", f.read()))
    w = _world(tmp_path); assert {"arxiv.org", "www.creator-retention-notes.com"} <= named <= set(drift.NOT_A_DEPENDENCY) | W.PAGES
    for h in named: assert w.handle(NOW, JOB, "HEAD", f"https://{h}/a", {}, b"", {})[0] == 200, h
    assert not w.unknown


def test_a_red_look_ahead_says_which_check_fails():
    from tools import livesim as L
    log = "LOOK AHEAD from 2027-01-03 to 2027-02-28 19:00\n....F\nE   assert 1 == 2\nFAILED tests/test_docs_current.py::test_a - assert 1 == 2\nERROR tests/test_x.py - ImportError\n2 failed, 90 passed in 3s\n"
    assert L.ahead_says(log + "rehearsal ok\n") == "tests/test_docs_current.py::test_a; tests/test_x.py; the free rehearsal ended with: rehearsal ok" and L.ahead_says("libfaketime is not on this machine: nothing was looked at\n") == "libfaketime is not on this machine: nothing was looked at"

def test_a_checks_answer_is_the_last_line_it_printed_not_what_it_says_beside_it(tmp_path):
    """25 Dec 2026: the memory line on the error channel stood last in the log, so the hourly job that writes stories never began in a life; its workflow reads the printed answer alone."""
    from tools import livesim as LS
    log = str(tmp_path / "7.log"); fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND); out, err = LS.streams(fd, log, ["preprod", "--check"]); print("no\nyes", file=out); print("highest memory of this preprod job: 9 MB", file=err)
    job = type("J", (), {"log": log}); assert LS.Life.last_line(None, job) == "yes" and "highest memory" in open(log, encoding="utf-8").read() and "yes" in open(log, encoding="utf-8").read()
    plain = str(tmp_path / "8.log"); out, _err = LS.streams(os.open(plain, os.O_WRONLY | os.O_CREAT), plain, ["observer"]); print("PROBE {}", file=out); assert LS.Life.last_line(None, type("J", (), {"log": plain})) == "PROBE {}" and not os.path.exists(plain + ".answer")      # the observer's own answer stands in its log
    seed = str(tmp_path / "9.log"); out, _err = LS.streams(os.open(seed, os.O_WRONLY | os.O_CREAT), seed, lambda: None); print("seeded", file=out); assert LS.Life.last_line(None, type("J", (), {"log": seed})) == "seeded"      # the job that fills the Sheet is a function, no list of words: it ended red and the whole life had no Sheet
