"""STAGE 1 D8 - THE VOICE of a form-D Short (cell SHORT_VOICE_D = "<voice kind>|<name>", looks.voice_force): the cell names one of the sellers'
voice kinds and a voice; the voice job of a form-D Short - and of no other Short and no long video - then speaks with that engine, model and
name; the request the voice job sends is the body the sample-maker sent for the same kind, so what was heard on the card is what is made; an
unreadable cell and the Short is not started. Fake mode, no keys, no network."""
import os, pytest
from tests.test_s1d_look import SC
from whatifs import core, eleven as EL, formats as FMT, looks as LK, samplekinds as SK, shorts2 as SH


def test_d_voice_cell_picks_engine_model_and_name(monkeypatch, tmp_path, setting):
    assert LK.VOICE_KINDS == {"voice_el_v4": ("eleven", "v4"), "voice_el_turbo": ("eleven", "turbo"), "voice_google": ("google", None)}
    assert set(LK.VOICE_KINDS) == {k for k, v in SK.KINDS.items() if v.get("voice")}                # every voice kind of the sellers' table, no other
    setting("SHORT_SHEET_FILE", "sheet.png")
    for cell, want in (("voice_el_v4|Brian", ("eleven", "v4", "Brian")), ("voice_el_turbo|Liam", ("eleven", "turbo", "Liam")), (" voice_google | Puck ", ("google", None, "Puck"))):
        setting("SHORT_VOICE_D", cell); assert LK.ready() == "" and EL._forced() is None, cell
        with LK.voice_force("D"):
            assert EL._forced() == want, cell
            if want[0] == "eleven":
                assert EL.model_id() == EL.TTS[want[1]] == SK.KINDS[cell.split("|")[0].strip()]["model"]      # the kind's own model
                assert set(EL.speakers(None, {"DIRECTOR": None}, "SHD8|short").values()) == {want[2]}           # the cell's voice speaks the guide
        assert EL._forced() is None                                                                  # nothing stays picked after it
        for other in ("A", "B", "C", "S1", ""):                                                      # every other Short, and a long video (no Short format): as before
            with LK.voice_force(other): assert EL._forced() is None, other
    assert core.DEFAULTS["VOICE_ENGINE_PICK"][0] == "eleven" and "SHORT_VOICE_D" in core.DEFAULTS    # long videos keep their own pick
    # the voice job of a form-D Short runs inside the pick - and a Short of another form does not
    import whatifs.voice as V
    seen = []; real = V.narrate
    def narrate(text, blend, *a, **k): seen.append((EL._forced(), getattr(blend, "gvoice", ""))); return real(text, blend, *a, **k)
    monkeypatch.setattr(V, "narrate", narrate)
    setting("SHORT_VOICE_D", "voice_google|Puck"); wd = str(tmp_path / "d"); os.makedirs(wd)
    with FMT.short_using("D"): SH.voice(SC, "SHD8V", wd)
    assert seen and all(f == ("google", None, "Puck") and g == "Puck" for f, g in seen), seen        # Google's voice of that name
    del seen[:]; setting("SHORT_VOICE_D", "voice_el_v4|Brian"); wd = str(tmp_path / "e"); os.makedirs(wd)
    with FMT.short_using("D"): SH.voice(SC, "SHD8W", wd)
    assert seen and all(f == ("eleven", "v4", "Brian") for f, _g in seen), seen
    del seen[:]; wd = str(tmp_path / "a"); os.makedirs(wd)
    with FMT.short_using("A"): SH.voice(SC, "SHD8A", wd)
    assert seen and all(f is None for f, _g in seen), seen
    # an unreadable cell: the Short is not started (looks.ready is asked before the first paid call)
    for bad in ("", "Brian", "voice_el_v4|", "voice_el_v9|Brian", "music_1min|Brian", "pic_google|Brian", "|Brian"):
        setting("SHORT_VOICE_D", bad); assert "SHORT_VOICE_D" in LK.ready(), bad
        with pytest.raises(ValueError, match="SHORT_VOICE_D"): LK.voice_force("D")

    # the estimate prices the voice the cell names, for form D only
    from whatifs import costguard as CG, governor as G
    monkeypatch.setattr(EL, "env", lambda name: "set" if name == "FAL_KEY" else ""); monkeypatch.setattr(G, "tool_on", lambda *a, **k: True)
    def vline(fmt="D"): return {l["key"]: l for l in CG.lines("short", fmt=fmt)}["voice"]
    setting("VOICE_ENGINE_PICK", "google"); setting("SHORT_VOICE_D", "voice_el_v4|Brian"); a = vline(); assert a["item"] == "eleven_tts" and vline("A")["item"] == "gemini_tts", a
    setting("SHORT_VOICE_D", "voice_el_turbo|Brian"); b = vline(); assert b["item"] == "eleven_tts" and 0 < b["inr"] < a["inr"], (a, b)      # the cheaper model of the two
    setting("VOICE_ENGINE_PICK", "eleven"); setting("SHORT_VOICE_D", "voice_google|Puck"); assert vline()["item"] == "gemini_tts" and vline("A")["item"] == "eleven_tts"
    setting("SHORT_VOICE_D", "nobody"); assert vline()["item"] == "eleven_tts"                       # an unreadable cell breaks no estimate (the Short itself is not started)


def test_the_body_equals_the_samples_body(monkeypatch, setting):
    sent = []; setting("ELEVEN_STABILITY", "0.5")                                                  # the samples were spoken with 0.5; the cell ships 0.3 since 25 Dec 2026
    monkeypatch.setattr(EL, "_call", lambda mid, args, usd=0.0: (sent.append((mid, dict(args))), EL._fake(mid, args))[1])
    text = "If a tornado is coming, never hide under a bridge."
    for n, kind in enumerate(("voice_el_v4", "voice_el_turbo")):
        setting("SHORT_VOICE_D", kind + "|Brian"); del sent[:]
        with LK.voice_force("D"):
            name = EL.speakers(None, {"DIRECTOR": None}, "SHD8B|short")["DIRECTOR"]; EL.speak(text, name, EL.model_id(), 12345 + n, episode="SHD8B")
        assert len(sent) == 1 and sent[0][0] == SK.KINDS[kind]["model"], sent                         # the same endpoint
        assert sent[0][1] == SK.BODY[kind](text, None, (), "Brian", 12345 + n, None), sent[0][1]      # the same body, key for key: what he heard is what he gets
    setting("ELEVEN_STABILITY", "0.9"); del sent[:]                                                  # the one value of the body that is a cell: moved, the body is no longer the sample's
    with LK.voice_force("D"): EL.speak(text, "Brian", EL.model_id(), 777, episode="SHD8B")
    assert sent[0][1] != SK.BODY["voice_el_turbo"](text, None, (), "Brian", 777, None) and sent[0][1]["stability"] == 0.9
    assert core.DEFAULTS["ELEVEN_STABILITY"][0] == "0.3"                                             # as his Sheet has had it since 24 Dec 2026
