"""FIVE FAULTS A PRACTICE LIFE OF 15 DAYS FOUND (28 Dec 2026), each seen red first: a half-price order
settling lower was told as a hand-lowered cost, the scene chooser asked a role no call can name, a scene
under the door's length was drawn and held, a private upload counted as posted, and the practice world
named every film a Short and gave the joined film's writer no answer. Offline, WI_FAKE=1."""
import ast, calendar, datetime as dt, glob, json, os, types
import pytest
from whatifs import core
from whatifs.core import S

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 28, 12, 0, tzinfo=UTC)
H = dt.timedelta(hours=1)


class KV:
    def __init__(self): self.d = {}
    def get(self, k): return self.d.get(k)
    def put(self, k, v): self.d[k] = v; return 200


# ------------------------------------------------------------------ 1. false cost cards
def test_a_half_price_order_settling_lower_is_no_card_but_a_hand_lowered_cost_is(setting, monkeypatch):
    from whatifs import dash as DS, models as M, unwatched as UNW
    kv = KV(); monkeypatch.setattr(DS, "_kv", lambda: kv)
    rate = S("USD_INR", float)
    row = {"key": "later|life6test", "batch_id": "b-life6", "episode_id": "EP6", "role": "story_writer",
           "family": "opus", "model": "m6", "state": "open", "usd": round(100.0 / rate, 5)}
    M._later_book(row); core.flush_costs()
    UNW.keep_spend("produce")
    toks = {"in": 1000, "read": 0, "w5": 0, "w1h": 0, "out": 200}
    M._later_settle(row, round(40.0 / rate, 6), toks)      # the pipeline itself settles the row lower
    on_sheet = next(r for r in core.store().rows("Cost_Log") if r.get("cid") == M._later_cid(row))
    assert float(on_sheet["inr"]) == pytest.approx(40.0) and on_sheet.get("basis") == "measured_batch"
    UNW.check_spend("produce")
    assert not [r for r in core.store().rows("Owner_Actions") if "made smaller" in str(r.get("message") or r.get("text") or "")]
    assert not str(S("SPEND_LOWERED") or "")
    core.store().update("Cost_Log", "cid", M._later_cid(row), {"inr": 10.0})   # now a PERSON makes it smaller
    UNW.check_spend("produce")
    assert str(S("SPEND_LOWERED") or "").endswith("|30.00"), S("SPEND_LOWERED")
    assert [r for r in core.store().rows("Owner_Actions") if "made smaller" in str(r)]


def test_a_half_price_look_settled_by_cost_restate_is_no_false_card(setting, monkeypatch):
    from whatifs import dash as DS, unwatched as UNW
    kv = KV(); monkeypatch.setattr(DS, "_kv", lambda: kv)
    rate = S("USD_INR", float)
    core.cost("gemini_flash", "google", 0, 80.0 / rate, "EP6", basis="timeout_unread", cid="flexlife6")
    core.flush_costs(); UNW.keep_spend("produce")
    assert core.cost_restate("flexlife6", 30.0 / rate, basis="measured_flex", units=50)
    UNW.check_spend("produce")
    assert not str(S("SPEND_LOWERED") or "")
    assert not [r for r in core.store().rows("Owner_Actions") if "made smaller" in str(r)]


