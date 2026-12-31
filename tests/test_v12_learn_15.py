"""v12 B8 step 15 - miss 279, the free-written scene: the writer may arrange a verified scene freely in the PICTURE (which items, where, in which order, on
which cue) but only with the texts and numbers of its own verified scene, each text with its own value and none left out; a stored free form is checked
again at every clean; a refused one leaves the template scene; the switch off tries none. No clock, no unseeded randomness."""
import copy, json, datetime as dt
import pytest
from whatifs import core, drawn as DRAWN, scenes as SCN, media as MD, models as MDL
from whatifs.core import store, iso
from whatifs.org import learning as LRN

G_COUNT = {"kind": "counter", "label": "Pillows airborne", "from": 0, "to": 8_000_000_000, "unit": ""}
LINES = ["You wake up and the pillows are gone.", "Eight billion pillows rise over every city tonight.", "You watch them go.", "Then the sky fills up.",
         "Eight billion pillows rise again over the sea.", "You hold on.", "Eight billion pillows rise one last time.", "The end."]
EP = "EP203112010001"
NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
NOT_SHOWN = "an item the verified scene does not show"


def _units(): return [{"i": k, "text": t, "start": k * 4.0, "end": k * 4.0 + 3.7, "words": [], "speaker": "GUIDE"} for k, t in enumerate(LINES)]


def _film(graphic_at=(1,)):
    units = _units(); shots = [{"type": "graphic", "graphic": dict(G_COUNT), "prompt": "p"} if k in graphic_at else {"type": "still", "prompt": "p"} for k in range(len(units))]
    return shots, units, units[-1]["end"] + 0.3


def _scene(variant=0): return dict(DRAWN.from_graphic(MD.clean_graphic(G_COUNT))[0], variant=variant)


def _free(sc=None):
    """The scene's own free form with its bar moved - a real rearrangement the kit can lay out."""
    f = copy.deepcopy(DRAWN.expand(sc or _scene())); bar = next(it for it in f["items"] if it["id"] == "bar"); bar["at"] = [1, 4.5]; bar["span"] = [10, 0.3]
    return f


def _item(f, id_): return next(it for it in f["items"] if it["id"] == id_)


def _reply(free=None):
    r = {"template": "count", "slots": _scene()["slots"], "cues": []}
    if free is not None: r["free"] = free
    return r


def _go(reply, last=None):
    shots, units, total = _film()
    return SCN._one(shots, units, EP, 1, total, reply, {"count": 1} if last is None else last, {})      # last = count 1 -> this moment is variant 0


def _on(setting, pct="100"):
    setting("DRAWN_FREE_ON", "TRUE"); setting("DRAWN_FREE_SHARE_PCT", pct); setting("DRAWN_JUDGE_ON", "TRUE")      # B8 step 16: a free scene is used only on the judge's look


def _picks_free(monkeypatch):
    """B8 step 16: the blind judge planted to pick the free scene whenever it is shown (its own tests: tests/test_v12_learn_16.py)."""
    monkeypatch.setattr(SCN, "judge", lambda ep, i, texts, laid: (next((k for k, c in enumerate(laid) if c[1] == "free"), 0), "planted", True))


def test_the_five_gold_scenes_pass_as_their_own_free_form():
    for t, c in DRAWN.TEMPLATES.items():
        sc = dict(c["gold"], free=copy.deepcopy(DRAWN.expand(c["gold"])))
        assert DRAWN.clean(sc) == (sc, ""), t
    assert {"id", "kind", "at", "span", "colour", "text", "value", "of"} <= DRAWN.FREE_KEYS and "glow" not in DRAWN.FREE_KEYS     # the keys the kit draws, computed
    assert {"size", "align", "unit", "runs"} <= DRAWN.FREE_KEYS      # TO VERIFY (a): the keys of an item beyond _it's eight (a step's show is a LIST of ids)


