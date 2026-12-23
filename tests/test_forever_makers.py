"""FOREVER 2 (22 Dec 2026, the audit's A3): a maker of the form-D Shorts that its seller no longer has gives way to the next fitting maker of the same
job by itself - through the same money door, at its own price, told once; asked for nothing before the script and the voice are paid; the ids are read
by the Model Steward every week. Fake mode, no key, no network: every seller is planted."""
import datetime as dt, io, json, os
import pytest
from PIL import Image
from whatifs import anim as AN, clips as CL, core, costguard as CG, governor as G, looks as LK, makers as MK, models as M, samplekinds as SK, scout as SC, sellers as SL, shorts2 as SH, silence as SIL, steward as ST
from tests.test_s1d_clips import _d_run

HEY, TURBO = SK.KINDS["clip_heygen_768_5s"]["model"], SK.KINDS["clip_h3turbo_768_3s"]["model"]
SCHNELL, FIG = SK.KINDS["pic_plain"]["model"], SK.KINDS["pic_google"]["model"]
T0 = dt.datetime(2027, 2, 3, 6, 0, tzinfo=dt.timezone.utc)


def _png():
    b = io.BytesIO(); Image.new("RGB", (72, 128), (200, 90, 20)).save(b, "PNG"); return b.getvalue()

def _rows(ep, item=None):
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep and item in (None, r["item"])]

def _told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("maker|")]

class R:
    def __init__(self, code, body=""): self.status_code, self.text = code, body
    def json(self): return json.loads(self.text or "{}")

@pytest.fixture
def sellers(monkeypatch):
    """The paid road with planted sellers: `dead` = the models their seller no longer has; every other one sells. sent = who was asked."""
    dead, sent = set(), []
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False)
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, "")); monkeypatch.setattr(CL, "shape_ok", lambda *a: (True, ""))
    def call(kind, text, start=None, refs=(), voice=None, http=None, seed=None):
        k = SK.KINDS[kind]; sent.append((kind, len(refs)))
        if k["model"] in dead: return {"state": "failed", "usd": 0.0, "data": None, "extra": None, "model": k["model"], "why": "fal refused the job (404): " + SK.GONE}
        return {"state": "paid", "usd": k["bound"], "data": _png(), "extra": None, "model": k["model"], "why": ""}
    monkeypatch.setattr(SK, "call", call); return dead, sent


# ------------------------------------------------------------------ the seller's answer
@pytest.mark.parametrize("code,body,gone", [(404, "", True), (410, "", True), (400, '{"detail": "This endpoint is deprecated"}', True), (400, '{"error": {"message": "models/x is no longer available"}}', True),
                                            (422, '{"detail": "image_url: field required"}', False), (400, '{"detail": "invalid model input: file not found"}', False), (401, "no key", False), (403, "balance exhausted", False)])
@pytest.mark.parametrize("kind", ["pic_plain", "pic_google"])
def test_a_missing_or_retired_model_is_told_apart_from_any_other_refusal(monkeypatch, code, body, gone, kind):
    monkeypatch.setenv("FAL_KEY", "k"); monkeypatch.setenv("GEMINI_KEY", "k")
    http = type("H", (), {"post": staticmethod(lambda *a, **k: R(code, body))})
    r = SK.call(kind, "a road", http=http); assert r["state"] == "failed" and r["usd"] == 0.0 and (SK.GONE in r["why"]) is gone and f"({code})" in r["why"], r


def test_the_sellers_door_says_gone_and_books_nothing(sellers, tmp_path):
    dead, sent = sellers; dead.add(SCHNELL)
    with pytest.raises(SL.Gone, match="404"): SL.buy("pic_plain", "a road", "SHM1", str(tmp_path / "f0.png"))
    assert len(sent) == 1 and _rows("SHM1") == []


# ------------------------------------------------------------------ the next fitting maker, inside the same door, at its own price
def test_a_dead_clip_maker_gives_way_to_the_next_at_its_own_price_and_he_is_told_once(sellers, tmp_path, setting):
    dead, sent = sellers; dead.add(HEY); start = str(tmp_path / "f0.png"); open(start, "wb").write(_png())
    assert LK.clip_kind() == "clip_heygen_768_5s" and LK.clip_usd() == 0.175
    for i in range(2): LK.clip(start, "the wind turns", str(tmp_path / f"c{i}.mp4"), "SHM2", start, seed=f"s{i}", need=2.4)
    assert [k for k, _n in sent] == ["clip_heygen_768_5s", "clip_h3turbo_768_3s", "clip_h3turbo_768_3s"], "the dead one is asked once, never again"
    rows = _rows("SHM2", "hero_clip"); assert [r["model"] for r in rows] == [TURBO, TURBO] and all(float(r["units"]) == 3 for r in rows)
    assert abs(sum(float(r["inr"]) for r in rows) - 2 * 0.15 * core.S("USD_INR", float)) < 0.02      # its own price, once a clip
    assert LK.clip_kind() == "clip_h3turbo_768_3s" and LK.clip_usd() == 0.15 and LK.clip_s() == 3.0      # every estimate, the plan and the month's share follow
    line = next(l for l in CG.lines("short", fmt="D") if l["key"] == "hero_clips"); assert line["calls"].keys() == {"sell:clip_h3turbo_768_3s"}, line
    t, = _told(); assert "moving clips" in t["text"] and "Nothing for you to do" in t["text"] and "Rs" in t["text"] and t["kind"] == "model_switch", t["text"]
    assert core.S("SHORT_CLIP_KIND") == "clip_heygen_768_5s", "his pick stays written: it comes back when the seller has it again"