# ------------------------------------------------------------------ 2. the scene chooser's role
def _model_call_roles():
    """{role: [where]} of every role literal or named constant handed to a models.ask / ask_batch call."""
    out = {}
    for path in glob.glob(os.path.join(os.path.dirname(core.__file__), "..", "whatifs", "**", "*.py"), recursive=True):
        try: tree = ast.parse(open(path, encoding="utf-8").read())
        except Exception: continue
        aliases, consts = set(), {}
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                for a in n.names:
                    if a.name == "models": aliases.add(a.asname or "models")
                    elif (n.module or "").endswith("models") and a.name in ("ask", "ask_batch"): aliases.add(a.asname or a.name)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    if a.name.endswith("models"): aliases.add(a.asname or "models")
            elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
                for t in n.targets:
                    if isinstance(t, ast.Name): consts[t.id] = n.value.value
            elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Tuple):
                for t in n.targets:
                    if isinstance(t, ast.Tuple):
                        for elt, val in zip(t.elts, n.value.elts):
                            if isinstance(elt, ast.Name) and isinstance(val, ast.Constant) and isinstance(val.value, str): consts[elt.id] = val.value
            elif isinstance(n, ast.Call) and n.args and (
                    (isinstance(n.func, ast.Attribute) and n.func.attr in ("ask", "ask_batch") and isinstance(n.func.value, ast.Name) and n.func.value.id in aliases)
                    or (isinstance(n.func, ast.Name) and n.func.id in aliases)):
                a0 = n.args[0]; role = a0.value if isinstance(a0, ast.Constant) and isinstance(a0.value, str) else consts.get(a0.id) if isinstance(a0, ast.Name) else None
                if role: out.setdefault(role, []).append(f"{os.path.basename(path)}:{n.lineno}")
    return out


def test_every_role_named_for_a_model_call_exists_in_the_role_table():
    from whatifs import models as M
    roles = _model_call_roles()
    assert roles, "the scan found no model calls at all"
    bad = {r: w for r, w in roles.items() if M.route(r)[0] not in M.CHAINS}
    assert not bad, bad


def test_the_scene_chooser_asks_the_cheap_reading_role():
    from whatifs import models as M, scenecut as SC
    assert M.route(SC.LOOK_ROLE)[0] == "flash" and M.CHAINS["flash"][0] == ("g", "gem_flash")


# ------------------------------------------------------------------ 3. a scene too short to post
def _film(answer_at=None):
    """Eight short lines on one voice clock; line 5 ends the run at about 23 s, line 6 at about 27 s."""
    specs = [
        ("What if the brick fell from his pocket?", {"strike": True, "face": "calm", "tone": "calm", "action": "jump"}),
        ("At breakfast nothing seemed wrong at all.", {"face": "calm", "tone": "calm", "action": "talk"}),
        ("A second brick smashed the chair beside him.", {"danger": True, "face": "scared", "tone": "sharp", "action": "talk"}),
        ("His boss was walking up the stairs.", {"hurt": True, "face": "scared", "tone": "panic", "action": "talk"}),
        ("Quick hide them behind the old coat rack.", {"strike": True, "face": "calm", "tone": "calm", "action": "talk"}),
        ("The wall tumbled onto his shoes and everyone laughed.", {"joke": 1, "face": "laugh", "tone": "calm", "action": "talk"}),
        ("He told the truth and every brick turned to feathers.", {"decides": True, "pay": "truth", "face": "calm", "tone": "calm", "action": "talk", "place": "hall"}),
        ("Only honesty lifts the weight from you.", {"answer": True, "face": "calm", "tone": "warm", "action": "talk"}),
    ]
    if answer_at is not None: specs = specs[:answer_at] + [specs[-1]]
    lines, words, ls, us, rows = [], [], [], [], []
    for i, (say, meta) in enumerate(specs):
        l = {"say": say, "who": "hero" if i % 2 else "nina", "place": meta.get("place", "kitchen"), **{k: v for k, v in meta.items() if k != "place"}}; lines.append(l)
        a = i * 3.8; ws = say.split(); d = 3.5 / len(ws); first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(ws)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
        ls.append({"first": first, "last": len(words) - 1, "who": l["who"]})
        us.append({"line": i, "who": l["who"], "start": got[0]["s"], "end": got[-1]["e"], "words": got})
        rows.append({"line": i, "word": 0, "kind": "scene", "place": meta.get("place", "kitchen"), "set": meta.get("place", "kitchen"), "light": "day",
                     "camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
                     "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": meta.get("action", "jump"), "target": None, "faces": "you", "face": meta.get("face", "calm"), "holds": None},
                             {"person": "nina", "spot": "left", "to_spot": None, "action": "listen", "target": None, "faces": "hero", "face": meta.get("face", "calm"), "holds": None}],
                     "things": [], "insert": None, "beats": [], "wants": "stay safe", "sound": ""})
    script = {"lines": lines, "rows": rows, "paper": {"moments": []}, "plan": {}, "drawer": "stage"}
    return script, {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}


