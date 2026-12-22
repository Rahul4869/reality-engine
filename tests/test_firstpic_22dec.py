"""THE FIRST PICTURE BY ITSELF (22 Dec 2026): a "no" of a stranger's look at picture 1 has its words written anew, whole inside the seller's limit; the look has a proof
of its own; only a proven look may hold a Short, before any clip is bought. Fake mode, no keys, no network."""
import json, os, pytest
from tests.test_beat_22dec import CALM, SC, SMALL, YES, _first, _row1
from whatifs import beat as BEAT, core, looks as LK, samplekinds as SK, shorts2 as SH

NEW = {"event": "The tornado tears the road open right behind the man", "body": "he is thrown forward, arms flung out", "face": "wide eyes, open mouth, afraid", "camera": "close, from low in front"}
WORDS = "The tornado tears the road open right behind the man, he is thrown forward, arms flung out, wide eyes, open mouth, afraid, close, from low in front"
OLD = SC["beats"][0]["picture"]
SUIT = "a white space suit with ONE orange band on the sleeve and a big clear helmet"      # clothes of its own: the launch slate's only row that brings any (whatifs/data/launch_slate.json, 2-space-leak)


def _writer(monkeypatch, *answers):
    """Drives the writer of picture 1's words: its answers in order (the last one repeats; an exception is raised). Returns the list of (system, prompt) it was asked."""
    from whatifs import models as M
    asked = []; real = M.ask
    def ask(role, system, prompt, *a, **k):
        if role != "first_picture": return real(role, system, prompt, *a, **k)
        asked.append((str(system), prompt)); r = answers[min(len(asked), len(answers)) - 1]
        if isinstance(r, Exception): raise r
        return r
    monkeypatch.setattr(M, "ask", ask); return asked


# ------------------------------------------------------------------ point 1: new words, not a tail
def test_a_no_has_the_words_written_anew_and_the_picture_and_its_clip_get_the_same_ones(tmp_path, monkeypatch, setting):
    asked = _writer(monkeypatch, NEW)
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP1", looks=(CALM, YES), lumas=(100, 110))
    assert [p[1] for p in pics] == ["SHFP1|0", "SHFP1|0|beat1"] and looks == 2 and luma == 110 and len(asked) == 1
    assert WORDS in pics[1][2] and OLD not in pics[1][2] and BEAT.FIRST_SHOW.strip() not in pics[1][2], pics[1][2]               # the new words whole, none of the old, no general sentence behind them
    assert pl["shots"][0]["picture"] == WORDS and WORDS in pl["asked"] and OLD not in pl["asked"], pl["asked"]                     # the picture's own moving clip is asked with the same words
    assert _row1(pl)["state"] == "pass" and pl["beat"]["first_picture"]["words"] == WORDS

def test_the_writer_is_told_the_premise_the_first_sentence_the_old_words_what_was_seen_and_the_room(tmp_path, monkeypatch, setting):
    asked = _writer(monkeypatch, NEW); _first(tmp_path, monkeypatch, setting, "SHFP2", looks=(CALM, YES)); system, prompt = asked[0]
    for x in ("What if a tornado reached you in sixty seconds?", SC["beats"][0]["line"], OLD, CALM["seen"], CALM["moment"], CALM["size"]): assert x in prompt, x
    for x in ("event", "body", "face", "camera", "afraid or struggling", "never calm", "bone", "wound", "blood"): assert x in system, x
    room = LK.room({"picture": "the man"}, SH._f1l()["tail"]); assert f"{room} characters" in prompt and 200 < room < 300

@pytest.mark.parametrize("bad", [RuntimeError("no answer"), None, {}, dict(NEW, face=""), dict(NEW, face="calm eyes"), dict(NEW, body="a broken bone in his leg"), dict(NEW, event="blood on the road"),
                                 dict(NEW, event="The tornado tears the road open " * 9), {"event": OLD, "body": "x", "face": "y"}])
def test_a_writer_that_fails_or_writes_what_may_not_be_drawn_leaves_todays_way(tmp_path, monkeypatch, setting, bad):
    asked = _writer(monkeypatch, bad); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP3", looks=(CALM, YES), lumas=(100, 110))
    assert len(asked) == 1 and [p[1] for p in pics] == ["SHFP3|0", "SHFP3|0|beat1"] and OLD in pics[1][2] and BEAT.FIRST_SHOW.strip() in pics[1][2] and luma == 110
    assert pl["shots"][0]["picture"] == OLD and OLD in pl["asked"] and "words" not in pl["beat"]["first_picture"]

