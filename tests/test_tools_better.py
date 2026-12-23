"""TOOLS 4 (22 Dec 2026): a cheaper or better maker of a Short's pictures or clips is found by the scout, tested once beside the one in use, taken only when at
least as good, one change at a time, with the way back; a voice is only proposed. Fake mode: every page, answer and look is planted."""
import datetime as dt, json, sys, types
import pytest
from whatifs import bettertools as BT, core, costguard as CG, governor as G, looks as LK, makers as MK, notify as NT, samplekinds as SK, scout as SC, sellers as SL, shorts2 as SH, steward as STW
from tests.test_forever_makers import R, _png, _rows
NOW = dt.datetime(2027, 2, 7, 6, 0, tzinfo=dt.timezone.utc)      # a Sunday
EDIT, CLIP, PLAIN = "bytedance/seedream/v5.5/edit", "newmaker/newclip/image-to-video", "newmaker/newimg/v2"
# the makers' own words, read on fal's pages on 22 Dec 2026 (free, no key)
PAGE = {EDIT: "seedream v5.5 edit. Pricing is calculated per output image, including an input-image fee for each output generated. Each output costs $0.03 at 1K or 1.5K , $0.0525 at 2K , or $0.1185 at 4K , plus $0.012 per input image per output .",
        CLIP: "NewClip. Video costs $0.02 per second at 480p , $0.03 per second at 768p , and $0.075 per second at 1080p and 2K .",
        PLAIN: "NewImg. Your request will cost $ 0.002 per megapixel . Images are billed by rounding up to the nearest megapixel."}
TOKENS = "Nano. Text/thinking tokens (per 1M): $1.764 input, $8.823 output. Image tokens (per 1M): $1.764 input, $35.294 output."
SIZE = {"anyOf": [{"$ref": "#/components/schemas/ImageSize"}, {"type": "string", "enum": ["square", "portrait_16_9"]}]}
PROPS = {EDIT: {"prompt": {}, "num_images": {"type": "integer"}, "image_size": SIZE, "enable_safety_checker": {}, "output_format": {"enum": ["jpeg", "png"]}, "image_urls": {"type": "array"}},
         CLIP: {"prompt": {}, "image_url": {"type": "string"}, "duration": {"type": "integer", "minimum": 5, "maximum": 30}, "resolution": {"enum": ["480p", "768p", "1080p", "2k"]}, "seed": {}, "generate_audio": {}},
         PLAIN: {"prompt": {}, "image_size": SIZE, "num_images": {}, "seed": {}}}
CAT = {EDIT: "image-to-image", CLIP: "image-to-video", PLAIN: "text-to-image"}
LISTED = {EDIT: (0.03, "images"), CLIP: (0.02, "seconds"), PLAIN: (0.002, "megapixels")}

def _doc(p, need=("prompt",)): return {"components": {"schemas": {"NewInput": {"properties": p, "required": list(need)}}}}
def _say(noes=()): return {"answers": {k: "no" if k in noes else "yes" for k in SH.stills_asked()}, "remake": [], "inserts": []}
def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind]
def _changes(): return [(r["role"], r["from"], r["to"]) for r in core.store().rows("Model_Changes")]
def _list(*ids, released="2027-01-20", **more):
    core.store().append("Tool_Scout", [dict({"ts": core.iso(NOW), "endpoint_id": i, "name": i.split("/")[1], "category": CAT[i], "unit_price": LISTED[i][0], "unit": LISTED[i][1], "released": released, "licence": "commercial"}, **more) for i in ids])