def test_a_moved_bar_is_a_clean_free_scene_and_the_form_is_what_expand_returns():
    sc = dict(_scene(), free=_free()); assert DRAWN.clean(sc) == (sc, "") and DRAWN.expand(sc) is sc["free"] and _item(DRAWN.expand(sc), "bar")["at"] == [1, 4.5]
    assert DRAWN.expand(_scene())["items"][2]["at"] == [2, 4]      # without "free" the template's own form


def test_a_free_scene_shows_only_its_verified_scenes_texts():
    sc = _scene(); f = _free(); _item(f, "title")["text"] = "Something the scene never says"
    assert DRAWN.clean(dict(sc, free=f)) == (None, NOT_SHOWN)
    f = _free(); f["title"] = "Another title"; assert DRAWN.clean(dict(sc, free=f)) == (None, "a title the verified scene does not show")


def test_a_free_scene_cannot_show_another_number():
    f = _free(); _item(f, "value")["value"] = 9_000_000_000.0
    assert DRAWN.clean(dict(_scene(), free=f)) == (None, NOT_SHOWN)


def test_a_free_scene_cannot_pair_a_number_with_another_text():
    f = _free(); _item(f, "value")["text"] = _item(f, "title")["text"]      # both the text and the number are the scene's own - the PAIR was never verified
    assert DRAWN.clean(dict(_scene(), free=f)) == (None, NOT_SHOWN)


def test_a_free_scene_cannot_drop_a_number():
    f = _free(); f["items"] = [it for it in f["items"] if it["id"] != "value"]; f["steps"][1]["show"] = ["bar"]
    assert DRAWN.clean(dict(_scene(), free=f)) == (None, "a number of the verified scene is left out")


def test_a_key_outside_the_kit_is_refused():
    f = _free(); _item(f, "bar")["glow"] = 3
    assert DRAWN.clean(dict(_scene(), free=f)) == (None, "not in the scene language: glow")
    f = _free(); _item(f, "bar")["size"] = "value"      # a key of the kit, but the item differs from the verified scene's in more than its place
    assert DRAWN.clean(dict(_scene(), free=f))[0] is None


def test_a_free_form_is_refused_for_a_size_a_box_an_id_a_step_or_a_cue_the_kit_cannot_draw():
    for edit in (lambda f: _item(f, "bar").update(at=[1, 5.9]), lambda f: _item(f, "bar").update(colour="red"), lambda f: _item(f, "bar").update(id="Bar!"),
                 lambda f: _item(f, "bar").update(id="value"), lambda f: f["steps"][1].update(how="wiggle"), lambda f: f["steps"][1].update(cue="a" * 41),
                 lambda f: f["steps"][1].update(show=["nothing"]), lambda f: f["steps"].pop(), lambda f: f["items"].extend([copy.deepcopy(f["items"][2])] * 11)):
        f = _free(); edit(f); assert DRAWN.clean(dict(_scene(), free=f))[0] is None
    assert DRAWN.FREE_ITEMS_MAX == 16      # RULING_FREE: every item once - the kit's largest scene, a ladder of five rungs, is 1 + 3 x 5 items (MEASURED in the test below)


def test_a_stored_free_form_is_checked_again_at_every_clean():
    sc = dict(_scene(), free=_free()); assert DRAWN.clean(sc)[1] == ""
    stored = copy.deepcopy(sc); _item(stored["free"], "title")["text"] = "X"      # changed after it was stored
    assert DRAWN.clean(stored) == (None, NOT_SHOWN)
    units = _units(); assert "L" in SCN.proof(sc, units, 1, 3.7, 25)      # the render's layout draws the free form
    with pytest.raises(DRAWN.Refused): SCN.proof(stored, units, 1, 3.7, 25)


