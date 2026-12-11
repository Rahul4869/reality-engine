"""JOB 11, THE TOOLS SOAK - the month's line for a hero clip second with the three tools ON at their shipped defaults. With fal's key present
(as it is live) the ElevenLabs voice's line in costguard.lines("long") and the clips' own sound lower governor.line_usd_s(); the clip market
(clips.choice) must still find a ranked hero model the month's plan can pay, or the repo's own rehearsal stops at tools/rehearsal.py:276
("the hero clip model is not the clip market's pick") and the month makes fewer Shorts (clips.pick: 'fits' False). The control: Google's
voice (VOICE_ENGINE_PICK google), everything else the same. Fake mode only: FAL_KEY is a dummy; nothing is bought. Run against a local merge
of week-10dec-tools-v / -s / -i (see DUET/REPORT_JOB_11.md)."""
import pytest
from whatifs.core import DEFAULTS, set_setting

DUMMY = "dummy-fal-key-for-tests"


def _line(monkeypatch, **cells):
    from whatifs import clips as CL, governor as G, costguard as CG
    monkeypatch.setenv("FAL_KEY", DUMMY)
    for k, v in DEFAULTS.items(): set_setting(k, v[0])          # every cell as it ships (tests/conftest.py pins older prices and switches off)
    for k, v in cells.items(): set_setting(k, v)
    p = CL.choice()
    voice = [round(l["inr"], 1) for l in CG.lines("long") if l["key"] == "voice"]
    return p, G.line_usd_s(), voice


def test_duet_toolsoak_control_with_googles_voice_the_clip_market_fits_the_month(monkeypatch):
    p, line, voice = _line(monkeypatch, VOICE_ENGINE_PICK="google")
    assert p and p["fits"], ("control: Google's voice, the plan still does not fit", round(line, 4), voice, p and p["why"])


def test_duet_toolsoak_with_the_elevenlabs_voice_the_clip_market_still_fits_the_month(monkeypatch):
    """The voice line of a long video is about Rs 128 with ElevenLabs against Rs 25 with Google's voice (x4 videos x the safety margin);
    the line falls under the cheapest ranked hero clip and clips.choice()['fits'] turns False with nothing else changed."""
    p_g, line_g, voice_g = _line(monkeypatch, VOICE_ENGINE_PICK="google")
    p, line, voice = _line(monkeypatch)
    assert p and p["fits"], (f"with the tools at their shipped defaults the month can pay USD {line:.4f} a hero clip second (Google's voice: "
                             f"USD {line_g:.4f}); the long video's voice line is Rs {voice} (Google's: Rs {voice_g}); the clip market says: "
                             + str(p and p["why"]))
