"""THE TRIAL SHORT (his item 1021; the desk, 22 Dec 2026): one Short started by hand WHILE he is paused (special.yml `rehearse`, cli --rehearse) is made to
the end, judged in the same job and put on his card, and nothing of it is sent anywhere until his Resume. It takes the launch slate's first open row,
whatever else waits; a second one is not bought while the first stands; one that fails leaves the first Shorts after his Resume free. Fake mode, no keys."""
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import pytest
import yaml
from whatifs import cli, core, formats as FMT, launch as LA, manage as MG, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH
from tests.s1j_kit import GOOD
from tests.test_s1d_clips import _d_run
from tests.test_s1d_joins import YES, _looks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = lambda n: dt.timedelta(hours=n)
PAUSE_WORDS = "The pipeline is paused: nothing is posted before your Resume, also after your Good."
FIRST = json.load(open(os.path.join(ROOT, "whatifs", "data", "launch_slate.json"), encoding="utf-8"))[0]


def _shorts(): return [r for r in core.store().rows("Specials") if r.get("kind") == "short"]
def _paid(): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("basis") != "summary"]
def _cards(sid): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"special|{sid}"]

def _cli(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", *args]); cli.main()
    return capsys.readouterr().out.strip().splitlines()[-1]


@pytest.fixture
def sent(monkeypatch):
    """Every call that would put a film on a platform, or open one there (each still answers as the offline one does)."""
    out = []
    for name in ("yt_upload", "ig_reel", "fb_reel", "yt_set_privacy"):
        def spy(*a, _n=name, _r=getattr(PUB, name), **k): out.append(_n); return _r(*a, **k)
        monkeypatch.setattr(PUB, name, spy)
    return out


@pytest.fixture
def ready(monkeypatch, tmp_path, setting):
    """Form D can be made, its judge and the stills look are proven, uploads are open - and he is paused. The topic is picked by the real pick."""
    pick = SH.pick_topic; _d_run(monkeypatch, tmp_path, setting); monkeypatch.setattr(SH, "pick_topic", pick)
    setting("UPLOAD_LOCK", "off"); setting("PAUSED", "TRUE"); setting("SHORTS_TRACK_ON", "FALSE")
    for k in ("TWO_SCREENS_ON", "SHORT_EYE_ON", "SCENE_FELT_OK"): setting(k, "TRUE")      # ... and he felt the ten-second scene (the lock below)


@pytest.fixture
def topic(ready, monkeypatch):
    """A run up to its writer: [(topic, form)] of each Short that was really started."""
    out = []
    def write(t, fmt, *a, **k): out.append((t, fmt)); raise RuntimeError("the test stops at the writer")
    monkeypatch.setattr(SH, "write", write); return out


def _told(monkeypatch):
    """The offline writer never reads its brief: here it does what the brief of the slate's first row says (as in tests/test_slate_22dec.py)."""
    from whatifs import models as M
    def told(o):
        if isinstance(o, dict) and o.get("beats"):
            o["beats"][-1]["line"] = "And the thundercloud is still there when you look back."; n = len(o["beats"]) - 1
            lo, _, unit = (FIRST["count_from"] or "100 metres").partition(" "); hi = float((FIRST["count_to"] or "9000 metres").split()[0])
            for k, x in enumerate(o["beats"][1:]): x["label"] = f"{float(lo) + (hi - float(lo)) * k / (n - 1):.1f} {unit}"
        return o
    many, one = M.ask_many, M.ask
    monkeypatch.setattr(M, "ask_many", lambda jobs, **k: [told(o) for o in many(jobs, **k)]); monkeypatch.setattr(M, "ask", lambda *a, **k: told(one(*a, **k)))


# ------------------------------------------------------------------ the whole road: made, judged, on his card - and nowhere else
def test_paused_with_rehearse_it_is_made_judged_and_on_his_card_and_nothing_is_uploaded(monkeypatch, capsys, ready, sent, setting):
    """The real command, the real making (every gate, picture and clip offline), the real hand-over and door; only the judge's looks are stood in. Then his
    silence, then his Good, both still paused: nothing leaves. After his Resume the same film goes out - so the stop was the pause, nothing else."""
    from whatifs import filmjudge as FJ, specials as SP
    monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD)); looks = _looks(monkeypatch, [YES])      # the offline pictures are plain: as in tests/test_s1d_whole.py
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)                                    # the lock is no help here: the pause alone must hold it
    _told(monkeypatch)
    _cli(monkeypatch, capsys, "special", "--kind", "short"); assert not _shorts() and not _paid() and looks == []      # paused, without it: nothing made, nothing paid
    out = json.loads(_cli(monkeypatch, capsys, "special", "--kind", "short", "--rehearse"))
    r, = _shorts(); sid = r["id"]
    assert out["id"] == sid and r["slate"] == FIRST["id"] and r["title"] == FIRST["title"] and r["made"] and r["format"] == "D", (out, r["status"])
    assert r["status"] == "AWAITING_APPROVAL" and r["checks"] == "pass" and PD.verdict(sid) == ("pass", r["sha"]) and len(looks) == 2, r
    card, = _cards(sid); assert card["kind"] == "special_ready" and card["status"] in ("OPEN", "QUEUED") and "Watch: https://" in card["text"] and PAUSE_WORDS in card["text"], card
    assert sent == [] and REL.records(sid) == [] and not r.get("yt_id")
    core.store().update("Owner_Actions", "id", card["id"], {"expires_at": core.iso(core.now_utc() - H(1))})      # his silence is over, still paused
    for _ in range(3): assert MG.tick() == {"action": "paused"}
    assert "paused" in SP._ready_silence(_cards(sid)[0])                                             # asked by hand, his silence itself says no
    assert "paused" in SP.approve(sid)                                                              # his Good: queued, not sent
    for _ in range(2): MG.tick()
    r, = _shorts(); assert sent == [] and not r.get("yt_id") and r["status"] == "UPLOAD_WAITING (the pipeline is paused)", (sent, r)
    setting("PAUSED", "FALSE"); MG.tick(); r, = _shorts()
    assert "yt_upload" in sent and r["yt_id"] and r["status"] == "POSTED", (sent, r)


