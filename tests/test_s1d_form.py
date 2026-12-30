"""STAGE 1, task D1 (DUET/STAGE1/PLAN.md): form D, a Short of 45 to 75 seconds in 12 to 20 scenes, is DATA with cells of its own and ships at 0;
a one-time job sets it to 100 beside every other share at 0, once. Each rule is proven both ways."""
from whatifs import core, formats as FMT, manage as MG


def test_d_is_a_form_with_its_own_cells(setting):
    d = FMT.SHORTS["D"]
    assert d["camera"] == "scenes" and d["status"] == "on" and d["scenes"] == (12, 20) and d["share"] == "SHORT_SHARE_D" and d["caption_words"] == 3
    assert (core.DEFAULTS["SHORT_SHARE_D"][0], core.DEFAULTS["SHORT_MIN_S_D"][0], core.DEFAULTS["SHORT_MAX_S_D"][0]) == ("100", "45", "75")
    assert FMT.scenes_cells("D") == (0, 45.0, 75.0) and FMT.short_len("D") == (45.0, 75.0) and "D" not in FMT.short_shares()      # ships 0
    setting("SHORT_SHARE_D", "100"); assert FMT.short_shares().get("D") == 100
    setting("SHORT_MAX_S_D", "300"); assert FMT.short_len("D") == (45.0, FMT.PLATFORM_MAX_S)                                    # never past the platform's three minutes
    assert FMT.short_len("A") == (28.0, 35.0) and FMT.short_len("B") == (50.0, 64.0) and FMT.short_len("C") == (125.0, 165.0)   # the others as before


def test_d_never_takes_as_cells(setting):
    """D reads its OWN cells by name: moving A's, B's or C's cells never moves D, and moving D's never moves theirs."""
    for k, v in (("SHORT_SHARE_A", "40"), ("SHORT_MIN_S_A", "10"), ("SHORT_MAX_S_B", "99"), ("SHORT_SHARE_C", "50"), ("SHORT_MAX_S_C", "170")): setting(k, v)
    assert FMT.scenes_cells("D") == (0, 45.0, 75.0)
    setting("SHORT_SHARE_D", "30"); setting("SHORT_MIN_S_D", "50"); setting("SHORT_MAX_S_D", "70")
    assert FMT.scenes_cells("A")[0] == 40 and FMT.scenes_cells("A")[1] == 10.0 and FMT.scenes_cells("B")[2] == 99.0 and FMT.scenes_cells("C")[0] == 50
    assert FMT.scenes_cells("D") == (30, 50.0, 70.0)


def test_the_one_time_job_sets_d_to_100_once(setting):
    st = core.store()
    assert core.DEFAULTS["STAGE1_FORM_D_ON"][0] == "TRUE" and MG.stage1_form_d(st) == [] and not core.S("STAGE1_D_DONE")       # JOB 30 E6 (the plan's D12): ships ON - and waits: the figure's sheet is not filed, nothing moves, nothing is marked done
    setting("STAGE1_FORM_D_ON", "FALSE"); setting("SHORT_SHEET_FILE", "sheet.png")
    assert MG.stage1_form_d(st) == [] and not core.S("STAGE1_D_DONE")                        # switched off: nothing moves, even with the sheet filed
    setting("STAGE1_FORM_D_ON", "TRUE")                                                      # form D can be made: its figure's sheet is filed
    for k, v in (("SHORT_SHARE_A", "42"), ("SHORT_SHARE_B", "25"), ("SHORT_SHARE_C", "33"), ("SHORT_SHARE_S1", "7")): setting(k, v)
    assert MG.stage1_form_d(st) == ["SHORT_SHARE_" + k for k in ("S1", "S2", "S3", "A", "B", "C", "D")]
    assert FMT.short_shares() == {"D": 100} and core.S("STAGE1_D_DONE").strip()
    setting("SHORT_SHARE_A", "10"); setting("SHORT_SHARE_D", "60")                      # a share moved later (by the learner or by him) stays
    assert MG.stage1_form_d(st) == [] and FMT.short_shares() == {"A": 10, "D": 60}


