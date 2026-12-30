"""The judge of a set's long film and the door that asks it (23 Dec 2026). Its code half is proven here on planted copies of one made film: every fault caught, the clean one not. Its looks are stood in: no
real service is asked, nothing is paid. The ordinary long video, the monthly compilation and Case Files stay refused in the very words of before, the set's judge proven and its cell on. Offline only."""
import contextlib, datetime as dt, json, os, pathlib, shutil, subprocess, sys
import pytest
from whatifs import cli, core, episode as EP, filmjudge as FJ, governor as G, judgejob as JJ, manage as MG, preprod as PP, preview as PV, publicdoor as DOOR, publish as PUB, release as REL, setjudge as SJ, spinoff as SPO
from tests.test_m_judge_ready import _plant_cli, _ready

SEC = 36
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True, capture_output=True, timeout=300)
FAST = ("-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-ar", "48000")
def rec(**kw):
    """The shot list of the made film: nine shots of four seconds, five of them new, each with its own picture, three parts."""
    frm = ["", "1.4", "", "2.7", "", "3.3", "", "4.9", ""]
    return dict({"shots": [[i * 4.0, i * 4.0 + 4.0, f, i + 1] for i, f in enumerate(frm)], "chapters": [[0, "What did he hear?"], [12.0, "The key"], [24.0, "The door"]]}, **kw)

@contextlib.contextmanager
def swap():
    """What is set in here is undone at its end, and nothing else is (the proof's own runner knows no monkeypatch.context: tests/test_v12_floor.py)."""
    m = pytest.MonkeyPatch()
    try: yield m
    finally: m.undo()

@pytest.fixture(scope="module")
def film():
    """One wide film that moves and sounds, level as the master step leaves it; made once a process."""
    from tests.conftest import _TMP
    p = pathlib.Path(_TMP) / "set_film_clean.mp4"
    if p.exists(): return p
    ff("-f", "lavfi", "-i", f"testsrc2=size=1920x1080:rate=10:duration={SEC},eq=brightness='0.3*t/{SEC}':eval=frame", "-f", "lavfi", "-i", f"anoisesrc=color=pink:duration={SEC}:sample_rate=48000:seed=7", "-af", "loudnorm=I=-14:TP=-3:LRA=7", *FAST, "-shortest", p); return p

@pytest.fixture(autouse=True)
def _bars(setting): setting("SET_FILM_MIN_S", "30"); setting("SET_FILM_MAX_S", "60"); setting("SET_PARTS_MIN", "3"); setting("PAUSED", "FALSE")

def planted(film, tmp_path, *how):
    out = tmp_path / "planted.mp4"; ff("-i", film, *how, *FAST, out); return out


# ------------------------------------------------------------------ the code half: nothing is paid
def test_the_clean_film_has_no_fault(film):
    bad, m = SJ.code_half(film, rec()); assert bad == [] and m["new"] == round(20 / 36, 3) and m["size"] == "1920x1080" and m["chapters"] == 3 and m["questions"] == 1, (bad, m)      # a chapter named as a question is counted, never a fault

@pytest.mark.parametrize("fault,how", [
    ("black", ("-vf", "drawbox=t=fill:color=black:enable='between(t,10,14)'")),
    ("standing", ("-filter_complex", "[0:v]split[a][b];[b]trim=start=8:end=8.1,setpts=PTS-STARTPTS,loop=-1:1:0,trim=duration=11,setpts=PTS+8/TB[s];[a][s]overlay=enable='between(t,8,18.5)':eof_action=pass", )),
    ("silent", ("-af", "volume=0:enable='between(t,9,15)'")),
    ("loudness", ("-af", "volume=-14dB")),
    ("size", ("-vf", "scale=1280:720")),
    ("bars", ("-vf", "drawbox=w=656:h=ih:t=fill:color=black:enable='between(t,16,20)',drawbox=x=1264:w=656:h=ih:t=fill:color=black:enable='between(t,16,20)'")),
    ("bars", ("-vf", "drawbox=w=iw:h=138:t=fill:color=black,drawbox=y=942:w=iw:h=138:t=fill:color=black")),
])
def test_every_planted_fault_of_the_file_is_caught_and_named(film, tmp_path, fault, how):
    bad, m = SJ.code_half(planted(film, tmp_path, *how), rec()); assert any(b.startswith(fault) for b in bad), (fault, bad, m)
    if fault in ("silent", "bars", "size", "loudness"): assert len(bad) == 1, bad      # nothing else is said against it