def test_a_card_sent_in_a_pause_says_that_nothing_is_posted_before_his_resume(setting):
    """Its other words (Good posts it, it goes public at this hour, his silence posts it) are untrue as long as he is paused: said first, on that card only."""
    from whatifs import touches as TO
    for sid, on in (("SHRHC", "TRUE"), ("SHRHD", "FALSE")):
        setting("PAUSED", on); TO.eye_card(sid, "t", 24, " Watch: https://x", fmt="D"); text = _cards(sid)[0]["text"]
        assert (PAUSE_WORDS in text) == (on == "TRUE") and (on == "FALSE" or text.index(PAUSE_WORDS) < text.index("It goes public")), text


def test_with_his_eye_off_a_judged_short_goes_to_publishing_and_waits_there_for_his_resume(monkeypatch, ready, sent, setting, tmp_path):
    """SHORT_EYE_ON FALSE and three Shorts reviewed: no card is asked, the Short goes straight to Publishing - which asks the pause too."""
    from tests.s1j_kit import make_film
    from tests.test_s1d_joins import _made
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); setting("SHORT_EYE_ON", "FALSE"); setting("SHORTS_REVIEW_FIRST_N", "0")
    f = str(tmp_path / "f.mp4"); make_film(f, seconds=40.0, size="360x640"); _made("SHRHP", f, status="MADE"); core.store().update("Specials", "id", "SHRHP", {"checks": "pass", "title": "t"})
    row = next(r for r in _shorts() if r["id"] == "SHRHP"); PD.record("SHRHP", "pass", {}, row["sha"])
    SH._route(row, "t", ["One line."], f, None, 0, core.now_utc()); MG.tick()
    r, = _shorts(); assert sent == [] and not r.get("yt_id") and r["status"] == "UPLOAD_WAITING (the pipeline is paused)", (sent, r)
    setting("PAUSED", "FALSE"); REL.short("SHRHP", path=f); assert "yt_upload" in sent, _shorts()     # the same film, the same call, not paused: it goes


def test_no_test_clip_goes_up_either_and_a_shut_lock_still_stops_it(topic, monkeypatch, setting):
    ran = []; monkeypatch.setattr(LA, "upload_check", lambda *a, **k: (ran.append(1), setting("UPLOAD_LOCK", "off"))); setting("UPLOAD_LOCK", "unknown"); setting("UPLOAD_CHECK_AT", "")
    assert LA.due_check(); SH.run(force=True, rehearse=True); assert ran == [] and len(topic) == 1
    SH.run(force=True); assert ran == [1]                                                            # any other Short: the check as before
    setting("UPLOAD_LOCK", "on"); assert SH.run(force=True, rehearse=True)["skipped"] == "upload_lock" and len(topic) == 2