def test_a_refused_free_form_leaves_the_template_scene(setting, monkeypatch):
    _on(setting); _picks_free(monkeypatch); bad = _free(); _item(bad, "bar")["glow"] = 3
    rec = _go(_reply(bad)); assert rec["by"] == "writer" and "free" not in rec and rec["variant"] == 0      # the next candidate, as at HEAD
    f = _free(); rec = _go(_reply(f)); assert rec["by"] == "free" and rec["free"] == f and rec["why"] == "" and rec["template"] == "count"
    assert _go(_reply(f), last={"count": 0})["by"] == "writer"      # variant 1: the free form, made for variant 0, is checked again at the variant the scene gets


def test_switched_off_no_free_scene_is_tried(setting, monkeypatch):
    _on(setting); _picks_free(monkeypatch); setting("DRAWN_FREE_ON", "FALSE"); assert _go(_reply(_free()))["by"] == "writer"
    _on(setting, "0"); assert _go(_reply(_free()))["by"] == "writer"


def test_the_free_arm_is_a_share_of_moments(setting):
    grid = [(f"EP2031{e:04d}", i) for e in range(100) for i in range(10)]
    setting("DRAWN_FREE_SHARE_PCT", "0"); assert not any(SCN.free_arm(e, i) for e, i in grid)
    setting("DRAWN_FREE_SHARE_PCT", "100"); assert all(SCN.free_arm(e, i) for e, i in grid)
    setting("DRAWN_FREE_SHARE_PCT", "25"); n = sum(SCN.free_arm(e, i) for e, i in grid); assert 180 <= n <= 320 and SCN.free_arm(EP, 1) == SCN.free_arm(EP, 1)


def test_the_call_names_at_most_two_free_moments_and_serves_the_paragraph_only_then(setting, monkeypatch):
    seen = []; monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **kw: seen.append((str(system), prompt)) or {"scenes": []})
    wanted = [{"unit": u} for u in (1, 4, 6)]
    _on(setting); SCN.ask(EP, wanted); s, p = seen[-1]; assert p.endswith(" FREE: [1, 4]") and '"free"' in s and "@@" not in s and "THE SAME texts and numbers" in s
    setting("DRAWN_FREE_ON", "FALSE"); SCN.ask(EP, wanted); s, p = seen[-1]; assert "FREE" not in p and "THE SAME texts" not in s and "@@" not in s
    _on(setting, "0"); SCN.ask(EP, wanted); s, p = seen[-1]; assert "FREE" not in p and "THE SAME texts" not in s


def test_a_cut_scene_reply_still_leaves_the_code_scenes(setting, monkeypatch):
    def cut(*a, **k): raise ValueError("the reply was cut at max_tokens")
    monkeypatch.setattr(MDL, "ask", cut); _on(setting); setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100")
    shots, units, total = _film((1, 4)); d = {}; out = SCN.place(shots, units, EP, d, total, True)
    assert [r["by"] for r in d["drawn"]["scenes"]] == ["code", "code"] and out[1]["scene"]["by"] == "code" and "free" not in out[1]["scene"]


def test_a_free_scene_is_stored_put_back_and_counted(setting, monkeypatch):
    f = _free(); monkeypatch.setattr(SCN, "ask", lambda ep, wanted: {1: dict(_reply(f), unit=1)}); monkeypatch.setattr(SCN, "last_used", lambda: {"count": 1})      # this moment is variant 0
    _on(setting); _picks_free(monkeypatch); setting("DRAWN_ON", "TRUE"); setting("DRAWN_SHARE_PCT", "100"); setting("DRAWN_MIN_S", "1.0")
    shots, units, total = _film(); d = {}; out = SCN.place(shots, units, EP, d, total, True)
    assert d["drawn"]["scenes"][0]["by"] == "free" and out[1]["scene"]["free"] == f and SCN.feature(d) == {"drawn": ["count0"], "drawn_free": 1}
    assert SCN.feature(d, shown=set()) == {"drawn": []} and SCN.m_place(out) == {"slots": 1, "drawn_by_writer": 0, "drawn_by_code": 0, "kept_card": 0}
    again = SCN.place(shots, units, EP, d, total, False); assert again[1]["scene"]["free"] == f and again[1]["scene"]["by"] == "free"      # a resume puts it back, and asks no model
    d["drawn"]["scenes"][0]["free"]["items"][0]["text"] = "X"; assert SCN.place(shots, units, EP, d, total, False)[1].get("scene") is None      # a stored form that fails the check is dropped