def test_length_and_shot_list_faults_are_caught(film, setting):
    setting("SET_FILM_MIN_S", "490"); setting("SET_FILM_MAX_S", "720"); assert SJ.code_half(film, rec())[0] == ["length: 36 s, a set's film runs 490 to 720 s"]
    setting("SET_FILM_MIN_S", "10"); setting("SET_FILM_MAX_S", "30"); assert SJ.code_half(film, rec())[0] == ["length: 36 s, a set's film runs 10 to 30 s"]
    setting("SET_FILM_MIN_S", "30"); setting("SET_FILM_MAX_S", "60"); one = lambda **kw: SJ.code_half(film, rec(**kw))[0]
    old = [[i * 4.0, i * 4.0 + 4.0, "" if i in (0, 4, 8) else f"{1 + i % 6}.{i + 2}", i] for i in range(9)]; assert one(shots=old) == ["new: 33% of the film is new, at least 35% must be"]
    assert one(shots=rec()["shots"][:7]) == ["shot list: it is 28 s long, the film 36 s"] and one(shots=[]) == ["shot list: there is none"]
    assert one(chapters=[[0, "a"], [12, "b"]]) == ["chapters: 2, at least 3 are needed"] and one(chapters=[[3, "a"], [14, "b"], [25, "c"]]) == ["chapters: the first does not start at 0:00"]
    assert one(chapters=[[0, "a"], [6, "b"], [25, "c"]]) == ["chapters: one is shorter than 10 s"]

def test_no_opening_is_used_twice(film):
    one = lambda i, f: SJ.code_half(film, rec(shots=[s if k not in i else [s[0], s[1], f, s[3]] for k, s in enumerate(rec()["shots"])]))[0]
    assert one((0,), "2.1") == ["opening: the film opens on the opening of Short 2"] and one((1, 5), "3.1") == ["opening: the opening of Short 3 is shown 2 times"] and one((3,), "2.1") == []      # once, inside, it means something else there

def test_thirty_seconds_with_nothing_new_are_found_by_code_in_the_shot_list_and_in_the_picture(film, tmp_path, setting):
    """The desk's ruling 4: this row is no look's. The list says which picture is new; the file is asked too, for a list can be wrong."""
    old = [s[:3] + [1 if k > 1 else k] for k, s in enumerate(rec()["shots"])]; assert SJ.code_half(film, rec(shots=old))[0] == ["nothing new: 32 s without a picture that was not there before, by its shot list"]
    assert SJ.nothing_new([[0, 29, "", 1], [29, 58, "", 2]]) == 29 and SJ.nothing_new([[0, 5, "", 1], [5, 45, "", 1], [45, 50, "", 2]]) == 45 and SJ.nothing_new([]) == 0
    setting("SET_FILM_MAX_S", "90"); twice = planted(film, tmp_path, "-filter_complex", "[0:v]split[a][b];[0:a]asplit[c][d];[a][c][b][d]concat=n=2:v=1:a=1[v][w]", "-map", "[v]", "-map", "[w]")
    shots = rec()["shots"] + [[a + 36, b + 36, f, n + 9] for a, b, f, n in rec()["shots"]]; bad, m = SJ.code_half(twice, rec(shots=shots)); assert bad == [f"nothing new: {m['seen_before_s']} s of the film look like seconds before them"] and 30 <= m["seen_before_s"] <= 36, (bad, m)

def test_a_film_that_cannot_be_read_is_never_clean(tmp_path):
    p = tmp_path / "x.mp4"; p.write_bytes(b"not a film")
    with pytest.raises(Exception): SJ.code_half(p, rec())

def test_a_dark_room_with_one_lit_face_has_no_bars(tmp_path):
    p = tmp_path / "dark.mp4"; ff("-f", "lavfi", "-i", "color=black:size=640x360:rate=5:duration=6", "-vf", "geq=lum='235*exp(-((X-320)^2+(Y-180)^2)/9000)':cb=128:cr=128", "-c:v", "libx264", "-pix_fmt", "yuv420p", p); assert SJ.bars(p) == 0


