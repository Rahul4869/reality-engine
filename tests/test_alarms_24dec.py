"""HE HEARS THE TRUTH, ONCE (24 Dec 2026, the first watched lives): a lost story film is never a green job, one matter is one card, what heals by itself is no push, and a Sheet put back from its backup pays and posts nothing twice. Offline stand-ins only."""
import copy, datetime as dt, json, os, re, subprocess, sys
import pytest, requests
from whatifs import cli, core, governor as G, notify as NT, publish as PUB, release as REL, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST, storyvoice as SV
from tests.test_story_run import NOW, go, quick, road      # noqa: F401 - fixtures
from tests.channel_mark import mark_our_channel

@pytest.fixture(autouse=True)
def before_the_law(monkeypatch):
    """These tests were written for each kind's roads of before (MESSAGES_FEW_ON FALSE) and the morning message (DAILY_BRIEF_ON TRUE). Since 1 Jan 2027 (item 1882) the law of few messages ships: tests/test_messages_1jan.py."""
    for k, v in (("MESSAGES_FEW_ON", "FALSE"), ("DAILY_BRIEF_ON", "TRUE")): monkeypatch.setitem(core.DEFAULTS, k, (v, *core.DEFAULTS[k][1:]))


H = lambda n: dt.timedelta(hours=n)
REAL_NOW = dt.datetime.now(dt.timezone.utc).isoformat()      # the page is drawn by the real clock: a stamp of 25 December turned this test red three hours later (25 Dec 2026)
CARDS = lambda kind=None: [r for r in core.store().rows("Owner_Actions") if kind is None or r.get("kind") == kind]

def _ours(*a, **k): return {}["a word nobody wrote"]                     # a mistake of our own code: KeyError


# ------------------------------------------------------------------ 1: green does not mean made
@pytest.fixture
def job(quick, monkeypatch, tmp_path):
    """The job that makes the Shorts, as special.yml runs it: it asks for the record of a crash."""
    p = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(p)); monkeypatch.setitem(core.JOB, "name", "special"); core.FAULTS.clear(); yield p; core.FAULTS.clear()

def test_a_film_our_own_code_lost_leaves_the_record_that_turns_the_job_red_and_he_gets_no_card(job, monkeypatch):
    monkeypatch.setattr(STR, "film", _ours); r = go(); said = job.read_text(encoding="utf-8")
    assert not r["ok"] and "KeyError" in said and re.findall(r'File "[^"]*?/?whatifs[/\\]storyrun\.py"', said) and not CARDS("slot_skipped"), (r, CARDS())
    assert [x for x in core.store().rows("Specials") if x["id"] == r["id"]][0]["status"].startswith("FAILED")

def test_the_whole_command_ends_as_before_and_the_workflow_looks_for_that_very_file(job, monkeypatch, capsys):
    monkeypatch.setattr(STR, "film", _ours); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "short", "--force"]); cli.main(); assert job.exists()
    yml = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "special.yml"), encoding="utf-8").read()
    assert "WI_CRASH_FILE: last_error.txt" in yml and "if: hashFiles('last_error.txt') != ''" in yml and "exit 1" in yml

def test_two_films_lost_by_one_fault_are_one_fault_for_the_repair_bot(job, monkeypatch):
    import hashlib
    sig = lambda: hashlib.md5(re.sub(r"\d+", "", job.read_text(encoding="utf-8")[-600:]).encode()).hexdigest()      # tools/repair.py's own rule
    monkeypatch.setattr(STR, "film", _ours); go(); a = sig(); go(now=NOW + H(48)); assert sig() == a

CPE = subprocess.CalledProcessError
OUT = {      # what stops the film -> (where it stops, what is raised, in whose code, the line he gets about it)
    "a seller says no": (STR, "film", RuntimeError("clip: 404 - nothing billed"), "whatifs", "outside"), "the network": (STR, "film", requests.ConnectionError("gone"), "requests", "outside"),
    "ffmpeg was killed": (STR, "film", CPE(-9, ["ffmpeg", "-y"]), "lib", "outside"), "its words are too long": (SV, "speak", ST.Held("its words need 80.0 s"), "whatifs", "story"),
    "no room for an order": (STR, "film", G.NoRoom("no room"), "whatifs", "money")}

def _stops(e, tmp_path, house):
    """A step that raises `e` from a file of that house: where a fault began is read from its own line."""
    d = tmp_path / house; d.mkdir(exist_ok=True); f = d / "made_up.py"; f.write_text("def stop(*a, **k):\n    raise E\n", encoding="utf-8"); ns = {"E": e}; exec(compile(f.read_text(encoding="utf-8"), str(f), "exec"), ns); return ns["stop"]

@pytest.mark.parametrize("what", OUT)
def test_what_something_outside_stopped_stays_green_and_is_one_card_for_all_the_films_it_stops(job, monkeypatch, tmp_path, what):
    mod, where, e, house, says = OUT[what]; was = getattr(mod, where); monkeypatch.setattr(mod, where, _stops(e, tmp_path, house)); go(); go(now=NOW + H(48)); c = CARDS("slot_skipped")
    assert not job.exists() and len(c) == 1 and STR.LOST[says] in c[0]["text"] and c[0]["dedupe_key"] == f"special|lost|{says}" and "Nothing for you to do" in c[0]["text"], (c, job.exists() and job.read_text(encoding="utf-8"))
    monkeypatch.setattr(mod, where, was); assert go(now=NOW + H(96))["ok"] and CARDS("slot_skipped")[0]["status"] == "ANSWERED"      # a Short is made again: the line leaves by itself

