"""JOB 88 (31 Dec 2026): up to three whole little stories out of every long film - how many, on which days, which platforms. Offline, WI_FAKE=1."""
import datetime as dt, json

from whatifs import core, publish as PUB, release as REL, scenecut as SC
from whatifs import governor as G, paintalive as PA, setfilm as SF

NOW = dt.datetime(2026, 12, 31, 9, 0, tzinfo=dt.timezone.utc)
LID = "SC20261228090000"


def _add_long(ts):
    core.store().append("Specials", [{"ts": core.iso(ts), "id": LID, "kind": SF.KIND, "format": "comic", "title": "What if every lie turned into a brick?",
                                      "yt_id": "vid" + LID[-8:], "status": "POSTED"}])


def _piece(n, pub, extra=""):
    return {"ts": core.iso(pub + dt.timedelta(hours=n)), "id": f"SH{n}", "kind": "short", "format": "D", "slate": f"story:{LID}.{n}",
            "turns": f"story_scene_of={LID};story_scene={n}{extra}", "title": f"Piece {n}", "script": "A red brick drops!", "made": core.iso(pub)}


# ------------------------------------------------------------------ 4. NUMBER: up to three a film, its own day, day 2 and day 4, never waiting for views
def test_up_to_three_pieces_a_film_and_never_more(setting):
    setting("SCENE_ON", "TRUE")
    for cell, got in (("0", 0), ("1", 1), ("2", 2), ("3", 3), ("9", 3)):
        setting("SCENE_SHORTS", cell); assert SC.limit() == got, cell
    setting("SCENE_SHORTS", "3"); assert SC.room(NOW) == 3
    assert core.DEFAULTS["SCENE_SHORTS"][0] == "3" and "0 to 3" in core.DEFAULTS["SCENE_SHORTS"][1]      # 1 Jan 2027 (92be4deb): up to three ship, each passing the one money door for a further Short


