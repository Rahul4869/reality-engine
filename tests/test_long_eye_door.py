"""THE LONG FILM'S DOOR (LONG_RULING 2.2 to 2.4): no machine can yet tell a good long film from a weak one, so a film in the flat 2D look goes public only on
the code half (proven here on planted copies) AND the owner's own Approve; his Don't publish is kept with his reason; his silence holds it and nothing new is
paid. With the look off every answer is the one of before. Fake mode, no key, no network."""
import datetime as dt, json, os, subprocess
import pytest
from whatifs import core, contract as CON, episode as EP, flat2d as FL, formats as FMT, ladder as LAD, longdoor as LD, manage as MG, notify as NT, preprod as PP, publicdoor as DOOR, publish as PUB, qc as QC, topicgate as TPG, touches as TO
from whatifs.org import memos as M, verdicts as VER
from tests.paid_calls import watch
from tests.test_flat2d_road import SUN, _film, _job, _ctx

EPS, DIG, VID = "EP2099011510", "d" * 64, "aBcDeFgHiJk"
LONG = "judgevoid|long"
def rows(tab): return core.store().rows(tab)
def cards(kind=None): return [r for r in rows("Owner_Actions") if kind is None or r.get("kind") == kind]
def row(ep=EPS): return next(r for r in rows("Episodes") if r["episode_id"] == ep)
def on(setting): setting("LONG_LOOK", "flat2d")

@pytest.fixture(autouse=True)
def _open(monkeypatch): monkeypatch.setattr("whatifs.launch.uploads_open", lambda: True); monkeypatch.setattr(MG, "paused", lambda: False)      # the channel's two locks are open (their own tests: test_v12_u1fix_239)

def film(ep=EPS, status="UPLOADED", look="flat2d", half=True, days=3):
    """A finished, uploaded, private long film; `half` = the code half's pass for this very cut is on record."""
    slot = (core.now_utc() + dt.timedelta(days=days)).strftime("%Y-%m-%dT15:00:00Z")
    core.store().append("Episodes", [{"episode_id": ep, "status": status, "yt_id": VID, "title": "The Sun goes out at noon", "slot_et": slot, "draw_json": json.dumps({"look": look} if look else {}),
                                      "uploaded_at": core.iso(), "updated": core.iso()}])
    DOOR.record_sent(ep, DIG, VID)
    if half: LD.record_half(ep, DIG)
    return slot

def asked(monkeypatch, ep=EPS, **k):
    slot = film(ep, **k); monkeypatch.setattr(PUB, "yt_set_privacy", lambda *a, **kk: True)
    CON.await_approval(ep, VID, slot, "", kind=LD.CARD); return slot, next(r for r in cards(LD.CARD) if r["episode_id"] == ep)

def tap(card, label):
    say = dict(json.loads(card["buttons"]))[label]; return NT.answer(card["id"], say, "dash")


# ------------------------------------------------------------------ the code half: planted copies, 4 of 4 caught and the clean one not
CHS, TOTAL = [["0:00", "Lights out"], ["0:09", "The long night"], ["0:18", "What the dark costs"]], 24.0

def _drawn(setting, monkeypatch, out, one_place=False):
    """A real drawn film of 24 s through the road's own steps."""
    from whatifs import flatfilm as FF
    on(setting); FMT.use("F1"); setting("FPS", "24"); shots, units = _film(SUN[:8], (3, 6), 3.0)
    for s in shots if one_place else []:
        for sc in s.get("scenes") or []: sc["place"] = "street"
    job = _job(out, shots, units, FF.assets(shots, units, str(out), "EP1")); job.render_all(); return job, shots, units

def _judged(m, job, shots, units, **k):
    """The live calls: the file's own problems, the two rows of the final gate, the code half."""
    g = CON.run("final", _ctx(job, shots, units, **dict({"master": m, "chapters": CHS}, **k)), "EP1", write=False, only=(CON.p_flat, CON.p_chapters))
    return LD.code_half(QC.file_problems(m, TOTAL), g["rows"])