def test_a_mistake_of_ours_that_reads_like_a_seller_who_brought_nothing_is_no_sellers_fault(job, monkeypatch, tmp_path):
    """The makers keep every error to themselves (storypics._buy): a broken order of ours was told to him as "the seller did not deliver", for ever."""
    held = _stops(SP.Held(f"{SH.WAITS}: its clips did not all come"), tmp_path, "whatifs")
    def make(*a):
        try: _ours()
        except Exception as e: core.log(f"the stand-in maker gave no mp4 for 3 ({e})", "WARN")
        held()
    monkeypatch.setattr(SP, "make", make); r = go(); assert r["held"] and "KeyError" in job.read_text(encoding="utf-8") and not CARDS("slot_skipped"), CARDS()
    core.FAULTS.clear(); job.unlink(); monkeypatch.setattr(SP, "make", held); r = go(now=NOW + H(48)); assert r["held"] and not job.exists() and "The seller of our moving pictures did not deliver" in CARDS("slot_skipped")[0]["text"]

def test_a_finished_film_our_own_check_could_not_measure_is_a_fault_of_the_code_too(job, monkeypatch):
    from whatifs import filmjudge as FJ
    monkeypatch.setattr(FJ, "measures", _ours); bad, _found = STR.seen({"path": "x.mp4"}, "s", "SH1"); assert "could not be measured" in bad and STR._broke("SH1") and "KeyError" in job.read_text(encoding="utf-8")

@pytest.mark.parametrize("stop, card", [("the judge is away", None), ("the engine is paused", None), ("the story is refused", "story"), ("no time is left", "time")])
def test_every_other_end_is_green_and_he_hears_of_it_only_when_a_film_is_lost(job, monkeypatch, tmp_path, stop, card):
    from whatifs import manage
    if stop == "the judge is away": monkeypatch.setattr(ST, "story", _stops(ST.Unjudged({"title": "x"}), tmp_path, "whatifs"))
    if stop == "the story is refused": monkeypatch.setattr(ST, "story", _stops(ST.Held("the writer's answer could not be read twice"), tmp_path, "whatifs"))
    if stop == "the engine is paused": monkeypatch.setattr(manage, "paused", lambda *a, **k: True)
    if stop == "no time is left": monkeypatch.setattr(SH, "time_left_min", lambda *a: 3.0)
    r = go(); assert not r["ok"] and not job.exists() and [c["dedupe_key"] for c in CARDS("slot_skipped")] == ([f"special|lost|{card}"] if card else []), (r, CARDS())


# ------------------------------------------------------------------ 2: one matter, one card
import time_machine
from tests.test_v12_owner import _alarms_told, _mailbox, _window, _wire
T0 = dt.datetime(2026, 12, 25, 4, 0, tzinfo=dt.timezone.utc)      # Fri 25 Dec, 9:30 in the morning, India time
at = lambda h: time_machine.travel(T0 + H(h), tick=False)
WRONG = "pipeline_stop|channel_same"; SAID = "The new YouTube key opens the same channel as the old one, so no film is sent. Make the YouTube key again and pick the new channel at its sign-in."

@pytest.fixture
def his(monkeypatch, setting):
    """What reaches him, recorded: the pushes and the mails. No question of the pipeline's own stands open."""
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PHONE_SHAPE_ON", "TRUE")): setting(k, v)
    b = _wire(monkeypatch); m = _mailbox(monkeypatch); _window(False); return type("His", (), {"pushes": b, "mails": m, "say": staticmethod(lambda: json.dumps(b[-1]) if b else "")})

def _day_by_day(days, stands, key=WRONG, text=SAID, every=6):
    """The detector fires at every tick while the matter lasts; the tick's own round of the alarms runs behind it. Returns the hours at which he was pushed."""
    got = []
    for h in range(0, days * 24, every):
        with at(h):
            n = len(_alarms_told())
            if stands(h): NT.send("pipeline_stop", text, tier="now", urgent=True, dedupe_key=key)
            else: NT.close_key(key, "it is over")
            NT.alarm_retry()
            if len(_alarms_told()) > n: got.append(h)
    return got

def test_a_stop_that_lasts_a_month_is_one_push_one_reminder_after_three_days_and_one_a_week(his):
    got = _day_by_day(30, lambda h: True); days = [round(h / 24) for h in got]
    assert days == [0, 3, 10, 17, 24] and len(his.mails) == 1 and len(CARDS("pipeline_stop")) == 1 and int(CARDS("pipeline_stop")[0]["count"]) == 120, (days, his.mails)

def test_it_closes_by_itself_and_the_next_stop_is_a_new_one_told_at_once(his):
    got = _day_by_day(8, lambda h: h < 30 or h >= 120); a, b = CARDS("pipeline_stop")
    assert got == [0, 120] and a["status"] == "ANSWERED" and a["answer"].startswith("done: ") and b["status"] == "OPEN", (got, a, b)