def _film_row(i, value, arm):
    store().append("Analytics", [{"episode_id": f"E{i}", "yt_id": f"y{i}", "avg_view_pct": value}])
    store().append("Monitor48", [{"yt_id": f"y{i}", "video_key": f"E{i}", "kind": "long", "published": iso(NOW - 20 * DAY)}])
    store().append("Video_Features", [{"yt_id": f"y{i}", "video_key": f"E{i}", "format": "F1", "arm": json.dumps(arm)}])


def test_h_free_is_filed_and_reads_free_against_drawn_without_free(monkeypatch):
    core.set_setting("LEARN_LOOP_ON", "TRUE")
    row = next(h for h in LRN.seed() if h["id"] == "H-FREE")
    assert (row["reading"], row["metric"], row["direction"], row["min_n"], row["days"], row["tell"]) == ("split", "avg_view_pct", "up", 6, 60, "D6")
    for i in range(2): _film_row(i, 70, {"drawn": ["count0"], "drawn_free": 1})
    for i in range(2, 5): _film_row(i, 40, {"drawn": ["count0"]})
    for i in range(5, 8): _film_row(i, 99, {"drawn": []})
    _film_row(8, 99, {})
    LRN.file_seed(now=NOW); case = next(r for r in store().rows("Docket") if r["ref"] == "H-FREE"); r = LRN.READINGS["split"](case, store(), NOW)
    assert (r["n"], r["value"], r["base"]) == (2, 70.0, 40.0)


# ---------------------------------------------------------------- RULING_FREE (FX-C): bound by id, moved by group - in the kit a name and its number,
# a bar and its length, a cause and its effect are bound by PLACE, so a place inside a group is content (CR_MG_C 1, SILENTFAIL_MG_C 1-4)
ONCE = "not the items of its verified scene, each once"
OWN = "an item that is not its own item of the verified scene"
STEP = "a step that is not one of its verified scene's"
MOVED = "a name moved away from its own number, bar or arrow"
APART = "two parts the verified scene draws on each other moved apart"
OVER = "two groups of the scene lie on each other"
ORDER = "the order of cause and effect (or of the rungs) is changed"


def _G(t): return dict(copy.deepcopy(DRAWN.TEMPLATES[t]["gold"]), variant=0)


def _F(sc): return json.loads(json.dumps(DRAWN.expand(sc)))


def _mv(f, ids, dx, dy):
    for i in ids: _item(f, i)["at"] = [_item(f, i)["at"][0] + dx, _item(f, i)["at"][1] + dy]


def test_a_free_scene_cannot_move_a_number_to_another_name():
    for t, a, b in (("compare", "name_a", "name_b"), ("part", "val_p", "val_w"), ("ladder", "t0", "t2"), ("flow", "link0", "link2")):      # CR_MG_C's swap_check.py: all four ACCEPTED and laid out at 179ce13
        f = _F(_G(t)); _item(f, a)["at"], _item(f, b)["at"] = _item(f, b)["at"], _item(f, a)["at"]
        assert DRAWN.clean(dict(_G(t), free=f)) == (None, MOVED), t
    f = _F(_G("ladder")); _item(f, "t0")["text"], _item(f, "t2")["text"] = _item(f, "t2")["text"], _item(f, "t0")["text"]      # the places kept, the times swapped
    assert DRAWN.clean(dict(_G("ladder"), free=f)) == (None, OWN)