def test_the_code_half_catches_every_planted_copy_and_passes_the_clean_film(setting, monkeypatch, tmp_path):
    job, shots, units = _drawn(setting, monkeypatch, tmp_path); m = job.master; still = str(tmp_path / "still.png")
    def ff(*args): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)
    def plant(name, *args): p = str(tmp_path / f"{name}.mp4"); ff("-i", m, *args, "-preset", "ultrafast", p); return p
    ff("-ss", "10", "-i", m, "-frames:v", "1", still)
    copies = {"black": plant("black", "-vf", "drawbox=color=black:t=fill:enable='between(t,10,13)'"), "frozen": plant("frozen", "-i", still, "-filter_complex", "[0:v][1:v]overlay=enable='between(t,10,13)'"),
              "silence": plant("silence", "-af", "volume=0:enable='between(t,10,15.5)'", "-c:v", "copy"), "loudness": plant("loudness", "-af", "volume=-14dB", "-c:v", "copy")}
    ok, faults = _judged(m, job, shots, units); assert ok and faults == [], faults
    for what, p in copies.items():
        ok, faults = _judged(p, job, shots, units); print("PLANTED", what, "->", faults)
        assert not ok and (what in [c for c, _w in faults] or what == "frozen" and any("stands still" in w for _c, w in faults)), (what, faults)
    ok, faults = _judged(m, job, shots, units, chapters=[*CHS[:2], ["0:18", "What happens to the ice?"]]); assert not ok and "a question" in faults[0][1], faults
    assert LD.version() == LD.PROVEN, f"the code half changed: the copies above were caught by {LD.version()} - write it in longdoor.PROVEN"

def test_the_code_half_catches_a_film_that_stays_in_one_place(setting, monkeypatch, tmp_path):
    job, shots, units = _drawn(setting, monkeypatch, tmp_path, one_place=True); ok, faults = _judged(job.master, job, shots, units)
    assert not ok and any("in one place" in w for _c, w in faults) and any("places in the first" in w for _c, w in faults), faults

def test_the_code_half_catches_a_slow_film(setting, monkeypatch, tmp_path):
    setting("FLAT_PIECE_SEC_FIRST", "6"); setting("FLAT_PIECE_SEC", "6"); job, shots, units = _drawn(setting, monkeypatch, tmp_path); ok, faults = _judged(job.master, job, shots, units)
    assert not ok and any("the picture changes every" in w for _c, w in faults), faults

def test_a_check_that_did_not_run_is_never_a_pass():
    good = [{"feature": "flat_film", "status": CON.PASS, "evidence": ""}, {"feature": "chapters", "status": CON.PASS, "evidence": ""}]
    assert LD.code_half([], good) == (True, [])
    for bad in ([], good[:1], good[1:], [dict(good[0], status=CON.NA), good[1]]): assert LD.code_half([], bad)[0] is False, bad
    assert LD.code_half([{"code": "vision_mismatch", "detail": "x"}], good)[0] is True          # a model's look is no part of the code half
    assert LD.code_half(None, good)[0] is False                                                  # no record of the file's own checks

def test_a_chapter_that_asks_is_named_plainly_before_any_money():
    chs = [("0:00", "Lights out"), ("1:10", "What happens to the ice?"), ("2:20", "Why does the wind stop"), ("3:40", "What the dark costs")]
    assert FL.plain_chapters(chs) == [("0:00", "Lights out"), ("1:10", "Part 2"), ("2:20", "Part 3"), ("3:40", "What the dark costs")]


# ------------------------------------------------------------------ may a long film start?
def test_with_the_look_on_a_long_film_starts_without_the_shorts_judge_and_he_is_told_once(setting):
    from tests.test_m_judge_ready import _void_lines
    assert DOOR.may_start("long")[0] is False; n = len(_void_lines()); on(setting)
    for _ in range(3): assert DOOR.may_start("long") == (True, "his own Approve is the door of a long film")
    told = [r for r in rows("Owner_Actions") if r.get("dedupe_key") == LD.TOLD_KEY]; assert len(told) == 1 and len(_void_lines()) == n
    for w in ("first 3 long videos wait for your Approve", "KOHG4Ik5Hdk", "never posts it", "no next long video is paid while one waits", "no machine can yet tell a good long film from a weak one"): assert w in told[0]["text"], w
    core.store().update("Owner_Actions", "id", told[0]["id"], {"status": "EXPIRED"}); DOOR.may_start("long")
    assert len([r for r in rows("Owner_Actions") if r.get("dedupe_key") == LD.TOLD_KEY]) == 1      # never a second time