@pytest.fixture(autouse=True)
def _bench(setting, monkeypatch, tmp_path):
    """Form D is the Short that is made; the sellers' table is put back after each test; the pages, the schemas and the looks are planted."""
    keep = [dict(d) for d in (SK.KINDS, SK.BODY, SK.FIXED_USD, SL.SECONDS)]
    from PIL import Image
    Image.new("RGB", (720, 1280), (90, 90, 90)).save(tmp_path / "sheet.png")
    for k, v in {"SHORT_SHARE_D": "100", "SHORT_SHEET_FILE": str(tmp_path / "sheet.png"), "SHORT_LOOK": "B", "SHORT_PLAIN_BY_MONTH": '{"2027-01": "pic_plain"}', "SHORT_CLIP_KIND": "clip_heygen_768_5s"}.items(): setting(k, v)
    monkeypatch.setattr(SC, "fal_schema", lambda m: _doc(PROPS[m])); monkeypatch.setattr(BT, "WORK", str(tmp_path)); monkeypatch.setattr(core, "WORK", str(tmp_path))
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "")); monkeypatch.setattr(LK, "plain_kind", lambda now=None, _r=LK._plain_pick: MK.use("plain", _r(NOW)))
    yield
    for d, k in zip((SK.KINDS, SK.BODY, SK.FIXED_USD, SL.SECONDS), keep): d.clear(); d.update(k)
    MK.FOUND.clear()

def _look(monkeypatch, bad=lambda p: False, noes=lambda names: ()):
    """The two looks of a Short's pictures, answering by the files' names: `cur..` = the maker in use, `new..` = the candidate."""
    import os
    asked = {"eye": [], "set": []}
    def eye(img, say, picture, ep): n = os.path.basename(img); asked["eye"].append(n); return {"ok": not bad(n), "shows": True, "clean": not bad(n), "why": "x", "show": ""}
    def look(paths, ep, roles=None): n = [os.path.basename(p) for p in paths]; asked["set"].append(n); return _say(noes(n))
    monkeypatch.setattr(SH, "_picture_eye", eye); monkeypatch.setattr(SH, "_stills_eye", look); return asked

def _go(now=NOW): return BT.weekly(now, fetch=lambda url: PAGE[url.split("/models/")[1]])


# ------------------------------------------------------------------ the scout reads pictures and voices too
def test_the_scout_reads_pictures_and_voices_and_his_live_cell_follows_once(setting):
    from whatifs import manage as MG
    assert set(core.DEFAULTS["SCOUT_CATEGORIES"][0].split(",")) == set(SC.CATEGORIES)
    setting("SCOUT_CATEGORIES", "image-to-video"); setting("TOOLS4_DONE", ""); MG.tools4_upgrade(core.store()); assert SC.categories() == core.DEFAULTS["SCOUT_CATEGORIES"][0].split(",")
    setting("SCOUT_CATEGORIES", "image-to-video"); MG.tools4_upgrade(core.store()); assert SC.categories() == ["image-to-video"], "moved once: a value he sets later stays"
    setting("TOOLS4_DONE", ""); setting("SCOUT_CATEGORIES", "text-to-image"); MG.tools4_upgrade(core.store()); assert SC.categories() == ["text-to-image"], "his own value stays"

def test_the_scouts_rows_say_when_a_model_came_and_under_which_licence(monkeypatch, setting):
    from whatifs import clips as CL
    monkeypatch.setattr(CL, "on", lambda: False); setting("SCOUT_ON", "TRUE"); setting("SCOUT_LAST", ""); setting("SCOUT_CATEGORIES", "image-to-image,text-to-image")
    monkeypatch.setattr(SC, "fal_catalog", lambda *a: [{"endpoint_id": EDIT if a == ("image-to-image",) else PLAIN, "metadata": {"display_name": "S", "status": "active", "date": "2026-11-11T09:00:00Z", "license_type": "commercial"}}])
    monkeypatch.setattr(SC, "fal_prices", lambda ids: {}); monkeypatch.setattr(SC, "aa_ranking", lambda *a: {}); SC.weekly(dt.datetime(2027, 2, 3, 6, 0, tzinfo=dt.timezone.utc))
    assert {(r["endpoint_id"], r["released"], r["licence"]) for r in core.store().rows("Tool_Scout")} == {(EDIT, "2026-11-11", "commercial"), (PLAIN, "2026-11-11", "commercial")}