def test_a_clip_too_short_for_its_shot_is_never_taken(sellers, tmp_path):
    """In the middle of a Short planned with 5-second clips: a 3-second clip cannot cover a 4.5-second shot. This Short ends; the next is planned for the new maker."""
    dead, sent = sellers; dead.add(HEY); start = str(tmp_path / "f0.png"); open(start, "wb").write(_png())
    with pytest.raises(SL.Gone): LK.clip(start, "the wind turns", str(tmp_path / "c0.mp4"), "SHM3", start, need=4.5)
    assert len(sent) == 1 and _rows("SHM3") == [] and LK.clip_kind() == "clip_h3turbo_768_3s" and len(_told()) == 1


def test_the_money_door_is_asked_again_before_a_dearer_maker(sellers, tmp_path, monkeypatch, setting):
    dead, sent = sellers; dead |= {TURBO}; setting("SHORT_CLIP_KIND", "clip_h3turbo_768_3s"); start = str(tmp_path / "f0.png"); open(start, "wb").write(_png()); asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est) or False, "Rs 3 left"))
    with pytest.raises(SL.Gone): LK.clip(start, "the wind turns", str(tmp_path / "c0.mp4"), "SHM4", start, need=2.0)
    assert len(sent) == 1 and asked == [pytest.approx(0.175 * core.S("USD_INR", float))] and _rows("SHM4") == []      # the cheapest a second is HeyGen's, dearer than the dead one a clip: asked, refused, nothing bought


def test_the_figures_picture_goes_to_googles_other_picture_model_with_the_sheet(sellers, tmp_path, monkeypatch, setting):
    """The one maker of the table that takes the figure's sheet is gone: the picture model of role gem_image (tab Models - the pipeline tests and renews it) draws him, with the sheet."""
    dead, sent = sellers; dead.add(FIG); sheet = str(tmp_path / "sheet.png"); open(sheet, "wb").write(_png()); asked = []
    monkeypatch.setattr(M, "model", lambda role: "other-picture-model" if role == "gem_image" else None)
    def google(prompt, refs, path, ep, aspect="16:9"): asked.append((prompt, refs, aspect)); core.cost("image_ref", "google", 1, core.S("PRICE_GEM_IMAGE_USD", float), ep); open(path, "wb").write(_png()); return path
    monkeypatch.setattr(AN, "gemini_image", google)
    shot = {"picture": "the man stands on a road", "figure": True}; still = LK.buyer(shot, sheet)
    for i in range(2): assert still(LK.words(shot), str(tmp_path / f"f{i}.png"), "SHM5")[0].endswith(f"f{i}.png")
    assert [k for k, _n in sent] == ["pic_google"] and [(p, r, a) for p, r, a in asked] == [(LK.words(shot), [sheet], "9:16")] * 2, (sent, asked)
    assert LK.usd() == LK.plan_usd() == core.S("PRICE_GEM_IMAGE_USD", float), "an estimate counts the maker that is really asked"
    line = next(l for l in CG.lines("short", fmt="D") if l["key"] == "pictures")
    assert line["item"] == "image_ref" and line["calls"].keys() == {"sell:" + MK.ROLE}, line
    assert len(_told()) == 1 and "the pictures" in _told()[0]["text"]


def test_a_picture_without_him_goes_to_the_other_plain_maker(sellers, tmp_path, setting):
    dead, sent = sellers; dead.add(SCHNELL); setting("SHORT_PLAIN_KIND", "pic_plain"); shot = {"picture": "an empty road at dusk", "figure": False}
    LK.buyer(shot, "sheet.png")(LK.words(shot), str(tmp_path / "f0.png"), "SHM6")
    assert sent == [("pic_plain", 0), ("pic_google", 0)] and LK.plain_kind() == "pic_google" and LK.usd(False) == SK.KINDS["pic_google"]["bound"]


