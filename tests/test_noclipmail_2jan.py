"""2 Jan 2027: while our own movement makes every scene (cell MOVERS = own) nobody is told about a clip model that is bought, and none is looked for; the cell brings both back."""
import pytest
from whatifs import core, filmmodels as FMD, samplekinds as SK, scout as SC, steward as SW


@pytest.mark.parametrize("movers, told", [("own", 0), ("modal", 2)])
def test_a_newer_or_ending_clip_model_is_a_line_only_where_clips_are_bought(setting, monkeypatch, movers, told):
    setting("MOVERS", movers); a = [SK.KINDS[k]["model"] for k in FMD._makers()][0]; vendor = a.split("/")[0]
    monkeypatch.setattr(SC, "fal_status", lambda ids: {m: "deprecated" if m == a else "active" for m in ids})
    monkeypatch.setattr(SC, "fal_catalog", lambda category="image-to-video": [{"endpoint_id": a, "metadata": {"status": "active", "date": "2026-09-01"}}, {"endpoint_id": f"{vendor}/newer-video/image-to-video", "metadata": {"display_name": "Newer Video", "status": "active", "date": "2099-12-01"}}])
    SC.makers_week(); rows = [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith(("newer_clip|", "clip_ending|", "mover_ending|"))]; assert (len(rows) >= told) and bool(rows) is bool(told), rows


def test_the_steward_looks_for_none_and_sends_no_card(setting):
    setting("MOVERS", "own"); asked = []; assert SW.discover(lambda url: asked.append(url) or "") == [] and asked == [] and SW.scout_card() is None
    setting("MOVERS", "modal"); SW.discover(lambda url: asked.append(url) or ""); assert asked