# ------------------------------------------------------------------ the start
def test_not_paused_or_another_kind_is_refused_in_plain_words_and_nothing_is_paid(monkeypatch, capsys, setting):
    from whatifs import judgejob as JJ, specials as SP, spinoff as SPO
    for mod, name in ((SH, "run"), (SP, "run"), (SPO, "run"), (SPO, "compile_month"), (JJ, "here")): monkeypatch.setattr(mod, name, lambda *a, _n=name, **k: pytest.fail(f"{_n} was started"))
    setting("PAUSED", "FALSE")
    for kind in ("short", "special", "cast_intro", "casefiles", "compilation", "judge", "set"):
        assert _cli(monkeypatch, capsys, "special", "--kind", kind, "--rehearse").startswith("refused: "), kind
    setting("PAUSED", "TRUE")
    for kind in ("special", "cast_intro", "casefiles", "compilation", "judge"):      # "set" in a pause: the one long film the desk named (tests/test_alonelong_25dec.py)
        assert _cli(monkeypatch, capsys, "special", "--kind", kind, "--rehearse").startswith("refused: "), kind
    monkeypatch.setattr(MG, "paused", lambda: (_ for _ in ()).throw(RuntimeError("the Sheet did not answer")))      # the pause was not READ: no trial
    with pytest.raises(RuntimeError): _cli(monkeypatch, capsys, "special", "--kind", "short", "--rehearse")
    assert _paid() == []


def test_no_trial_is_bought_before_he_felt_the_ten_second_scene(topic, monkeypatch, capsys, setting):
    """HIS RULE (item 1081: the first trial was made and paid, and he felt nothing): a joined ten-second scene he feels comes before the next whole paid film. The cell
    ships FALSE, only he sets it; the command and the maker both refuse, in one plain sentence, before anything paid - the judge's looks after the maker too."""
    from whatifs import judgejob as JJ
    from whatifs.org import strategy as STR
    looks = []; monkeypatch.setattr(JJ, "here", lambda *a, **k: looks.append(a) or {})
    assert core.DEFAULTS["SCENE_FELT_OK"][0] == "FALSE" and "SCENE_FELT_OK" in STR.OWNER_ONLY
    for v in ("FALSE", "", "maybe"):
        setting("SCENE_FELT_OK", v); said = _cli(monkeypatch, capsys, "special", "--kind", "short", "--rehearse")
        assert said.startswith("refused: ") and "ten-second scene" in said and "SCENE_FELT_OK" in said and "nothing was paid" in said, said
        r = SH.run(force=True, rehearse=True); assert r["skipped"] == "scene_not_felt" and "ten-second scene" in r["why"], r
    assert topic == [] and looks == [] and not _shorts() and not _paid()


def _felt_rows(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "scene_wait"]

def test_no_short_of_any_kind_is_paid_before_he_felt_the_scene_and_he_reads_one_line_why(topic, monkeypatch, setting):
    """The same rule after his Resume (order of 22 Dec): an ordinary Short, a winner's follow-up, the push's daily one, a Short whose voice waits, his own start and a
    special reel are refused before anything paid. He reads ONE line why, once for the whole wait, and his page says it as long as it is so."""
    from whatifs import dash as DS, push as PU, specials as SP
    setting("PAUSED", "FALSE"); setting("SHORTS_TRACK_ON", "TRUE"); setting("SPECIALS_ON", "TRUE"); setting("SCENE_FELT_OK", "FALSE")
    monkeypatch.setattr(SP, "concept", lambda *a, **k: pytest.fail("a special reel was begun"))
    refused = lambda r: r["ok"] is False and r["skipped"] == "scene_not_felt" and "ten-second scene" in r["why"]
    assert refused(SH.run(force=True)) and refused(SH.run(force=True, skip_wait=True)) and refused(SH.run(episode_id="SHX1", force=True))
    monkeypatch.setattr(SH, "due", lambda *a, **k: True)
    for name, at in (("order_due", SH), ("order_due", PU), ("voice_waiting", SH)):
        m = pytest.MonkeyPatch(); m.setattr(at, name, lambda *a, **k: {"video_key": "V", "id": "V"})
        try: assert refused(SH.run()), name
        finally: m.undo()
    r = SP.run("special", force=True); assert r["ok"] is False and "ten-second scene" in r["why"], r
    assert topic == [] and not _shorts() and not _paid()
    rows = _felt_rows(); assert len(rows) == 1 and "No Short is made or paid for" in rows[0]["text"] and "SCENE_FELT_OK" in rows[0]["text"], rows
    from whatifs import notify as NT; assert not NT.may_ask(rows[0]) and not NT.stops(rows[0]) and rows[0]["id"] not in {r["id"] for r in NT.waiting()}      # told once: never under "Needs you", never said again every three days
    assert "No Short is made or paid for" in DS._videos()["figure"]
    core.store().update("Owner_Actions", "id", rows[0]["id"], {"status": "EXPIRED"}); SH.run(force=True); assert len(_felt_rows()) == 1      # read and gone: never sent a second time
    core.store().update("Owner_Actions", "id", rows[0]["id"], {"status": "OPEN"})
    setting("SCENE_FELT_OK", "TRUE"); SH.run(force=True); assert len(topic) == 1      # he felt one: Shorts are made as before, the line leaves both screens
    assert _felt_rows()[0]["status"] == "ANSWERED" and "No Short is made or paid for" not in DS._videos()["figure"]