def test_the_three_post_on_the_films_own_day_and_two_and_four_days_after_it(setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3")
    pub = NOW - dt.timedelta(days=6); _add_long(pub)
    rows = [_piece(1, pub), _piece(2, pub), _piece(3, pub, f";{SC.NO_YT}")]
    core.store().append("Specials", rows)
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    for row, h in zip(rows, (6, 48, 96)):      # the first: LONG_SHORT_GAP_H hours after its film
        assert SC.post_wait(row, pub + dt.timedelta(hours=h) - dt.timedelta(minutes=1)) != "", h
        assert SC.post_wait(row, pub + dt.timedelta(hours=h, minutes=1)) == "", h


def test_the_second_and_third_are_cut_on_their_day_without_waiting_for_views(setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3")
    pub = NOW - dt.timedelta(days=10); _add_long(pub)
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(G, "long_first", lambda: True)      # the month's machine is shared: before, a second waited for 1,500 views
    monkeypatch.setattr(PA, "spare_usd", lambda *a, **k: 1000.0); monkeypatch.setattr(SC, "views", lambda ep: 0); pays = [True]; monkeypatch.setattr(SC, "carried", lambda lid, now=None: pays[0])      # 1 Jan 2027: on its day where no film still owed loses by it
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    assert SC.due(pub + dt.timedelta(days=1)) == "" and SC.due(pub + dt.timedelta(days=2, minutes=1)) == LID
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}, {"ep": "SH2", "scene": 4, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    assert SC.due(pub + dt.timedelta(days=3)) == "" and SC.due(pub + dt.timedelta(days=4, minutes=1)) == LID
    pays[0] = False; assert SC.due(pub + dt.timedelta(days=6)) == ""; pays[0] = True
    setting("SCENE_SHORTS", "2"); assert SC.due(pub + dt.timedelta(days=6)) == ""      # the cell is the limit


def test_youtube_gets_the_best_two_and_the_third_is_marked_for_instagram_and_facebook_only():
    picked = [{"i": 3, "scene": 1}, {"i": 9, "scene": 2, "loops": 1}, {"i": 15, "scene": 3, "loops": 2}]
    got = SC.with_yt(picked)
    assert [c["yt"] for c in got] == [True, True, False] and [c["i"] for c in got] == [3, 9, 15]
    assert [c["yt"] for c in SC.with_yt(picked[:1], good_n=2)] == [False]      # a film with two made already: the next is not YouTube's
    t = SC.turns_of(LID, dict(got[2], scene=3)); assert SC.no_youtube({"turns": t}) and t.endswith(SC.NO_YT)
    assert not SC.no_youtube({"turns": SC.turns_of(LID, dict(got[0], scene=1))}) and not SC.no_youtube({"turns": f"story_scene_of={LID};story_scene=1"})


def test_a_piece_for_instagram_and_facebook_only_is_never_sent_to_youtube_and_is_posted(setting, monkeypatch):
    sent = []
    row = dict(_piece(3, NOW - dt.timedelta(days=6), f";{SC.NO_YT}"), status="MADE", file="drive:SH3.mp4")
    core.store().append("Specials", [row])
    monkeypatch.setattr(REL, "master", lambda r, path=None: ("/tmp/SH3.mp4", "d" * 64))
    for name, val in (("rule", lambda *a, **k: ""), ("_door", lambda *a, **k: None), ("_there", lambda *a, **k: {}), ("_off_the_row", lambda *a, **k: ""),
                      ("_near", lambda *a, **k: False), ("_same_day", lambda *a, **k: False), ("cover", lambda r, c=None: "/tmp/c.jpg"), ("probe", lambda p: {}),
                      ("texts", lambda r: {}), ("_look_for", lambda *a, **k: False)):
        monkeypatch.setattr(REL, name, val)
    from whatifs import launch as LA, manage as MG, shown as SHOWN
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); monkeypatch.setattr(MG, "paused", lambda *a, **k: False)
    monkeypatch.setattr(SC, "post_wait", lambda r, now=None: ""); monkeypatch.setattr(SHOWN, "may_follow", lambda now: (True, ""))

    def one(platform, r, path, digest, cov, pr, tx, rec, now):
        sent.append(platform); REL._save(r["id"], platform, now, state=REL.DONE, native_id=f"N_{platform}"); return REL.DONE
    monkeypatch.setattr(REL, "_one", one)
    got = REL._release("SH3", None, None, NOW)
    assert sent == ["instagram", "facebook"] and got["states"]["youtube"] == REL.SKIPPED
    recs = {r["platform"]: r for r in REL.records("SH3")}
    assert recs["youtube"]["state"] == REL.SKIPPED and not recs["youtube"]["native_id"]
    after = next(r for r in core.store().rows("Specials") if r["id"] == "SH3"); assert after["status"] == "POSTED" and not after["yt_id"] and after["ig"] == "N_instagram"


# ------------------------------------------------------------------ 1. THE MARKS: whole little stories, a bad mark refused with its reason, a film without marks gets them
from tests.test_sceneshort_27dec import _rich_film      # 27 lines of 3.8 s: kitchen 0-3, hall 4-8, office 9-14, street 15-20, rooftop 21-26 (its answer and end)

def _mk(first, last, **kw):
    return dict({"first": first, "last": last, "who": "the liar", "can": "every lie he tells turns into a brick", "deed": "he hides the bricks",
                 "turn": "the boss walks in", "ends": "a wall of bricks falls on the boss", "end_kind": "laugh"}, **kw)


def test_a_bad_mark_is_refused_with_its_reason(setting):
    script, voice = _rich_film()
    assert SC.mark_faults(script, voice, _mk(2, 8)) == []
    assert any("lasts" in w for w in SC.mark_faults(script, voice, _mk(2, 4)))                                   # under 25 s
    assert any("lasts" in w for w in SC.mark_faults(script, voice, _mk(2, 16)))                                  # over 45 s
    assert any("middle of an event" in w for w in SC.mark_faults(script, voice, _mk(14, 20)))                     # "Because that is why ..."
    asks = json.loads(json.dumps(script)); asks["lines"][8]["say"] = "Did a whole wall of bricks just fall on his shoes?"
    assert any("no end" in w for w in SC.mark_faults(asks, voice, _mk(2, 8)))                                    # it ends on a question
    hang = json.loads(json.dumps(script)); hang["lines"][9]["say"] = "And then the printer cracks."
    hang["lines"][9]["place"] = "hall"
    assert any("no end" in w for w in SC.mark_faults(hang, voice, _mk(2, 8)))                                    # the next line in the place goes on with it
    assert any("film's own end" in w for w in SC.mark_faults(script, voice, _mk(19, 26)))
    assert any("says nothing of turn" in w for w in SC.mark_faults(script, voice, _mk(2, 8, turn="")))
    assert any("none of laugh" in w for w in SC.mark_faults(script, voice, _mk(2, 8, end_kind="moral")))
    kept, refused = SC.lawful_marks(script, voice, [_mk(2, 8), _mk(4, 12), _mk(10, 20), _mk(14, 20), _mk(19, 26)])
    assert [(m["first"], m["last"]) for m in kept] == [(2, 8), (10, 20)]
    assert [m["first"] for m, _w in refused] == [4, 14, 19]
    assert "shares more than a third" in refused[0][1][0] and "middle of an event" in refused[1][1][0] and any("film's own end" in w for w in refused[2][1])      # (4,12) shares 5 of its 9 lines with (2,8)


def test_a_film_with_marks_is_cut_only_where_its_writer_marked_it(setting):
    setting("PIECE_MARKS_ON", "TRUE")
    script, voice = _rich_film(); script["pieces"] = [_mk(2, 8), _mk(10, 20), _mk(14, 20), _mk(19, 26)]      # four marks, two of them bad
    marks = SC.marks_of(script, voice, LID)
    assert [(m["first"], m["last"], m["by"]) for m in marks] == [(2, 8, "paper"), (10, 20, "paper")]
    got = SC.pick_scenes(script, voice, n=3, learned=[], marks=marks)
    assert sorted((c["i"], c["j"]) for c in got) == [(2, 8), (10, 20)] and all(c["mark"]["end_kind"] == "laugh" for c in got)
    assert [c["yt"] for c in SC.with_yt(got)] == [True, True]


def test_a_film_written_without_marks_gets_them_from_one_small_call_of_its_writer(setting, monkeypatch):
    from whatifs import comicfilm as CF, comicwrite as CW
    setting("PIECE_MARKS_ON", "TRUE")
    script, voice = _rich_film(); asked = []
    real = CW._door
    def door(role, prompt, system="", **k): asked.append((role, k.get("step"))); return real(role, prompt, system=system, **k)
    monkeypatch.setattr(CF, "_had", lambda lid: 0.0)
    marks = SC.marks_of(script, voice, LID, ask=door)
    assert asked == [("story_writer", SC.MARK_STEP)] and marks and all(m["by"] == "writer" for m in marks)
    assert all(SC.mark_faults(script, voice, m) == [] for m in marks)
    monkeypatch.setattr(CF, "_had", lambda lid: 1e9)      # the film's own stop is spent: no call, the present search cuts
    asked.clear(); assert SC.marks_of(script, voice, LID, ask=door) is None and asked == []      # Job 105: no answer, asked again later (tests/test_job105_month.py)
    setting("PIECE_MARKS_ON", "FALSE"); monkeypatch.setattr(CF, "_had", lambda lid: 0.0)
    assert SC.marks_of(script, voice, LID, ask=door) == [] and asked == []


def test_the_marks_of_a_film_are_kept_so_its_writer_is_asked_once(setting, monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, comicwrite as CW, publicdoor as DOOR, shorts2 as SH
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3"); setting("PIECE_MARKS_ON", "TRUE"); setting("PIECE_LOOK_ON", "FALSE")
    script, voice = _rich_film(); _add_long(NOW - dt.timedelta(days=2))      # no marks on its paper: its writer is asked
    def back(film, src, what):
        import os; os.makedirs(src, exist_ok=True)
        with open(os.path.join(src, f"{what}.json"), "w", encoding="utf-8") as f: json.dump(script if what == "script" else voice, f)
        return {what: True}
    monkeypatch.setattr(SC.SF, "_back", back); monkeypatch.setattr(SC.SF, "_rows", lambda one: {}); monkeypatch.setattr(SC.SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(SC.SF, "clean", lambda ep: None); monkeypatch.setattr(SC, "WORK", str(tmp_path))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None, **k: (True, ""))
    monkeypatch.setattr(CF, "_had", lambda lid: 0.0); monkeypatch.setattr(SC, "draw", lambda sheet, wd, out: None)
    monkeypatch.setattr(SC, "_finish", lambda lid, st, p, *a: SC._closed(lid, st, p, a[-1], {"ok": True, "id": p["ep"]}))
    asked, real = [], CW._door
    def door(role, prompt, system="", **k):
        if k.get("step") == SC.MARK_STEP: asked.append(role)
        return real(role, prompt, system=system, **k)
    monkeypatch.setattr(CW, "_door", door)
    first = SC._run(LID, NOW)
    assert first["ok"] and asked == ["story_writer"] and SC._state(LID)["marks"]
    st = SC._state(LID); st["plan"] = []; SC._keep(LID, st, NOW)      # nothing queued: the next piece is chosen anew, at the gate
    second = SC._run(LID, NOW + dt.timedelta(days=2, minutes=5))
    assert second["ok"] and second["id"] != first["id"] and asked == ["story_writer"]      # the kept marks serve the next piece: the writer is not asked again
    assert all(x.get("about", {}).get("piece") == "mark" for x in SC._state(LID)["made"])


# ------------------------------------------------------------------ 7. LEARNING: the piece's row keeps its kind of opening, of ending and its length
def test_a_pieces_record_keeps_its_opener_its_kind_of_end_and_its_length_and_the_learning_reads_them(setting):
    setting("PIECE_MARKS_ON", "TRUE")
    script, voice = _rich_film(); script["pieces"] = [_mk(2, 8, end_kind="shock"), _mk(10, 20)]
    got = SC.pick_scenes(script, voice, n=3, learned=[], marks=SC.marks_of(script, voice, LID))
    for c in got:
        a = c["about"]; assert a["piece"] == "mark" and a["opener"] in ("whatif", "own_line") and a["seconds"] == c["seconds"] and a["length"] in ("short", "long")
    assert sorted(c["about"]["end_kind"] for c in got) == ["laugh", "shock"]
    plain = SC.pick_scenes(script, voice, n=3, learned=[])
    assert plain and all(c["about"]["piece"] == "search" and c["about"]["end_kind"] == "" for c in plain)
    hist = [{"views": v, "about": {"end_kind": k, "opener": "own_line"}} for v, k in ((900, "laugh"), (1200, "laugh"), (1500, "laugh"), (100, "shock"), (80, "shock"), (60, "shock"))]
    w = SC.lean_weights(hist); assert w[("end_kind", "laugh")] == 1 and w[("end_kind", "shock")] == -1 and ("opener", "own_line") not in w
    assert SC._lean_tier({"end_kind": "laugh"}, w) == 1


# ------------------------------------------------------------------ 6. LAST LOOK: a stranger must say who, what and how it ends; one mend, then left out, never holding up the others
def _cut(script, voice, i, j):
    got = SC.pick_scenes(script, voice, n=3, learned=[], marks=[dict(_mk(i, j), by="paper")]); assert got, (i, j); return dict(got[0], pre=False, w=0)


def test_a_stranger_reads_only_the_pieces_words_and_a_piece_he_cannot_tell_is_mended_once(setting, monkeypatch):
    from whatifs import comicfilm as CF
    script, voice = _rich_film(); monkeypatch.setattr(CF, "_had", lambda lid: 0.0); asked = []
    def ask(role, system, prompt, episode=None):
        from whatifs import fakes as FK
        asked.append(prompt); return FK.fake_reply("sceneshort_stranger", prompt)
    c = _cut(script, voice, 2, 8)
    assert SC.stranger_look(script, c, LID, ask=ask) == ("told", "") and asked[0].count("\n") == 7 and "office" not in asked[0]      # its seven lines, nothing of the film
    he = json.loads(json.dumps(script)); he["lines"][2]["say"] = "He drops a red brick straight out of his pocket onto the table!"
    said, why = SC.stranger_look(he, c, LID, ask=ask); assert said == "lost" and "no who" in why
    m = SC.mend_for_stranger(he, voice, c); assert m["pre"] and m["w"] == 0 and m["seconds"] > c["seconds"]
    assert SC.stranger_look(he, m, LID, ask=ask)[0] == "told"      # with the film's What-if line before it he can say who
    assert SC.mend_for_stranger(he, voice, m) is None              # once
    monkeypatch.setattr(CF, "_had", lambda lid: 1e9); assert SC.stranger_look(script, c, LID, ask=ask)[0] == "unasked"      # the film's stop holds: no look is paid


def test_a_piece_the_stranger_cannot_tell_is_left_out_before_anything_is_drawn_and_the_next_goes_on(setting, monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, publicdoor as DOOR, shorts2 as SH
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3"); setting("PIECE_MARKS_ON", "TRUE"); setting("PIECE_LOOK_ON", "TRUE")
    script, voice = _rich_film(); script["lines"][2]["say"] = "He drops a red brick straight out of his pocket onto the table!"
    script["lines"][0]["say"] = "At first light the kettle sings."      # no What-if line: no mend there is
    script["pieces"] = [_mk(2, 8), _mk(10, 20)]
    _add_long(NOW - dt.timedelta(days=2))
    def back(film, src, what):
        import os; os.makedirs(src, exist_ok=True)
        with open(os.path.join(src, f"{what}.json"), "w", encoding="utf-8") as f: json.dump(script if what == "script" else voice, f)
        return {what: True}
    monkeypatch.setattr(SC.SF, "_back", back); monkeypatch.setattr(SC.SF, "_rows", lambda one: {}); monkeypatch.setattr(SC.SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(SC.SF, "clean", lambda ep: None); monkeypatch.setattr(SC, "WORK", str(tmp_path))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None, **k: (True, ""))
    monkeypatch.setattr(CF, "_had", lambda lid: 0.0)
    drawn = []; monkeypatch.setattr(SC, "draw", lambda sheet, wd, out: drawn.append(sheet)); monkeypatch.setattr(SC, "_finish", lambda lid, st, p, *a: {"ok": True, "id": p["ep"], "i": p["i"]})
    monkeypatch.setattr(SC, "look_pick", lambda script, voice, cands, *a, **k: [dict(c, unjudged=True) for c in sorted(cands, key=lambda c: c["i"])])      # the look could not be had: code chose, so the stranger reads
    first = SC._run(LID, NOW)
    assert first["ok"] is False and SC.STRANGER_LOST in first["why"] and not drawn
    st = SC._state(LID); assert st["made"][0]["failed"].startswith(SC.STRANGER_LOST) and [x["i"] for x in st["plan"]] == [10]
    second = SC._run(LID, NOW + dt.timedelta(minutes=5)); assert second == {"ok": True, "id": second["id"], "i": 10} and len(drawn) == 1      # the next piece is not held up
