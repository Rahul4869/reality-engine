"""M0 v3 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md R13 (2)-(3), R14 (3), T-B): THE ONE TABLE of what a sample run may buy, and the one call of each kind.
Main fixes the model, the size and the seconds of every kind; a card names only the kind, the words, the start picture, the references and the voice.
call() never books, never writes to the store, never asks a money door, reads only FAL_KEY and GEMINI_KEY, and imports nothing of whatifs.samples."""
from __future__ import annotations

# bound = the most one call of the kind may cost, USD (the sellers' pages, read by the desk 18 Dec 2026); provider = whose key asks it;
# max_refs = reference pictures it takes; start = it takes a first frame; voice = it takes a voice name; ext = the file it gives.
KINDS = {
    "pic_google":          {"bound": 0.06,  "provider": "google", "model": "gemini-nano-banana-3",                "max_refs": 6, "start": False, "voice": False, "ext": "png"},
    "pic_plain":           {"bound": 0.003, "provider": "fal",    "model": "fal-ai/flux/schnell",                 "max_refs": 0, "start": False, "voice": False, "ext": "png"},
    "clip_heygen_768_5s":  {"bound": 0.175, "provider": "fal",    "model": "heygen/heygen-video/image-to-video",  "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_h3max_768_3s":   {"bound": 0.35,  "provider": "fal",    "model": "minimax/h3-max/reference-to-video",   "max_refs": 2, "start": True,  "voice": False, "ext": "mp4"},
    "clip_h3turbo_768_3s": {"bound": 0.15,  "provider": "fal",    "model": "minimax/h3-max-turbo/image-to-video", "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_h3turbo_768_2s": {"bound": 0.09,  "provider": "fal",    "model": "minimax/h3-max-turbo/image-to-video", "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_omni_720_3s":    {"bound": 0.25,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 5, "start": True,  "voice": False, "ext": "mp4"},
    "voice_el_v4":         {"bound": 0.04,  "provider": "fal",    "model": "elevenlabs/tts/eleven-v4",            "max_refs": 0, "start": False, "voice": True,  "ext": "wav"},
    "voice_el_turbo":      {"bound": 0.02,  "provider": "fal",    "model": "elevenlabs/tts/eleven-v4-turbo",      "max_refs": 0, "start": False, "voice": True,  "ext": "wav"},
    "voice_google":        {"bound": 0.05,  "provider": "google", "model": "gemini-3.8-flash-tts",                "max_refs": 0, "start": False, "voice": True,  "ext": "wav"},
    "music_1min":          {"bound": 0.6,   "provider": "fal",    "model": "elevenlabs/music/v2.5",               "max_refs": 0, "start": False, "voice": False, "ext": "wav"},
}


def call(kind, text, start=None, refs=(), voice=None, http=None):
    """ONE paid call of `kind` -> {"state": "paid" | "unsettled" | "failed", "usd", "data", "extra", "model", "why"} (T-B; typed next)."""
    raise NotImplementedError("samplekinds.call is typed in T-B")