# ------------------------------------------------------------------ the looks: settled yes rows, a third only where two differ
YES = dict.fromkeys(SJ.ROWS, "yes")
def row_of(film, fid="SF1", record=None, **kw):
    """A made film of a set on record, its master in the offline Drive."""
    shutil.copyfile(film, os.path.join(PUB._fake_drive(), fid + ".mp4"))
    r = dict({"ts": core.iso(), "id": fid, "kind": SJ.KIND, "title": "t", "format": "set", "status": DOOR.NO_VERDICT, "premise": "Why can he hear them?", "sec": SEC, "file": "drive:" + fid + ".mp4", "sha": REL.sha(str(film)),
              "line_map": json.dumps(record or rec())}, **kw)
    core.store().append("Specials", [r]); return r

def looks(monkeypatch, answers):
    """The looks' answers in their order (None = void); what was asked."""
    asked, left = [], list(answers)
    def gem(src, question, road, fake, clean, episode=None): asked.append((str(src), question, episode)); FJ._VOID["why"] = ""; a = left.pop(0); FJ._VOID["why"] = "" if a else "transport"; return clean(a) if a else None
    monkeypatch.setattr(FJ, "_asked", gem); monkeypatch.setattr(FJ, "_wait", lambda s: None); return asked

def prove(ok="pass", version=None): DOOR._put(SJ.EP, SJ.FEATURE, ok, {"version": version or SJ.version()})
def no(k): return dict(YES, **{k: "no"})

def test_two_looks_pass_a_film_whose_every_row_is_a_settled_yes(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film); prove(); asked = looks(monkeypatch, [YES, YES]); s, ev = FJ.film_verdict("SF1", SJ.KIND)
    assert s == "pass" and len(asked) == 2 and ev["digest"] == REL.sha(str(film)) and ev["version"] == SJ.version() and ev["why"] == "no fault found (this check stops broken films, it says nothing about hits)" and all(e == "SF1" and "Why can he hear them?" in q for _s, q, e in asked)
    assert not any(w in asked[0][1].lower() for w in ("better", "score", "1 to 10", "viral"))      # it asks for faults, never whether the film will be watched

def test_the_third_look_is_bought_only_where_two_differ_and_a_settled_no_fails(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film); prove()
    a = looks(monkeypatch, [YES, no("same_people"), YES]); assert FJ.film_verdict("SF1", SJ.KIND)[0] == "pass" and len(a) == 3
    a = looks(monkeypatch, [YES, no("same_people"), no("same_people")]); s, ev = FJ.film_verdict("SF1", SJ.KIND); assert s == "fail" and ev["why"].startswith("the rows: same_people is a no") and SJ.SAYS in ev["why"] and len(a) == 3
    for k in SJ.ROWS: looks(monkeypatch, [no(k), no(k)]); assert FJ.film_verdict("SF1", SJ.KIND)[0] == "fail", k

def test_a_miss_of_the_code_half_fails_and_buys_no_look(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film, record=rec(chapters=[])); prove(); a = looks(monkeypatch, []); s, ev = FJ.film_verdict("SF1", SJ.KIND); assert s == "fail" and a == [] and ev["why"].startswith("chapters: 0")

def test_a_void_is_never_a_pass_and_is_tried_as_often_as_a_short(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film); prove()
    for n in range(FJ.LIVE_TRIES):
        a = looks(monkeypatch, [YES, None]); s, ev = FJ.film_verdict("SF1", SJ.KIND); assert s == "void" and len(a) == 2 and f"try {n + 1} of 3" in ev["why"]
    a = looks(monkeypatch, [YES, YES]); assert FJ.film_verdict("SF1", SJ.KIND)[0] == "void" and a == [] and DOOR.verdict("SF1")[0] == "void" and not DOOR.may_go_public("SF1", "R9", str(film), SJ.KIND)[0]

