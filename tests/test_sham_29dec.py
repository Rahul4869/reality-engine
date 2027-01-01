"""JOB S1, the sham reader: one test a fault found in the patches of the one count. Each was red on 69602b3a plus its patch and is green with its mend."""


# ---- M5b: the pinned OpenCV is not on the golden frames' verified list: Checks red, no repair ever merges
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_M5b_pinned_opencv_is_a_verified_setup():
    from tests.golden_frames import golden
    req = open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read()
    pin = re.search(r"^opencv-python-headless>=(\d+\.\d+\.\d+)", req, re.M).group(1)
    lo, hi = re.search(r"^numpy>=([\d.]+),<([\d.]+)", req, re.M).groups()
    v = lambda s: tuple(int(x) for x in s.split("."))
    g = golden()
    ok = [s for s in [g["versions"]] + g["verified"] if s["cv2"] == pin and v(lo) <= v(s["numpy"]) < v(hi)]
    assert ok, f"no verified pair for the pinned OpenCV {pin} with NumPy >={lo},<{hi}: the v9 golden test fails where production installs"


# ---- M3: enddates.py is not PROTECTED: test_job63_repairs stays red, Checks red
def test_m3_enddates_is_protected():
    from tools import repair as RP
    assert "whatifs/enddates.py" in RP.PROTECTED


# ---- M3: joined with M6 the two-build cap is lost and the monthly look can crash
def test_M6_an_error_two_builds_did_not_mend_buys_no_third(setting):
    import datetime as dt, json
    from whatifs import core, comebacks as CB, enddates as ED
    now = dt.datetime(2027, 3, 1, 12, tzinfo=dt.timezone.utc)
    line = "release of SH1 refused: the sample fault"
    core.store().append("Run_Log", [{"ts": core.iso(now - dt.timedelta(days=k)), "level": "ERROR", "message": line} for k in (1, 3, 5)])
    key = CB.norm(line)
    setting("END_DATES", "[]")
    setting("END_DATE_REPAIRS", json.dumps([{"name": key[:200], "at": at, "tag": ED.tag_of(key)} for at in ("2027-01-01", "2027-02-01")]))
    asked = []
    ED.start_monthly(now=now, request=lambda spec, kind: asked.append(spec) or True)
    assert asked == [], "a third repair build was bought for the same error"


# ---- M9b: no step saves the YouTube channel key: the first link of the channel sign-in is skipped
import os, re, urllib.parse


def test_M9b_every_key_of_the_channel_sign_in_has_its_step(monkeypatch):
    from tools import google_signin as G
    got = []
    monkeypatch.setenv("G_CLIENT_ID", "cid")
    monkeypatch.setattr(G, "_tell", lambda pairs, steps, tail: got.extend(pairs))      # only the sending is stood in
    G.channel_link()
    names = [G.key_name(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["scope"][0]) for _head, url in got]
    assert names == ["G_REFRESH_YT", "G_REFRESH_MAIL"]
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "CURRENT", "OWNER_HELP.md"), encoding="utf-8") as f:
        part = re.split(r"(?m)^## ", f.read())[2]
    assert not [n for n in names if f"`{n}`" not in part], part


# ---- M3: a fault from outside still buys a repair build (RULES 3)
import datetime as dt
import pytest
from whatifs import core, enddates as ED

DAYS = [dt.datetime(2027, 1, d, 9, 0, tzinfo=dt.timezone.utc) for d in (10, 11, 12)]


class _Answer:
    def __init__(self, code, body): self.status_code, self._body, self.text = code, body, str(body)
    def json(self): return self._body


def _builds(monkeypatch):
    from whatifs import builds as BLD
    calls = []
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: calls.append((spec, kind)) or True)
    return calls