def test_the_camera_gives_way_as_a_whole_before_anything_is_cut(tmp_path, monkeypatch, setting):
    long = dict(NEW, event="The tornado tears the wet black road open right behind the running man and lifts the broken pieces high", camera="seen close from low in front of him, his whole body filling the picture from the top to the bottom")
    _writer(monkeypatch, long); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP4", looks=(CALM, YES)); said = pl["shots"][0]["picture"]
    assert said.endswith("afraid") and "whole body" not in said and said in pics[1][2] and SH._f1l()["tail"] in pics[1][2]          # event, body and face whole, and the light's own words behind them

def test_at_most_the_two_tries_that_exist_and_the_second_call_is_told_what_the_first_new_picture_showed(tmp_path, monkeypatch, setting):
    two = dict(NEW, event="The tornado lifts the man off the road by his legs"); seen = dict(CALM, seen="a man running on a road")
    asked = _writer(monkeypatch, NEW, two); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP5", looks=(CALM, seen, CALM), lumas=(100, 100, 100))
    assert len(asked) == 2 == SH.PICTURE_FIX_TRIES and len(pics) == 3 and looks == 3 and luma == 100
    assert WORDS in asked[1][1] and seen["seen"] in asked[1][1] and OLD not in asked[1][1]
    assert pl["shots"][0]["picture"] == OLD and OLD in pl["asked"] and _row1(pl)["state"] == "miss" and "words" not in pl["beat"]["first_picture"]      # no better: the picture that was there stands, and the shot says what it shows

def test_the_better_of_two_new_pictures_stands_with_its_own_words(tmp_path, monkeypatch, setting):
    two = dict(NEW, event="The tornado lifts the man off the road by his legs")
    _writer(monkeypatch, NEW, two); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP6", looks=(CALM, SMALL, CALM), lumas=(100, 110, 120))
    assert luma == 110 and pl["shots"][0]["picture"] == WORDS and WORDS in pl["asked"]                                             # small but happening is better than calm; the third is not

def test_new_words_no_look_has_answered_yet_are_tried_once_more_and_not_paid_again(tmp_path, monkeypatch, setting):
    asked = _writer(monkeypatch, NEW, dict(NEW, event="The second call that nobody may pay")); told = []; real = SH._picture_eye
    monkeypatch.setattr(SH, "_picture_eye", lambda img, say, pic, ep: (told.append(pic), real(img, say, pic, ep))[1])
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP7", looks=(CALM, YES), lumas=(100, 110, 120), eye=lambda n: {"shows": n != 2, "clean": True, "why": "a beach"})
    assert len(asked) == 1 and [p[1] for p in pics] == ["SHFP7|0", "SHFP7|0|beat1", "SHFP7|0|beat2"] and WORDS in pics[2][2] and looks == 2 and luma == 120
    assert told[:3] == [OLD, WORDS, WORDS]                                                                                         # the picture eye holds the new picture beside the new words, never the old

def test_a_later_look_over_all_pictures_makes_it_again_from_its_new_words(tmp_path, monkeypatch, setting):
    _writer(monkeypatch, NEW); own = {}
    monkeypatch.setattr(SH, "_stills_mend", lambda sc, shots, o, *a: (own.update(o), (0, set()))[1]); monkeypatch.setattr(SH, "_stills_record", lambda *a: {"answer": "pass", "noes": []})
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFPA", looks=(CALM, YES), stills=True); sent = []
    monkeypatch.setattr("whatifs.sellers.buy", lambda kind, text, ep, path, **k: (sent.append(text), path)[1]); own[0]["still"](own[0]["words"] + " A clear foreground.", "x.png", "SHFPA", **SH._f1l())
    assert WORDS in sent[0] and OLD not in sent[0] and "A clear foreground." in sent[0], sent

def test_with_its_cell_off_nobody_writes_and_todays_sentence_is_used(tmp_path, monkeypatch, setting):
    assert core.DEFAULTS["SHORT_FIRST_WORDS_ON"][0] == "TRUE"; setting("SHORT_FIRST_WORDS_ON", "FALSE"); asked = _writer(monkeypatch, NEW)
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFPB", looks=(CALM, YES)); assert asked == [] and BEAT.FIRST_SHOW.strip() in pics[1][2]

def test_a_picture_the_look_passes_costs_no_word(tmp_path, monkeypatch, setting):
    asked = _writer(monkeypatch, NEW); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFPC"); assert asked == [] and len(pics) == 1
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFPD", lumas=(83, 95)); assert asked == [] and len(pics) == 2 and OLD in pics[1][2]      # only its light was off: the same words

