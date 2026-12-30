"""WHO SPEAKS AND WHAT IS KEPT IN A LONG FILM (25 Dec 2026): of seven speakers no two sound alike, none like the narrator; and a job that dies in the middle loses few of the pictures and clips it paid for. Fake mode, no keys, no network."""
import copy, shutil
import pytest
from whatifs import eleven as EL, setfilm as SF, shorts2 as SH, storypics as PICS, storyshort as ST, storysound as SS, storyvoice as SV
from tests.test_set_film import CLEAN, NOW, made      # noqa: F401 - fixture
from tests.test_story_run import road      # noqa: F401 - fixture

KINDS = [k for k in ST.VOICES if k != ST.NARRATOR]

@pytest.mark.parametrize("narrator", EL.SHORT_PICKS)
def test_no_two_kinds_sound_alike_and_none_like_the_narrator(narrator, setting):
    setting("SHORT_VOICE_D", f"voice_el_v4|{narrator}"); assert (EL.short_voice() or EL.DEFAULT_VOICE) == narrator and {"BIGMAN", "OLDMAN", "OLDWOMAN", "CHILD"} <= set(KINDS)
    v = SV.voices({"figures": [{"id": f"F{i}", "voice": k} for i, k in enumerate(KINDS)] + [{"id": "ME", "voice": ST.NARRATOR}, {"id": "DOG", "voice": ""}]}); assert v.pop("ME") == narrator and "DOG" not in v
    assert len(set(v.values())) == len(v) == len(KINDS) + 1 and all(x in EL.LASTING for x in v.values()), v

def _wide(monkeypatch):
    bought = []; buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, key, *a, **k: bought.append((kind, key)) or buy(self, kind, key, *a, **k)); return bought

def _dies(monkeypatch, at, kind="p"):
    """The look at the picture (or clip) of that shot gets no answer, once: the film stops there."""
    left = [1]
    def look(f, fs, k, *a, **kw):
        if k == at and str(f).endswith(".mp4") == (kind == "c") and left and left.pop(): raise RuntimeError("the look got no answer")
        return copy.deepcopy(CLEAN)
    monkeypatch.setattr(PICS, "look", look)

def _job(tmp_path):
    shutil.rmtree(tmp_path / "job1", ignore_errors=True); PICS._FILM.clear()
    try: return SF.run(NOW)
    except RuntimeError as e: return {"ok": False, "why": str(e)}

def test_few_bought_pictures_are_open_at_a_time_and_the_free_machine_is_not_loaded_for_eight(setting):
    assert SF._batch() == SF.BATCH <= 8; setting("FREE_MOTION_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); assert SF._batch() == 36

def test_with_the_free_machine_on_no_shot_is_ordered_twice(made, monkeypatch, setting, tmp_path):
    setting("FREE_MOTION_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); monkeypatch.setattr(SF, "FREE_BATCH", 4); monkeypatch.setattr(SF, "BATCH", 2); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    pics = SF.SPL.drawn(SF.SPL.current()["film"]["script"]); assert len(pics) == 9; went = []; real = PICS._rounds
    monkeypatch.setattr(PICS, "_rounds", lambda what, todo, *a, **k: (went.append(list(todo)) if what == "picture" else None, real(what, todo, *a, **k))[1]); r = _job(tmp_path); assert r["ok"], r
    assert [len(x) for x in went] == [4, 4, 1] and sorted(k for x in went for k in x) == sorted(pics), went

def test_a_look_without_an_answer_loses_no_picture_but_its_own(made, monkeypatch, tmp_path):
    monkeypatch.setattr(SH, "time_left_min", lambda: None); fs = SF.SPL.current()["film"]["script"]; pics = SF.SPL.drawn(fs); bought = _wide(monkeypatch); _dies(monkeypatch, pics[2]); a = _job(tmp_path); assert not a.get("ok"); one = [k for kind, k in bought if kind == "pic_google_wide"]; assert len(one) >= 5
    r = _job(tmp_path); assert r["ok"], r; two = [k for kind, k in bought if kind == "pic_google_wide"]; assert len(two) == len(pics) + 1      # the one nobody looked at is bought again, no other

def test_a_clip_without_an_answer_loses_no_other_clip(made, monkeypatch, tmp_path):
    monkeypatch.setattr(SH, "time_left_min", lambda: None); clips = SF.SPL.clips(SF.SPL.current()["film"]["script"]); assert len(clips) > 2; bought = _wide(monkeypatch); _dies(monkeypatch, clips[1], "c"); a = _job(tmp_path); assert not a.get("ok")
    r = _job(tmp_path); assert r["ok"], r; assert len([1 for kind, _k in bought if kind.startswith("clip")]) == len(clips) + 1

def test_a_picture_like_an_earlier_one_finds_it_when_that_one_was_made_by_the_job_before(made, monkeypatch, tmp_path):
    p = SF.SPL.current(); pics = SF.SPL.drawn(p["film"]["script"]); first, last = pics[0], pics[-1]; monkeypatch.setattr(ST, "like", lambda st, k: first if k == last else 0); monkeypatch.setattr(SF, "_batch", lambda: 4); seen = {}; real = PICS._rounds
    def rounds(what, todo, by, bring, *a, **k):
        def b(m, want):
            if what == "picture": seen.update({x[0]: 1 for x in want})
            return bring(m, want)
        return real(what, todo, by, b, *a, **k)
    monkeypatch.setattr(PICS, "_rounds", rounds); pages = {}; pic = SF.WideStandIn.pictures; monkeypatch.setattr(SF.WideStandIn, "pictures", lambda self, st, want, page: pages.update({w[0]: page.get(w[0]) for w in want}) or pic(self, st, want, page))
    left = iter([80, 80, 10]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 10)); a = _job(tmp_path); assert a.get("waits") and last not in pages; monkeypatch.setattr(SH, "time_left_min", lambda: None); r = _job(tmp_path); assert r["ok"], r
    assert [x for x in PICS._many(pages[last]) if str(x).endswith(f"p{first:03d}.png")] and not [x for x in PICS._many(pages[pics[1]]) if str(x).endswith(f"p{first:03d}.png")]