# ------------------------------------------------------------------ one candidate, read from its maker's own page and inputs
def test_a_makers_price_is_the_dearest_word_of_its_own_page_at_our_size():
    assert BT.page_usd(PAGE[EDIT], "figure") == pytest.approx(0.042), "one picture at 1K and the fee of the one sheet"
    assert BT.page_usd(PAGE[PLAIN], "plain") == 0.002 and BT.page_usd("It costs $0.04 per image .", "figure") == 0.04
    assert BT.page_usd("$0.02 per megapixel", "figure") == 0.04, "the sheet it reads is billed as a picture too"
    assert BT.page_usd(PAGE[CLIP], "clip", "768p") == 0.03 and BT.page_usd("$0.05 per second", "clip", "720p") == 0.05
    assert BT.page_usd("$0.02 per second at 480p, $0.09 per second at 1080p", "clip", "720p") == 0.09, "our size is not named: the dearest"
    for t in (TOKENS, "no figure at all", "$0.001 per compute second"): assert BT.page_usd(t, "figure") is None, t

def test_a_candidates_request_is_built_from_its_own_inputs():
    row, why = BT.read("figure", EDIT, lambda u: PAGE[EDIT], 0.0503); assert why == "" and row["bound"] == pytest.approx(0.042), why
    assert row["args"] == {"image_size": {"width": 720, "height": 1280}, "num_images": 1, "enable_safety_checker": True, "output_format": "png"} and row["refs"] == "image_urls" and not row["seed"]
    row, why = BT.read("clip", CLIP, lambda u: PAGE[CLIP], 0.175); assert why == "" and row["bound"] == pytest.approx(0.15) and row["secs"] == 5 and row["start"] == "image_url"
    assert row["args"] == {"duration": 5, "resolution": "768p", "generate_audio": False} and row["seed"]

@pytest.mark.parametrize("props,page,need,word", [
    ({"prompt": {}, "image_urls": {"type": "array"}}, None, (), "upright"), ({"prompt": {}, "image_size": SIZE}, None, (), "sheet"), (None, TOKENS, (), "price"),
    (None, "This endpoint is deprecated. " + PAGE[EDIT], (), "retired"), (None, None, ("prompt", "lora_path"), "lora_path"), (None, PAGE[EDIT].replace("0.03 ", "0.30 "), (), "over the price rule"), ({}, None, (), "inputs")])
def test_what_cannot_do_the_job_or_cannot_be_priced_is_refused_with_its_reason(monkeypatch, props, page, need, word):
    monkeypatch.setattr(SC, "fal_schema", lambda m: _doc(PROPS[EDIT] if props is None else props, need)); row, why = BT.read("figure", EDIT, lambda u: page or PAGE[EDIT], 0.0503); assert row is None and word in why, why


# ------------------------------------------------------------------ found, tested, taken
def test_an_as_good_and_cheaper_maker_of_the_mans_pictures_is_taken_after_one_test_beside_the_one_in_use(monkeypatch):
    _list(EDIT); asked = _look(monkeypatch); r = _go(); assert r["taken"] == EDIT and r["job"] == "figure", r
    assert LK.figure_kind() == EDIT and LK.ready() == "" and _changes() == [("short_figure", "pic_google", EDIT)]
    assert asked["set"][0] == ["cur0.png", "cur1.png", "cur2.png"] and asked["set"][1] == ["new0.png", "new1.png", "new2.png"] and sorted(asked["set"][2]) == sorted(asked["set"][0] + asked["set"][1]), "each alone, then both as ONE set: the same man"
    c, = _cards("model_switch"); assert "the pictures with the man in them" in c["text"].lower() and "Rs" in c["text"] and "OLDMAKER short_figure" in str(c)
    assert LK.usd(True) == pytest.approx(0.042) and LK.plan_usd(True) == pytest.approx(0.042), "the plan and the door count the new price"
    assert {x["model"] for x in core.store().rows("Cost_Log")} == {"gemini-nano-banana-3", EDIT}