def test_answers_that_say_neither_yes_nor_no_settle_nothing(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film); prove(); looks(monkeypatch, [dict(YES, voice_ok="maybe"), dict(YES, voice_ok="maybe")]); assert FJ.film_verdict("SF1", SJ.KIND)[0] == "void"
    assert SJ._clean("x") is None and SJ._clean({"why": "nothing"}) is None

def test_no_look_without_a_proven_judge_the_money_or_the_right_file(film, monkeypatch, setting):
    row_of(film); a = looks(monkeypatch, []); setting("SET_ON", "TRUE"); said = FJ.film_verdict("SF1", SJ.KIND); assert said[0] == "void" and said[1]["why"].startswith("NOT CHECKED: ") and "not proven" in said[1]["why"] and SJ.SAYS in said[1]["why"]      # ruling 5: held as not checked, never passed
    prove(); monkeypatch.setattr(G, "production_room_inr", lambda *x, **k: 20.0); assert "the money door said no" in FJ.film_verdict("SF1", SJ.KIND)[1]["why"]
    core.store().update("Specials", "id", "SF1", {"sha": "0" * 64}); assert "its master could not be had" in FJ.film_verdict("SF1", SJ.KIND)[1]["why"] and a == [] and FJ.film_verdict("SF9", SJ.KIND)[0] == "void"

def test_a_look_is_shown_the_opening_every_join_and_the_last_minute_and_is_asked_about_nothing_else():
    """The desk's ruling 4: neither the whole film twice nor its first 75 seconds only."""
    ch = [[0, "a"], [52, "b"], [120, "c"], [200, "d"], [300, "e"], [470, "f"]]; got = SJ.pieces(ch, 520.0)
    assert got == [(0.0, 60.0), (112.0, 128.0), (192.0, 208.0), (292.0, 308.0), (460.0, 520.0)] and SJ.shown_s(got) == 60 + 3 * 16 + 60 + 4 * SJ.GREY_S      # a join beside the opening or inside the last minute is part of it
    q = SJ.question(SJ.ROWS, "Why?"); assert "PIECES of ONE film" in q and "grey second" in q and "30 seconds" not in q and "always_new" not in SJ.ROWS and "Why?" in q

def test_the_copy_holds_the_pieces_in_their_order_with_a_grey_second_between_them(film, tmp_path):
    out = SJ.copy_of([(film, 0.0, 6.0), (film, 20.0, 26.0)], tmp_path / "look.mp4"); assert abs(FJ._duration(out) - 13) < 0.6 and SJ._size(out) == (640, 360)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "6.5", "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout; assert max(raw) - min(raw) <= 6

def test_the_copy_a_look_gets_fits_the_request_whatever_the_length():
    for s in (120, 300, 720): assert (SJ.rate_kbps(s) + 48) * 1000 / 8 * s <= 14 * 1024 * 1024, s


# ------------------------------------------------------------------ the proof of the looks: before any long film is paid for
@pytest.fixture
def shorts(tmp_path, setting):
    """A set with four finished Shorts of 48 seconds; each second of picture and sound is its own."""
    setting("SET_ON", "TRUE"); st = core.store(); st.append("Stories", [{"ts": core.iso(), "kind": "set", "id": "set-one", "short_id": "", "title": "the long film", "json": "{}"}])
    for i in range(1, 5):
        p = os.path.join(PUB._fake_drive(), f"SH{i}.mp4"); ff("-f", "lavfi", "-i", f"testsrc=size=216x384:rate=5:duration=48", "-f", "lavfi", "-i", f"sine=frequency={200 * i}:duration=48", "-vf", f"hue=h={80 * i}", *FAST, p)
        st.append("Specials", [{"ts": core.iso(), "id": f"SH{i}", "kind": "short", "format": "D", "status": "POSTED", "file": f"drive:SH{i}.mp4", "sha": REL.sha(p), "sec": 48, "slate": f"story:s{i}"}])
        st.append("Stories", [{"ts": core.iso(), "kind": "story", "id": f"s{i}", "short_id": f"SH{i}", "title": f"s{i}", "json": json.dumps({"set": "set-one"})}]); DOOR.record(f"SH{i}", "pass", {}, REL.sha(p), "j")
    return "set-one"