def test_the_other_kinds_ask_the_film_judge_as_before(setting):
    before = {k: DOOR.may_start(k) for k in ("short", "compilation", "casefiles")}; on(setting)
    assert {k: DOOR.may_start(k) for k in before} == before and not any(v[0] for v in before.values())

def test_an_unproven_code_half_starts_nothing(setting, monkeypatch):
    on(setting); monkeypatch.setattr(LD, "PROVEN", "0" * 12); ok, why = DOOR.may_start("long"); assert ok is False and "code half" in why, why

def test_the_topic_gate_is_still_asked(setting, monkeypatch):
    on(setting); monkeypatch.setattr(TPG, "proven", lambda: True); monkeypatch.setattr(TPG, "ready", lambda: (False, "the topic judge is out"))
    assert DOOR.may_start("long") == (False, "the topic judge is out")

def test_no_next_long_film_is_paid_while_one_waits(setting, monkeypatch):
    on(setting); asked(monkeypatch); ok, why = DOOR.may_start("long"); assert ok is False and "The Sun goes out at noon" in why and "your Approve" in why, why
    ran = []; monkeypatch.setattr(PP, "due", lambda now=None: core.now_utc() + dt.timedelta(hours=40)); monkeypatch.setattr("whatifs.preview.run", lambda mode="preview": ran.append(mode) or {"ok": True})
    assert PP.run(check_only=True) == "no" and PP.run(force=True)["due"] is False and ran == []          # the early writing neither
    r = EP.produce((core.now_utc() + dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")); assert r["ok"] is False and r["skipped"] == "judge_void", r
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, "")); assert MG._produce_slot(rows("Episodes")) is None and len(rows("Episodes")) == 1 and rows("Cost_Log") == []

def test_an_old_film_of_the_old_look_never_blocks_the_door(setting):
    on(setting); film(look="", status="AWAITING_APPROVAL", half=False); assert DOOR.may_start("long")[0] is True


# ------------------------------------------------------------------ the card
def test_the_card_is_plain_names_the_hit_and_never_leaves_by_itself(setting, monkeypatch):
    on(setting); slot, c = asked(monkeypatch); t = c["text"]
    assert [l for l, _v in json.loads(c["buttons"])] == ["Approve", "Don't publish"] and c["expires_at"] == "" and row()["status"] == "AWAITING_APPROVAL" and c["urgent"] == "TRUE"
    for w in ("The Sun goes out at noon", "https://www.youtube.com/watch?v=KOHG4Ik5Hdk", "with the sound on", "https://studio.youtube.com/video/" + VID, "If you do nothing it stays private", "no next long video"): assert w in t, (w, t)
    for w in ("EP20", "gate", "verdict", "flat2d", "LONG_LOOK", "digest"): assert w not in t, (w, t)
    assert len(t) < 1500 and c in NT.needs() and NT.name(LD.CARD) != "Long eye"

def test_his_approve_is_the_pass_and_gives_it_its_time(setting, monkeypatch):
    on(setting); slot, c = asked(monkeypatch); sent = []; monkeypatch.setattr(PUB, "yt_schedule", lambda vid, s: sent.append((vid, s)))
    assert DOOR.may_go_public(EPS, "R6", None, "long")[0] is False
    out = tap(c, "Approve"); assert "approved" in out and sent == [(VID, slot)] and row()["status"] == "SCHEDULED", out
    assert DOOR.verdict(EPS) == ("pass", DIG) and DOOR.may_go_public(EPS, "R4", None, "long")[0] is True and DOOR.may_start("long")[0] is True
    assert DOOR.sweep_private() == [] and row()["status"] == "SCHEDULED"

@pytest.mark.parametrize("why", ["no code half", "another cut"])
def test_his_approve_never_passes_a_cut_the_code_half_did_not_see(setting, monkeypatch, why):
    on(setting); slot, c = asked(monkeypatch, half=why != "no code half"); monkeypatch.setattr(PUB, "yt_schedule", lambda *a: pytest.fail("it went out"))
    if why == "another cut": DOOR.record_sent(EPS, "e" * 64, VID)
    out = tap(c, "Approve"); assert "stays private" in out and DOOR.verdict(EPS)[0] == "void" and row()["status"] == "AWAITING_APPROVAL"
    assert next(r for r in cards(LD.CARD))["status"] == "OPEN"                                      # nothing happened: the card still asks