def test_the_taken_maker_is_asked_with_his_sheet_and_booked_at_its_price(monkeypatch, tmp_path):
    _list(EDIT); _look(monkeypatch); _go(); sent = []
    MK.FOUND.clear(); SK.KINDS.pop(EDIT); SK.BODY.pop(EDIT); SK.FIXED_USD.pop(EDIT)      # another job, another machine: the table is as it is typed
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setenv("FAL_KEY", "k")
    monkeypatch.setattr(SK, "_fal", lambda model, args, http: (sent.append((model, args)), ("paid", {"images": [{"url": "https://x/a.png"}]}, ""))[1]); monkeypatch.setattr(SK, "_fetch", lambda url, http: _png())
    LK.buyer({"picture": "he stands on a hill"}, str(tmp_path / "sheet.png"))("he stands", str(tmp_path / "f0.png"), "SHT4A", seed="s")
    model, body = sent[-1]; assert model == EDIT and len(body["image_urls"]) == 1 and body["image_size"] == {"width": 720, "height": 1280} and "seed" not in body
    row, = _rows("SHT4A"); assert row["model"] == EDIT and float(row["inr"]) == pytest.approx(0.042 * core.S("USD_INR", float), abs=0.01) and row["item"] == "image"

@pytest.mark.parametrize("bad,noes,word", [(lambda n: n == "new1.png", lambda n: (), "clean"), (lambda n: False, lambda n: ("light",) if n[0].startswith("new") else (), "light"),
                                           (lambda n: False, lambda n: ("figure",) if len(n) == 6 else (), "not the same man")])
def test_a_worse_maker_is_never_taken_and_not_tested_again_soon(monkeypatch, bad, noes, word):
    _list(EDIT); asked = _look(monkeypatch, bad, noes); r = _go(); assert r["taken"] == "" and word in r["why"], r
    assert LK.figure_kind() == "pic_google" and _changes() == [] and _cards("model_switch") == []
    n = len(asked["eye"]); assert _go(NOW + dt.timedelta(days=28)).get("job") is None and len(asked["eye"]) == n, "not again within the quarter"

def test_a_dearer_maker_must_win_outright_and_fit_the_months_plan(monkeypatch, setting):
    monkeypatch.setitem(PAGE, EDIT, PAGE[EDIT].replace("$0.03 ", "$0.05 ")); monkeypatch.setattr(G, "split", lambda now=None: {"free_inr": 5000}); _list(EDIT); _look(monkeypatch)
    r = _go(); assert r["taken"] == "" and "dearer" in r["why"], r
    setting("BETTER_SEEN", ""); setting("MODEL_SCOUT_LOG", ""); _look(monkeypatch, bad=lambda n: n == "cur1.png"); monkeypatch.setattr(G, "split", lambda now=None: {"free_inr": 0}); r = _go(); assert r.get("job") is None, "the month cannot carry it: no test is paid"
    setting("BETTER_SEEN", ""); setting("MODEL_SCOUT_LOG", ""); monkeypatch.setattr(G, "split", lambda now=None: {"free_inr": 5000}); assert _go()["taken"] == EDIT

def test_a_look_that_could_not_look_or_a_maker_in_use_that_failed_gives_no_verdict(monkeypatch):
    _list(EDIT); _look(monkeypatch); monkeypatch.setattr(SH, "_stills_eye", lambda paths, ep, roles=None: None); r = _go(); assert r["taken"] == "" and r["void"], r
    assert LK.figure_kind() == "pic_google" and EDIT not in BT._book()["seen"], "it is tested again later"

def test_a_candidate_that_cannot_deliver_loses_before_the_maker_in_use_is_paid(monkeypatch):
    _list(EDIT); _look(monkeypatch); real = SL.buy; paid = []
    def buy(kind, *a, **k):
        if kind == EDIT: raise RuntimeError("fal refused the job (422) - nothing billed")
        paid.append(kind); return real(kind, *a, **k)
    monkeypatch.setattr(SL, "buy", buy); r = _go(); assert r["taken"] == "" and "422" in r["why"] and paid == [], r