def test_with_no_maker_left_the_short_is_not_started_and_he_is_told_what_to_do(sellers, setting):
    setting("SHORT_SHEET_FILE", "sheet.png"); assert LK.ready() == ""
    for k in LK.CLIP_KINDS: MK.gone(k, "retired", T0)
    assert "no maker" in LK.ready() and "clips" in LK.ready()
    last = _told()[-1]; assert last["kind"] == "model_plan" and "Claude" in last["text"] and last["tier"] == "now", last
    from whatifs import notify as NT
    assert "Open Claude" in NT.phone(last) and (core.parse_iso(last["expires_at"]) - core.parse_iso(last["created"])).days >= 29, NT.phone(last)
    assert [r["kind"] for r in _told()] == ["model_switch", "model_switch", "model_plan"], "one message a maker that was in use, none for one that was not"


def test_the_switch_off_is_as_before(sellers, tmp_path, setting):
    dead, sent = sellers; dead.add(SCHNELL); setting("MAKER_NEXT_ON", "FALSE"); setting("SHORT_PLAIN_KIND", "pic_plain"); shot = {"picture": "an empty road", "figure": False}
    with pytest.raises(RuntimeError, match="nothing billed"): LK.buyer(shot, "sheet.png")(LK.words(shot), str(tmp_path / "f0.png"), "SHM7")
    assert len(sent) == 1 and _told() == [] and LK.plain_kind() == "pic_plain"


# ------------------------------------------------------------------ asked before the script and the voice are paid
def test_the_makers_are_asked_before_the_script_is_written(monkeypatch, tmp_path, setting):
    """The whole run: fal's own listing and page say the clip maker is gone - free to ask - and the writer starts with the next one in place."""
    _d_run(monkeypatch, tmp_path, setting); seen = {}
    monkeypatch.setattr(MK, "FAKE", False); monkeypatch.setattr(MK, "_google", lambda mid: True)
    monkeypatch.setattr(SC, "fal_status", lambda ids: {i: "missing" if i == HEY else "active" for i in ids}); monkeypatch.setattr(MK, "_page", lambda mid: False if mid == HEY else True)
    def write(*a, **k): seen["kind"] = LK.clip_kind(); raise RuntimeError("the test ends here")
    monkeypatch.setattr(SH, "write", write)
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHM8"); assert seen == {"kind": "clip_h3turbo_768_3s"}, (seen, r)
    assert len(_told()) == 1


@pytest.mark.parametrize("listing,page,there", [("active", None, True), ("missing", False, False), ("missing", True, None), ("missing", None, None), (None, None, None)])
def test_one_missing_line_or_an_unread_page_never_moves_a_maker(monkeypatch, listing, page, there):
    """Gone = the listing does not show it AND its own page says so; what could not be read changes nothing."""
    monkeypatch.setattr(MK, "FAKE", False)
    def status(ids):
        if listing is None: raise OSError("no answer")
        return {i: listing for i in ids}
    monkeypatch.setattr(SC, "fal_status", status); monkeypatch.setattr(MK, "_page", lambda mid: page); assert MK.there("clip_heygen_768_5s") is there


# ------------------------------------------------------------------ the Steward's weekly look
def _week(setting, monkeypatch, pages, now):
    setting("MODEL_LADDERS", json.dumps({"hero": [], "living": [], "still": [], "premium": []})); setting("MODEL_UPGRADE_SCOUT_ON", "FALSE")
    monkeypatch.setattr(MK, "FAKE", False); monkeypatch.setattr(MK, "_google", lambda mid: None); monkeypatch.setattr(SC, "fal_status", lambda ids: {i: "active" for i in ids}); asked = []
    ST.watch(fetch=lambda url: asked.append(url) or pages.get(url.split("models/", 1)[-1], "$0.035 per second"), now=now); return asked


def test_the_steward_reads_the_makers_pages_every_week_and_moves_before_the_last_day(monkeypatch, setting):
    asked = _week(setting, monkeypatch, {}, T0); assert any(u.endswith(HEY) for u in asked) and LK.clip_kind() == "clip_heygen_768_5s"
    page = {HEY: "This endpoint will be deprecated on February 28, 2027. $0.035 per second"}
    _week(setting, monkeypatch, page, T0 + dt.timedelta(days=1)); lead = core.S("MODEL_SWITCH_LEAD_DAYS", int)
    assert LK.clip_kind() == ("clip_heygen_768_5s" if 24 > lead else "clip_h3turbo_768_3s")
    _week(setting, monkeypatch, page, dt.datetime(2027, 2, 26, 6, tzinfo=dt.timezone.utc)); assert LK.clip_kind() == "clip_h3turbo_768_3s" and len(_told()) == 1 and "28 Feb" in _told()[0]["text"]
    _week(setting, monkeypatch, page, dt.datetime(2027, 3, 5, 6, tzinfo=dt.timezone.utc)); assert len(_told()) == 1 and LK.clip_kind() == "clip_h3turbo_768_3s"