def test_the_tick_starts_no_short_before_he_felt_the_scene_and_the_rest_goes_on(ready, monkeypatch, setting):
    """The half-hourly tick after his Resume: no Short's job is started; the films already made are still judged and released."""
    from whatifs import builds as BLD, judgejob as JJ, machine_time as MT, release as REL
    sent, went = [], []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, **k: sent.append((inputs or {}).get("kind")) or True)
    monkeypatch.setattr(MT, "room", lambda kind: (True, "")); monkeypatch.setattr(SH, "due", lambda *a, **k: True)
    monkeypatch.setattr(JJ, "start", lambda *a, **k: went.append("judge")); real = REL.settle; monkeypatch.setattr(REL, "settle", lambda *a, **k: went.append("release") or real(*a, **k))
    setting("PAUSED", "FALSE"); setting("SHORTS_TRACK_ON", "TRUE"); setting("SHORTS_LAST_DISPATCH", ""); setting("SCENE_FELT_OK", "FALSE")
    MG.tick(); assert "short" not in sent and "judge" in went and "release" in went and len(_felt_rows()) == 1 and not core.S("SHORTS_LAST_DISPATCH"), (sent, went)
    MG.tick(); assert "short" not in sent and len(_felt_rows()) == 1
    setting("SCENE_FELT_OK", "TRUE"); MG.tick(); assert sent.count("short") == 1


def test_a_new_short_he_asks_for_by_tap_is_refused_in_true_words(ready, monkeypatch, setting):
    from whatifs import builds as BLD, notify as NT, specials as SP
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: pytest.fail("a job was started")); setting("PAUSED", "FALSE"); setting("SCENE_FELT_OK", "FALSE")
    core.store().append("Specials", [{"ts": core.iso(), "id": "SHR1", "kind": "short", "status": "AWAITING_APPROVAL"}])
    said = SP._answer({"id": "", "episode_id": "SHR1", "kind": "special_review"}, "SPECIAL REMAKE short")
    assert said.startswith("nothing was started") and "ten-second scene" in said and "kept, not posted" in said, said

def test_the_daily_job_puts_the_cell_on_his_sheet_once_and_never_touches_it_again(setting):
    st = core.store(); rows = lambda: [r for r in st.rows("Settings") if r.get("key") == "SCENE_FELT_OK"]
    st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") != "SCENE_FELT_OK"] or [{"key": "PAUSED", "value": "TRUE", "note": ""}])      # a Sheet of before the lock
    assert not rows(); MG._top_up(st); assert [r["value"] for r in rows()] == ["FALSE"]
    st.update("Settings", "key", "SCENE_FELT_OK", {"value": "TRUE"}); MG._top_up(st); assert [r["value"] for r in rows()] == ["TRUE"]


def test_only_the_trial_passes_the_pause_that_stops_a_short_half_way(monkeypatch, ready, setting):
    """The two places that ask the pause while a Short is written (the free checks before its voice, the pictures) let the trial by and nobody else."""
    from whatifs import shorthook as SHH
    sc = json.loads(__import__("whatifs.fakes", fromlist=["x"]).fake_reply("short_script", "PREMISE: x\nSHORT FORMAT: D\n"))
    assert SHH.free_text(sc, "D", "SHRHX")[0][0] == "paused"
    monkeypatch.setattr(SH, "_TRIAL", {"SHRHT"}); assert "paused" not in [f for f, _w in SHH.free_text(sc, "D", "SHRHT")] and SHH.free_text(sc, "D", "SHRHX")[0][0] == "paused"
    monkeypatch.setattr(SH, "time_left_min", lambda: 5.0); assert SHH.free_text(sc, "D", "SHRHT")[0][0] == "time"      # every other stop stays


