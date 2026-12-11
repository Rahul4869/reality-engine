"""JOB 19 item 5 (job 15 F3): THE COVER ART IS NOT BOUGHT AGAIN ON A RESUME. The key art bought for a package is marked (episode.ART_KEYS: which
prompt and words it was bought for), kept beside the checkpoint (checkpoint.save_art; restored with the stage) and drawn again for free when the
same video is resumed; another package buys new art; the switch ART_RESUME_ON FALSE buys again as before. The whole-production red case of job 15
is tests/test_duet_outage_production.py. Fake mode."""
import json, os
import pytest
from whatifs import core, episode as EP, checkpoint as CK, media as MD, art as ART


def _raw(out, side="a"):
    d = out if side == "a" else os.path.join(out, "_b"); os.makedirs(d, exist_ok=True)
    MD.fake_image(os.path.join(d, "thumb_raw.jpg"), 1920, 1080, "k"); return d


def test_the_mark_says_which_package_the_art_was_bought_for(tmp_path, setting):
    out = str(tmp_path); _raw(out); k = EP._art_key("a lighthouse", "WHAT IF")
    assert not EP._art_same(out, "a", k)
    EP._art_mark(out, "a", k)
    assert EP._art_same(out, "a", k) and not EP._art_same(out, "a", EP._art_key("a lighthouse", "ANOTHER")) and not EP._art_same(out, "b", k)
    setting("ART_RESUME_ON", "FALSE"); assert not EP._art_same(out, "a", k)


def test_the_runner_up_is_drawn_again_not_bought_again(tmp_path, setting, monkeypatch):
    setting("PKG_RESCUE_ON", "TRUE"); out = str(tmp_path); pkg = {"thumb_prompt_b": "the tide at night", "thumb_text_b": "GONE"}
    bought = []; real = ART.thumbnail
    monkeypatch.setattr(ART, "thumbnail", lambda *a, **k: bought.append(1) or real(*a, **k))
    monkeypatch.setattr(EP.QC, "check_thumb", lambda p, ph: (True, {}))
    assert EP._thumb_b(pkg, {}, out, "EPART1", False) and len(bought) == 1
    os.remove(os.path.join(out, "thumb_b.jpg"))
    assert EP._thumb_b(pkg, {}, out, "EPART1", False) and len(bought) == 1, "the runner-up's key art was bought a second time"
    assert EP._thumb_b(dict(pkg, thumb_prompt_b="another idea"), {}, out, "EPART1", False) and len(bought) == 2


def test_the_art_travels_with_the_checkpoint(tmp_path):
    """save_art keeps the art in Drive beside the checkpoint; restore on an empty folder (another machine) brings it back; clear removes it."""
    st = core.store(); out = tmp_path / "a"; out.mkdir(); ep = "EPART2"
    st.append("Episodes", [{"episode_id": ep, "slot_et": "2027-01-02T14:00:00Z", "status": "VISUALS", "notes": "attempts=1"}])
    (out / "plan.json").write_text("{}"); CK.save(str(out), ep, "plan")
    _raw(str(out)); _raw(str(out), "b"); EP._art_mark(str(out), "a", "k1"); EP._art_mark(str(out), "b", "k2")
    assert CK.save_art(str(out), ep, ["thumb_raw.jpg", EP.ART_KEYS, "_b/thumb_raw.jpg"])
    fresh = tmp_path / "b"; fresh.mkdir()
    assert CK.restore(ep, str(fresh)) == "plan"
    assert (fresh / "thumb_raw.jpg").is_file() and (fresh / "_b" / "thumb_raw.jpg").is_file() and EP._art_same(str(fresh), "a", "k1") and EP._art_same(str(fresh), "b", "k2")
    CK.clear(ep)
    assert CK.ART_KEY not in json.loads(json.dumps(CK._assets_of(next(r for r in st.rows("Episodes") if r["episode_id"] == ep))))