def test_m3_dead_youtube_signin_buys_no_repair(monkeypatch, setting):
    from whatifs import scenecut as SC, publish as PUB
    calls = _builds(monkeypatch)
    for k, v in (("SCENE_ON", "TRUE"), ("COMIC_ON", "TRUE")): setting(k, v)
    core.store().append("Specials", [{"id": "SC202701010000", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "vidLONG",
                                      "ts": "2027-01-01T09:00:00Z", "title": "A film"}])
    monkeypatch.setattr(core.requests, "post", lambda *a, **k: _Answer(400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."}))
    monkeypatch.setattr(PUB, "yt_status", lambda vid: core.google_access("yt"))      # the seller's answer, through the real sign-in code
    monkeypatch.setitem(core._gtok, "yt", {"v": "", "exp": 0})
    for day in DAYS:
        monkeypatch.setattr(core, "now_utc", lambda day=day: day)
        assert not SC.run("SC202701010000", day)["ok"]
        core.flush_log()
    said = [r["message"] for r in core.store().rows("Run_Log") if "the job broke" in r["message"]]
    assert len(said) == 3 and "invalid_grant" in said[0], said
    ED.start_monthly(now=DAYS[-1])
    assert calls == [], calls


@pytest.mark.parametrize("line", [
    "comic films: the job broke: RuntimeError: all models failed for script: Claude 400: Your credit balance is too low to access the Anthropic API",
    "episode failed: image credit is empty - top up fal.ai (reminder email sent); will retry next hour",
    "film judge: the run broke: RuntimeError: Gemini 429: RESOURCE_EXHAUSTED",
    "pre-flight FAILED: google sign-in: Google sign-in failed (400): invalid_grant",
    "tick crashed: Sheets busy after retries",
    "episode failed: monthly budget cap reached; no new paid model calls will be started",
])
def test_m3_outside_lines_buy_no_repair(monkeypatch, line):
    calls = _builds(monkeypatch)
    core.store().append("Run_Log", [{"ts": core.iso(d), "job": "special", "episode_id": "", "level": "ERROR", "message": line} for d in DAYS])
    ED.start_monthly(now=DAYS[-1])
    assert calls == [], calls


# ---- M8: the ideas still run out once three hit wishes are on the tab
import datetime as dt


def test_m8_shelf_does_not_run_dry_beside_three_hit_wishes(monkeypatch, setting):
    from whatifs import comicidea as CI, governor as G, demand as DM, setplan as SPL
    setting("COMIC_IDEAS_ON", "TRUE")
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "room")); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    start = dt.datetime(2027, 1, 1, 6, tzinfo=dt.timezone.utc)
    CI.file_wishes([{"wish": w, "hit": f"v{i}", "views": 100, "at": "2026-12-01"} for i, w in enumerate(("to fly over every wall", "to own a second sun", "to talk to the sea"))], start)
    films = 0
    for day in range(90):
        now = start + dt.timedelta(days=day)
        CI.weekly([], now)
        waiting = [(r, d) for r, d in CI.newest(CI.IDEA) if d.get("state") == "waiting"]
        if not waiting: continue
        r, d = waiting[-1]; films += 1
        SPL._row(CI.IDEA, r["id"], now, json=SPL._js(dict(d, state="taken")))
        SPL._row(CI.REC, f"SC{films:03d}", now, json=SPL._js({k: d.get(k) for k in ("title", "engine", "palette", "opening", "ending")}))
        if films >= 60: break
    assert films >= 60, f"the shelf ran dry after {films} films"