def test_what_he_has_seen_does_not_come_back_the_next_tick_as_a_new_card(his):
    with at(0): NT.answer(NT.send("pipeline_stop", SAID, dedupe_key=WRONG), "SEEN")
    for h in (6, 12, 30, 48, 66):
        with at(h): NT.send("pipeline_stop", SAID, dedupe_key=WRONG); NT.alarm_retry()
    assert len(his.pushes) == 1 and len(his.mails) == 1 and [c["status"] for c in CARDS("pipeline_stop")] == ["ANSWERED"], CARDS()
    with at(73): NT.send("pipeline_stop", SAID, dedupe_key=WRONG)
    c, = CARDS("pipeline_stop"); assert c["status"] == "OPEN" and len(his.pushes) == 2 and "since" in his.say()      # it still lasts: the reminder, on the same card
    with at(74): NT.answer(c["id"], "SEEN")
    with at(74 + 24 * 5): NT.send("pipeline_stop", SAID, dedupe_key=WRONG)      # nobody fired for days: the matter was over, this is another stop
    assert len(CARDS("pipeline_stop")) == 2 and len(his.pushes) == 3

def test_a_stop_that_is_mailed_by_its_sender_is_mailed_no_more_often_than_it_is_said(his, setting):
    from whatifs import episode as EP
    for d in range(12):
        with at(24 * d): EP._preflight_mail("the image key is missing"); NT.alarm_retry()
    assert len(CARDS("pipeline_stop")) == 1 and len(_alarms_told()) == 3 and len(his.mails) == 3, (his.mails, len(_alarms_told()))

def test_new_videos_not_started_is_one_matter_whatever_the_figures_in_its_reason(his, monkeypatch, setting):
    from whatifs import manage as MG, publicdoor as PD, episode as EP
    n = [100]; monkeypatch.setattr(PD, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(G, "can_start_episode", lambda *a, **k: (False, f"the reserve holds Rs {n[0]:,}")); monkeypatch.setattr(G, "start_reason", lambda why: "other")
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, "")); src = open(MG.__file__, encoding="utf-8").read()
    k = [m for m in re.findall(r'pipeline_stop\|start\|[^\n]+', src)]; assert k and "0-9" in k[0], k      # the figures leave the key before it is made

SENDERS = lambda: {(os.path.basename(p), m) for p in __import__("glob").glob("whatifs/**/*.py", recursive=True) + ["tools/repair.py"]
                   for m in re.findall(r'dedupe_key=f?"((?:pipeline_stop\||norow\||upbad\||upunknown\|)[^"{]*)', open(p, encoding="utf-8").read())}

def test_every_stop_has_its_own_name_and_says_what_goes_on_and_only_a_full_stop_is_called_production_stopped():
    from whatifs import builds, silence, release
    keys = {m for _p, m in SENDERS()} - {"pipeline_stop|"} | {"pipeline_stop|torn|SCF1", "pipeline_stop|files|SCF1"} | {      # a key whose first word is a name in the code (ownfilm._card) stands here with its two words
        builds.REFUSED_KEY + "special.yml", silence.KEY, release.WAIT_KEY + "2026-12-25T00:00:00Z", "pipeline_stop|stall|never"} | {f"pipeline_stop|channel_{w}" for w in ("same", "none", "unnamed", "stranger")}
    assert len(keys) >= 18, keys
    for k in sorted(keys):
        s = NT.stand({"kind": "pipeline_stop", "dedupe_key": k, "text": "x"}); head = NT.headline({"kind": "pipeline_stop", "dedupe_key": k})
        assert s and len(head) <= 24 and (head == "Production stopped") == k.startswith("pipeline_stop|films_wait|"), (k, head)
        assert s[2] or k.startswith(("pipeline_stop|films_wait|", "pipeline_stop|silence", "pipeline_stop|main|")), k      # these three say it in their own words
    assert NT.name("pipeline_stop") != "Production stopped" and NT.headline({"kind": "kids_flag"}) == NT.name("kids_flag")

def test_a_stop_of_one_part_says_so_on_every_screen(his):
    from whatifs import dash as D, plain as PL, wa as WA
    with at(0): NT.send("pipeline_stop", SAID, dedupe_key=WRONG); c, = CARDS("pipeline_stop")
    shown = [his.say(), NT.phone(c), json.dumps(PL.words(c)), json.dumps(D._need_row(c)), json.dumps(WA._alarm_list([c])), NT._email_body(c)]
    assert all("Production stopped" not in x and "no new videos are made" not in x for x in shown), shown
    assert all("films are still made" in x for x in shown[:4] + shown[5:]) and "Films wait to go up" in shown[0] and "Films wait to go up" in shown[4], shown

@pytest.fixture
def quiet_brief(his, monkeypatch):
    """The morning message with no other card open; its mail's subject as his inbox shows it."""
    from whatifs import digests as DG, publish as PUB
    subj = []; monkeypatch.setattr(PUB, "email", lambda s, h, kind="essential": subj.append((PUB.email_mime("x@example.com", s, h)["Subject"], h)) or True)
    monkeypatch.setattr("whatifs.dash.low_rows", lambda: [])
    return type("B", (), {"subj": subj, "send": staticmethod(lambda kind="daily", now=None: DG.send(kind, now=now) and subj[-1]), "head": staticmethod(DG.head)})