def test_a_run_under_the_doors_line_takes_the_next_whole_line():
    from whatifs import scenecut as SC
    script, voice = _film()
    picks = SC.pick_scenes(script, voice, n=3, learned=[])
    assert picks, "no scene was chosen at all"
    for c in picks: assert c["seconds"] >= SC.SHORT_S[0], c
    assert picks[0]["j"] >= 6, picks[0]      # the 23 s run to line 5 was not chosen; the next whole line was taken


def test_no_run_long_enough_means_none_chosen_and_one_log_line():
    from whatifs import scenecut as SC
    script, voice = _film(answer_at=6)
    before = len(core.store().rows("Run_Log"))
    assert SC.pick_scenes(script, voice, n=3, learned=[]) == []
    core.flush_log()
    said = [r for r in core.store().rows("Run_Log")[before:] if "long enough whole" in str(r.get("message") or "")]
    assert len(said) == 1, [r.get("message") for r in core.store().rows("Run_Log")[before:]]


def test_a_held_scene_is_no_success_of_the_day(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, handback as HB, ladder as LAD, publicdoor as DOOR, scenecut as SC, setfilm as SF, shorts2 as SH, storyrun as STR, voiceheard as VH
    script, voice = _film()
    cand = SC.pick_scenes(script, voice, n=1, learned=[])[0]
    p = dict(cand, ep="SHheld6", tries=0, hook="")
    st = {"made": [], "now": p, "plan": []}
    wd = str(tmp_path / "wd"); src = str(tmp_path / "src"); os.makedirs(wd); os.makedirs(src)
    open(os.path.join(wd, "silent.mp4"), "wb").write(b"x")
    monkeypatch.setattr(SF, "_back", lambda *a, **k: {})
    monkeypatch.setattr(SC, "cut_sound", lambda s, parts, out, **k: out)
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: None)
    monkeypatch.setattr(VH, "check_file", lambda *a, **k: {"fail": False, "line": "ok", "bad_lines": []})
    monkeypatch.setattr(SC, "join", lambda silent, mix, cap, out, total, hook_png=None, **more: (open(out, "wb").write(b"x"), out)[1])
    monkeypatch.setattr(SC, "cover", lambda shot, text, out, **k: out); monkeypatch.setattr(SC, "cover_frame", lambda silent, total, wd, at, shot: (at, ""))
    monkeypatch.setattr(SC.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="" if k.get("text") else b"", stderr="" if k.get("text") else b""))      # the first second is heard as bytes
    monkeypatch.setattr(SC, "_shape", lambda path: "1080,1920")
    monkeypatch.setattr(CF, "missed", lambda *a, **k: [])
    monkeypatch.setattr(DOOR, "record_stills", lambda *a, **k: None)
    monkeypatch.setattr(STR, "gate", lambda ep, kind, checks=None: {"ok": kind != "short_file"})
    monkeypatch.setattr(STR, "seen", lambda *a, **k: ("", "found"))
    monkeypatch.setattr(SH, "_keep_master", lambda *a, **k: {"file": "drive:m.mp4", "cover": "drive:c.jpg"})
    monkeypatch.setattr(SH, "_put", lambda *a, **k: None)
    monkeypatch.setattr(SH, "_file_hold", lambda rec, gf, publish: {"status": "HELD"})
    monkeypatch.setattr(LAD, "enter", lambda *a, **k: True)
    monkeypatch.setattr(HB, "by_hand", lambda row: False)
    monkeypatch.setattr(SF, "clean", lambda *a, **k: None)
    out = SC._finish("LID6", st, p, {"id": "LID6", "title": "Long brick title", "yt_id": "ylong"}, script, voice, wd, src, os.path.join(wd, "silent.mp4"), NOW)
    assert out["ok"] is False, out
    assert st["made"] and st["made"][-1].get("failed"), st["made"]