def test_the_money_door_the_judge_and_the_stills_proof_still_stop_it(topic, monkeypatch, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # nothing is paid: under the law of few messages (1 Jan 2027, item 1882) the word that the judge is void is a WhatsApp message with a cost row of its own
    door = SH._budget_ok; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "Rs 5 left after this")); assert SH.run(force=True, rehearse=True)["skipped"] == "budget"
    monkeypatch.setattr(SH, "_budget_ok", door)
    PD._put(PD.STILLS_EP, PD.STILLS_PROOF, "fail", {"version": "x"}); r = SH.run(force=True, rehearse=True); assert r["skipped"] == "judge_void" and "stills" in r["why"], r
    assert topic == [] and not _shorts() and not _paid()


@pytest.mark.parametrize("cell", ["voice_el_v4|George", None])
def test_the_trials_writer_is_told_darians_pace_though_the_sheet_still_says_george(ready, monkeypatch, setting, cell):
    """The voice cells move at the start of a run (eleven.LASTING); the order's syllables are read after it. None = a Sheet without the cell."""
    from whatifs import looks as LK, models as M
    core.set_setting("VOICE_FLIPS_DONE", "")
    if cell: core.set_setting("SHORT_VOICE_D", cell)
    said = []
    def stop(*a, **k): said.append(json.dumps([a, k], default=str)); raise RuntimeError("the test stops at the writer's order")
    monkeypatch.setattr(M, "ask_many", stop); monkeypatch.setattr(M, "ask", stop); SH.run(force=True, rehearse=True)
    order = next(x for x in said if "You write ONE standalone vertical Short" in x)
    assert "at most 14 syllables" in order and LK.voice_pick() == ("voice_el_v4", "Darian") and LK.syllable_s() == LK.SYLLABLE_S["voice_el_v4|Darian"] == 0.222


def _spend(ep, seller, inr): core.cost("clips", seller, 1, inr / core.S("USD_INR", float), episode=ep)

def test_the_trial_has_a_stop_of_its_own_at_his_594_rupees(setting):
    """Item 1057: at most Rs 594 in all. The month has room for far more; only the trial's own job is shut, on every road to a seller."""
    from whatifs import governor as G, sellers as SL
    _spend("SHOLD", "fal", 300); assert not G.monthly_cap_reached() and G.trial_left_inr() is None      # no trial: no stop of its own
    G.trial_starts(); assert G.trial_left_inr() == 589.0                                                                    # what was spent before it is not the trial's
    _spend("SHT", "fal", 580); assert not G.monthly_cap_reached()
    _spend("SHT", "anthropic", 9); assert G.monthly_cap_reached() and G.monthly_cap_reached(maintenance=True)
    assert not G.fal_allowed() and not G.claude_allowed() and not SL.door("voice_google")[0]
    assert G.TRIAL_MOST_INR == 594.0 and G.production_room_inr() > 1000                                                     # the month itself is open


def test_the_makers_stop_sooner_so_that_the_trials_film_is_always_judged(setting):
    """Help desk 3's reading, 22 Dec: pictures and clips could use the 594 up, and the judge was then void("cap") - a paid film nobody judged."""
    from whatifs import costguard as CG, filmjudge as FJ, governor as G, sellers as SL
    judge = next(x["inr"] for x in CG.lines("short", fmt="D") if x["key"] == "film_judge"); G.trial_starts()
    assert G._TRIAL["after"] >= judge > (FJ.LIVE_LOOKS + FJ.LIVE_THIRD + FJ.LIVE_PAIRS) * FJ.LOOK_USD * core.S("USD_INR", float)      # its share is the bound of every look, not the measured price
    left = G.trial_left_inr(making=True); _spend("SHT", "fal", left - 1); assert G.fal_allowed() and SL.door("pic_google")[0]
    _spend("SHT", "fal", G.TRIAL_ORDER_INR); assert not G.fal_allowed() and not SL.door("pic_google")[0]                     # the last order is made and paid: no further one
    assert not G.monthly_cap_reached(maintenance=False) and G.trial_left_inr() >= G._TRIAL["after"]                          # the door filmjudge asks is open, with all its looks' money


def _shots(n=12, sec=4.0): return [{"i": i, "type": "kling", "src": "picture", "start": i * sec, "end": (i + 1) * sec, "buy": 5} for i in range(n)]