@pytest.mark.parametrize("kind", ["daily", "weekly"])
def test_no_brief_says_no_action_needed_while_a_card_waits_for_him_and_it_names_that_card_first(quiet_brief, kind):
    b = quiet_brief
    with at(0): s, _h = b.send(kind); assert s == f"[Reality Engine] No action needed: {kind} brief" and "Needs you: 0" in b.head(kind)
    with at(1): NT.send("pipeline_stop", SAID, dedupe_key=WRONG)
    with at(2):
        s, h = b.send(kind); assert "No action" not in s and s == f"[Reality Engine] Needs you: Films wait to go up - {kind} brief", s
        top = b.head(kind).splitlines(); assert "Needs you: 1" in top[1] and "Films wait to go up" in top[1], top      # right under the date, before every figure
        assert ">Needs you<" in PUBH(s, h) and "No action" not in PUBH(s, h)

def PUBH(s, h):
    from whatifs import publish as PUB
    return PUB.email_html(s.replace("[Reality Engine] ", ""), h)

def test_the_digest_too_and_the_page_too(quiet_brief, his):
    from whatifs import dash as D
    with at(0): NT.digest(force=True); assert "No action needed: Fri 25 Dec digest" in quiet_brief.subj[-1][0]
    with at(1): NT.send("pipeline_stop", SAID, dedupe_key=WRONG); NT.digest(force=True); assert "Needs you: Films wait to go up - Fri 25 Dec digest" in quiet_brief.subj[-1][0], quiet_brief.subj[-1][0]
    n, = D._needs_list(True); assert n["title"] == "Films wait to go up" and n["verbs"] and "films are still made" in n["leave"]      # it stands in "Needs you", never under "Nothing needs you"

def test_the_first_line_of_the_page_names_the_card_that_waits_and_a_young_alarm_is_no_problem(his, monkeypatch, setting, tmp_path):
    from whatifs import dash as D
    from tests.test_v12_owner_face import _render
    monkeypatch.setattr("whatifs.dash.low_rows", lambda: []); monkeypatch.setattr("whatifs.settle.settled", lambda row: "")
    def home(name, **over): h = _render(dict(json.loads(json.dumps(D.build_snapshot(), default=str)), generated_at=REAL_NOW, health={"last_runs": [{"ok": True, "wf": "tick", "ago": "1 h"}], "expiring": [], "read": "ok"}, balances={"rows": []}, **over), tmp_path, name); return re.sub(r"<[^>]+>", " ", h["home"] + h["settled"])
    with at(0): NT.send("org_watchdog", "The pipeline's own watchdog has not run for 13 hours.", dedupe_key="org_watchdog|x"); h = home("young"); assert "PROBLEM" not in h and "has not run for 13 hours" in h, h[:600]      # on the page, never as a fault of the whole
    with at(1): NT.send("expiry", "Your key ends on 3 Jan.", [("Done", "RENEWED")], dedupe_key="expiry|x|3"); h = home("asks"); assert "NEEDS YOU" in h and "First: Something expires soon" in h, h[:600]
    with at(2): NT.send("pipeline_stop", SAID, dedupe_key=WRONG); h = home("stop"); assert "PROBLEM" in h and "Films wait to go up - read it below" in h and "Nothing needs you" not in h and "Production stopped" not in h, h[:600]

def test_a_stop_that_asks_nothing_of_him_is_not_counted_as_needing_him(quiet_brief):
    with at(0): NT.send("pipeline_stop", "2 finished Shorts have waited for more than a day. Nothing for you to do.", default="they are sent again by themselves", dedupe_key="pipeline_stop|films_wait|2026-12-24T00:00:00Z")
    with at(1): assert NT.waiting() == [] and "No action needed" in quiet_brief.send()[0] and "Production stopped" in quiet_brief.head()

def test_the_evening_list_is_not_a_second_push_of_an_alarm(his):
    from whatifs import digests as DG
    with at(9): NT.send("pipeline_stop", SAID, dedupe_key=WRONG); n = len(his.pushes)
    for h in (9.1, 33, 57, 81):
        with at(h): DG.needs_tick()
    assert len(his.pushes) == n


def _youtube_says(monkeypatch, code, cid="UC-ours"):
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: type("R", (), {"status_code": code, "json": staticmethod(lambda: {"items": [{"id": cid}]})})())

@pytest.mark.parametrize("key,code,cid", [("yt_signin", 401, "UC-ours"), ("wrong_channel", 200, "UC-other")])
def test_a_key_that_youtube_refuses_is_told_at_once_and_its_card_closes_by_itself_once_our_channel_answers(his, monkeypatch, setting, key, code, cid):
    """Refused is not mute: a 401 heals only by his hand. Both cards stayed open for ever after he had made the key again."""
    import hashlib
    monkeypatch.setenv("G_REFRESH_YT", "new"); setting("YT_CHANNEL_MARK", hashlib.sha256(b"UC-ours").hexdigest()[:16]); monkeypatch.setattr(REL, "shut_out", lambda now=None: ["SH1"]); monkeypatch.setattr(PUB, "channel_who", lambda: "another channel")
    with at(0): _youtube_says(monkeypatch, code, cid); PUB.channel_check(); assert [c["dedupe_key"] for c in CARDS("pipeline_stop")] == ["pipeline_stop|" + key] and len(his.pushes) == len(his.mails) == 1, CARDS()
    with at(24): PUB.channel_check(); assert len(his.pushes) == 1 and len(NT.waiting()) == 1
    with at(48): _youtube_says(monkeypatch, 200); PUB.channel_check(); assert CARDS("pipeline_stop")[0]["status"] == "ANSWERED" and NT.waiting() == [] and len(his.pushes) == 1