def test_a_youtube_error_leaves_his_card_open(setting, monkeypatch):
    on(setting); slot, c = asked(monkeypatch)
    def boom(*a): raise RuntimeError("503")
    monkeypatch.setattr(PUB, "yt_schedule", boom); tap(c, "Approve")
    c = cards(LD.CARD)[-1]; assert c["status"] == "OPEN" and row()["status"] == "AWAITING_APPROVAL"
    monkeypatch.setattr(PUB, "yt_schedule", lambda *a: None); assert "approved" in tap(c, "Approve") and row()["status"] == "SCHEDULED"

def test_his_dont_is_kept_with_his_reason_and_the_next_film_may_start(setting, monkeypatch):
    on(setting); setting("OWNER_VERDICT_ON", "TRUE"); slot, c = asked(monkeypatch); monkeypatch.setattr(PUB, "yt_schedule", lambda *a: pytest.fail("it went out"))
    tap(c, "Don't publish"); assert row()["status"] == "HELD_BY_OWNER" and DOOR.verdict(EPS)[0] == "fail" and VER._row(EPS)["verdict"].lower() == "down"
    w = cards("short_why")[-1]; assert w["episode_id"] == EPS and "Short" not in w["text"] and [l for l, _v in json.loads(w["buttons"])] == [x[0] for x in TO.WHY], w
    tap(w, "Dull"); assert VER._row(EPS)["text"] == "Not published by him: it is dull"
    ev = json.loads(DOOR._rows(EPS, DOOR.VERDICT)[-1]["evidence"]); assert ev["by"] == "him" and ev["why"] == "it is dull" and ev["digest"] == DIG
    assert DOOR.may_start("long")[0] is True and "stays private" in CON.approve(EPS, his=True) and row()["status"] == "HELD_BY_OWNER"

def test_his_silence_holds_it_and_nothing_new_is_paid(setting, monkeypatch, fresh_store=None):
    on(setting); slot, c = asked(monkeypatch); paid = watch(monkeypatch); real = core.now_utc(); monkeypatch.setattr(PUB, "yt_schedule", lambda *a: pytest.fail("silence posted it"))
    for d in (1, 4, 20, 60):
        t = real + dt.timedelta(days=d); NT.expire_defaults(t); CON.review_sweep(); DOOR.sweep_private(t); DOOR.sweep(t)
        assert DOOR.may_start("long", t)[0] is False and row()["status"] == "AWAITING_APPROVAL" and cards(LD.CARD)[-1]["status"] == "OPEN" and cards(LD.CARD)[-1] in NT.needs(), d
    assert CON.approve_by_silence(EPS).startswith("held") and DOOR.verdict(EPS)[0] == "void" and row()["status"] == "AWAITING_APPROVAL"
    assert CON.approve(EPS).startswith("held") and not dict(paid) and rows("Cost_Log") == [] and M.stall(now=real + dt.timedelta(days=60)) == ""

def test_a_film_whose_look_is_switched_off_later_still_waits_for_him(setting, monkeypatch):
    on(setting); asked(monkeypatch); setting("LONG_LOOK", "old"); t = core.now_utc() + dt.timedelta(days=1); DOOR.sweep_private(t); DOOR.sweep(t)
    assert row()["status"] == "AWAITING_APPROVAL" and CON.approve(EPS).startswith("held") and CON.approve(EPS, his=True).startswith("approved")


# ------------------------------------------------------------------ R3: the first film needs no promoted Short
def test_the_first_flat_film_needs_no_promoted_short_the_second_does(setting):
    setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE"); assert LAD.gate(salvo=True)[0] is False; on(setting)
    assert LAD.gate()[0] is False                                                                    # a draft never records it
    ok, why, r = LAD.gate(salvo=True); assert ok and r["by"] == "first_flat_film" and LAD.gate(salvo=True)[2]["id"] == r["id"]
    film(); core.store().update("Ladder", "id", r["id"], {"state": "OVERRIDE_USED"}); assert LAD.gate(salvo=True)[0] is False