def seen(monkeypatch, spent=5.5, **by):
    """The proof's looks: what a look says of the clean copy, the late one and the one that stops."""
    asked = []; good = {"words_match": "yes", "ends_whole": "yes"}; say = {"clean": good, "late": dict(good, words_match="no"), "cut": dict(good, ends_whole="no")}; say.update(by)
    def gem(src, question, road, fake, clean, episode=None):
        k = os.path.basename(str(src))[:-4]; asked.append((k, question)); a = say[k]; a = a.pop(0) if isinstance(a, list) else a; FJ._VOID["why"] = "" if a else "error"; return clean(a) if a else None
    monkeypatch.setattr(FJ, "_asked", gem); monkeypatch.setattr(FJ, "_wait", lambda s: None); monkeypatch.setattr(FJ, "_spent_inr", lambda: spent); return asked

def test_both_plants_caught_and_the_clean_one_clean_is_the_pass_row(shorts, monkeypatch, capsys):
    asked = seen(monkeypatch); assert SJ.ready()[0] is False; r = SJ.prove(shorts); assert r["status"] == "pass" and SJ.ready() == (True, "the looks at a set's film are proven")
    assert sorted(k for k, _q in asked) == ["clean", "clean", "cut", "cut", "late", "late"] and all("words_match" in q and "ends_whole" in q and "same_people" not in q and "answered" not in q for _k, q in asked)      # only the rows a plant touches
    ev = json.loads(r["evidence"]); assert ev["proven_rows"] == ["words_match", "ends_whole"] and set(ev["not_proven_rows"]) == set(SJ.ROWS) - {"words_match", "ends_whole"} and SJ.SAYS in ev["why"] and ev["films"] == ["SH1", "SH2", "SH3", "SH4"]      # what it did not prove stands on its row, and the Shorts it was made of
    said = capsys.readouterr().out; assert "about Rs " in said and f"stops at Rs {SJ.PROOF_MOST_INR:.0f}" in said

@pytest.mark.parametrize("by,why", [({"late": {"words_match": "yes", "ends_whole": "yes"}}, "pictures 20 s late: not caught"), ({"cut": {"words_match": "yes", "ends_whole": "yes"}}, "a film that stops in the middle: not caught"),
                                    ({"clean": {"words_match": "yes", "ends_whole": "no"}}, "the clean one: ends_whole is a no")])
def test_a_plant_missed_or_a_clean_one_refused_is_no_pass(shorts, monkeypatch, by, why):
    seen(monkeypatch, **by); r = SJ.prove(shorts); assert r["status"] == "fail" and why in json.loads(r["evidence"])["why"] and SJ.ready()[0] is False
    a = seen(monkeypatch); assert SJ.prove(shorts)["status"] == "fail" and a == []      # the same version is not asked again until it says yes

def test_the_proof_stops_before_the_look_that_could_pass_its_bound(shorts, monkeypatch):
    a = seen(monkeypatch, spent=40.0); r = SJ.prove(shorts); assert r["status"] == "void" and "money" in json.loads(r["evidence"])["why"] and len(a) == 2 and SJ.ready()[0] is False      # Rs 80 spent: the third is not asked

def test_a_proof_that_could_not_look_is_void_and_may_be_asked_again(shorts, monkeypatch):
    seen(monkeypatch, late=None); assert SJ.prove(shorts)["status"] == "void"; seen(monkeypatch); assert SJ.prove(shorts)["status"] == "pass"
    seen(monkeypatch, late=None); prove("pass"); assert SJ.ready()[0] is True      # a later run that saw nothing takes nothing away

def test_no_proof_without_enough_finished_shorts_or_money(shorts, monkeypatch):
    a = seen(monkeypatch)
    with swap() as m: m.setattr(G, "extras_allowed", lambda est, kind="": (False, "no room")); r = SJ.prove(shorts)
    assert r["status"] == "void" and "money" in json.loads(r["evidence"])["why"] and a == []
    DOOR.record("SH4", "fail", {}, "x", "j"); assert "fewer than" in json.loads(SJ.prove(shorts)["evidence"])["why"] and a == []