def test_a_youtube_that_gives_no_answer_waits_a_day_on_the_dashboard(his, monkeypatch, setting):
    monkeypatch.setenv("G_REFRESH_YT", "new"); setting("YT_CHANNEL_MARK", "x" * 16); monkeypatch.setattr(REL, "shut_out", lambda now=None: ["SH1"])
    with at(0): _youtube_says(monkeypatch, 503); PUB.channel_check(); assert [c["dedupe_key"] for c in CARDS("pipeline_stop")] == ["pipeline_stop|channel_mute"] and his.pushes == his.mails == []

# seen in the first life with these rules (14 days, 24 Dec 2026): one ask came five times on one day - its own mail, the morning, the evening's push, its mail and the digest
EVE = lambda d: 10.5 + 24 * d      # 20:00 in India
ASK = lambda kind, **k: NT.send(kind, "Two keys have no end date on record. Look them up.", [("Done", "OK")], default="it is asked once, never again", **k)

@pytest.fixture
def evening(his, monkeypatch, setting):
    from whatifs import digests as DG
    setting("NEEDS_HOUR_IST", "19"); setting("NEEDS_SAID", ""); setting("NEEDS_SENT", ""); monkeypatch.setattr("whatifs.dash.low_rows", lambda: []); monkeypatch.setattr("whatifs.dash._balance_rows", lambda: []); return DG

def test_a_card_that_had_its_own_message_is_not_told_again_by_the_evening_list(his, evening):
    with at(EVE(0) - 9): ASK("token_undated", tier="week", dedupe_key="a"); ASK("month_card", tier="now", dedupe_key="b")
    with at(EVE(0) - 9): told, = CARDS("month_card"); assert told["delivered_at"] and {r["kind"] for r in NT.waiting()} == {"token_undated", "month_card"}, CARDS()
    core.store().update("Owner_Actions", "id", CARDS("token_undated")[0]["id"], {"status": "ANSWERED"}); n = len(his.pushes), len(his.mails)
    with at(EVE(0)): assert evening.needs_tick() is False and (len(his.pushes), len(his.mails)) == n      # only the one he had this morning is open
    with at(EVE(1)): ASK("token_undated", tier="week", dedupe_key="c"); assert evening.needs_tick() is True      # a new one is

def test_on_a_digest_evening_the_list_is_one_mail_not_two(his, evening):
    with at(EVE(0)): ASK("token_undated", tier="week", dedupe_key="a"); NT.digest(force=True); assert evening.needs_tick() is True and len(his.mails) == 1 and len(his.pushes) == 1, his.mails
    with at(EVE(1)): ASK("token_undated", tier="week", dedupe_key="b"); assert evening.needs_tick() is True and len(his.mails) == 2 and len(his.pushes) == 2      # no digest today: its own mail

def test_an_open_alarm_in_the_morning_line_is_never_cut_inside_a_word_and_never_says_its_name_twice(quiet_brief):
    with at(1): NT.send("pipeline_stop", "Nothing has gone public since Sat 26 Dec: 3 Shorts were tried and none came out: it did not pass these checks: the film judge's own look at the film. Nothing for you to do yet.", dedupe_key="pipeline_stop|silence")
    with at(2): line, = [x for x in quiet_brief.head("daily").splitlines() if x.startswith("ALARM open")]
    assert line == "ALARM open: Nothing has gone public since Sat 26 Dec: 3 Shorts were tried and none came out: it did not pass these checks: the..." and len(line) <= 132, line

def test_the_date_beside_the_first_card_is_that_cards_own_or_names_the_other(quiet_brief):
    with at(1): NT.send("pipeline_stop", SAID, dedupe_key=WRONG); ASK("token_undated", tier="week", dedupe_key="a", expires_h=48)
    with at(2): top = quiet_brief.head("daily").splitlines()[1]
    assert "first: Films wait to go up" in top and "(the first closes" not in top and '("A key has no end date" closes on' in top, top
    core.store().update("Owner_Actions", "id", CARDS("pipeline_stop")[0]["id"], {"status": "ANSWERED"})
    with at(3): top = quiet_brief.head("daily").splitlines()[1]; assert "first: A key has no end date (the first closes on" in top, top