def test_a_free_scene_keeps_cause_above_effect_and_the_rungs_in_order():
    f = _F(_G("flow")); _mv(f, ["box1", "link1", "arrow1"], 0, 1.2); _mv(f, ["box2", "link2", "arrow2"], 0, -1.2)      # whole links: the effect drawn above its cause
    assert DRAWN.clean(dict(_G("flow"), free=f)) == (None, ORDER)
    f = _F(_G("ladder")); _mv(f, ["t0", "dot0", "x0"], 0, 4); _mv(f, ["t2", "dot2", "x2"], 0, -4)      # whole rungs: the last rung first
    assert DRAWN.clean(dict(_G("ladder"), free=f)) == (None, ORDER)
    f = _F(_G("flow")); f["steps"][1], f["steps"][2] = f["steps"][2], f["steps"][1]      # the effect's step before the cause's
    assert DRAWN.clean(dict(_G("flow"), free=f)) == (None, STEP)


def test_a_free_scene_shows_every_item_of_its_scene_once():
    f = _F(_G("flow")); f["items"] = [x for x in f["items"] if x["id"] != "arrow1"]; f["steps"][2]["show"] = ["box1", "link1"]      # an arrow (a claim: causes) left out
    assert DRAWN.clean(dict(_G("flow"), free=f)) == (None, ONCE)
    f = _F(_G("compare")); f["items"].append(dict(_item(f, "val_a"), id="val_c", at=[7, 4.5], span=[5, 0.5])); f["steps"][2]["show"].append("val_c")      # the Moon's number again, by the Sun
    assert DRAWN.clean(dict(_G("compare"), free=f)) == (None, ONCE)


def test_a_free_bar_keeps_its_length_a_ring_its_whole_and_a_legend_its_colours():
    f = _F(_G("compare")); _item(f, "bar_a")["span"] = [12, 0.6]      # a bar's length is span x value: the Moon's bar drawn longer than the Sun's
    assert DRAWN.clean(dict(_G("compare"), free=f)) == (None, MOVED)
    f = _F(_G("compare")); _mv(f, ["val_a"], 0, -0.1); assert DRAWN.clean(dict(_G("compare"), free=f)) == (None, MOVED)      # one number nudged alone
    f = _F(_G("part")); _item(f, "part")["at"] = [8, 1.25]; assert DRAWN.clean(dict(_G("part"), free=f)) == (None, MOVED)      # the part's ring off the whole's
    f = _F(_G("part")); _item(f, "name_p")["colour"], _item(f, "name_w")["colour"] = _item(f, "name_w")["colour"], _item(f, "name_p")["colour"]      # the legend: a name's only tie to its ring
    assert DRAWN.clean(dict(_G("part"), free=f)) == (None, MOVED)
    f = _F(_G("part")); _mv(f, ["part", "name_p", "val_p"], 0, 0.25)      # the part's whole group moved: its ring no longer on the whole's
    assert DRAWN.clean(dict(_G("part"), free=f)) == (None, APART)


def test_two_groups_of_a_free_scene_never_lie_on_each_other():
    f = _F(_G("compare")); _mv(f, ["name_b", "bar_b", "val_b"], 0, -1)      # the Sun's whole row pushed into the Moon's: a name stands beside the other number
    assert DRAWN.clean(dict(_G("compare"), free=f)) == (None, OVER)