# ------------------------------------------------------------------ 4. a private upload is not posted
T0 = NOW - 3 * H; T1 = NOW - H; T2 = NOW - dt.timedelta(minutes=20)


def _gated_short(state, public_at=""):
    core.store().append("Specials", [{"id": "SG6", "kind": "short", "ts": core.iso(T0), "made": core.iso(T0),
                                     "title": "Gated six", "format": "story", "status": "POSTED", "yt_id": "ygo6", "sec": 40}])
    core.store().append("Ladder", [{"id": "SG6", "topic": "SG6", "premise": "p", "title": "Gated six", "format": "story",
                                    "yt_id": "ygo6", "posted": core.iso(T1), "state": "POSTED"}])
    core.store().append("HD_Wait", [{"vid": "ygo6", "kind": "short", "uploaded": core.iso(T1), "cap_min": "60", "ai": "TRUE",
                                     "state": state, "public_at": public_at, "hd": "yes", "minutes": "", "note": ""}])


def test_measure_learning_and_spacing_read_the_public_hour_not_the_upload():
    from whatifs import brain as BR, lifetime as LIFE, release as REL
    _gated_short("PUBLIC", core.iso(T2))
    by_yt = {r[1]: r for r in BR._short_ids()}
    assert by_yt["ygo6"][2] == core.iso(T2), by_yt.get("ygo6")          # learning, and measure through it
    assert {r[1]: r[2] for r in LIFE._public()}["ygo6"] == core.iso(T2)
    outs = dict(REL.outs("", [{"id": "SG6", "platform": "youtube", "native_id": "ygo6"}], long=False))
    assert outs.get("SG6") == T2, outs                        # spacing between films


def test_a_film_still_private_is_not_counted_public_anywhere():
    from whatifs import brain as BR, ladder as LAD, release as REL
    _gated_short("WAITING")
    assert "ygo6" not in {r[1] for r in BR._short_ids()}
    core.store().update("Ladder", "id", "SG6", {"state": "MADE", "posted": ""})
    LAD.read(NOW)
    row = LAD.row("SG6"); assert row["state"] == "MADE" and not row.get("posted"), row


def test_the_gate_opening_a_film_starts_the_ladder_clock_then(setting, monkeypatch):
    from whatifs import hdgate as HG, ladder as LAD, publish as PUB, publicdoor as DOOR, release as REL
    core.store().append("Specials", [{"id": "SGO6", "kind": "short", "ts": core.iso(T0), "title": "Opening six", "status": "MADE"}])
    core.store().append("Ladder", [{"id": "SGO6", "topic": "SGO6", "premise": "p", "title": "Opening six",
                                    "yt_id": "", "posted": "", "state": "MADE"}])
    core.store().append("HD_Wait", [{"vid": "ygo66", "kind": "short", "uploaded": core.iso(T1), "cap_min": "60", "ai": "TRUE",
                                     "state": "WAITING", "public_at": "", "hd": "", "minutes": "", "note": ""}])
    got = {"privacy": "private", "processed": True, "hd": True, "kids": False, "ai": True, "title": "Opening six"}
    reads = [got, dict(got, privacy="public")]
    monkeypatch.setattr(PUB, "yt_read", lambda vid: reads.pop(0) if reads else dict(got, privacy="public"))
    monkeypatch.setattr(PUB, "yt_set_privacy", lambda vid, p: True)
    monkeypatch.setattr(DOOR, "film_of", lambda vid: ("SGO6", "short"))
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    monkeypatch.setattr(DOOR, "hand_in", lambda fid: "")
    monkeypatch.setattr(REL, "drawn_id", lambda fid: "")
    ok, note = HG.go_public("ygo66", NOW)
    assert ok, note
    row = LAD.row("SGO6")
    assert row["state"] == "POSTED" and row["posted"] == core.iso(NOW), row