def test_an_undated_key_heads_one_morning_and_then_the_weekly_message_alone(quiet_brief):
    """Duet job 64 (25 Dec 2026): "A key has no end date" stood at the head of the morning message six days running."""
    with at(1): ASK("token_undated", tier="week", dedupe_key="a", expires_h=168)
    said = lambda n, kind: next((l for l in quiet_brief.head(kind).splitlines() if l.startswith("Needs you")), "")
    with at(2): assert "A key has no end date" in said(2, "daily")
    for n in (26, 74, 122):
        with at(n): assert said(n, "daily") == "Needs you: 0" and "Needs you" not in NT.mail_subject("morning"), n
    with at(74): assert "A key has no end date" in said(74, "weekly") and [r["kind"] for r in NT.waiting()] == ["token_undated"]      # it stands on his page all the while
    with at(74): ASK("month_card", tier="now", dedupe_key="b"); s = said(74, "daily"); assert s.startswith("Needs you: 1 - first: ") and "key" not in s, s

def test_kept_shorts_that_ask_nothing_of_him_are_no_mail_beside_the_morning_line(his, monkeypatch, setting):
    from tests.test_mend_11dec import _kept_rows, _rp_on
    _rp_on(setting); setting("TWO_SCREENS_ON", "TRUE"); now = core.now_utc(); n = len(his.mails), len(his.pushes)
    _kept_rows(now, *((f"SH20991212071{i}", 31 - i, "FILE_HELD (film_verdict)") for i in (1, 2, 3))); SH.cadence(now)
    c, = CARDS("shorts_kept"); assert json.loads(c["buttons"]) == [] and (len(his.mails), len(his.pushes)) == n, his.mails


# ------------------------------------------------------------------ 3: what heals by itself within a day is no push
HEALS = {"the watchdog": ("org_watchdog", "org_watchdog|x", "The watchdog has not run for 13 hours."), "the outside clock": ("pipeline_stop", "pipeline_stop|clock_silent", "The outside clock has stood still for 2 hours."),
         "GitHub is mute": ("pipeline_stop", "pipeline_stop|github|special.yml", "GitHub did not answer when it was asked to start the job."), "YouTube is mute": ("pipeline_stop", "pipeline_stop|channel_mute", "A finished film waits because YouTube did not say.")}

@pytest.mark.parametrize("what", HEALS)
def test_what_heals_within_a_day_stands_on_the_dashboard_only(his, monkeypatch, what):
    from whatifs import dash as D, digests as DG
    k, key, text = HEALS[what]; monkeypatch.setattr("whatifs.settle.settled", lambda row: "")
    with at(0): NT.send(k, text, tier="now", urgent=True, dedupe_key=key); c, = CARDS(k); assert his.pushes == his.mails == [] and [a["id"] for a in D._alarms(True)] == [c["id"]], (his.pushes, his.mails)
    for h in (3, 12, 23):
        with at(h): NT.send(k, text, tier="now", urgent=True, dedupe_key=key); NT.alarm_retry(); assert not [r for r in NT.waiting()] and text[:20] not in DG.head()
    assert his.pushes == his.mails == [] and len(CARDS(k)) == 1
    with at(24.5): NT.alarm_retry()
    assert len(his.pushes) == len(his.mails) == 1 and CARDS(k)[0]["delivered_at"], his.mails      # it still stands after a day: now he hears of it, once
    with at(25): NT.alarm_retry(); assert len(his.pushes) == len(his.mails) == 1

def test_an_alarm_that_does_not_heal_is_never_left_off_his_list(his):
    """Only a stop that mostly heals by itself waits a day in silence: an alarm of any other kind that came in quietly (tier "week") stands on his list at once."""
    with at(0):
        a = NT.send("risk_lock", "Uploads are locked.", [("Open the uploads", "RISK OPEN v1")], tier="week", dedupe_key="risk_lock|y"); NT.send("org_watchdog", "It has not run for 13 hours.", tier="week", dedupe_key="org_watchdog|y")
        assert [r["id"] for r in NT.waiting()] == [a] and [NT.hushed(r) for r in core.store().rows("Owner_Actions")] == [False, True]

def test_one_that_healed_never_reached_him(his):
    with at(0): NT.send("pipeline_stop", HEALS["GitHub is mute"][2], dedupe_key="pipeline_stop|github|special.yml")
    with at(9): NT.close_key("pipeline_stop|github|special.yml", "GitHub accepted the start")
    with at(30): NT.alarm_retry()
    assert his.pushes == his.mails == []

def test_a_refusal_that_follows_the_silence_is_said_at_once_and_so_is_everything_that_needs_his_hand(his):
    with at(0): NT.send("pipeline_stop", HEALS["GitHub is mute"][2], dedupe_key="pipeline_stop|github|special.yml")
    with at(2): NT.send("pipeline_stop", "GitHub refused to start the job (it answered 401).", dedupe_key="pipeline_stop|github|special.yml")
    assert len(his.pushes) == len(his.mails) == 1 and "401" in his.say() and len(CARDS("pipeline_stop")) == 1
    n = 1
    for k, key in (("money_stop", "money_stop|2026-12"), ("uploads_private", "uploads_private|x"), ("pipeline_stop", "pipeline_stop|yt_signin"), ("pipeline_stop", "pipeline_stop|wrong_channel"), ("policy", "policy|x"), ("risk_lock", "risk_lock|x")):
        with at(3): NT.send(k, "Something only he can do.", dedupe_key=key)
        n += 1; assert len(his.pushes) == len(his.mails) == n, key