@pytest.mark.parametrize("spent", [0, 200, 260, 300, 330])
def test_the_trials_clips_are_counted_before_the_first_is_paid(setting, spent):
    from whatifs import costguard as CG, governor as G
    shots = _shots(); pl = {"format": "D", "shots": shots, "seconds": 48.0}; by = {x["key"]: x["inr"] for x in CG.lines("short", fmt="D", shots=shots, seconds=48.0)}
    G.trial_starts(); _spend("SHT", "google", spent); SH._trial_clips("SHT", pl, shots); bought = [s for s in shots if s["type"] == "kling"]
    assert bought == shots[:len(bought)] and (len(bought) == 12) == (589 - G._TRIAL["after"] - spent >= by["hero_clips"] + by.get("clip_sound", 0)), (spent, len(bought))                      # what does not fit is taken from the end
    for _ in bought: assert G.fal_allowed(); _spend("SHT", "fal", by["hero_clips"] / 12)
    if by.get("clip_sound"): assert G.fal_allowed(); _spend("SHT", "fal", by["clip_sound"])
    assert G.trial_left_inr() >= G._TRIAL["after"], spent                                                                   # every clip counted is paid, and every look still is


def test_a_trial_that_cannot_pay_its_opening_is_held_before_a_clip(setting):
    from whatifs import governor as G
    G.trial_starts(); _spend("SHT", "google", 500); shots = _shots()
    with pytest.raises(SH.PictureHeld): SH._trial_clips("SHT", {"format": "D", "shots": shots, "seconds": 48.0}, shots)
    G._TRIAL.clear(); SH._trial_clips("SHT", {"format": "D", "shots": shots, "seconds": 48.0}, shots); assert all(s["type"] == "kling" for s in shots)      # no trial: nothing is counted


def test_an_earlier_try_of_the_trial_counts_into_the_same_594(topic, setting):
    from whatifs import governor as G
    core.store().append("Specials", [{"ts": core.iso(), "id": "SHOLDTRIAL", "kind": "short", "format": "D", "slate": FIRST["id"], "status": "FAILED (x)", "title": ""}])
    _spend("SHOLDTRIAL", "fal", 400); core.flush_costs(); G.trial_starts(); assert G.trial_left_inr() == 189.0
    _spend("SHOLDTRIAL", "fal", 170); core.flush_costs(); r = SH.run(force=True, rehearse=True); assert r == {"ok": False, "skipped": "trial_money"}, r


# ------------------------------------------------------------------ its topic
def _waits(sid, slate="", n=5):
    core.store().append("Specials", [{"ts": core.iso(core.now_utc() - H(n)), "id": sid, "kind": "short", "title": "old", "format": "A", "status": SH.VOICE_WAITING, "made": "", "premise": "What if snow were hot?",
                                      "slate": slate, "voice_tries": 1, "draft": json.dumps({"sc": {"title": "old", "beats": []}, "topic": {"premise": "What if snow were hot?", "slate_id": slate}, "choice": {"level": "when"}})}])


def test_it_takes_the_slates_first_open_row_whatever_else_waits(topic, monkeypatch):
    from whatifs import push as PU
    _waits("SHRHV"); order = {"video_key": "SHWIN", "premise": "What if snow were hot?"}
    monkeypatch.setattr(SH, "order_due", lambda now=None: dict(order)); monkeypatch.setattr(PU, "order_due", lambda now=None: dict(order, push=True)); monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "A")
    SH.run(force=True, rehearse=True); (t, fmt), = topic
    assert t["slate_id"] == FIRST["id"] == "1-thundercloud" and t["title"] == FIRST["title"] and fmt == "D", (t, fmt)
    assert next(r for r in _shorts() if r["id"] == "SHRHV")["status"] == SH.VOICE_WAITING            # the one that waits is left as it was


def test_a_trial_whose_voice_failed_once_is_the_one_that_goes_on(topic, monkeypatch):
    _waits("SHRHO", n=9); _waits("SHRHS", slate=FIRST["id"], n=2); got = []
    monkeypatch.setattr(SH, "_resumed", lambda w: got.append(w["id"]) or (_ for _ in ()).throw(RuntimeError("stop")))
    with pytest.raises(RuntimeError): SH.run(force=True, rehearse=True)
    assert got == ["SHRHS"] and topic == []                                                         # its kept script: never written, nor paid, twice


def test_with_no_open_row_nothing_is_started(topic, monkeypatch, tmp_path):
    p = tmp_path / "s.json"; p.write_text("[]"); monkeypatch.setattr(SH, "SLATE_PATH", str(p))
    assert SH.run(force=True, rehearse=True)["skipped"] == "no topic" and topic == [] and not _shorts()


