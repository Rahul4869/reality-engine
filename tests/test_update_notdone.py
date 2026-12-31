"""UPDATE 1 U11 (the owner's order, 13 Dec 2026): "Nothing observed is stored while a limitation keeps it undone in silence" - every technique the
outside learning files carries one mark set by code (done by us / can do now / needs, with what and a rupee figure when the price cells give one),
and the weekly message carries at most 3 lines of what winning channels do that we cannot yet; a line leaves once told or done."""
import datetime as dt
import json

from whatifs import core, notdone as ND

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)


def test_the_mark_is_set_by_code_with_what_it_needs_and_its_figure():
    assert ND.mark("a host on camera reacts")[0] == ND.NEEDS and "face" in ND.mark("a host on camera reacts")[1]
    k, what, inr = ND.mark("every shot moving, no stills")
    rs = 5 * core.S("PRICE_LIVING_USD", float) / 5 * core.S("USD_INR", float) * core.S("SHORTS_PER_MONTH", int)      # the pipeline's own price cells
    assert k == ND.NEEDS and inr == round(rs) and ND.label(k, what, inr) == f"needs: 5 more moving seconds a Short; about Rs {round(rs)} a month"
    assert ND.mark("first-person POV opening")[0] == ND.DONE and ND.label(*ND.mark("captions word by word")).startswith("done by us: captions")
    assert ND.mark("a split screen with a map")[0] == ND.CAN and ND.label(*ND.mark("a split screen")) == "can do now"
    assert ND.mark("a trending sound under the reveal")[0] == ND.NEEDS                 # read before 'sound' is ours


def test_a_row_of_several_aspects_is_needs_if_any_aspect_needs_else_can_else_done():
    assert ND.row_mark(["POV", "fast cuts", "a trending sound"]).startswith("needs: a trending licensed sound")
    assert ND.row_mark(["POV", "a split screen"]) == ND.CAN
    assert ND.row_mark(["POV", "fast cuts", "unknown"]).startswith("done by us")
    assert ND.title_mark("What if your bath boiled?").startswith("done by us") and ND.title_mark("Your bath is boiling").startswith("done by us")
    assert ND.title_mark("The Moon fell on Tuesday") == ND.CAN


def test_every_filed_technique_carries_its_mark(setting, monkeypatch):
    from whatifs import craft as CR, playbook as PB
    assert all("mark" in core.TABS[t] for t in ("Technique_Library", "Trend_Brief", "Playbook", "Small_Watch"))
    setting("TECHNIQUE_RESEARCH_ON", "TRUE"); setting("OUTLIER_RANK_ON", "FALSE")
    CR.research_techniques()
    rows = core.store().rows("Technique_Library"); assert rows and all(r.get("mark") for r in rows), rows
    ok, _bad = PB.vet([{"rule": "Show a presenter on camera in the first second", "department": "writer", "metric": "hold", "source_url": "https://example.org/a"}])
    assert ok and ok[0]["mark"].startswith("needs: a real face on camera"), ok


def _lib(ts, hook, vid):
    return {"ts": ts, "video_id": vid, "title": "t", "hook_device": hook, "first_3s_visual": "POV", "cut_rhythm": "fast cuts", "sound_moment": "", "payoff_structure": "",
            "mark": ND.row_mark([hook, "POV", "fast cuts"])}


def test_the_weekly_lines_are_at_most_three_newest_and_most_seen_first_and_leave_once_told(setting):
    st = core.store()
    st.append("Technique_Library", [_lib("2026-12-10T00:00:00Z", "a host on camera", "a1"), _lib("2026-12-18T00:00:00Z", "a trending sound drop", "a2"),
                                    _lib("2026-12-18T01:00:00Z", "a trending song under it", "a3"), _lib("2026-12-12T00:00:00Z", "a live stream clip", "a4"),
                                    _lib("2026-12-11T00:00:00Z", "a drone shot of the city", "a5"), _lib("2026-12-18T00:00:00Z", "POV", "a6")])
    wl = ND.week_lines(NOW); lines = [l for l, _g in wl]
    assert len(lines) == 3 and "trending licensed sound" in lines[0] and all(l.startswith("Seen on winning channels and not done by us yet: ") for l in lines), lines
    assert wl[0][1]["n"] == 2 and all(len(l) <= 220 for l in lines)
    ND.told(wl[:1], NOW)                                                   # only the first went (the head's cut kept the others out)
    left = [l for l, _g in ND.week_lines(NOW)]
    assert len(left) == 3 and not any("trending" in l for l in left) and lines[1] in left and "face on camera" in left[2], left      # the told leave; the unsaid wait their turn
    assert all("; told 2026-12-20" in r["mark"] for r in st.rows("Technique_Library") if r["video_id"] in ("a2", "a3"))


def test_a_needs_line_that_became_done_leaves_by_itself(setting, monkeypatch):
    core.store().append("Technique_Library", [_lib("2026-12-18T00:00:00Z", "a host on camera", "b1")])
    assert ND.week_lines(NOW)
    monkeypatch.setattr(ND, "_NEED", [])                                   # the limitation is gone: its words no longer read NEEDS
    assert ND.week_lines(NOW) == []


def test_the_weekly_message_carries_the_lines_after_his_alarms_and_needs_and_stamps_only_what_went(setting, monkeypatch):
    from whatifs import digests as DG, wa as WA, publish as PUB
    core.store().append("Trend_Brief", [{"week": "2026-W51", "kind": "rule", "item": "Film real footage on location", "detail": "", "source": "trend scout",
                                         "mark": ND.label(*ND.mark("Film real footage on location"))}])
    top = DG.head("weekly", NOW)
    assert "Seen on winning channels and not done by us yet: Film real footage on location - needs real filmed footage" in top, top
    assert top.index("Needs you") < top.index("Seen on winning channels")
    monkeypatch.setattr(WA, "push", lambda *a, **k: "wamid.1"); monkeypatch.setattr(PUB, "email", lambda *a, **k: False)
    DG._send_new("weekly", NOW)
    assert "; told " in core.store().rows("Trend_Brief")[0]["mark"] and ND.week_lines(NOW) == []


def test_the_dashboard_shows_them_among_the_observations(setting):
    from whatifs import owner_view as OV
    core.store().append("Playbook", [{"rule_id": "PBX", "department": "writer", "rule": "Do a collab with a bigger channel", "status": "queued", "added": "2026-12-18T00:00:00Z",
                                      "mark": ND.label(*ND.mark("Do a collab with a bigger channel"))}])
    items = OV.observations()["items"]
    assert any("Seen on winning channels and not done by us yet: Do a collab" in str(i.get("text")) for i in items), items
    assert json.dumps(items)