# ------------------------------------------------------------------ clips
def _clips(monkeypatch, make):
    """The clip each maker gives: make(kind) -> seconds of movement ("moves", "still", "jump", "wide")."""
    import subprocess
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None):
        core.cost("x", "fal", 1, 0.0, ep, model=SK.KINDS[kind]["model"])
        if SK.KINDS[kind]["ext"] == "png": SL._stand_in(kind, text, path, start, seed); return path
        how = make(kind); src = {"moves": "testsrc2=s=360x640:r=24:d=5", "still": "color=gray:s=360x640:r=24:d=5", "wide": "testsrc2=s=640x360:r=24:d=5", "jump": ""}[how]
        if how == "jump": subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=black:s=360x640:r=24:d=2.5", "-f", "lavfi", "-i", "color=white:s=360x640:r=24:d=2.5", "-filter_complex", "[0][1]concat=n=2:v=1:a=0", path], check=True)
        else: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-pix_fmt", "yuv420p", path], check=True)
        return path
    monkeypatch.setattr(SL, "buy", buy)

def test_an_as_good_clip_maker_is_taken_after_the_clip_checks(monkeypatch):
    _list(CLIP); _look(monkeypatch); _clips(monkeypatch, lambda k: "moves"); r = _go(); assert r["taken"] == CLIP, r
    assert LK.clip_kind() == CLIP and LK.clip_usd() == pytest.approx(0.15) and LK.clip_s() == 5 and LK.ready() == "" and _changes() == [("short_clip", "clip_heygen_768_5s", CLIP)]
    assert next(l for l in CG.lines("short", fmt="D") if l["key"] == "hero_clips")["calls"].keys() == {"sell:" + CLIP}

@pytest.mark.parametrize("how,word", [("still", "stands still"), ("jump", "jumps"), ("wide", "shape")])
def test_a_clip_that_stands_still_jumps_or_has_another_shape_is_never_taken(monkeypatch, how, word):
    _list(CLIP); _look(monkeypatch); _clips(monkeypatch, lambda k: how if k == CLIP else "moves"); r = _go(); assert r["taken"] == "" and word in r["why"] and LK.clip_kind() == "clip_heygen_768_5s", r


# ------------------------------------------------------------------ money, one change at a time
def test_nothing_is_paid_when_the_test_is_too_dear_the_door_is_shut_or_the_month_had_its_two(monkeypatch, setting):
    _list(EDIT, PLAIN, CLIP); asked = _look(monkeypatch)
    setting("BETTER_TEST_MOST_INR", "5"); assert _go().get("job") is None or _go()["job"] == "plain"; setting("BETTER_SEEN", ""); setting("MODEL_SCOUT_LOG", "")
    setting("BETTER_TEST_MOST_INR", core.DEFAULTS["BETTER_TEST_MOST_INR"][0]); monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (False, "the month is tight")); n = len(asked["eye"]); assert "tight" in _go()["why"] and len(asked["eye"]) == n
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "")); setting("BETTER_SEEN", json.dumps({"paid": ["2027-02-01", "2027-02-03"]})); assert "this month" in _go()["why"] and len(asked["eye"]) == n
    setting("BETTER_SEEN", ""); setting("BETTER_ON", "FALSE"); assert _go() == {} and len(asked["eye"]) == n

def test_the_whole_test_stays_inside_the_scouts_money_at_the_dearest_prices():
    for job in BT.JOBS: assert BT.worst_inr(job, *{"figure": (0.06, 0.06), "clip": (0.175, 0.175), "plain": (0.06, 0.06)}[job]) <= float(core.DEFAULTS["BETTER_TEST_MOST_INR"][0]) <= core.S("BAKEOFF_CAP_INR", float), job
    l = next(x for x in CG.lines("org") if x["key"] == "better_test"); assert l["n"] == BT.MONTH_MOST and l["inr"] == pytest.approx(BT.MONTH_MOST * core.S("BETTER_TEST_MOST_INR", float))

def test_one_test_a_week_and_the_scouts_own_test_counts(monkeypatch):
    _list(EDIT, PLAIN); asked = _look(monkeypatch); _go(); n = len(asked["eye"]); assert n and "week" in _go(NOW + dt.timedelta(hours=3))["why"] and len(asked["eye"]) == n