# ------------------------------------------------------------------ 4: the morning line of a day on which a film was held
def test_the_morning_says_in_one_sentence_that_a_film_was_held_and_how_it_goes_on(road, monkeypatch):
    from whatifs import digests as DG, manage as M
    held = lambda *a: (_ for _ in ()).throw(SP.Held("picture 3: the shoe has two left feet"))
    line = lambda h: [x for x in DG.head("daily", NOW + H(h)).splitlines() if "held back" in x]
    was = SP.make; monkeypatch.setattr(SP, "make", held); r = go(); assert r["held"]
    assert line(12) == ["One film was held back by its checks and is tried again next."], DG.head("daily", NOW + H(12))      # storyshort.first tells the same story once more
    assert line(40) == [] and line(-1) == []                                                  # said on its own morning only
    monkeypatch.setattr(M, "paused", lambda: True); assert line(12) == ["One film was held back by its checks. It goes on when you resume."]; monkeypatch.setattr(M, "paused", lambda: False)
    monkeypatch.setattr(ST, "FIRST_TRIES", 1); assert line(12) == ["One film was held back by its checks and is tried again next."]      # a fault of the machine or the seller uses up no try of the story
    core.store().update("Specials", "id", r["id"], {"status": "HELD (held: picture 3: the shoe has two left feet)"}); assert line(12) == ["One film was held back by its checks, and another is made in its place."]      # this story is passed over
    monkeypatch.setattr(STR, "STANDS_MOST", 101.0); monkeypatch.setattr(SP, "make", was); assert go(now=NOW + H(6))["ok"]; assert line(12) == ["One film was held back by its checks, and another was made in its place."]      # its stand-in clips are pictures that only the camera moves

def test_a_finished_film_its_own_checks_or_the_judge_kept_is_said_too_and_what_waits_or_he_stopped_is_not(road):
    from whatifs import digests as DG, publicdoor as DOOR
    st = core.store(); line = lambda: [x for x in DG.head("daily", NOW + H(12)).splitlines() if "held back" in x]
    row = lambda i, status, made=NOW: st.append("Specials", [{"ts": core.iso(NOW - H(1)), "id": i, "kind": "short", "status": status, "made": core.iso(made) if made else "", "title": i}])
    row("WAITS", f"FAILED (held: {SH.WAITS}: its clips did not all come)", None); row("HIS", "HELD (his word: no)"); row("CODE", "FAILED (the Short failed (x))", None); row("OUT", "posted"); assert not line(), line()
    row("FILE", "FILE_HELD (length_s)"); assert line() == ["One film was held back by its checks, and another was made in its place."] or "One film" in line()[0]
    row("JUDGE", "FILE_HELD (film_verdict)", NOW - H(60)); assert len(line()) == 1 and "One film" in line()[0]      # made days ago: its own day counts
    DOOR._put("JUDGE", DOOR.VERDICT, "fail", {}); st.update_where("Feature_Ledger", {"episode_id": "JUDGE"}, {"ts": core.iso(NOW + H(2))}); assert line() and line()[0].startswith("2 films were held back by their checks"), line()


# ------------------------------------------------------------------ 5: a Sheet put back to an older copy of itself pays and posts nothing twice
def _copy(): return copy.deepcopy(core.store().d)
def _put_back(old): st = core.store(); st.d = copy.deepcopy(old); st.save()

@pytest.fixture
def sent(monkeypatch, setting):
    """What really leaves for a platform, counted. The offline platforms keep it, as the real ones do; the Sheet forgets."""
    from tests.test_v12_release import _count, _shipped_cells
    from whatifs import filmjudge as FJ, formats as FMT, publicdoor as DOOR, stillsproof as SPF
    PUB.FAKE_FAULTS.clear(); setting("ANTI_MYTH_ON", "TRUE"); _shipped_cells(setting); monkeypatch.setattr(DOOR, "LEGACY", False); mark_our_channel()
    for f in [x for x in FMT.SHORTS if x != "D"] + ["D"]:      # the judge is proven, as tests/test_m9_public_door.py proves it
        DOOR._put("JUDGE-" + f, DOOR.CALIBRATED, "pass", {"form": "test", "version": DOOR._judge_version(), "mark": 1, "marks": [], "rupees": 0, "run": "t"})
        DOOR._put(f"JUDGE-{f}-design", FJ.DESIGN_FEATURE, "pass", {"form": f, "door_version": DOOR._judge_version(), "design_version": FJ.design_version(), "marks": "test", "rupees": 0, "run": "t"})
    DOOR._put(DOOR.STILLS_EP, DOOR.STILLS_PROOF, "pass", {"version": SPF.version(), "marks": "test", "rupees": 0, "run": "t"}); return _count(monkeypatch)

ONCE = {"youtube": 1, "instagram": 1, "facebook": 1}