@pytest.mark.parametrize("n", range(5))
def test_new_words_reach_the_seller_whole_on_every_row_of_the_launch_slate(n, monkeypatch, setting):
    """MEASURED at the seller's door: the five rows as the plan makes them, each with words as long as its own room allows."""
    from whatifs import sellers as SL
    row = json.load(open(os.path.join(os.path.dirname(BEAT.__file__), "data", "launch_slate.json"), encoding="utf-8"))[n]; s = {"i": 0, "picture": row["first_picture"], "clothes": row.get("clothes")}
    sent = []; monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: (sent.append(text), path)[1])
    for tail in (SH._f1l(), {}):
        light = "" if tail else SH.FIRST_LIGHT; room = LK.room(dict(s, picture="the man"), tail.get("tail") or light); assert room >= 190, room
        new = ("the man falls " * 30)[:room - 1].strip(); shot = dict(s, picture=new); LK.buyer(s, "sheet.png").anew(new)(LK.words(shot) + light, "x.png", "SHFPE", **tail)
        assert new in sent[-1] and (tail.get("tail") or light).strip() in sent[-1] and len(sent[-1]) <= SK.TEXT_MOST, (room, sent[-1])

def test_the_new_words_are_a_line_of_the_one_cost_model_and_the_money_door_counts_them(setting, monkeypatch):
    from whatifs import costguard as CG, models as M
    line = lambda f: [l for l in CG.lines("short", fmt=f) if l["key"] == "short_first_words"]
    got = line("D"); assert len(got) == 1 and got[0]["n"] == SH.PICTURE_FIX_TRIES and 0.3 < got[0]["inr"] < 3 and got[0]["calls"] == {"text:first_picture": SH.PICTURE_FIX_TRIES}, got
    assert line("A") == [] and "first_picture" in CG.PRODUCTION and M.ROUTES["first_picture"] == M.ROUTES["hooks"] == ("sonnet", "edit")      # the class of the Short's other small rewrite, never a model of its own
    asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1]); shots = [{"i": 0, "src": "picture"}, {"i": 1, "src": "picture"}]
    SH._picture_door(shots, "SHFD", False, 720, 1280, usd=0.05); setting("SHORT_FIRST_WORDS_ON", "FALSE"); SH._picture_door(shots, "SHFD", False, 720, 1280, usd=0.05); assert asked[0] > asked[1] and line("D") == []

def test_the_offline_writer_passes_the_codes_own_check():
    got = BEAT.new_words("What if a wave came?", "A wave comes.", "a man on a beach", BEAT.judged(CALM), {"picture": "the man"}, "", "SHFPF"); assert got and "a man on a beach" not in got


# ------------------------------------------------------------------ point 2: what stands behind the words reaches the maker whole
LONG = "the man standing on the white line of an empty black road between two dry yellow fields, a thin grey tornado far behind him at the edge of the picture, a silver car with its door open beside him, low light from the left side"
KEEPS = {False: 140, True: 100}      # characters of the shot's own words that stay in front of them (before the mend: 100 in every row)

@pytest.mark.parametrize("clothes", [None, SUIT])
@pytest.mark.parametrize("luma", [83, 100])
def test_todays_sentence_and_the_light_reach_the_seller_whole_behind_long_words(tmp_path, monkeypatch, setting, clothes, luma):
    """MEASURED at the seller's door before the mend: with clothes of its own FIRST_LIGHT was cut in the middle, and every row lost the light cell's words and half of its own."""
    setting("SHORT_FIRST_WORDS_ON", "FALSE"); pics, looks, pl, _l = _first(tmp_path, monkeypatch, setting, "SHFQ1", looks=(CALM, YES), lumas=(luma, 110), shot={"picture": LONG, "clothes": clothes})
    t = pics[1][2]; behind = [BEAT.FIRST_SHOW.strip(), SH.FIRST_LIGHT.strip() if luma == 83 else SH._f1l()["tail"]]; assert len(t) <= SK.TEXT_MOST
    for x in behind: assert x in t, t[-260:]
    assert t.endswith(behind[-1]), t[-120:]                                                                                        # nothing behind it is cut in the middle: the light is asked for once, whole
    own = t[len(LK._lead({"picture": LONG, "clothes": clothes})) + 1:t.index(behind[0])]; assert len(own) >= KEEPS[bool(clothes)] and LONG.startswith(own.strip(" .")), own

def test_a_dim_no_gets_its_new_words_and_the_clear_light_whole(tmp_path, monkeypatch, setting):
    _writer(monkeypatch, NEW); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP8", looks=(CALM, YES), lumas=(83, 95)); assert WORDS in pics[1][2] and SH.FIRST_LIGHT.strip() in pics[1][2] and luma == 95
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHFP9", looks=(CALM, YES), lumas=(60, 95, 96)); assert pics[1][1] == "SHFP9|0|light" and WORDS in pics[2][2] and SH.FIRST_LIGHT.strip() in pics[2][2]      # made in clear light once already: it stays