# ---- M15: one sheet too many lets a partial second answer replace every sheet
def test_M15_a_count_fault_keeps_the_sheets_that_were_right(setting):
    import copy
    from whatifs import paintplan as PP
    from tests.test_paintfilm_28dec import ANA_FIG, BEN_FIG, _sheet
    setting("PAINTED_ON", "TRUE")
    rows = [{"n": 1, "who": "ana", "place": "yard", "say": "I keep the gate.", "seen": "ana at the gate in the yard"},
            {"n": 2, "who": "ben", "place": "yard", "say": "Look at me.", "seen": "ben in the yard", "climax": True}]
    good = [_sheet("fig_ana", "figure", "ana", "Ana, a tall woman in a red coat", ANA_FIG),
            _sheet("fig_ben", "figure", "ben", "Ben, a short man in a blue coat", BEN_FIG),
            _sheet("place_yard", "place", "yard", "A yard with a gate", ["yard_as", "yard_changed", "yard_below", "yard_far"])]
    moves = [dict(_sheet(f"mv_{i}", "move", "ben", "Ben, a short man in a blue coat", [f"ben_{i}_{k}" for k in range(6)]), layout="six")
             for i in range(4)]                                     # one more than PAINT_MOVES_MAX (3)
    first = copy.deepcopy(good) + moves
    first[1]["look"] = ""                                           # and one ordinary fault on one sheet
    heard = []

    def ask(role, prompt, **kw):
        heard.append(prompt)                                        # the second time it does as it is told: the named sheet alone
        return {"sheets": copy.deepcopy(first if len(heard) == 1 else [good[1]])}
    got = [s["id"] for s in PP.sheets(rows, ask=ask)]
    assert "give back ONLY the sheets named here" in heard[1]
    assert {"fig_ana", "fig_ben", "place_yard", "mv_0"} <= set(got), got


# ---- M3: a crash that stops all paper writing is taken for a warning
import datetime as dt
from whatifs import core, enddates as ED


def test_m3_paper_writer_that_crashes_every_day_is_repaired(monkeypatch, setting):
    from whatifs import comicfilm as CF, builds as BLD
    calls = []
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind="tweak", **kw: calls.append((spec, kind)) or True)
    setting("COMIC_ON", "TRUE"); setting("COMIC_PAPERS_ON", "TRUE")
    def broken(): raise KeyError("step")      # a mistake of our own code, inside the job
    monkeypatch.setattr(CF, "_picked_up", broken)
    for d in (10, 11, 12):
        day = dt.datetime(2027, 1, d, 9, 0, tzinfo=dt.timezone.utc)
        monkeypatch.setattr(core, "now_utc", lambda day=day: day)
        assert CF.write_ahead(day)["written"] == 0
        core.flush_log()
    said = [r["message"] for r in core.store().rows("Run_Log") if "no paper was written ahead: KeyError" in r["message"]]
    assert len(said) == 3, said
    ED.start_monthly(now=day)
    assert len(calls) == 1 and calls[0][1] == "repair", calls


# ---- M15: after one unreadable answer money and a silent service no longer make the film wait
import pytest


@pytest.mark.parametrize("why", ["money", "away"])
def test_M15_waits_for_money_and_a_silent_service_after_an_unreadable_answer(setting, why):
    from whatifs import comicwrite as CW, paintplan as PP
    setting("PAINTED_ON", "TRUE")
    rows = [{"n": 1, "who": "ana", "place": "yard", "say": "I keep the gate.", "seen": "ana at the gate in the yard"}]
    then = CW.Held("money: Rs 90 spent is over Rs 100") if why == "money" else CW.Away("503")
    heard = []

    def ask(role, prompt, **kw):
        heard.append(prompt)
        if len(heard) == 1: return "no json here"
        raise then
    with pytest.raises(type(then)):
        got = PP.sheets(rows, ask=ask)
        print([s["id"] for s in got])


# ---- last_dot: the block on new ideas after a money stop lifts with the next day's dollar rate
import datetime as dt
from whatifs import core
from tests import test_comicfilm as TC
from tests.test_comicfilm import NOW as COMIC_NOW, paper      # noqa: F401 (the offline comic film)


@pytest.fixture
def comic_road(monkeypatch, setting, tmp_path):      # its own name, not an import's other name: the proof's serial runner knows fixtures by their def
    return TC.road.__wrapped__(monkeypatch, setting, tmp_path)