def test_one_trial_is_bought_while_it_stands_another_is_refused(topic):
    t = core.iso(core.now_utc() - H(2)); core.store().append("Specials", [{"ts": t, "id": "SHRH1", "kind": "short", "format": "D", "status": "AWAITING_APPROVAL", "made": t, "slate": FIRST["id"], "premise": "p"}])
    r = SH.run(force=True, rehearse=True); assert r["skipped"] == "trial_made" and "SHRH1" in r["why"] and topic == [] and len(_shorts()) == 1, r
    core.store().update("Specials", "id", "SHRH1", {"status": "FILE_HELD (film_verdict)"})          # the judge's no: it stands no more; its row is used, the next one is open
    SH.run(force=True, rehearse=True); assert topic[0][0]["slate_id"] == "2-space-leak"


# ------------------------------------------------------------------ the judge in the same job
def test_the_judge_looks_at_the_trial_alone_the_others_keep_waiting(monkeypatch, ready, tmp_path):
    from whatifs import filmjudge as FJ, judgejob as JJ
    from tests.test_s1d_joins import _made
    f = tmp_path / "f.mp4"; f.write_bytes(b"film"); asked = []
    for sid in ("SHRHA", "SHRHB"): _made(sid, f, status="AWAITING_APPROVAL")
    monkeypatch.setattr(FJ, "film_verdict", lambda fid, kind, path=None: asked.append(fid) or ("pass", {"digest": "d"}))
    assert JJ.here() == {"judged": [], "lost": []} and asked == []                                  # a pause: nobody looks
    assert JJ.here("SHRHB")["judged"] == ["SHRHB"] and asked == ["SHRHB"] and PD.verdict("SHRHA")[0] == "void"


# ------------------------------------------------------------------ a trial that fails
def _resume(monkeypatch, at):
    from whatifs import caretaker as CT
    monkeypatch.setattr(CT, "now_utc", lambda: at); assert CT._policy_answer({}, "RESUME") == "resumed"


@pytest.mark.parametrize("status,made,nxt", [("FAILED (the clip seller did not answer)", False, "1-thundercloud"), ("HELD (short_open)", False, "1-thundercloud"), ("FILE_HELD (film_verdict)", True, "2-space-leak")])
def test_a_failed_trial_does_not_hold_the_first_short_after_his_resume(monkeypatch, setting, status, made, nxt):
    for k, v in (("SPLIT_ON", "FALSE"), ("REPAIR_LOOP_ON", "TRUE"), ("ORG_ON", "TRUE"), ("PALACE_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_START_HOUR_IST", "0"), ("PAUSED", "TRUE")): setting(k, v)
    now = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc); t = now - H(20)                  # the trial 20 hours ago (the India day before), his Resume an hour ago
    for i in range(3): core.store().append("Specials", [{"ts": core.iso(now - H(24 * (9 - i))), "id": f"SHOLD{i}", "kind": "short", "status": "HELD (short_plain)", "made": "", "premise": f"p{i}"}])      # what stood before it
    core.store().append("Specials", [{"ts": core.iso(t), "id": "SHTRIAL", "kind": "short", "format": "D", "status": status, "made": core.iso(t) if made else "", "slate": FIRST["id"], "premise": "p"}])
    _resume(monkeypatch, now - H(1))
    assert SH.cadence(now) == (True, "") and SH.due(now) and SH.made_this_month(now) == 0            # no wait, no stop, and December does not count it
    assert SH.pick_topic(None, now, "D")["slate_id"] == nxt                                         # not made: one of its row's two tries is gone; made: its row is used
    core.store().append("Specials", [{"ts": core.iso(now - H(.5)), "id": "SHNEW", "kind": "short", "status": "HELD (short_plain)", "made": "", "premise": "q"}])
    assert "a Short was held or failed" in SH.cadence(now)[1]                                       # one that fails after his Resume: the day's wait as before


