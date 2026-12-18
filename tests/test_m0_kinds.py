"""M0 v3 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md R14 (3), T-B): whatifs/samplekinds.py - the one table of kinds and the one call of each."""
import pytest

from whatifs import samplekinds as SK

KIND_NAMES = {"pic_google", "pic_plain", "clip_heygen_768_5s", "clip_h3max_768_3s", "clip_h3turbo_768_3s", "clip_h3turbo_768_2s",
              "clip_omni_720_3s", "voice_el_v4", "voice_el_turbo", "voice_google", "music_1min"}
FIELDS = {"bound", "provider", "model", "max_refs", "start", "voice", "ext"}


def test_the_table_has_exactly_the_kinds_and_fields_of_r14():
    assert set(SK.KINDS) == KIND_NAMES
    for k, v in SK.KINDS.items():
        assert set(v) == FIELDS, k
        assert isinstance(v["bound"], float) and 0 < v["bound"] <= 0.6, k
        assert v["provider"] in ("fal", "google") and isinstance(v["model"], str) and v["model"], k
        assert isinstance(v["max_refs"], int) and 0 <= v["max_refs"] <= 6 and v["ext"] in ("png", "mp4", "wav"), k
        assert v["start"] is k.startswith("clip_") and v["voice"] is k.startswith("voice_"), k
    assert SK.KINDS["clip_h3max_768_3s"]["max_refs"] == 2                       # R14 (1): H3 Max at most 2 references
    assert {k: v["bound"] for k, v in SK.KINDS.items()} == {
        "pic_google": 0.06, "pic_plain": 0.003, "clip_heygen_768_5s": 0.175, "clip_h3max_768_3s": 0.35, "clip_h3turbo_768_3s": 0.15,
        "clip_h3turbo_768_2s": 0.09, "clip_omni_720_3s": 0.25, "voice_el_v4": 0.04, "voice_el_turbo": 0.02, "voice_google": 0.05, "music_1min": 0.6}