def test_the_move_to_form_d_waits_while_form_d_cannot_be_made(setting):
    """The switch on, but form D cannot be made with the cells as they are (the figure's sheet not filed, a pick's cell unreadable): the shares
    stay as they are and nothing is marked done - the forms that can be made keep being made - and the move runs once the cells are right."""
    from whatifs import looks as LK
    st = core.store(); setting("STAGE1_FORM_D_ON", "TRUE")
    for k, v in (("SHORT_SHARE_A", "42"), ("SHORT_SHARE_B", "25"), ("SHORT_SHARE_C", "33")): setting(k, v)
    assert core.DEFAULTS["SHORT_SHEET_FILE"][0] == "" and "SHORT_SHEET_FILE" in LK.ready()                 # as shipped: no sheet is filed
    before = FMT.short_shares(); assert before.get("A") == 42 and "D" not in before
    assert MG.stage1_form_d(st) == [] and not core.S("STAGE1_D_DONE") and FMT.short_shares() == before          # nothing moved
    setting("SHORT_SHEET_FILE", "sheet.png"); setting("SHORT_CLIP_KIND", "clip_of_no_table")             # the sheet filed, a pick unreadable: still waiting
    assert "SHORT_CLIP_KIND" in LK.ready() and MG.stage1_form_d(st) == [] and not core.S("STAGE1_D_DONE") and FMT.short_shares() == before
    setting("SHORT_CLIP_KIND", core.DEFAULTS["SHORT_CLIP_KIND"][0]); assert LK.ready() == ""
    assert MG.stage1_form_d(st) and FMT.short_shares() == {"D": 100} and core.S("STAGE1_D_DONE").strip()   # the cells right: it runs, once


def test_the_voice_need_counts_form_d_only_by_the_share_the_plan_makes(setting):
    """Form D at 0 (as it ships) leaves the month's voice need as it was before D; at 100 every Short still to make is counted at D's longest."""
    from whatifs import eleven as EL, governor as G, shorts2 as SH
    for k, v in (("S1", 0), ("S2", 0), ("S3", 0), ("A", 50), ("B", 50), ("C", 0)): setting("SHORT_SHARE_" + k, str(v))
    setting("SHORTS_PER_MONTH", "12")
    k = EL.usd_1k(EL.model_id()) / 1000.0; sh = 12 - SH.made_this_month(); lg = max(0, G.max_long_videos() - G.long_videos_this_month())
    base = lg * EL.chars(core.S("RUNTIME_MAX_SEC", float)) * k
    assert abs(EL.voice_need_usd() - (sh * EL.chars(FMT.short_len("B")[1]) * k + base)) < 1e-9          # D at 0: B's 64 s, as before form D
    setting("SHORT_SHARE_A", "0"); setting("SHORT_SHARE_B", "0"); setting("SHORT_SHARE_D", "100")
    assert abs(EL.voice_need_usd() - (sh * EL.chars(75.0) * k + base)) < 1e-9                           # D at 100: its own 75 s


def test_d_has_a_brief_of_its_own_and_its_pictures_show_the_figure():
    """The writer of a form-D Short is told its own form: a what-if question for a title (JOB 56; was a statement), the count's scenes, and pictures that SHOW the viewer as one man
    (never the first-person rule of A, B and C, which forbids a face); the other forms' briefs are as they were."""
    d = FMT.short_brief("D")
    assert 'FORMAT D "THE COUNTED WHAT-IF"' in d and "ONE plain question, 'What if ...?'" in d and "12 to 20 SCENES" in d and "(1) condition" in d and "(2) count" in d and "(3) ending" in d
    assert "'the man'" in d and '"figure\\": false' not in d and '"figure": false' in d and "No faces of people" not in d and "through the viewer's" not in d
    assert '"title": "<= 60 characters, the plain question"' in d and '"verdict"' not in d.split("JSON only:")[1]      # JOB 56 (22 Dec 2026): form D's title is the plain what-if question (was: a statement, no question mark)
    for k in ("A", "B", "C"):
        b = FMT.short_brief(k); assert FMT.SHORT_SCENES in b and "'the man'" not in b and '"figure"' not in b, k
    assert FMT.short_scale("D") == 20 / 16 and FMT.short_tokens("D") == 1875 and FMT.short_scale("A") == 1.0          # the writing allowance follows the row's most scenes
    assert FMT.short_hooks("D") == ("if_flip", "if_command", "when", "number") and "D" not in FMT.SHORT_OPENING_OF and "D" not in FMT.TITLE_STATEMENT    # DESK B3+ (pin moved BY DESIGN, was one), the writing ruling of 22 Dec (again, was five): four opening kinds; one title form


def test_a_d_short_is_never_offered_a_question_as_its_title():
    """The title pick (packaging.short_titles) offers a Short's premise as a second title; a premise is a question, and a form-D title never is."""
    from whatifs import packaging as PK
    row = {"format": "D", "title": "A Storm Just Moved Into Your House", "premise": "What if a storm moved into your house?", "script": "Your house just got a storm.\nThat morning you only stare at it."}
    assert "What if a storm moved into your house?" in PK.short_titles(dict(row, format="A"))          # the other forms as before
    got = PK.short_titles(row); assert got[0] == row["title"] and all("?" not in t for t in got), got