def test_while_another_change_is_young_nothing_is_tested(monkeypatch):
    core.store().append("Model_Changes", [{"ts": core.iso(NOW - dt.timedelta(days=5)), "role": "short_writer", "from": "a", "to": "b", "why": "x", "kind": "switch"}])
    _list(EDIT); asked = _look(monkeypatch); assert "one change at a time" in _go()["why"] and asked["eye"] == []
    assert "still on trial" in _go(NOW + dt.timedelta(days=14))["why"] and _go(NOW + dt.timedelta(days=28))["taken"] == EDIT      # the join of 23 Dec 2026: the book's own rule (changes.TRIAL_DAYS), not this module's 14 days

def test_the_book_of_changes_is_asked_once_it_is_on_the_branch(monkeypatch):
    """desk/safechange-22dec holds whatifs/changes.py (may_start(key, now) -> (ok, why)); it decides then, not the rule of this module."""
    m = types.ModuleType("whatifs.changes"); seen = []; m.may_start = lambda key, now=None, st=None: (seen.append(key), (False, "one change at a time: the book says so"))[1]
    monkeypatch.setitem(sys.modules, "whatifs.changes", m); import whatifs; monkeypatch.setattr(whatifs, "changes", m, raising=False)
    _list(EDIT); asked = _look(monkeypatch); assert "the book says so" in _go()["why"] and seen == ["short_figure"] and asked["eye"] == []


# ------------------------------------------------------------------ the way back
def test_his_tap_puts_the_old_maker_back_and_the_new_one_is_not_offered_again(monkeypatch):
    _list(EDIT); asked = _look(monkeypatch); _go(); row = _cards("model_switch")[0]
    assert "again" in STW._answer(row, "OLDMAKER short_figure") and LK.figure_kind() == "pic_google" and _changes()[-1] == ("short_figure", EDIT, "pic_google")
    n = len(asked["eye"]); _go(NOW + dt.timedelta(days=200)); assert len(asked["eye"]) == n

def test_a_taken_maker_that_dies_gives_the_work_back_to_the_typed_one(monkeypatch):
    _list(EDIT); _look(monkeypatch); _go(); MK.gone(EDIT, "404", NOW); assert LK.figure_kind() == "pic_google" and LK.ready() == ""

def test_a_taken_maker_whose_row_is_lost_never_stops_a_short(setting):
    setting("SHORT_FIGURE_KIND", "somebody/lost/edit"); setting("SHORT_CLIP_KIND", "somebody/lost/image-to-video"); setting("SHORT_PLAIN_KIND", "somebody/lost"); setting("MAKERS_FOUND", "not json")
    assert (LK.figure_kind(), LK.plain_kind(), LK.clip_kind()) == ("pic_google", "pic_plain", "clip_heygen_768_5s") and LK.ready() == ""


# ------------------------------------------------------------------ the voice is only proposed; the live caller
def test_a_cheaper_voice_is_only_told_and_his_voice_speaks_on(monkeypatch):
    core.store().append("Tool_Scout", [{"ts": core.iso(NOW), "endpoint_id": "newmaker/tts/v2", "name": "NewVoice 2", "category": "text-to-speech", "unit_price": 0.02, "unit": "1000 characters", "released": "2027-01-20", "licence": "commercial"}])
    _look(monkeypatch); was = core.S("SHORT_VOICE_D"); _go(); c, = _cards("model_new"); assert "newmaker/tts/v2" in c["text"] and was.split("|")[1] in c["text"] and "Open Claude" in c["text"] and "speaks every Short" in c["text"]
    assert core.S("SHORT_VOICE_D") == was and _changes() == [] and core.store().rows("Cost_Log") == []
    _go(NOW + dt.timedelta(days=30)); assert len(_cards("model_new")) == 1, "once a quarter at most"

def test_the_sunday_block_calls_it_only_outside_a_pause_and_only_when_no_other_test_ran():
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG); i = src.index("BETT.weekly("); line = src[src.rindex("\n", 0, i):src.index("\n", i)]; assert "not paused()" in line and "test_candidates() is None" in line and src.index("strftime(\"%a\") in (\"Sun\",)") < i
