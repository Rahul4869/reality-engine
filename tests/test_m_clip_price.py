"""Job 26 T24a (F76): the hero clip row prices what fal charges (fal's page, read by the desk on 17 Dec 2026: 0.02 / 0.035 / 0.075 / 0.075 USD a
second at 480p / 768p / 1080p / 2k), in the built-in row AND, once, in his live cell where it still holds the old figures. Fake mode."""
import json
from whatifs import core, clips as CL, manage as MG

HEY = "heygen/heygen-video/image-to-video"
OLD = {"480p": 0.02, "768p": 0.02, "1080p": 0.06, "2k": 0.06}
NEW = {"480p": 0.02, "768p": 0.035, "1080p": 0.075, "2k": 0.075}


def _row(rows): return next(r for r in rows if r["id"] == HEY)


def _settings(): return {r.get("key"): r.get("value") for r in core.store().rows("Settings")}


def test_the_hero_clip_row_prices_what_fal_charges():
    r = _row(json.loads(core.DEFAULTS["CLIP_MODELS"][0]))
    assert r["usd_s"] == NEW, r["usd_s"]
    assert CL.usd_s(r) == 0.035 and abs(CL.usd(r, 6.2) - 7 * 0.035) < 1e-9
    assert core.DEFAULTS["PRICE_KLING_USD"][0] == "0.175" and core.DEFAULTS["PRICE_LIVING_USD"][0] == "0.175"     # 5 s x 0.035, the fallbacks
    assert core.DEFAULTS["CLIPPRICE_FLIPS_DONE"][0] == ""


def test_the_one_time_move_corrects_an_old_live_hero_row_once():
    other = {"id": "fal-ai/other/image-to-video", "name": "Other", "usd_s": {"768p": 0.07}, "res": "768p", "base": 0.35, "read": "2026-11-20"}
    hey = {**_row(json.loads(core.DEFAULTS["CLIP_MODELS"][0])), "usd_s": dict(OLD), "base": 0.1}
    core.set_setting("CLIP_MODELS", json.dumps([hey, other])); core.set_setting("PRICE_KLING_USD", "0.10"); core.set_setting("PRICE_LIVING_USD", "0.10")
    core.set_setting("CLIPPRICE_FLIPS_DONE", "")
    MG.clipprice_upgrade(core.store())
    rows = json.loads(_settings()["CLIP_MODELS"])
    h = _row(rows)
    assert h["usd_s"] == NEW and h["base"] == 0.1, h
    assert {k: v for k, v in h.items() if k != "usd_s"} == {k: v for k, v in hey.items() if k != "usd_s"}     # every other field kept
    assert json.dumps(rows[1]) == json.dumps(other)                                                           # the other row, as it was
    s = _settings(); assert s["PRICE_KLING_USD"] == "0.175" and s["PRICE_LIVING_USD"] == "0.175"
    stamp = s["CLIPPRICE_FLIPS_DONE"]; assert stamp.strip()
    core.set_setting("CLIP_MODELS", json.dumps([hey, other]))                                                # a second call changes nothing
    MG.clipprice_upgrade(core.store())
    s = _settings(); assert _row(json.loads(s["CLIP_MODELS"]))["usd_s"] == OLD and s["CLIPPRICE_FLIPS_DONE"] == stamp


def test_a_live_row_with_other_figures_is_left_and_told(monkeypatch):
    from whatifs import notify as NT
    told, said = [], []
    monkeypatch.setattr(NT, "send", lambda *a, **k: told.append(a))
    monkeypatch.setattr(MG, "log", lambda m, *a, **k: said.append(m))
    hey = {**_row(json.loads(core.DEFAULTS["CLIP_MODELS"][0])), "usd_s": {"480p": 0.02, "768p": 0.05, "1080p": 0.06, "2k": 0.06}}
    core.set_setting("CLIP_MODELS", json.dumps([hey])); core.set_setting("PRICE_KLING_USD", "0.25"); core.set_setting("CLIPPRICE_FLIPS_DONE", "")
    MG.clipprice_upgrade(core.store())
    s = _settings()
    assert _row(json.loads(s["CLIP_MODELS"]))["usd_s"]["768p"] == 0.05 and s["PRICE_KLING_USD"] == "0.25"
    assert told == [] and len([m for m in said if HEY in m]) == 1, said


def test_a_missing_cell_moves_nothing():
    st = core.store()
    before = [dict(r) for r in st.rows("Settings") if r.get("key") in ("CLIP_MODELS", "PRICE_KLING_USD", "PRICE_LIVING_USD")]
    core.set_setting("CLIPPRICE_FLIPS_DONE", "")
    MG.clipprice_upgrade(st)
    assert [dict(r) for r in st.rows("Settings") if r.get("key") in ("CLIP_MODELS", "PRICE_KLING_USD", "PRICE_LIVING_USD")] == before
    assert _settings()["CLIPPRICE_FLIPS_DONE"].strip()


def test_every_clip_row_names_its_page_and_read_date():
    for r in json.loads(core.DEFAULTS["CLIP_MODELS"][0]):
        assert str(r.get("page") or "").startswith("https://") and len(str(r.get("read") or "")) == 10, r["id"]
