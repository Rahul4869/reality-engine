"""Job 97 (1): A THIRD WAY THAT RINGS. A card of a balance, a key or a credit that ends, or a stopped pipeline also opens or extends ONE GitHub issue a
kind, at most once a day, with the code's own words only (no money, nothing of the card); the program closes it when no card of its kind is open."""
import datetime as dt

from tests.test_b_years_24dec import T0, H, DAY, _at, hub, roads  # noqa: F401 - that file's stand-in GitHub, for these tests too
from whatifs import core, notify as NT


def test_a_money_card_opens_one_issue_without_its_own_words_and_closes_when_settled(roads, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # as before item 1882 (1 Jan 2027): since then the issue opens only where no road took the card (the next test)
    hub = roads.hub; roads.mail = True
    with _at(T0): aid = NT.send("recharge", "Recharge fal: Rs 2,400 is left of your card ending 4242", tier="now", dedupe_key="recharge|fal")
    i, = hub.issues
    assert i["title"] == NT.GH_SAYS["recharge"][0] and "dashboard" in i["body"] and "2,400" not in str(i) and "4242" not in str(i) and "fal" not in i["body"]
    assert i["assignees"] == ["someone"]
    with _at(T0 + H): NT.send("recharge", "Recharge fal again", tier="now", dedupe_key="recharge|fal2"); NT.third_road()
    assert len(hub.issues) == 1 and i["comments"] == [] and i["state"] == "open"              # once a day a kind, and still open while its card stands
    with _at(T0 + 2 * H): NT.send("credit_expiry", "The credit ends", tier="now", dedupe_key="credit_expiry|x")
    assert len(hub.issues) == 2                                                               # another kind: its own issue
    for r in core.store().rows("Owner_Actions"):
        if r["kind"] == "recharge": core.store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED"})
    with _at(T0 + 3 * H): NT.third_road()
    assert i["state"] == "closed" and i["title"].startswith("Settled") and hub.issues[1]["state"] == "open"
    with _at(T0 + 2 * DAY): NT.send("recharge", "Recharge fal, once more", tier="now", dedupe_key="recharge|fal3")
    assert len(hub.issues) == 2 and i["state"] == "open" and i["comments"][-1].startswith("It is back.")      # the SAME issue opens again


def test_a_stopped_pipeline_rings_its_own_issue_and_no_second_for_the_same_fault(roads):
    with _at(T0): NT.send("pipeline_stop", "Something stopped", dedupe_key="pipeline_stop|x"); NT.third_road()
    assert [i["title"] for i in roads.hub.issues] == [NT.GH_SAYS["pipeline_stop"][0]]       # not a second issue "an alarm that could not reach you"


def test_under_the_law_of_few_messages_a_money_card_no_road_took_rings_and_one_he_got_does_not(roads):
    """1 Jan 2027: item 1882 took the ring out of the sending, and the end of the tick left these kinds out too: an empty balance was told nowhere."""
    with _at(T0): NT.send("recharge", "Recharge fal", tier="now", dedupe_key="recharge|fal"); NT.third_road(); NT.third_road()
    i, = roads.hub.issues; assert i["title"] == NT.GH_SAYS["recharge"][0] and i["comments"] == []
    roads.mail = True
    with _at(T0 + H): NT.send("expiry", "A key ends", tier="now", dedupe_key="expiry|x"); NT.third_road()
    assert len(roads.hub.issues) == 1


def test_an_ordinary_card_rings_nothing(roads):
    with _at(T0): NT.send("title_pick", "Pick a title", tier="now", dedupe_key="t|1"); NT.third_road()
    assert roads.hub.issues == []


# ------------------------------------------------------------------ 2. the Meta key without an end date
def test_the_page_key_card_teaches_the_way_that_lasts():
    from whatifs import meta_keys as MK
    t = MK.instructions(MK.PAGE)
    for words in ("Business Settings", "System users", "Assign assets", "its Instagram account", "Generate token", "Never", "/me/accounts",
                  "pages_show_list", "pages_read_engagement", "pages_manage_posts", "instagram_basic", "instagram_content_publish", "instagram_manage_insights"):
        assert words in t, words
    assert "Extend Access Token" not in t                                                     # the 60-day road is not taught any more


def test_a_key_without_an_end_is_written_on_its_row_and_no_renewal_card_goes(monkeypatch, setting):
    from tests.test_metakeys_27dec import NOW as KNOW, _probe, _setup
    from whatifs import caretaker as CT, meta_keys as MK
    setting("DRIFT_ON", "TRUE"); _setup(monkeypatch); _probe(MK.PAGE, until=0)
    row = MK.row_for(MK.PAGE)
    assert "noend" in MK.tags(row) and str(row["renew"]).startswith("no end date") and not row.get("expires")
    assert MK.remind(MK.PAGE, row, KNOW) == [] and CT.expiry_check() is not False
    assert [r for r in core.store().rows("Owner_Actions") if r.get("kind") in ("meta_key_renewal", "expiry") and "Facebook" in str(r.get("text"))] == []