def test_a_maker_that_is_there_again_gets_its_job_back_once(monkeypatch, setting):
    MK.gone("clip_heygen_768_5s", "404", T0); assert LK.clip_kind() == "clip_h3turbo_768_3s"
    _week(setting, monkeypatch, {}, T0 + dt.timedelta(days=7)); assert LK.clip_kind() == "clip_heygen_768_5s"
    MK.gone("clip_heygen_768_5s", "404", T0 + dt.timedelta(days=8)); _week(setting, monkeypatch, {}, T0 + dt.timedelta(days=14)); assert LK.clip_kind() == "clip_h3turbo_768_3s", "twice gone stays gone: no see-saw"
    assert len(_told()) == 1


def test_the_card_of_the_silence_names_it(setting, monkeypatch):
    from whatifs import publicdoor as DOOR, formats as FMT
    setting("SHORT_SHEET_FILE", "sheet.png"); monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "")); monkeypatch.setattr(FMT, "short_shares", lambda: {"D": 1})
    for k in LK.CLIP_KINDS: MK.gone(k, "retired", T0)
    why, do = SIL.reason(T0, T0 - dt.timedelta(days=5)); assert "no maker" in why and "Claude" in do, (why, do)


# ------------------------------------------------------------------ the join of 23 Dec 2026: the one book of what the pipeline changed by itself (whatifs/changes.py, SAFECHANGE)
def test_a_maker_that_gave_way_stands_in_the_book_and_is_closed_when_it_is_back(monkeypatch, setting):
    """Without its line the watch would blame the newest change that IS in the book for worse films, and take an innocent one back."""
    from whatifs import changes as CH
    assert MK.gone("clip_heygen_768_5s", "fal refused the job (404)", T0)
    r, = [x for x in core.store().rows("Model_Changes") if x["role"] == "short_clip"]; assert (r["from"], r["to"], r["kind"]) == (HEY, TURBO, "switch") and "no longer has it" in r["why"]
    assert [c["role"] for c in CH.on_trial(T0 + dt.timedelta(days=1))] == ["short_clip"] and CH.in_use(r) == TURBO, "on trial: the next change of our own waits for it"
    assert not CH.may_start("opus", T0 + dt.timedelta(days=1))[0] and not CH.can_go_back(r), "and there is nothing to go back to"
    l, = CH.lines(T0 + dt.timedelta(days=1)); assert l["what"].startswith("The clip maker of the Shorts: ") and l["how"] == "on trial", l
    monkeypatch.setattr(MK, "there", lambda kind: True); MK.weekly({HEY: {"status": "ok"}}, T0 + dt.timedelta(days=8))
    assert LK.clip_kind() == "clip_heygen_768_5s"; r, = [x for x in core.store().rows("Model_Changes") if x["role"] == "short_clip"]; assert r["state"] == "went back" and CH.on_trial(T0 + dt.timedelta(days=9)) == []


def test_a_maker_nobody_uses_is_no_line_of_the_book(setting):
    assert MK.gone("clip_h3turbo_768_3s", "its page says it is retired", T0) and core.store().rows("Model_Changes") == []


def test_a_maker_the_pipeline_took_can_go_back_but_never_to_one_that_is_gone(setting):
    """The join of 23 Dec 2026: both kinds of line have the same role. The one the pipeline took by itself (TOOLS 4) has a way back; one that stood in for a lost maker has none."""
    from whatifs import changes as CH, steward as STW
    row = {"job": "figure", "model": "newmaker/man/edit", "bound": 0.03, "refs": "image_urls", "start": "", "args": {}}; now = core.now_utc()
    setting("MAKERS_FOUND", json.dumps({row["model"]: row})); STW.switch("short_figure", {"id": row["model"]}, "tested beside it: as good", tier="week")
    try:
        c, = CH.on_trial(now + dt.timedelta(days=1)); assert CH.in_use(c) == row["model"] and CH.can_go_back(c)
        CH.take_back(c, "the film judge passed 1 of the 6 Shorts made since", now + dt.timedelta(days=9)); assert LK.figure_kind() == "pic_google" and CH.on_trial(now + dt.timedelta(days=9)) == []
        STW.switch("short_figure", {"id": row["model"]}, "once more", tier="week"); c, = CH.on_trial(now + dt.timedelta(days=10)); setting("MAKERS_GONE", json.dumps({SK.KINDS["pic_google"]["model"]: {"on": "2027-01-05", "why": "gone", "n": 1}}))
        assert not CH.can_go_back(c), "the maker before it is gone from its seller"
    finally: MK.forget(row["model"])