def test_last_dot_money_block_outlives_the_next_days_dollar_rate(comic_road, monkeypatch, setting):      # noqa: F811
    from whatifs import comicfilm as CF, storyvoice as SV, dollar as DOL
    setting("COMIC_DRAWER", "cutout"); setting("DOLLAR_DAILY_ON", "TRUE")
    DOL.daily(COMIC_NOW)                                      # today's rate is written
    speak = SV.speak
    def dear(st, ep, wd):
        core.cost("voice", "eleven", 1, 4.0, f"{ep}|short")      # the seller billed far more than planned: this film cannot finish
        return speak(st, ep, wd)
    monkeypatch.setattr(SV, "speak", dear)
    r = CF.run(COMIC_NOW); assert not r["ok"] and r["why"].startswith("money"), r
    for h in (1, 2): assert CF.run(COMIC_NOW + dt.timedelta(hours=h))["id"] == r["id"]      # K22-12: the paid film is kept and tried the cheaper ways, no other is begun
    assert CF.due(COMIC_NOW + dt.timedelta(hours=3)) == ""     # blocked, as the card says
    monkeypatch.setattr(DOL, "bank", lambda last: 92.4)  # next morning the bank says 0.2 rupees more
    DOL.daily(COMIC_NOW + dt.timedelta(days=1))
    assert CF.due(COMIC_NOW + dt.timedelta(days=1)) == "", "the next idea is paid for again, on the same budget"
    assert CF.current()["id"] == r["id"] and len(list(CF.papers())) == 1


# ---- last_story: the mend of the spine can hold a paid film over a description sentence
def test_last_story_a_description_that_says_the_title_twice_holds_no_film(tmp_path, setting):
    import json
    from whatifs import comicwrite as CW
    from tests.test_comicwrite import spine as base_spine
    setting("COMIC_DRAWER", "cutout"); setting("NEXT_FILM_ON", "TRUE")
    title = "Placeholder Title Words"
    sp = dict(base_spine(), title=title, desc_hook=[
        "This neutral filler sentence stands in the first place of the words under the film today.",
        "A second neutral filler sentence stands here so that the form of two sentences is kept."])
    reply = dict(sp, desc_hook=["This filler says " + title + " again, so that the check of these words refuses it.", sp["desc_hook"][1]])
    purse = CW.Purse("T_G4", spent=lambda ep: 0.0, keep=0.0, stop=9999.0)
    out = CW.mend_step(dict(sp), ["fix rule"], purse, lambda *a, **k: json.dumps(reply), CW.Book("T_G4", work=str(tmp_path)), title=title)
    assert not any(title.lower() in s.lower() for s in out.get("desc_hook") or [])


# ---- M15: a refused moment field becomes an empty place, shown alone
def test_M15_a_moment_field_made_plain_still_holds_its_being(setting):
    import copy
    from whatifs import paintplan as PP
    from tests.test_paintfilm_28dec import ANA_FIG, _sheet
    setting("PAINTED_ON", "TRUE")
    rows = [{"n": 1, "who": "ana", "place": "yard", "say": "I keep the gate.", "seen": "ana at the gate in the yard", "climax": True}]
    moment = dict(_sheet("m_yard", "place", "yard", "The yard at the gate", ["gate_hit", "gate_fall", "gate_rise", "gate_end"]), moment=True, beings=["ana"])
    for f in moment["fields"]:
        f["text"] = "ana strikes the gate, from below"
    moment["fields"][0]["text"] = "ana strikes the gate, blood on her knuckles, from below"
    sheets = [_sheet("fig_ana", "figure", "ana", "Ana, a tall woman in a red coat", ANA_FIG), moment,
              _sheet("place_yard", "place", "yard", "A yard with a gate", ["yard_as", "yard_changed", "yard_below", "yard_far"])]
    got = PP.sheets(rows, ask=lambda role, prompt, **kw: {"sheets": copy.deepcopy(sheets)})
    text = next(f["text"] for s in got for f in s["fields"] if f["name"] == "gate_hit")
    assert "ana" in text.lower() and "blood" not in text.lower(), text