def test_the_proof_needs_no_set_a_held_short_of_ours_without_a_fault_does(shorts, monkeypatch):
    """The desk's ruling 5: first the films we already have. A Short that no judge passed, but in which the stranger found nothing to hold, is good enough to plant a fault in."""
    st = core.store(); [DOOR.record(f"SH{i}", "fail", {}, "x", "j") for i in range(1, 5)]; assert SJ.finished(shorts) == [] and SJ._base("") == []
    st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": f"SH{i}", "stage": "short_file", "feature": "short_stranger", "status": "PASS", "evidence": "", "promise": ""} for i in range(1, 5)])
    asked = seen(monkeypatch); assert [r["id"] for r in SJ._base("")] == ["SH4", "SH3", "SH2", "SH1"] and SJ.prove()["status"] == "pass" and len(asked) == 6

@pytest.fixture
def told(monkeypatch):
    from whatifs import notify as NT
    out = []; monkeypatch.setattr(NT, "send", lambda k, t, **kw: out.append((t, kw["dedupe_key"]))); return out

def test_the_sets_road_starts_the_proof_by_itself_once_and_never_paused_or_switched_off(shorts, monkeypatch, setting, told):
    """The help desk, 23 Dec: after 10 January nobody types the command, so the road of the sets runs it: from 150 s of finished Shorts of the set on, once a version, inside the month's money, after his Resume alone."""
    now = core.now_utc(); setting("PAUSED", "FALSE"); assert SJ.proof_due(shorts, now); setting("PAUSED", "TRUE"); assert not SJ.proof_due(shorts, now); setting("PAUSED", "FALSE"); setting("SET_ON", "FALSE"); assert not SJ.proof_due(shorts, now); setting("SET_ON", "TRUE")
    with swap() as m: m.setattr(G, "extras_allowed", lambda est, kind="": (est < SJ.PROOF_MOST_INR, "no room")); assert not SJ.proof_due(shorts, now)
    DOOR.record("SH4", "fail", {}, "x", "j"); assert not SJ.proof_due(shorts, now); DOOR.record("SH4", "pass", {}, REL.sha(os.path.join(PUB._fake_drive(), "SH4.mp4")), "j"); assert SJ.proof_due(shorts, now)      # 144 s are too few
    seen(monkeypatch); assert SJ.prove(shorts)["status"] == "pass" and not SJ.proof_due(shorts, now + dt.timedelta(days=9)) and told == []
    monkeypatch.setattr(SJ, "version", lambda: "another"); assert SJ.ready()[0] is False and SJ.proof_due(shorts, now)      # the questions or the model moved: it is proven again

def test_a_failed_proof_is_never_started_again_and_said_once(shorts, monkeypatch, setting, told):
    setting("PAUSED", "FALSE"); seen(monkeypatch, late={"words_match": "yes", "ends_whole": "yes"}); assert [SJ.prove(shorts)["status"] for _ in (1, 2)] == ["fail", "fail"] and not SJ.proof_due(shorts, core.now_utc() + dt.timedelta(days=30))
    assert len(told) == 1 and SJ.version() in told[0][1] and "the Shorts go on" in told[0][0] and SJ.SAYS in told[0][0]

def test_a_proof_that_could_not_look_is_tried_twice_and_the_third_try_is_refused(shorts, monkeypatch, setting, told):
    setting("PAUSED", "FALSE"); now = core.now_utc(); day = lambda d: now + dt.timedelta(days=d, minutes=1); clock = [now]; monkeypatch.setattr(DOOR, "iso", lambda *a: core.iso(clock[0]))
    with swap() as m: m.setattr(SJ, "_base", lambda s: []); assert SJ.prove(shorts)["status"] == "void" and not SJ.proof_due(shorts, day(0)) and SJ.proof_due(shorts, day(1)) and told == []      # nothing was asked: no try
    for i in (1, 2):
        clock[0] = day(i); assert SJ.proof_due(shorts, day(i)); seen(monkeypatch, late=None); assert SJ.prove(shorts)["status"] == "void" and not SJ.proof_due(shorts, day(i)) and len(told) == (i == 2)
    asked = seen(monkeypatch); assert not SJ.proof_due(shorts, day(40)) and SJ.prove(shorts)["status"] == "void" and asked == [] and len(told) == 1 and "Nothing to do" in told[0][0] and SJ.version() in told[0][1]      # nor by hand
    monkeypatch.setattr(SJ, "version", lambda: "another"); assert SJ.proof_due(shorts, day(40)) and SJ.prove(shorts)["status"] == "pass"