# ------------------------------------------------------------------ 5. the practice world
def test_practice_analytics_names_a_long_film_a_video():
    from tools import livesim_world as LW
    w = LW.World.__new__(LW.World)
    t0 = calendar.timegm(dt.datetime(2026, 12, 1, tzinfo=UTC).timetuple())
    w.videos = {"LONG6": {"sec": 3600, "public_at": t0, "at": t0}, "SH6": {"sec": 45, "public_at": t0, "at": t0}}
    w.faults = {}
    w.publish_due = lambda t: None
    w.hot_film = lambda x, t: False
    w.views_at = lambda v, t: int((t - v["public_at"]) // 3600)
    q = {"metrics": "estimatedMinutesWatched", "dimensions": "creatorContentType",
         "startDate": "2026-12-01", "endDate": "2026-12-05"}
    t = t0 + 10 * 86400
    body = json.loads(w.analytics(t, "learn", "GET", "/reports", q, {}, b"", {})[2])
    kinds = {r[0]: r[1] for r in body.get("rows") or []}
    assert kinds.get("VIDEOS", 0) > 0 and kinds.get("SHORTS", 0) > 0, kinds     # a long film's watch minutes count as a video's, not a Short's
    q2 = dict(q, filters="creatorContentType==VIDEOS")
    body2 = json.loads(w.analytics(t, "learn", "GET", "/reports", q2, {}, b"", {})[2])
    assert body2.get("rows") and all(r[0] == "VIDEOS" for r in body2["rows"]), body2


def test_the_practice_writer_answers_the_joined_film_with_every_bridge():
    from tools import livesim_long as LL
    from whatifs import hourfilm as HF
    prompt = "\n".join(f"STORY {n}: 'Film {n}'. Its first line: \"x\" Its last lines: \"y\" Its carrier: note." for n in range(1, 9))
    system = "bridges: [[lines], ... 7 of them], end words, choice [a, b], names"
    said = LL.answer("comic_hour", prompt, system)
    assert said, "the practice writer gave the joined film no answer"
    w = json.loads(said)
    assert HF.word_faults(w, 8) == [], HF.word_faults(w, 8)


# ------------------------------------------------------------------ also: the third joined asking
def test_the_third_joined_asking_names_exactly_what_is_missing(setting, monkeypatch):
    from whatifs import comicwrite as CW, hourfilm as HF, setfilm as SF
    films = [{"rec": {"lines": [{"say": "the man waits"}], "paper": {}}, "times": [(0.0, 1.0)], "cut": 2.0,
              "row": {"title": f"Film {n}"}, "thing": "kettle"} for n in range(4)]
    good = {"bridges": [["He keeps that one thought and takes it along to bed.", "Then a new thing waits for him."] for _ in range(3)],
            "end": ["Now you saw the kettle keep its promise to the man.", "Which would you keep, the kettle or the spoon?"],
            "choice": [1, 2], "names": ["The Kettle", "The Spoon"]}
    short = dict(good, bridges=good["bridges"][:1])
    assert any("bridge 2" in f for f in HF.word_faults(short, 4)), HF.word_faults(short, 4)
    asked = []
    answers = [json.dumps(short), json.dumps(short), json.dumps(good)]
    monkeypatch.setattr(CW, "_door", lambda role, prompt, **k: asked.append(prompt) or answers.pop(0))
    monkeypatch.setattr(HF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(SF, "_clock", lambda *a, **k: None)
    p = {"id": "HRlife6", "best": [0, 3], "tries": 0}
    w = HF._write(p, films)
    assert HF.word_faults(w, 4) == [] and len(asked) == 3
    assert "bridge 2" in asked[2] and "bridge 3" in asked[2], asked[2][-400:]