def test_a_legal_free_arrangement_is_accepted_and_lays_out():
    def ok(sc, f):
        sc = dict(sc, free=f); assert DRAWN.clean(sc) == (sc, ""); DRAWN.layout(f, 1920, 1080, 8.0, None, 5.0, 30, 2.0)
    f = _F(_G("compare")); _mv(f, ["name_a", "bar_a", "val_a"], 0, 2); _mv(f, ["name_b", "bar_b", "val_b"], 0, -2); ok(_G("compare"), f)      # the rows change places
    f = _F(_G("compare")); _item(f, "badge").update(at=[8, 5], span=[3, 0.9]); f["steps"][1], f["steps"][2] = f["steps"][2], f["steps"][1]
    _item(f, "bar_a")["colour"], _item(f, "bar_b")["colour"] = "b", "a"; ok(_G("compare"), f)
    f = _F(_G("ladder")); _mv(f, ["t1", "dot1", "x1"], 0, -0.6); _mv(f, ["t2", "dot2", "x2"], 0, -1.2); ok(_G("ladder"), f)
    f = _F(_G("flow")); _mv(f, ["box0", "link0"], -1, 0); _mv(f, ["box2", "link2", "arrow2"], 1, 0.5); ok(_G("flow"), f)      # a staircase
    f = _F(_G("part")); _mv(f, [x["id"] for x in f["items"] if x["id"] != "title"], 0, 0.25); ok(_G("part"), f)
    f = _F(_G("part"))
    for i in ("part", "name_p", "val_p"): _item(f, i)["colour"] = "b"
    ok(_G("part"), f)
    f = _F(_G("count")); _item(f, "title").update(at=[0, 5], span=[12, 1]); _mv(f, ["value"], 0, -1.5); _item(f, "bar").update(at=[0, 2.2], span=[12, 0.5]); ok(_G("count"), f)
    sc = _G("ladder"); sc["slots"]["rungs"] = [{"t": f"{k + 1} day", "text": f"Step {k}"} for k in range(5)]; f = _F(sc)
    assert len(f["items"]) == 16 == DRAWN.FREE_ITEMS_MAX; ok(sc, f)      # the kit's largest scene as its own free form
    sc = _G("flow"); sc["slots"]["links"] = [f"Thing {k}" for k in range(4)]; sc["cues"] = []; ok(sc, _F(sc))


def test_the_kit_fills_what_the_writer_does_not_write():
    base = DRAWN.expand(_G("compare"))
    def keep(f, ks): return dict(f, items=[{k: v for k, v in x.items() if k in ks} for x in f["items"]])
    four = keep(_F(_G("compare")), ("id", "at", "span", "colour")); eight = keep(_F(_G("compare")), ("id", "kind", "at", "span", "colour", "text", "value", "of"))
    dec = _F(_G("compare")); _item(dec, "bar_a")["value"] = round(_item(dec, "bar_a")["value"], 4)
    typo = _F(_G("compare")); _item(typo, "val_a")["text"] = _item(typo, "val_b")["text"]
    for w in (four, eight, dec, typo):
        assert DRAWN.clean(dict(_G("compare"), free=w))[0] is None      # unfilled, each is refused: the free compare was inert at 179ce13
        g = DRAWN.own_free(w, base); assert DRAWN.clean(dict(_G("compare"), free=g))[1] == "" and _item(g, "val_a")["text"] == "384,000 km"
    base = DRAWN.expand(_G("count"))
    f = _F(_G("count")); _item(f, "bar")["glow"] = 3; assert DRAWN.clean(dict(_G("count"), free=DRAWN.own_free(f, base))) == (None, "not in the scene language: glow")
    f = _F(_G("count")); _item(f, "bar")["size"] = "value"; g = DRAWN.own_free(f, base); assert "size" not in _item(g, "bar") and DRAWN.clean(dict(_G("count"), free=g))[1] == ""
    for junk in (None, [], {"items": 3}): assert DRAWN.own_free(junk, base) is junk
    junk = {"title": 1, "items": [3, {"id": ["x"]}, {"id": "nope"}], "steps": []}; assert DRAWN.clean(dict(_G("count"), free=DRAWN.own_free(junk, base)))[0] is None


def test_a_refused_free_form_is_logged_and_kept_on_the_record(setting, monkeypatch):
    _on(setting); _picks_free(monkeypatch); lines = []; monkeypatch.setattr(SCN, "log", lambda msg, *a, **k: lines.append((msg, a)))
    bad = _free(); _item(bad, "bar")["glow"] = 3; rec = _go(_reply(bad))
    assert rec["by"] == "writer" and rec["free_why"] == "not in the scene language: glow"
    assert [x for x in lines if "free form" in x[0]] == [("drawn scene 1: the writer's free form is refused (not in the scene language: glow) - its template scene is tried", ("WARN", EP))]
    del lines[:]; rec = _go(_reply(_free())); assert rec["by"] == "free" and "free_why" not in rec and not any("free form" in x[0] for x in lines)
    rec = _go(_reply(_free()), last={"count": 0}); assert rec["by"] == "writer" and rec["free_why"] and any("free form is refused" in x[0] for x in lines)      # variant 1 (RUL-GJ J3-3): now on record