def test_only_his_own_tap_reaches_that_pass():
    """The door writes his pass itself, asked by longdoor.yes alone; that is asked by contract.approve alone, and only with his=True - said in longdoor.approved
    alone, which only his taps (and his kept one, salvo.pair) call. Any other road to approve() leaves a flat film private."""
    import ast
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); seen = {"his_pass": set(), "yes": set(), "approved": set(), "his=True": set()}
    for dp, _d, fs in os.walk(os.path.join(root, "whatifs")):
        for f in fs:
            if not f.endswith(".py"): continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"); tree = ast.parse(open(os.path.join(dp, f), encoding="utf-8").read())
            for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
                for n in [n for n in ast.walk(fn) if isinstance(n, ast.Call)]:
                    name = getattr(n.func, "attr", getattr(n.func, "id", "")); mine = rel == "whatifs/longdoor.py" or "'LD'" in ast.dump(n.func)
                    if name == "his_pass" or (name in ("yes", "approved") and mine): seen[name].add(f"{rel}:{fn.name}")
                    if name == "approve" and any(k.arg == "his" for k in n.keywords): seen["his=True"].add(f"{rel}:{fn.name}")
    assert seen == {"his_pass": {"whatifs/longdoor.py:yes"}, "yes": {"whatifs/contract.py:approve"}, "his=True": {"whatifs/longdoor.py:approved"},
                    "approved": {"whatifs/longdoor.py:tapped", "whatifs/contract.py:_answer", "whatifs/org/salvo.py:pair"}}, seen


def test_the_door_itself_refuses_that_pass_for_anything_else(setting):
    """A Short, a film of the old look, an unknown one: his_pass writes nothing."""
    setting("LONG_LOOK", "flat2d"); core.store().append("Episodes", [{"episode_id": "EPOLD", "status": "AWAITING_APPROVAL", "yt_id": "v", "draw_json": "{}"}])
    for x in ("EPOLD", "SHX", "NOBODY"): assert DOOR.his_pass(x)[0] is False and DOOR.verdict(x) == ("void", "")


def test_the_repair_robot_never_changes_this_door_by_itself():
    from tools.repair import PROTECTED
    assert "whatifs/longdoor.py" in PROTECTED


def test_the_proof_moves_with_every_bar_and_every_measuring_function(setting, monkeypatch, tmp_path):
    """Each named bar and function counts, a missing one starts nothing, and reading them loads no module (the hourly job asks the door and has no ffmpeg)."""
    import ast, re, shutil, sys
    here = os.path.dirname(os.path.abspath(LD.__file__)); d = tmp_path / "whatifs"; d.mkdir(); mods = [m for m, _n in LD.CODE]
    for m in mods: shutil.copy(os.path.join(here, m + ".py"), d / f"{m}.py")
    monkeypatch.setattr(LD, "__file__", str(d / "longdoor.py")); fresh = lambda: (LD.version.cache_clear(), LD.version())[1]
    try:
        base = fresh(); assert base == LD.PROVEN; seen = {base}
        for m, names in LD.CODE:
            src = (d / f"{m}.py").read_text(encoding="utf-8")
            for n in names.split():
                node = next((x for x in ast.parse(src).body if isinstance(x, ast.FunctionDef) and x.name == n), None)
                if node:                                            # one harmless word more at the function's very end
                    L = src.split("\n"); i = node.end_lineno - 1; raw = L[i].encode(); L[i] = (raw[:node.end_col_offset] + b"; pass" + raw[node.end_col_offset:]).decode(); new, k = "\n".join(L), 1
                else: new, k = re.subn(rf"(?m)^((?:[A-Z_]+ = [^;\n]+; )*{n} = )", r"\g<1>0 or ", src, count=1)
                assert k == 1, (m, n); (d / f"{m}.py").write_text(new, encoding="utf-8"); v = fresh(); assert v not in seen, (m, n); seen.add(v)
            (d / f"{m}.py").write_text(src, encoding="utf-8")
        (d / "qc.py").write_text("x = 1\n", encoding="utf-8"); LD.version.cache_clear(); on(setting)
        ok, why = LD.may_start(); assert ok is False and "could not be read" in why, why
    finally: LD.version.cache_clear()
    code = "import sys; from whatifs import longdoor as L; L.version(); print(sorted(m for m in sys.modules if m in ('cv2', 'skia', 'whatifs.qc', 'whatifs.flatfilm', 'whatifs.motion', 'whatifs.render')))"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=os.path.dirname(here), env=dict(os.environ, WI_FAKE="1")).stdout.strip() == "[]"