# ------------------------------------------------------------------ who can set it
def test_only_a_hand_start_of_special_yml_can_ask_for_it():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "special.yml"), encoding="utf-8")); on = wf.get("on", wf.get(True))
    i = on["workflow_dispatch"]["inputs"]["rehearse"]; assert (i["required"], i["default"], i["type"]) == (False, "false", "string")
    assert wf["jobs"]["special"]["env"]["SPECIAL_REHEARSE"] == "${{ inputs.rehearse }}" and "schedule" not in on
    step = next(s for s in wf["jobs"]["special"]["steps"] if "whatifs.cli special" in str(s.get("run")))["run"]; assert "${{" not in step
    bash = next(p for p in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash", "/usr/bin/bash") if os.path.exists(p))
    for kind, re_, sw, want in (("short", "true", "false", "special --kind short --rehearse"), ("short", "true", "true", "special --kind short --rehearse"), ("short", "false", "false", "special --kind short"),
                                ("short", "", "true", "special --kind short --skip-wait"), ("short", "TRUE", "", "special --kind short"), ("cast_intro", "true", "", ""),
                                ("special", "true", "", ""), ("set", "true", "", "special --kind set --rehearse"), ("set", "", "", "special --kind set"), ("set", "false", "", "special --kind set"), ("", "", "", "special --kind set")):
        out = subprocess.run([bash, "-c", "python() { echo \"$@\"; }\n" + step], env=dict(os.environ, SPECIAL_KIND=kind, SPECIAL_REHEARSE=re_, SPECIAL_SKIP_WAIT=sw), capture_output=True, text=True)
        assert out.stdout.strip() == "-m whatifs.cli " + want if want else out.stdout.startswith("::notice::") and "whatifs" not in out.stdout, (kind, re_, sw, out.stdout, out.stderr)      # "" = a retired reel: nothing is started
    files = [f for g in (".github/workflows/*.yml", ".github/actions/*/*.yml", "whatifs/**/*.py", "tools/**/*.py", "mission_control/*") for f in glob.glob(os.path.join(ROOT, *g.split("/")), recursive=True) if os.path.isfile(f)]
    names = {os.path.relpath(f, ROOT).replace(os.sep, "/") for f in files if "rehearse" in open(f, encoding="utf-8", errors="replace").read().lower()}
    assert names <= {".github/workflows/special.yml", "whatifs/cli.py", "whatifs/judgejob.py", "whatifs/storyrun.py", "whatifs/shorts2.py", "whatifs/setfilm.py", "whatifs/stagejob.py", "whatifs/comicfilm.py", "whatifs/ownshort.py", "tools/livesim.py"}, names      # setfilm: only the words that say what the hand start does (25 Dec 2026). No schedule, tick, repair, dashboard or message hands it on
    # G2 (22 Dec 2026): tools/livesim.py plays special.yml against a pretend world, so it reads the same input: its one sender is replaced, a raw socket is refused - and nothing that runs live starts it
    world = open(os.path.join(ROOT, "tools", "livesim_world.py"), encoding="utf-8").read(); assert "requests.sessions.Session.send = send" in world and "socket.socket.connect = refuse" in world
    assert not [f for f in files if "livesim" in open(f, encoding="utf-8", errors="replace").read() and os.sep + "tools" + os.sep not in f]
    calls = [l for f in files if f.endswith(".py") for l in open(f, encoding="utf-8").read().splitlines() if "dispatch(" in l and "special.yml" in l]
    assert calls and [l.strip()[:120] for l in calls if "rehearse" in l] == ['return bool(BLD.dispatch("special.yml", {"kind": "set", **({"rehearse": "true"} if _practice(p) or _named(p) else {})}))'], calls      # THE STAGE (26 Dec 2026): a film started by hand goes on by hand, never one of the clock. 2 Jan 2027: the one trial film named in LONG_ALONE is started by hand too (_named), so its next job is as well


def test_the_films_job_has_a_repair_drill_that_touches_nothing_but_the_practice_file(tmp_path):
    """2 Jan 2027: a fault of a job that makes films is paid from the month's own room (builds.STOPS_FILMS); only a red Films job can prove that road. Started by hand with kind drill and one word."""
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "special.yml"), encoding="utf-8")); step = next(s for s in wf["jobs"]["special"]["steps"] if "whatifs.cli special" in str(s.get("run")))["run"]
    bash = next(p for p in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash", "/usr/bin/bash") if os.path.exists(p))
    for code, left in ((1, True), (0, False)):
        d = tmp_path / str(code); d.mkdir(); out = subprocess.run([bash, "-c", f"python() {{ echo \"$@\"; return {code}; }}\n" + step], env=dict(os.environ, SPECIAL_KIND="drill", SPECIAL_REHEARSE="numbers", SPECIAL_SKIP_WAIT=""), capture_output=True, text=True, cwd=d)
        assert out.returncode == 0 and out.stdout.strip() == "tools/drill.py numbers" and os.path.exists(d / "last_error.txt") is left, (code, out.stdout, out.stderr)