def test_a_refused_free_form_is_on_the_record_of_every_return(setting, monkeypatch):
    _on(setting); bad = _free(); _item(bad, "bar")["glow"] = 3; glow = "not in the scene language: glow"      # FX-C: RULING_FREE 3.2 (k) on _one's two other returns, and (j)
    monkeypatch.setattr(SCN, "judge", lambda ep, i, texts, laid: (None, "no picture shows the sentence", True))
    rec = _go(_reply(bad)); assert rec["by"] == "" and rec["judge"]["pick"] == "none" and rec["judge"]["n"] >= 1 and rec["free_why"] == glow      # the judge saw no picture
    def refuse(sc, *a): raise DRAWN.Refused("a text over its bound")
    monkeypatch.setattr(SCN, "_lays", refuse)
    rec = _go(_reply(bad)); assert rec["judge"]["n"] == 0 and rec["free_why"] == glow      # nothing laid out
    rec = _go(_reply(_free())); assert rec["judge"]["n"] == 0 and rec["free_why"] == "a text over its bound"      # a clean form its layout refuses (j)


def test_no_free_form_is_asked_when_the_judge_cannot_look(setting, monkeypatch):
    seen = []; monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **kw: seen.append((str(system), prompt)) or {"scenes": []})
    wanted = [{"unit": u} for u in (1, 4, 6)]
    _on(setting); SCN.ask(EP, wanted); s, p = seen[-1]; assert p.endswith(" FREE: [1, 4]") and "THE SAME texts" in s      # the judge on, its cap above 0: asked as before
    for key, off in (("DRAWN_JUDGE_ON", "FALSE"), ("DRAWN_JUDGE_MAX", "0")):      # no look, no free scene (R1 102): so no form is asked or paid for
        _on(setting); setting(key, off); SCN.ask(EP, wanted); s, p = seen[-1]; assert "FREE" not in p and "THE SAME texts" not in s, key


def test_a_form_of_four_keys_becomes_the_free_scene(setting, monkeypatch):
    _on(setting); _picks_free(monkeypatch); f = _free()
    sparse = dict(f, items=[{k: x[k] for k in ("id", "at", "span", "colour")} for x in f["items"]])      # the writer sends places and colours; the kit fills texts, numbers, sizes
    rec = _go(_reply(sparse)); assert rec["by"] == "free" and rec["free"] == f


# ---------------------------------------------------------------- FX-C2 (RVD_C): what a free scene draws over, hides or crowds stays as the kit draws it
ZORDER = "an item the verified scene draws over another is drawn under it"
PANEL = "an item coloured as the scrim behind the scene"
NEAR = "two groups of the scene stand too near to tell apart"
TITLE = "a lone item stands between a cause and its effect (or between two rungs)"


def _ring_a(L):
    """RVD_C's probe: pixels of the part's own colour (`a`, BGR) in the rings' box of the scene's last frame."""
    fr = DRAWN.frame(L, float(L["dur"]) - 0.01).astype(int); x0, y0, x1, y1 = [int(v) for v in next(p for p in L["items"] if p["id"] == "whole")["box"]]
    sub = fr[y0:y1, x0:x1]; return int(((sub[..., 0] > 225) & (sub[..., 2] < 150)).sum())