def test_rs_80_stop_all_tries_of_a_version_together(shorts, monkeypatch, setting, told):
    setting("PAUSED", "FALSE"); seen(monkeypatch, spent=45.0, late=None); assert SJ.prove(shorts)["status"] == "void" and told == []; later = core.now_utc() + dt.timedelta(days=2); room = []
    with swap() as m: m.setattr(G, "extras_allowed", lambda est, kind="": (room.append(est) or True, "")); assert SJ.proof_due(shorts, later)
    asked = seen(monkeypatch, spent=20.0); r = SJ.prove(shorts); ev = json.loads(r["evidence"]); assert r["status"] == "void" and len(asked) == 1 and ev["rupees"] == 20 and "Rs 65.00 spent" in ev["why"] and room == [35.0]      # 45 + 20: one more could pass 80
    assert len(told) == 1 and not SJ.proof_due(shorts, later + dt.timedelta(days=40))

def test_a_proof_whose_job_was_cut_off_counts_as_a_try_with_its_money(shorts, monkeypatch, setting, told):
    """A machine that dies in the middle writes no row: what it had asked for, the look in the air at its worst, is counted by the next job, so that all tries together stay under Rs 80."""
    setting("PAUSED", "FALSE"); seen(monkeypatch, cut=[{"words_match": "yes", "ends_whole": "no"}, "dead"]); real = SJ.look
    def look(p, *a, **k):
        if len([1 for x in calls]) == 3: raise SystemExit("cut off")
        calls.append(1); return real(p, *a, **k)
    calls = []; monkeypatch.setattr(SJ, "look", look)
    with pytest.raises(SystemExit): SJ.prove(shorts)
    assert SJ._proofs() == [] and SJ._tried(SJ.version())[2] == []; monkeypatch.setattr(SJ, "look", real); asked = seen(monkeypatch); r = SJ.prove(shorts); ev = json.loads(r["evidence"])
    assert r["status"] == "void" and "cut off" in ev["why"] and asked == [] and ev["looks"] == 4 and 3 * 5.5 + 5.5 <= ev["rupees"] < 40 and not SJ.proof_due(shorts, core.now_utc()) and told == []; assert SJ.prove(shorts)["status"] == "pass" and core.S("SET_PROOF_BEGUN") == ""

def test_the_films_own_row_names_what_is_not_proven(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film); prove(); left = [k for k in SJ.ROWS if k not in SJ.PROVEN_ON]; assert len(left) == 5 and SJ.not_proven() == "not proven: " + ", ".join(left)
    looks(monkeypatch, [YES, YES]); assert SJ.verdict("SF1", str(film))[1]["not_proven"] == left; looks(monkeypatch, [dict(YES, voice_ok="no")] * 2); s, ev = SJ.verdict("SF1", str(film)); assert s == "fail" and ev["not_proven"] == left

def test_the_two_plants_are_what_they_say(tmp_path):
    """The same clock runs in picture and sound: brightness goes up with each second; one word is said, from 0:32 to 0:34."""
    p = tmp_path / "base.mp4"; ff("-f", "lavfi", "-i", "nullsrc=size=64x64:rate=5:duration=60,geq=lum='16+3*floor(T)':cb=128:cr=128", "-f", "lavfi", "-i", "aevalsrc='(0.02+0.5*between(t,34,35))*sin(2*PI*300*t)':d=60", *FAST, p)
    def light(f, t): r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True).stdout; return round((r[2000] - 16) / 3)
    late, cut = SJ.plant(p, "late", tmp_path / "late.mp4"), SJ.plant(p, "cut", tmp_path / "cut.mp4")
    assert abs(FJ._duration(late) - 60) < 1 and abs(light(late, 50.5) - 30) <= 1 and abs(light(late, 5.5) - 45) <= 1      # at 0:50 the picture of 0:30; its first twenty seconds are the film's last
    assert 34 <= FJ._duration(cut) <= 35.3 and abs(light(cut, 30.5) - 30) <= 1      # it stops while the word is said