# ---- M6: a film the door refused is announced as the coming film
def test_M6_a_refused_film_is_not_the_coming_film(setting):
    import datetime as dt, json
    from whatifs import comicfilm as CF, comicidea as CI, core, ladder as LAD, publicdoor as DOOR, setplan as SPL
    now = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc)
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); setting("NEXT_FILM_ON", "FALSE"); setting("PAUSED", "FALSE")
    own = {"claim": "First claim.", "ask": "First ask?"}; refused = {"claim": "Refused claim.", "ask": "Refused ask?"}
    core.store().append("Specials", [
        {"id": "F1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yF1", "title": "n", "ts": core.iso(now - dt.timedelta(days=1)), "posted": core.iso(now - dt.timedelta(days=1))},
        {"id": "F2", "kind": "setfilm", "format": "comic", "status": DOOR.NO_VERDICT, "title": "n", "ts": core.iso(now)}])
    for fid, dare in (("F1", own), ("F2", refused)): SPL._row(CI.REC, fid, now, title="n", json=json.dumps({"id": fid, "dare": dare}))
    DOOR.record("F2", "fail", {"why": "x"})      # the door's judge said no: comicfilm._film closes the paper, the row stays HELD for good
    assert CF.unsent(now) is None
    text = LAD._long_question({"id": "F1", "title": "n"})
    assert "Refused" not in text and "First claim." in text, text


# ---- M1: a usual 500 s film of 2027 loses both masters while the third thumbnail is bought
import datetime as dt

from tests.test_paintfilm_28dec import road, clean_paint      # noqa: F401 (fixtures)


def test_m1_a_usual_500_s_film_of_2027_keeps_its_two_masters(road, setting, monkeypatch):
    import time_machine
    from whatifs import comicfilm as CF
    from tests import test_realwalk_28dec as RW
    left, real = [], CF._left_out
    monkeypatch.setattr(CF, "_left_out", lambda p, name, say=True: (left.append(name), real(p, name, say))[1])      # only listened to
    with time_machine.travel(dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc), tick=True):
        # 1 Jan 2027: under the live stop of a film, Rs 1,500 (tests/test_january_1jan.py); since the told road and the teller's readers the old default of Rs 450 no longer holds such a film at January's prices
        assert RW._film_walk(road, lambda k, v: setting(k, "1500" if k == "COMIC_FILM_MAX_INR" else v), monkeypatch, 500.0, paid=[]) == "film done"      # the whole film on the real road
    assert not [x for x in left if "master" in x], left


# ---- M4: a refused second ask puts a safe stand-in shot over a painted one
import copy

from tests.test_paintfilm_28dec import FakePaintAsk, GOOD_SHEETS, clean_paint      # noqa: F401 (fixtures)
from tests.test_painted_audit_3 import painted      # noqa: F401 (fixture)