def test_a_free_scene_keeps_the_kits_drawing_order_where_items_lie_on_each_other():
    def lay(f): return DRAWN.layout(f, 1920, 1080, 8.0, None, 5.0, 30, 2.0)
    kit = _F(_G("part")); assert DRAWN.clean(dict(_G("part"), free=kit))[1] == "" and _ring_a(lay(kit)) > 5000      # the kit's order: the part's ring drawn on the whole's
    f = _F(_G("part")); f["items"].sort(key=lambda x: {"title": 0, "part": 1, "whole": 2}.get(x["id"], 3))      # RVD_C HIGH: the part's ring listed before the whole's
    assert _ring_a(lay(f)) == 0      # laid out unchecked, the whole ring covers it: a full ring beside "21%"
    assert DRAWN.clean(dict(_G("part"), free=f)) == (None, ZORDER)
    g = DRAWN.own_free(dict(f, items=[{k: x[k] for k in ("id", "at", "span", "colour")} for x in f["items"]]), DRAWN.expand(_G("part")))      # the writer's four keys: own_free keeps its order
    assert DRAWN.clean(dict(_G("part"), free=g)) == (None, ZORDER)
    order = ["pct", "title", "whole", "name_w", "val_w", "part", "name_p", "val_p"]      # legal: a text before the rings (texts are drawn after shapes), the groups one by one
    f = _F(_G("part")); f["items"].sort(key=lambda x: order.index(x["id"])); _mv(f, [x["id"] for x in f["items"] if x["id"] != "title"], 0, 0.25)
    sc = dict(_G("part"), free=f); assert DRAWN.clean(sc) == (sc, "") and _ring_a(lay(f)) > 5000


def test_a_free_scene_never_draws_an_item_in_the_scrims_colour():
    f = _F(_G("flow")); _item(f, "arrow1")["colour"] = _item(f, "arrow2")["colour"] = "panel"      # RVD_C LOW 4: the arrows (a claim: causes) in the colour of the ground behind them
    assert DRAWN.clean(dict(_G("flow"), free=f)) == (None, PANEL)
    f = _F(_G("compare")); _item(f, "bar_a")["colour"] = "panel"; assert DRAWN.clean(dict(_G("compare"), free=f)) == (None, PANEL)      # the Moon's bar gone
    f = _F(_G("compare")); _item(f, "bar_a")["colour"] = "dim"; sc = dict(_G("compare"), free=f); assert DRAWN.clean(sc) == (sc, "")      # every other colour stays free


def test_two_groups_of_a_free_scene_keep_room_to_tell_them_apart():
    f = _F(_G("compare")); _mv(f, ["name_b", "bar_b", "val_b"], 0, -0.6)      # RVD_C LOW 2: the rows touch - the Sun's name as near the Moon's bar as the Moon's own name
    assert DRAWN.clean(dict(_G("compare"), free=f)) == (None, NEAR)
    f = _F(_G("compare")); _mv(f, ["name_b", "bar_b", "val_b"], 0, -0.35)      # nearer than the kit's 0.6, but as far as the widest gap inside a row (0.25): legal
    sc = dict(_G("compare"), free=f); assert DRAWN.clean(sc) == (sc, ""); DRAWN.layout(f, 1920, 1080, 8.0, None, 5.0, 30, 2.0)


def test_a_free_title_never_stands_between_a_cause_and_its_effect():
    f = _F(_G("flow")); _mv(f, ["box1", "link1", "arrow1", "box2", "link2", "arrow2"], 0, 1.2); _item(f, "title").update(at=[0, 1.9], span=[12, 1.0])      # RVD_C LOW 3
    assert DRAWN.clean(dict(_G("flow"), free=f)) == (None, TITLE)      # the cause, the title, then an arrow that leaves the title
    f = _F(_G("ladder")); _mv(f, ["t0", "dot0", "x0"], 0, -1.1); _item(f, "title").update(at=[0, 1.2], span=[12, 1.0])      # the title between the first two rungs
    assert DRAWN.clean(dict(_G("ladder"), free=f)) == (None, TITLE)
    f = _F(_G("flow")); _item(f, "title").update(at=[0, 5], span=[12, 1.0])      # legal: the title under the last effect
    sc = dict(_G("flow"), free=f); assert DRAWN.clean(sc) == (sc, ""); DRAWN.layout(f, 1920, 1080, 8.0, None, 5.0, 30, 2.0)