def test_the_version_follows_the_questions_and_no_other_judge_moves(monkeypatch):
    v, f = SJ.version(), FJ.version(); monkeypatch.setitem(SJ.ROWS, "voice_ok", "another question"); assert SJ.version() != v and FJ.version() == f


# ------------------------------------------------------------------ the door
def test_a_sets_film_starts_only_switched_on_and_proven_and_says_why_in_one_line(setting):
    _ready(); ask = lambda: DOOR.may_start(SJ.KIND)
    assert ask() == (False, "the long films of the sets are switched off (the cell SET_ON)"); setting("SET_ON", "TRUE")
    ok, why = ask(); assert ok is False and why == "the looks at a set's long film are not proven yet" and "\n" not in why
    prove(version="older"); assert ask() == (False, "the judge of a set's long film changed since its proof"); prove("fail"); assert ask() == (False, "the newest proof of the looks at a set's long film did not pass")
    prove(); assert ask()[0] is True; setting("CHANNEL_SHUT_AT", "2026-12-20T00:00:00Z"); assert ask()[0] is False

def test_the_sets_film_waits_for_its_verdict_at_the_door_and_goes_nowhere_without_it(film, monkeypatch, setting):
    setting("SET_ON", "TRUE"); row_of(film); _ready(); prove(); assert ("SF1", SJ.KIND, None) in DOOR.waiting() and "SF1" in JJ.open_films() and DOOR.may_go_public("SF1", "R9", str(film), SJ.KIND)[0] is False
    looks(monkeypatch, [YES, YES]); assert DOOR.sweep()["judged"] == ["SF1"] and DOOR.may_go_public("SF1", "R9", str(film), SJ.KIND)[0] is True and DOOR.waiting() == []

def test_a_film_that_waited_too_long_is_held_on_its_own_row(film, setting):
    setting("SET_ON", "TRUE"); row_of(film); DOOR._lose("SF1", SJ.KIND, core.now_utc()); assert core.store().rows("Specials")[-1]["status"] == "FILE_HELD (no film verdict)" and DOOR.waiting() == []

@pytest.mark.parametrize("on", ["FALSE", "TRUE"])
def test_every_other_long_film_is_refused_in_todays_words(monkeypatch, capsys, setting, on):
    """R1: the word "long" would open four roads to the old long video. The set's judge proven and switched on opens none of them, nor the compilation, nor Case Files."""
    _ready(); prove(); setting("SET_ON", on); monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, "")); assert DOOR.JUDGED_KINDS == ("short", DOOR.SETFILM) and "long" not in DOOR.JUDGED_KINDS      # Job 61: the set's kind is judged by its own judge
    with swap() as m: ran = _plant_cli(m); m.setattr(sys, "argv", ["whatifs.cli", "produce", "2026-12-26T15:00:00Z"]); cli.main()
    assert ran == [] and json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": False, "skipped": "judge_void"}      # cli
    r = EP.produce((core.now_utc() + dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert r["ok"] is False and r["skipped"] == "judge_void" and r["why"].endswith("no proven film judge can pass a film of the kind 'long' yet") and core.store().rows("Episodes") == []      # episode.produce
    assert MG._produce_slot([]) is None                                                                                                                                                 # the tick
    monkeypatch.setattr(PP, "due", lambda now=None: core.now_utc() + dt.timedelta(hours=40)); monkeypatch.setattr(PV, "run", lambda mode="preview": pytest.fail("the writers' room was paid")); assert PP.run(check_only=True) == "no" and PP.run(force=True)["due"] is False      # preprod
    for f, k in ((SPO.run, "casefiles"), (SPO.compile_month, "compilation")): r = f(force=True); assert r == {"ok": False, "why": f"not made: no proven film judge can pass a film of the kind '{k}' yet"}, r
    assert FJ.film_verdict("X", "long")[1]["why"] == "the film judge is proven on Shorts only" == FJ.film_verdict("X", "compilation")[1]["why"] and core.store().rows("Cost_Log") == []

def test_it_ships_off():
    assert core.DEFAULTS["SET_ON"][0] == "FALSE" and SJ.on() is False