def test_m4_a_refused_second_ask_never_puts_a_safe_shot_over_a_painted_one(painted, setting, monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, paintfilm as PF, paintplan as PP
    setting("PAINTED_ON", "TRUE"); setting("COMIC_FILM_MAX_INR", "450")
    sheets = copy.deepcopy(GOOD_SHEETS["sheets"])
    for s in sheets: s["ready"] = True
    fields = {f["name"]: {"pic": f["name"] + ".png", "points": {}} for s in sheets for f in s["fields"]}
    n = 30
    lines = [{"who": "Ana", "place": "yard", "say": f"Line {i} of the yard."} for i in range(n)]
    script = {"drawer": "stage", "rows": [], "lines": lines, "painted": {"sheets": sheets, "fields": fields, "shots": [], "plans": []}}
    v = {"clock": [(i * 3.0, i * 3.0 + 3.0) for i in range(n)], "seconds": n * 3.0}
    had = [0.0]
    monkeypatch.setattr(CF, "_had", lambda fid: had[0])
    assert PF.prepare(painted, script, v, str(tmp_path), ask=FakePaintAsk())
    named = 20
    at = next(i for i, s in enumerate(script["painted"]["shots"]) if named + 1 in s["lines"])
    old = copy.deepcopy(script["painted"]["shots"][at])

    class Bad(FakePaintAsk):      # the named line comes back with a picture no sheet holds; the money is then gone
        def __call__(self, role, prompt, **kw):
            got = super().__call__(role, prompt, **kw)
            for s in got["shots"]:
                if named + 1 in s["lines"]: s["layers"] = [{"place": "no_such_field"}]
            had[0] += 1000.0 if len(self.calls) else 0.0
            return got
    had[0] = 450.0 - CF.rest_inr(painted, "check") - PF._ask_most(PP.SHOTS_STEP, sheets) - 0.5
    ask = Bad()
    PF.replan(painted, script, [named], words=["brighter"], v=v, wd=str(tmp_path), ask=ask)
    assert ask.calls == ["paint_shots"], ask.calls      # one ask fitted, the second was refused for money
    new = script["painted"]["shots"][at]
    assert not new.get("safe") and new["layers"] == old["layers"], new


# ---- M4: the writing price is halved twice after three half-price films
import pytest

from tests.test_halfprice_26dec import seller      # noqa: F401 (fixture)


def test_m4_three_half_price_films_do_not_halve_the_reckoned_writing_price_twice(seller, setting, monkeypatch, tmp_path):
    from tests import test_halfprice_26dec as HP
    from whatifs import comicwrite as CW, core, costguard as CG
    setting("STORY_HALF_PRICE_ON", "TRUE"); setting("BATCH_ON", "TRUE")
    for out in range(1000, 400000, 250):      # an answer whose full price is the spine's guess
        if HP.full_inr(2000, out) >= CW.STEP_INR["spine"]: break
    monkeypatch.setitem(HP.USAGE, "output_tokens", out)
    ahead = lambda: next(x for x in CG.paid_steps("long", ahead=True) if x["key"] == "writing_spine")["inr"]
    for ep in ("SC1", "SC2", "SC3"):
        HP.through(tmp_path, seller, ep=ep)
    paid = [float(r["inr"]) for r in HP.books("SC1") if r["basis"] == "measured_batch" and str(r["role"]).split(":")[-1] == "story_writer"]
    assert paid[0] == pytest.approx(HP.full_inr(2000, out) * 0.5, rel=0.02)      # the spine's order, billed at half
    assert ahead() == pytest.approx(paid[0], rel=0.05), (ahead(), paid[0], CW.usual("spine"))


# ---- M6: failed tries of the ordinary Shorts eat the earned extra Shorts
def test_M6_failures_before_the_extras_do_not_eat_them(monkeypatch):
    import datetime as dt, json
    from whatifs import core, follow7 as F7, publish as PUB, scenecut as SC, setplan as SPL
    now = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); day = dt.timedelta(days=1)
    core.set_setting("SCENE_ON", "TRUE"); core.set_setting("SCENE_SHORTS", "2")
    core.store().append("Specials", [{"ts": core.iso(now - 30 * day), "id": "F1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yF1", "title": "n"}])
    monkeypatch.setattr(SC, "films", lambda now=None: [{"id": "F1", "yt_id": "yF1", "title": "n", "ts": core.iso(now)}])
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    SPL._row(F7.KIND, "F1", now, json=json.dumps({"began": "2027-01-18", "days": [["2027-01-18", 100], ["2027-01-19", 250]], "best": 150, "ended": False}))
    bad = lambda i, d: {"ep": f"SHx{i}", "at": core.iso(now - d * day), "failed": "no"}
    good = lambda i, d: {"ep": f"SH{i}", "at": core.iso(now - d * day)}
    SPL._row(SC.KIND, "F1", now, json=json.dumps({"made": [bad(1, 9), good(1, 8), bad(2, 6), good(2, 5)], "now": None, "plan": [], "no": ""}))
    assert F7.extra("F1") == 1 and SC.due(now) == "F1"