def test_a_film_that_waited_when_the_copy_was_made_and_went_out_since_is_not_posted_again(monkeypatch, setting, sent):
    from tests.test_fm1_one_sender import _clock, _recs, _row
    from tests.test_m9_public_door import _made
    from tests.test_v12_release import NOW as T
    from whatifs import publicdoor as DOOR
    DOOR.record("SHPUT1", "pass", {"marks": [5]}, _made(monkeypatch, setting, "SHPUT1"), "j1"); _clock(monkeypatch); REL.queue("SHPUT1", T); old = _copy()
    REL.settle(_clock(monkeypatch, 5)); assert sent == ONCE and _row("SHPUT1")["status"] == "POSTED", (sent, _row("SHPUT1"))
    up = _recs("SHPUT1")["youtube"]["native_id"]; _put_back(old); assert _row("SHPUT1")["status"] != "POSTED"
    for m in (65, 130, 500, 1600): REL.settle(_clock(monkeypatch, m))
    assert sent == ONCE, sent                                                                  # RED: two of each
    r = _recs("SHPUT1"); assert r["youtube"]["native_id"] == up and r["youtube"]["state"] == REL.DONE and _row("SHPUT1")["status"] == "POSTED" and _row("SHPUT1")["yt_id"] == up, r
    assert all(r[p]["state"] == REL.SKIPPED and "went out" in r[p]["note"] for p in ("instagram", "facebook")), r
    assert not [c for c in CARDS() if "stays private" in c["text"]]                              # it is public: no word that it is not

def test_when_the_channel_cannot_be_asked_a_film_waits_and_loses_no_try(monkeypatch, setting, sent):
    from tests.test_fm1_one_sender import _clock, _recs
    from tests.test_m9_public_door import _made
    from tests.test_v12_release import NOW as T
    from whatifs import publicdoor as DOOR
    DOOR.record("SHPUT2", "pass", {"marks": [5]}, _made(monkeypatch, setting, "SHPUT2"), "j1"); REL.queue("SHPUT2", T); real = PUB.on_channel
    monkeypatch.setattr(PUB, "on_channel", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("YouTube playlistItems 503")))
    for m in (5, 65, 130, 200): REL.settle(_clock(monkeypatch, m))
    assert sent == dict.fromkeys(ONCE, 0) and not int(float(_recs("SHPUT2")["youtube"].get("tries") or 0)) and _recs("SHPUT2")["youtube"]["state"] not in REL.FINAL
    assert REL.shut_out(T + dt.timedelta(minutes=200)) == ["SHPUT2"]      # it counts as a film YouTube does not take: two of them hold the next one back, and he is told after a day
    monkeypatch.setattr(PUB, "on_channel", real); REL.settle(_clock(monkeypatch, 260)); assert sent == ONCE

def test_an_ended_sign_in_met_by_that_question_is_told_at_once(monkeypatch, setting, sent, his):
    """The life of 24 Dec 2026 with a dead sign-in: two films waited three days and no word came, because the new question stood before the door that tells him."""
    from tests.test_fm1_one_sender import _clock
    from tests.test_m9_public_door import _made
    from tests.test_v12_release import NOW as T
    from whatifs import publicdoor as DOOR
    DOOR.record("SHPUT3", "pass", {"marks": [5]}, _made(monkeypatch, setting, "SHPUT3"), "j1"); REL.queue("SHPUT3", T); e = core.GoogleSignInDead("invalid_grant"); e.kind = "yt"
    monkeypatch.setattr(PUB, "on_channel", lambda *a, **k: (_ for _ in ()).throw(e)); REL.settle(_clock(monkeypatch, 5))
    assert [c["dedupe_key"] for c in CARDS("pipeline_stop")] == ["pipeline_stop|yt_signin"] and len(his.pushes) == 1 and sent == dict.fromkeys(ONCE, 0)

def test_a_story_told_since_the_copy_was_made_is_not_paid_a_second_time_and_the_next_one_is_told(quick, monkeypatch):
    old = _copy(); a, b = ST.first_list()[:2]; assert go()["title"] == a["title"]; paid = [d for d in quick if d[0] == "pictures"]
    PUB._fake_put("youtube", "vPut", sent={"snippet": {"title": a["title"]}, "status": {"privacyStatus": "public"}}, at=core.iso(NOW + H(3)))      # it went out
    _put_back(old); r = go(now=NOW + H(24)); assert r["ok"] and r["title"] == b["title"], r["title"]      # RED: the first story, paid and made again
    assert len([d for d in quick if d[0] == "pictures"]) == len(paid) + 1 and [d[1] for d in quick if d[0] == "voice"] == [a["title"], b["title"]]
    row = next(x for x in core.store().rows("Specials") if x["title"] == a["title"]); assert row["yt_id"] == "vPut" and row["status"] == "POSTED" and row["made"] == core.iso(NOW + H(3)) and row["slate"] == ST.MARK + a["id"]
    assert len(CARDS("ledger_miss")) == 1 and "not made or posted again" in CARDS("ledger_miss")[0]["text"] and NT.klass("ledger_miss") == NT.INFORM
    assert go(now=NOW + H(48))["title"] == ST.first_list()[2]["title"] and REL.settle(NOW + H(49)) is not None and len([x for x in core.store().rows("Specials") if x["title"] == a["title"]]) == 1

def test_a_channel_that_cannot_be_read_stops_no_film(quick, monkeypatch):
    monkeypatch.setattr(PUB, "uploads", lambda: (_ for _ in ()).throw(RuntimeError("YouTube channels 503"))); assert go()["title"] == ST.first_list()[0]["title"]
