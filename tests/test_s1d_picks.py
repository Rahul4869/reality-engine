"""STAGE 1 D10: the three picks of form D - its look, its clip kind, its voice - are cells with the sample card's values, and they are the owner's."""
from whatifs import core, looks as LK, samplekinds as SK
from whatifs.org import levers as LV, strategy as STR

# READ on the sample card of 18 Dec 2026 (its items on the sample branches): the two looks, the clip kinds it showed, the voices it spoke in
CARD = {"SHORT_LOOK": ("A", "B"),
        "SHORT_CLIP_KIND": ("clip_heygen_768_5s", "clip_h3max_768_3s", "clip_h3turbo_768_3s", "clip_omni_720_3s"),
        "SHORT_VOICE_D": {"voice_el_v4": ("Chris", "Brian", "Liam", "Will", "Eric", "George", "Darian"), "voice_google": ("Puck", "Fenrir")}}      # Darian was NOT on this card: he was heard on the voices card of 22 Dec 2026
PICKS = {"SHORT_LOOK": "B", "SHORT_CLIP_KIND": "clip_heygen_768_5s", "SHORT_VOICE_D": "voice_el_v4|Darian"}      # what stage 1 ships: HIS picks of 18 Dec 2026 (JOB 30 E5: the voice was the card's first, Chris, until his ear picked George; LASTING VOICES, 22 Dec 2026: George ends on 31 December, his ear picked Darian, item 1057)


def test_the_three_picks_are_cells_with_their_sample_values(setting, tmp_path):
    for cell, want in PICKS.items():
        assert cell in core.DEFAULTS and core.DEFAULTS[cell][0] == want and len(core.DEFAULTS[cell][1]) > 40, cell      # a cell, its shipped value, its note
        assert core.S(cell) == want, cell
    # each shipped value is one the sample card showed him - never a look, a clip kind or a voice he has not seen or heard
    kind, name = LK.voice_pick()
    assert LK.look() in CARD["SHORT_LOOK"] and LK.clip_kind() in CARD["SHORT_CLIP_KIND"] and name in CARD["SHORT_VOICE_D"][kind]
    # ... and every value of the card is a value the code can make a Short with (the look's text, the sellers' row, the voice kind's engine)
    assert set(CARD["SHORT_LOOK"]) == set(LK.LOOKS) == set(LK.card()["looks"]) and set(CARD["SHORT_CLIP_KIND"]) <= set(LK.CLIP_KINDS)
    assert set(CARD["SHORT_VOICE_D"]) <= set(LK.VOICE_KINDS) and all(SK.KINDS[k]["voice"] for k in CARD["SHORT_VOICE_D"])
    # the picks are READ from the cells: with the figure's sheet filed the shipped three make form D ready, and another value of the card is taken as written
    setting("SHORT_SHEET_FILE", str(tmp_path / "sheet.png")); assert LK.ready() == ""
    setting("SHORT_LOOK", "A"); setting("SHORT_CLIP_KIND", "clip_h3max_768_3s"); setting("SHORT_VOICE_D", "voice_google|Fenrir")
    assert (LK.look(), LK.clip_kind(), LK.voice_pick()) == ("A", "clip_h3max_768_3s", ("voice_google", "Fenrir")) and LK.ready() == ""
    # they are HIS picks: no department and no rule of the organisation turns one (strategy.OWNER_ONLY, the list a test holds), and none is a lever
    for cell in PICKS: assert cell in STR.OWNER_ONLY and LV.owner_of(cell) == "" and cell not in LV.LEVERS, cell