# ---- M6: one lost answer at a follow's end loses the owner's card for good
def test_M6_the_follow_card_survives_one_lost_answer(monkeypatch, setting):
    import datetime as dt, json
    from whatifs import comicidea as CI, core, follow7 as F7, publish as PUB, setplan as SPL
    now = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); day = dt.timedelta(days=1)
    core.store().append("Specials", [{"id": "F1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yF1", "title": "n", "ts": core.iso(now - 9 * day), "posted": core.iso(now - 9 * day)}])
    SPL._row(CI.REC, "F1", now - 9 * day, title="n", json=json.dumps({"id": "F1"}))
    calls = []
    def status(vid):
        calls.append(vid)
        if len(calls) == 1: raise ConnectionError("reset")
        return "public"
    monkeypatch.setattr(PUB, "yt_status", status)
    for i, views in enumerate((20000, 30000, 30000, 30000, 30000)): F7.tick([], {"yF1": views}, now + i * day)
    assert [r for r in core.store().rows("Owner_Actions") if "was followed for" in str(r.get("text"))], "the card never came"


# ---- first14_F9_only: the last chapter may still be under ten seconds
def test_first14_F9_only_the_last_chapter_lasts_ten_seconds_too(setting):
    from whatifs import comicfilm as CF
    setting("CLICK_RULES_ON", "TRUE")
    starts = [0.0, 20.0, 40.0, 60.0, 94.0]; end = 100.0
    clock = {"words": [{"t0": s, "t1": s + 1.0} for s in starts] + [{"t0": end - 1.0, "t1": end}], "lines": [{"first": i, "last": i} for i in range(len(starts) + 1)]}
    got = CF.chapters({"chapters": [{"name": f"c{i}", "line": i} for i in range(len(starts))]}, clock)
    t = [c[0] for c in got] + [end]
    assert len(got) >= 3 and all(b - a >= 10.0 for a, b in zip(t, t[1:])), got


# ---- M2: falling snow or running water counts a standing being as flying or running
import pytest
import tests.test_realwalk_28dec      # noqa: F401 (read while the real checker stands: it keeps the real prices of its looks)


@pytest.mark.parametrize("seen", ["hero waits, falling snow all round", "running water under the bridge", "hero stands. Flying sparks fill the night"])
def test_M2_weather_and_water_do_not_make_a_standing_being_fly_or_run(setting, seen):
    from whatifs import paintplan as PP
    setting("PAINTED_ON", "TRUE")
    sheets = [{"id": "fig_hero", "kind": "figure", "of": "hero", "fields": [{"name": "hero_stand", "text": "hero standing tall"}]},
              {"id": "face_hero", "kind": "faces", "of": "hero", "fields": [{"name": "hero_face", "text": "hero face close"}]},
              {"id": "yard", "kind": "place", "of": "yard", "fields": [{"name": "yard", "text": "the yard"}]}]
    rows = [{"n": i, "who": "", "place": "yard", "say": "So it goes.", "seen": s} for i, s in ((1, seen), (2, "hero face"), (3, seen))]
    stand = {"alive": "hero_stand", "size": "whole", "at": "centre"}
    shots = [{"n": n, "secs": 2, "camera": c, "words": "", "hits": [], "layers": [{"place": "yard"}, l]}
             for n, c, l in ((1, "push", stand), (2, "still", {"face": "hero_face", "speaks": False}), (3, "pull", dict(stand)))]
    assert not [f for f in PP.shot_faults(shots, rows, sheets) if "shown the same way" in f]
