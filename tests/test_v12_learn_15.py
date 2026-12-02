"""v12 B8 step 15 - miss 279, the free-written scene: the writer may arrange a verified scene freely in the PICTURE (which items, where, in which order, on
which cue) but only with the texts and numbers of its own verified scene, each text with its own value and none left out; a stored free form is checked
again at every clean; a refused one leaves the template scene; the switch off tries none. No clock, no unseeded randomness."""
import copy, json, datetime as dt
import pytest
from whatifs import core, drawn as DRAWN, scenes as SCN, media as MD, models as MDL
from whatifs.core import store, iso
from whatifs.org import learning as LRN

G_COUNT = {"kind": "counter", "label": "Pillows airborne", "from": 0, "to": 8000000000, "unit": ""}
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
    f = _free(); _item(f, "value")["value"] = 9000000000.0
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
    assert DRAWN.FREE_ITEMS_MAX == 10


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
