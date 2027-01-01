"""M0 v3 (NOTES/PLAN_SAMPLE_MAKER_18DEC.md R13 (2)-(3), R14 (3), T-B): THE ONE TABLE of what a sample run may buy, and the one call of each kind. See docs/CURRENT/SYSTEM.md."""
# Main fixes the model, the size and the seconds of every kind; a card names only the kind, the words, the start picture, the references and the voice.
# call() never books, never writes to the store, never asks a money door, reads only FAL_KEY and GEMINI_KEY, and imports nothing of whatifs.samples.
from __future__ import annotations
import base64, io, os, re, threading, time, wave
from urllib.parse import urlsplit
import requests

# bound = the most one call of the kind may cost, USD (the sellers' pages, read by the desk 18 Dec 2026); provider = whose key asks it;
# max_refs = reference pictures it takes; start = it takes a first frame; voice = it takes a voice name; ext = the file it gives.
KINDS = {
    "pic_google":          {"bound": 0.06,  "provider": "google", "model": "gemini-nano-banana-3",                "max_refs": 6, "start": False, "voice": False, "ext": "png"},
    "pic_google_wide":     {"bound": 0.06,  "provider": "google", "model": "gemini-nano-banana-3",                "max_refs": 6, "start": False, "voice": False, "ext": "png"},      # a wide picture of a set's long film (23 Dec 2026); thinking at medium from 31 Dec 2026: the bound holds about 2,400 tokens of thought at $7.50 a million beside the picture and its input
    "pic_google_wide2k":   {"bound": 0.09,  "provider": "google", "model": "gemini-nano-banana-3",                "max_refs": 6, "start": False, "voice": False, "ext": "png"},      # the wide picture at 2K (28 Dec 2026): Google's page, $0.0504 a 2K picture against $0.0336 a 1K one, so the 1K kind's bound scaled by the same 3:2 stands at $0.09 (with thinking at medium it holds about 4,000 tokens of thought)
    "pic_gpt_wide":        {"bound": 0.11,  "provider": "fal",    "model": "openai/gpt-image-2.6/flare/edit",     "max_refs": 3, "start": False, "voice": False, "ext": "png"},      # the finer painter (30 Dec 2026): fal's page read 31 Dec, 1920x1072 high $0.03945 (medium $0.03138), words $5 and $10 and references $8 a million
    # its larger page and its finer level (1 Jan 2027): fal's page read the same day, 1920x1072 high $0.03945 and xhigh $0.07014, 2560x1440 $0.05529 and $0.09828. 2880x1072 has no line there: held at the price of 2560x1440, which is larger
    "pic_gpt_wide_4x":     {"bound": 0.141, "provider": "fal",    "model": "openai/gpt-image-2.6/flare/edit",     "max_refs": 3, "start": False, "voice": False, "ext": "png"},      # four pictures, finer
    "pic_gpt_wide_6":      {"bound": 0.126, "provider": "fal",    "model": "openai/gpt-image-2.6/flare/edit",     "max_refs": 3, "start": False, "voice": False, "ext": "png"},      # six pictures, each as large as on the page of four
    "pic_gpt_wide_6x":     {"bound": 0.169, "provider": "fal",    "model": "openai/gpt-image-2.6/flare/edit",     "max_refs": 3, "start": False, "voice": False, "ext": "png"},
    "pic_gpt_wide_9":      {"bound": 0.126, "provider": "fal",    "model": "openai/gpt-image-2.6/flare/edit",     "max_refs": 3, "start": False, "voice": False, "ext": "png"},      # nine smaller ones, only by its cell
    "pic_plain":           {"bound": 0.003, "provider": "fal",    "model": "fal-ai/flux/schnell",                 "max_refs": 0, "start": False, "voice": False, "ext": "png"},
    "clip_heygen_768_5s":  {"bound": 0.175, "provider": "fal",    "model": "heygen/heygen-video/image-to-video",  "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_h3max_768_3s":   {"bound": 0.35,  "provider": "fal",    "model": "minimax/h3-max/reference-to-video",   "max_refs": 2, "start": True,  "voice": False, "ext": "mp4"},
    "clip_h3turbo_768_3s": {"bound": 0.15,  "provider": "fal",    "model": "minimax/h3-max-turbo/image-to-video", "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_h3turbo_768_2s": {"bound": 0.09,  "provider": "fal",    "model": "minimax/h3-max-turbo/image-to-video", "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_omni_720_3s":    {"bound": 0.25,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 5, "start": True,  "voice": False, "ext": "mp4"},
    "clip_omni_wide_3s":   {"bound": 0.25,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},      # a painted film's great moments (paintalive.great)
    "clip_omni_wide_5s":   {"bound": 0.38,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_omni_tall_5s":   {"bound": 0.38,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},
    "clip_omni_wide_8s":   {"bound": 0.60,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},      # a flowing film's greatest scenes (30 Dec 2026): Google's page, $0.07 a second at 720p
    "clip_omni_tall_8s":   {"bound": 0.60,  "provider": "google", "model": "gemini-omni-1.2-flash",               "max_refs": 0, "start": True,  "voice": False, "ext": "mp4"},      # ... and its Short's first one
    # THE NEXT MAKERS of a painted scene, five seconds each: fal's own pages, read 1 Jan 2027. Mischief 1 is made in one shape only, wide: an upright painting would be cut to a strip
    "clip_mischief480_wide_5s": {"bound": 0.025, "provider": "fal", "model": "tbc/mischief/mischief-1/image-to-video",          "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},      # 832x480, $0.005 a second asked for
    "clip_longcat480_wide_5s":  {"bound": 0.0275, "provider": "fal", "model": "fal-ai/longcat-video/distilled/image-to-video/480p", "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},    # $0.005 a made second of 15 pictures, 75 of them
    "clip_longcat480_tall_5s":  {"bound": 0.0275, "provider": "fal", "model": "fal-ai/longcat-video/distilled/image-to-video/480p", "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},
    "clip_mischief1_wide_5s": {"bound": 0.05,  "provider": "fal", "model": "tbc/mischief/mischief-1/image-to-video",            "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},      # 720p, $0.01 a second asked for, 16 pictures a second
    "clip_longcat_wide_5s":   {"bound": 0.055, "provider": "fal", "model": "fal-ai/longcat-video/distilled/image-to-video/720p", "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},      # $0.01 a made second of 30 pictures, 150 of them; the bound holds a grid that rounds them up
    "clip_longcat_tall_5s":   {"bound": 0.055, "provider": "fal", "model": "fal-ai/longcat-video/distilled/image-to-video/720p", "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},
    "clip_mischief2_wide_5s": {"bound": 0.10,  "provider": "fal", "model": "tbc/mischief/mischief-2/image-to-video",            "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},      # 768p, $0.02 a second asked for, 24 pictures a second, with or without sound
    "clip_mischief2_tall_5s": {"bound": 0.10,  "provider": "fal", "model": "tbc/mischief/mischief-2/image-to-video",            "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},
    "clip_heygen480_wide_5s": {"bound": 0.10,  "provider": "fal", "model": "heygen/heygen-video/image-to-video",                "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},      # 480p, $0.02 a second; its page has no field for the sound
    "clip_heygen480_tall_5s": {"bound": 0.10,  "provider": "fal", "model": "heygen/heygen-video/image-to-video",                "max_refs": 0, "start": True, "voice": False, "ext": "mp4"},
    "voice_el_v4":         {"bound": 0.04,  "provider": "fal",    "model": "elevenlabs/tts/eleven-v4",            "max_refs": 0, "start": False, "voice": True,  "ext": "wav"},
    "voice_el_turbo":      {"bound": 0.02,  "provider": "fal",    "model": "elevenlabs/tts/eleven-v4-turbo",      "max_refs": 0, "start": False, "voice": True,  "ext": "wav"},
    "voice_google":        {"bound": 0.05,  "provider": "google", "model": "gem_tts",                             "max_refs": 0, "start": False, "voice": True,  "ext": "wav"},      # the Models tab's role: picked live (_voice_model), never typed (K11)
    "music_1min":          {"bound": 0.6,   "provider": "fal",    "model": "elevenlabs/music/v2.5",               "max_refs": 0, "start": False, "voice": False, "ext": "wav"},
    "music_made":          {"bound": 0.10,  "provider": "google", "model": "lyria-4",                             "max_refs": 1, "start": False, "voice": False, "ext": "mp3"},      # one piece of a film's own music (musicmade): Google's page, $0.10 a request, about 45 s to 5 min, 48 kHz MP3 (read 31 Dec 2026)
}

FAL = "https://queue.fal.run/"
GEM = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEM_MODELS = "https://generativelanguage.googleapis.com/v1beta/models"
SEED = 20261218                 # the fixed seed where the model takes one, when the caller hands none (BUY hands one made from the item's key)
WAIT_S = 900                    # the longest a fal job is waited on (media.fal_run's own); then it is unsettled, never asked again
TEXT_MOST, VOICE_TEXT_MOST = 900, 500
PICTURE_TEXT_MOST = 2400         # Google's picture maker reads whole pages: a story's picture goes out with its light and its whole look (up to 1,480 letters; 24 Dec 2026). The other makers and the sample cards keep the 900
WIDE_TEXT_MOST = 8000            # the wide kinds: a painted sheet's order has 3,200 to 4,500 letters and was refused at 2,400 on both roads (30 Dec 2026)
SONG_TEXT_MOST = 4000            # a piece of music: the composer's paper for its part, in plain musical words and seconds

MISCHIEF_TEXT_MOST = 2000        # its page: 1 to 2,000 letters

WIDE_TEXT_PAGE = {"6": 12000, "6x": 12000, "9": 18000}      # a page with more pictures has more to say (the maker takes 32,000 letters, read 1 Jan 2027): each picture keeps the words it had on a page of four
def text_most(kind): return WIDE_TEXT_PAGE[kind.rsplit("_", 1)[-1]] if kind.startswith("pic_gpt_wide_") and kind.rsplit("_", 1)[-1] in WIDE_TEXT_PAGE else SONG_TEXT_MOST if kind == "music_made" else MISCHIEF_TEXT_MOST if "mischief" in kind else VOICE_TEXT_MOST if KINDS[kind]["voice"] else WIDE_TEXT_MOST if kind.startswith(("pic_google_wide", "pic_gpt_wide")) else PICTURE_TEXT_MOST if kind.startswith("pic_google") or kind.endswith(("_wide_5s", "_tall_5s", "_8s")) else TEXT_MOST
VOICE_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._-")
GOOGLE_HOST = "generativelanguage.googleapis.com"      # the only host a link from a Google answer is fetched from: the key already goes there
LINK_MOST = 60 * 1024 * 1024    # the most read from such a link (Omni answers with a link instead of the clip above 4 MB)
_sleep, _clock = time.sleep, time.monotonic      # tests hand their own


def _key(provider):
    """The only two keys this module reads: FAL_KEY and GEMINI_KEY."""
    return (os.environ.get("FAL_KEY", "") if provider == "fal" else os.environ.get("GEMINI_KEY", "")).strip()


def _uri(pair): return "data:%s;base64,%s" % (pair[1], base64.b64encode(pair[0]).decode("ascii"))      # media.py:261-267 from bytes: fal takes data URIs


def _img(pair): return {"type": "image", "mime_type": pair[1], "data": base64.b64encode(pair[0]).decode("ascii")}


def _gem_body(model, items, fmt, extra=None):
    body = {"model": model, "input": items, "response_format": fmt}
    if extra: body.update(extra)
    return body


def _voice_google(text, voice, model):
    from whatifs import tts_gemini as TG
    return TG._body([("A", text, "")], {"A": voice}, model)      # tts_gemini.py:290-302 with the model picked below: no Models-tab lookup in BUY


def _google_list(http):
    """Every model on Google's live list, to its last page; None = it was not read."""
    ms, tok = [], None
    for _page in range(10):
        r = http.get(GEM_MODELS, headers={"x-goog-api-key": _key("google")}, params=dict({"pageSize": 200}, **({"pageToken": tok} if tok else {})), timeout=(10, 30))
        if r.status_code != 200: return None
        j = r.json(); ms += [m for m in j.get("models") or [] if isinstance(m, dict)]; tok = j.get("nextPageToken")
        if not tok: break
    return ms


NEXT = {}                       # row 17c (24 Dec 2026): a picture model Google ended -> the one that draws instead, for this job (sellers._next_picture)


def _voice_model(http):
    """The Google voice model as the pipeline picks role gem_tts (drift.py:321-323: tts_gemini.pick_tts over every page of Google's live list; no
    preview while PREVIEW_ALLOWED_ROLES keeps its code default ""). BUY has no Sheet, so this pick IS the pipeline's. None = nothing to buy with."""
    from whatifs import tts_gemini as TG
    ms = _google_list(http)
    return None if ms is None else TG.pick_tts([str(m.get("name", "")).split("/")[-1] for m in ms])


def _page(t, r, w, h, quality):
    """The finer painter's order for a page of another size or level (fal's schema: sides in steps of 16, at most 3,840 long and three times as wide as high)."""
    return {"prompt": t, "image_urls": [_uri(x) for x in r], "image_size": {"width": w, "height": h}, "quality": quality, "reasoning_effort": "high", "num_images": 1, "output_format": "png", "background": "opaque", "enable_safety_checker": True}


# THE FIXED REQUEST BODY OF EACH KIND: size and seconds are main's, whatever a card says (a card cannot even name them).
BODY = {
    "pic_plain": lambda t, s, r, v, n, m: {"prompt": t, "image_size": {"width": 720, "height": 1280}, "num_images": 1, "enable_safety_checker": True,
                                     "num_inference_steps": 4},                                                        # media.py:233-234
    "clip_heygen_768_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 5, "resolution": "768p", "seed": n},      # clips.args on core.py:1515
    "clip_h3max_768_3s": lambda t, s, r, v, n, m: dict({"prompt": t, "image_url": _uri(s)}, **({"reference_image_urls": [_uri(x) for x in r]} if r else {}),
                                                 duration=3.0, resolution="768P", aspect_ratio="9:16", prompt_expansion_mode="disabled", seed=n),
    "clip_h3turbo_768_3s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 3.0, "resolution": "768P", "prompt_expansion_mode": "disabled", "seed": n},
    "clip_h3turbo_768_2s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 1.5, "resolution": "768P", "prompt_expansion_mode": "disabled", "seed": n},
    "voice_el_v4": lambda t, s, r, v, n, m: {"text": t, "voice": v, "stability": 0.5, "seed": n, "output_format": "pcm_24000", "timestamps": True},      # eleven.py:483
    "voice_el_turbo": lambda t, s, r, v, n, m: {"text": t, "voice": v, "stability": 0.5, "seed": n, "output_format": "pcm_24000", "timestamps": True},
    "music_1min": lambda t, s, r, v, n, m: {"prompt": t, "music_length_ms": 60000, "force_instrumental": True, "output_format": "pcm_48000"},      # eleven.py:649
    "pic_gpt_wide": lambda t, s, r, v, n, m: {"prompt": t, "image_urls": [_uri(x) for x in r], "image_size": {"width": 1920, "height": 1072}, "quality": "high", "reasoning_effort": "high",      # part N: with "low" a man ordered to hang from a hook stood beside it
                                        "num_images": 1, "output_format": "png", "background": "opaque", "enable_safety_checker": True},      # fal's schema (read 30 Dec 2026)
    "pic_gpt_wide_4x": lambda t, s, r, v, n, m: _page(t, r, 1920, 1072, "xhigh"),
    "pic_gpt_wide_6": lambda t, s, r, v, n, m: _page(t, r, 2880, 1072, "high"),
    "pic_gpt_wide_6x": lambda t, s, r, v, n, m: _page(t, r, 2880, 1072, "xhigh"),
    "pic_gpt_wide_9": lambda t, s, r, v, n, m: _page(t, r, 2560, 1440, "high"),
    # NOT SHOWN on Google's page (read to 200k of 357k characters): "9:16" for Nano Banana 3 - a refusal (4xx) is "failed", 0 (R2)
    "pic_google": lambda t, s, r, v, n, m: _gem_body(m, [_img(x) for x in r] + [{"type": "text", "text": t}],
                                               {"type": "image", "aspect_ratio": "9:16", "image_size": "1K"}, {"generation_config": {"thinking_level": "minimal"}}),
    # THE WAY BACK thinks at its maker's own default, "medium" (31 Dec 2026): it paints a film's page or thumbnail when the finer painter cannot
    "pic_google_wide": lambda t, s, r, v, n, m: _gem_body(m, [_img(x) for x in r] + [{"type": "text", "text": t}],
                                               {"type": "image", "aspect_ratio": "16:9", "image_size": "1K"}, {"generation_config": {"thinking_level": "medium"}}),
    "pic_google_wide2k": lambda t, s, r, v, n, m: _gem_body(m, [_img(x) for x in r] + [{"type": "text", "text": t}],
                                               {"type": "image", "aspect_ratio": "16:9", "image_size": "2K"}, {"generation_config": {"thinking_level": "medium"}}),
    # NOT SHOWN on Google's page: that the first image is the first frame when references are also given; that its sound can be switched off
    "clip_omni_720_3s": lambda t, s, r, v, n, m: _gem_body(m, [_img(s)] + [_img(x) for x in r] + [{"type": "text", "text": t}],
                                                     {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": "3s"}),
    "clip_omni_wide_3s": lambda t, s, r, v, n, m: _gem_body(m, [_img(s), {"type": "text", "text": t}], {"type": "video", "aspect_ratio": "16:9", "resolution": "720p", "duration": "3s"}),
    "clip_omni_wide_5s": lambda t, s, r, v, n, m: _gem_body(m, [_img(s), {"type": "text", "text": t}], {"type": "video", "aspect_ratio": "16:9", "resolution": "720p", "duration": "5s"}),
    "clip_omni_tall_5s": lambda t, s, r, v, n, m: _gem_body(m, [_img(s), {"type": "text", "text": t}], {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": "5s"}),
    "clip_omni_wide_8s": lambda t, s, r, v, n, m: _gem_body(m, [_img(s), {"type": "text", "text": t}], {"type": "video", "aspect_ratio": "16:9", "resolution": "720p", "duration": "8s"}),
    "clip_omni_tall_8s": lambda t, s, r, v, n, m: _gem_body(m, [_img(s), {"type": "text", "text": t}], {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": "8s"}),
    # the next makers: our words as they stand (each one's own rewriting off), the sound off where there is a field for it; Mischief takes a seed below 2 to the 31st
    "clip_mischief1_wide_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "resolution": "720p", "duration": 5, "prompt_processing": "original", "seed": n & 0x7FFFFFFF},
    "clip_mischief480_wide_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "resolution": "480p", "duration": 5, "prompt_processing": "original", "seed": n & 0x7FFFFFFF},
    "clip_longcat480_wide_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "num_frames": 75, "fps": 15, "enable_prompt_expansion": False, "seed": n},
    "clip_longcat480_tall_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "num_frames": 75, "fps": 15, "enable_prompt_expansion": False, "seed": n},
    "clip_longcat_wide_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "num_frames": 150, "fps": 30, "enable_prompt_expansion": False, "seed": n},
    "clip_longcat_tall_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "num_frames": 150, "fps": 30, "enable_prompt_expansion": False, "seed": n},
    "clip_mischief2_wide_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 5, "aspect_ratio": "16:9", "audio": False, "prompt_processing": "original", "seed": n & 0x7FFFFFFF},
    "clip_mischief2_tall_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 5, "aspect_ratio": "9:16", "audio": False, "prompt_processing": "original", "seed": n & 0x7FFFFFFF},
    "clip_heygen480_wide_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 5, "resolution": "480p", "prompt_enhancement": "disabled", "seed": n},
    "clip_heygen480_tall_5s": lambda t, s, r, v, n, m: {"prompt": t, "image_url": _uri(s), "duration": 5, "resolution": "480p", "prompt_enhancement": "disabled", "seed": n},
    "voice_google": lambda t, s, r, v, n, m: _voice_google(t, v, m),
    # Google's page "Generate and edit music with Lyria" (read 31 Dec 2026): the words, and one purely instrumental clip as a style reference; MP3 unless asked otherwise
    "music_made": lambda t, s, r, v, n, m: {"model": m, "input": [{"type": "audio", "mime_type": x[1], "data": base64.b64encode(x[0]).decode("ascii")} for x in r] + [{"type": "text", "text": t}]},
}
OMNI = ("clip_omni_720_3s", "clip_omni_wide_3s", "clip_omni_wide_5s", "clip_omni_tall_5s", "clip_omni_wide_8s", "clip_omni_tall_8s")
NEXT_MAKERS = tuple(k for k in KINDS if k.startswith(("clip_mischief", "clip_longcat", "clip_heygen480")))
UNKEPT = {"X-Fal-Store-IO": "0"}      # sent with their orders: fal keeps no copy of our words and paintings in its request history (else 90 days)
RATE = {"voice_el_v4": 0.08, "voice_el_turbo": 0.04}      # USD per 1,000 characters (eleven.py:480, the price cells)
FIXED_USD = {"pic_plain": 0.003, "clip_heygen_768_5s": 0.175, "music_1min": 0.6, "music_made": 0.10, "clip_mischief480_wide_5s": 0.025, "clip_longcat480_wide_5s": 0.025, "clip_longcat480_tall_5s": 0.025, "clip_mischief1_wide_5s": 0.05, "clip_longcat_wide_5s": 0.05, "clip_longcat_tall_5s": 0.05,
             "clip_mischief2_wide_5s": 0.10, "clip_mischief2_tall_5s": 0.10, "clip_heygen480_wide_5s": 0.10, "clip_heygen480_tall_5s": 0.10}      # still_usd(720, 1280); 5 s x 0.035; one started minute; one song whatever its length


def _out(kind, state, why, usd=None, data=None, extra=None, model=None):
    usd = 0.0 if state == "failed" else KINDS[kind]["bound"] if usd is None or state == "unsettled" else round(float(usd), 6)
    return {"state": state, "usd": usd, "data": data if state == "paid" else None, "extra": extra if state == "paid" else None,
            "model": model or KINDS.get(kind, {}).get("model", ""), "why": why}


def unsteady(kind, x):
    """Why `x` is no steadiness for a call of `kind` ("" = it is one): ElevenLabs' takes only, its own scale (0 = the freest, 1 = the steadiest; read on the seller's page 23 Dec 2026)."""
    k = KINDS[kind]
    if not (k["voice"] and k["provider"] == "fal"): return f"{kind} takes none"
    return "" if isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1 else "a number from 0 to 1"


def _refused(kind, text, start, refs, voice, seed=None):
    """Why the call may not be asked at all ("" = it may): nothing is sent for a refused call and it costs 0."""
    k = KINDS[kind]
    if not isinstance(text, str) or not text.strip() or not text.isascii() or len(text) > text_most(kind): return "the words are empty, not plain or too long"
    if not isinstance(refs, (list, tuple)) or len(refs) > k["max_refs"]: return "more references than the kind takes (%d)" % k["max_refs"]
    if kind == "pic_gpt_wide" and not refs: return "this painter works from a picture: none was handed"
    if (start is not None) != k["start"]: return "a first frame is needed for a clip and only for a clip"
    if (voice is not None) != k["voice"]: return "a voice is needed for a voice and only for a voice"
    if voice is not None and (not isinstance(voice, str) or not 1 <= len(voice) <= 40 or not set(voice) <= VOICE_CHARS): return "the voice name is not plain"
    takes = ("audio/mpeg", "audio/wav") if k["ext"] == "mp3" else ("image/png", "image/jpeg")
    for p in ([start] if start is not None else []) + list(refs):
        if not (isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], bytes) and p[0] and p[1] in takes): return "a picture is not (bytes, png or jpeg)" if k["ext"] != "mp3" else "a reference is not (bytes, mp3 or wav)"
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 4294967295): return "the seed is not a whole number 0 to 4294967295"
    if not _key(k["provider"]): return "no key for " + k["provider"]
    return ""


def _fal(model, args, http, more=None):
    """ONE fal job: submit, status, result (media.py:9-48 without steward or retries of the submit). -> (state, reply, why). more = headers of this order beside the usual two.
    R2: a refused submit (4xx) or no connection = failed; anything after that which is not a readable finished result = unsettled."""
    h = {"Authorization": "Key " + _key("fal"), "Content-Type": "application/json"}
    try: r = http.post(FAL + model, headers={**h, **(more or {})}, json=args, timeout=(10, 60))
    except requests.exceptions.ConnectTimeout: return "failed", None, "fal: no connection"
    except Exception as e: return "unsettled", None, "fal submit unanswered (%s): it may be queued and billed" % type(e).__name__
    if 400 <= r.status_code < 500: return "failed", None, "fal refused the job (%d)" % r.status_code
    if not 200 <= r.status_code < 300: return "unsettled", None, "fal submit answered %d: it may be queued and billed" % r.status_code
    try: j = r.json(); st, res = j.get("status_url"), j.get("response_url")
    except Exception: return "unsettled", None, "fal took the job; its answer is unreadable"
    if not all(isinstance(u, str) and u.startswith(FAL) for u in (st, res)): return "unsettled", None, "fal took the job; no job address on fal"
    t0 = _clock()
    while True:
        if _clock() - t0 > WAIT_S: return "unsettled", None, "fal: no finished result in %d s" % WAIT_S
        try: s = http.get(st, headers=h, timeout=(10, 30)).json()
        except Exception: s = {}
        s = s.get("status") if isinstance(s, dict) else None
        if s == "COMPLETED": break
        if s in ("FAILED", "ERROR"): return "unsettled", None, "fal: the job ended %s" % s
        _sleep(3)
    res_r = None
    for a in range(3):
        try: res_r = http.get(res, headers=h, timeout=(10, 60))
        except Exception: res_r = None
        if res_r is not None and res_r.status_code < 500: break
        if a < 2: _sleep(5 * (a + 1))
    if res_r is None or not 200 <= res_r.status_code < 300: return "unsettled", None, "fal result %s" % (getattr(res_r, "status_code", None) or "unanswered")
    try:
        j = res_r.json()
        if isinstance(j, dict): return "paid", j, ""
    except Exception: pass
    return "unsettled", None, "fal result unreadable"


DECLINES = ("third party", "third-party", "content provider", "copyright", "intellectual property", "trademark", "recitation", "prohibited", "safety", "blocklist", "policy", "policies", "spii",
            *(f"{no} {do}" for no in ("can't", "cannot", "can not", "unable to", "not able to", "won't") for do in ("generate", "create", "draw", "make", "help", "fulfil")))
LATER = ("try again later", "overloaded", "temporarily", "high demand", "rate limit", "quota", "too many requests", "currently unavailable")      # a crowd in the words of a refusal: the same order may be drawn in an hour
def _declines(said):
    """The word of DECLINES by which this answer is a refusal of the words or of the reference, else "". Our own word, never the maker's sentence: that may repeat the order's words, and it goes into the log and on a card."""
    t = str(said).lower(); return "" if any(w in t for w in LATER) else next((w for w in DECLINES if w in t), "")

def _says(j):
    """What a reply without a file says instead: its errors, its status and its words, short. The seller's page names status and errors[] {code, message} and shows no blocked picture (read 25 Dec 2026), so its plain words are read too."""
    j = j if isinstance(j, dict) else {}; errs = j.get("errors") or j.get("error") or []; errs = errs if isinstance(errs, list) else [errs]; out = [str(e.get(k) or "") for e in errs if isinstance(e, dict) for k in ("code", "status", "message")]
    out += [str(c.get("text") or "") for st in j.get("steps") or [] if isinstance(st, dict) for c in st.get("content") or [] if isinstance(c, dict) and c.get("type") == "text"]
    return " ".join(" ".join(out).split())[:160]

def declined(why): return str(why or "").split(": ", 1)[-1].startswith("declined") or str(why or "").startswith("declined")      # the maker does not want to draw THESE words or this reference: the same order gets the same answer, another one may be drawn (storypiece.again)
_SAID = threading.local()       # Google's own reason for the last refusal of this thread (26 Dec 2026): read by who writes the log, for call() itself never writes one
# its page "API errors", Generation blocked codes (read 26 Dec 2026): "When you receive one of these codes, modify your input" - the same words sent again are refused again
BLOCKED = ("safety", "recitation", "language", "prohibited_content", "spii", "blocklist", "jailbreak", "image_safety", "image_prohibited_content", "image_recitation", "image_other", "content_blocked")
def reason():
    """The code word of this thread's last refusal by Google, read once, so a later no of another seller never carries it; or our word for what its sentence says (_declines); "" = it was none, or it gave no word."""
    why = getattr(_SAID, "why", ""); _SAID.why = ""; return why

def _reason(r):
    try: e = r.json()["error"]; return next((str(c).lower() for c in (e.get("code"), e.get("status")) if re.fullmatch(r"[A-Za-z_]{3,40}", str(c or ""))), "")
    except Exception: return ""

def _gem(body, http):
    """ONE Google Interactions request (synchronous). -> (state, reply, why). R2: a refused request or no connection = failed; else not readable = unsettled.
    A 5xx is a refusal too: Google bills no request it answers with a 4xx or a 5xx (its page Billing, "Am I charged for failed, blocked, or canceled requests?", read 24 Dec 2026)."""
    h = {"x-goog-api-key": _key("google"), "content-type": "application/json"}; _SAID.why = ""
    try: r = http.post(GEM, headers=h, json=body, timeout=(10, 600))
    except requests.exceptions.ConnectTimeout: return "failed", None, "Google: no connection"
    except Exception as e: return "unsettled", None, "Google unanswered (%s): it may be billed" % type(e).__name__
    if 400 <= r.status_code < 500:
        try: said = _says(r.json())
        except Exception: said = ""
        code = _reason(r); no = (code if code in BLOCKED else _declines(said)) if r.status_code in (400, 403, 422) else ""; _SAID.why = no or code
        return "failed", None, "declined (%d): %s" % (r.status_code, no) if no else "Google refused the request (%d)" % r.status_code
    if r.status_code >= 500: return "failed", None, "Google answered %d" % r.status_code
    if not 200 <= r.status_code < 300: return "unsettled", None, "Google answered %d: it may be billed" % r.status_code
    try:
        j = r.json()
        if isinstance(j, dict): return "paid", j, ""
    except Exception: pass
    return "unsettled", None, "Google answer unreadable"


def _fetch(url, http):
    """The bought file, fetched again (three tries), never bought again (media.py:83-92); no key goes to the file's host."""
    if not isinstance(url, str) or not url.startswith("https://"): return None
    for a in range(3):
        try:
            r = http.get(url, timeout=(10, 300))
            if 200 <= r.status_code < 300 and r.content: return r.content
        except Exception: pass
        if a < 2: _sleep(5 * (a + 1))
    return None


def _part(j, typ):
    """Inline base64 of the last `typ` item in the reply's steps (Google's pages: steps[] model_output content), or None."""
    data = None
    for st in j.get("steps") or []:
        for c in (st.get("content") or []) if isinstance(st, dict) else []:
            if isinstance(c, dict) and c.get("type") == typ and c.get("data"): data = c["data"]
    try: return base64.b64decode(data, validate=True) if data else None
    except Exception: return None


def _link(j, typ):
    """The link of the last `typ` item in the reply's steps that came without inline data, or None."""
    uri = None
    for st in j.get("steps") or []:
        for c in (st.get("content") or []) if isinstance(st, dict) else []:
            if isinstance(c, dict) and c.get("type") == typ and not c.get("data") and isinstance(c.get("uri"), str): uri = c["uri"]
    return uri


# A PAID ANSWER IN A NEW FORMAT IS READ, NOT BOUGHT AGAIN (RULINGS K22-13): only where the documented place is empty
ECHO = ("input", "inputs", "input_config", "inputconfig", "request", "requests", "arguments", "args", "prompt", "thought", "thoughts", "summary",
        "image_url", "image_urls", "reference_image_urls", "thumbnail", "preview", "status_url", "response_url", "cancel_url")


def dicts(x, deep=0):
    """Every dict in a reply, but not what echoes our request and not the maker's thoughts."""
    if deep > 12: return
    if isinstance(x, list):
        for v in x: yield from dicts(v, deep + 1)
    elif isinstance(x, dict) and x.get("type") not in ("user_input", "thought") and x.get("role") != "user" and x.get("thought") is not True:
        yield x
        for k, v in x.items():
            if str(k).lower() not in ECHO: yield from dicts(v, deep + 1)


def _is(ext, raw, hint=""):
    """Is this a file of the kind asked for? Sound without a header only where the reply or the address says it is raw sound."""
    if ext == "png": return raw[:8] == b"\x89PNG\r\n\x1a\n" or raw[:3] == b"\xff\xd8\xff" or (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")
    if ext == "mp4": return raw[4:8] == b"ftyp"
    if ext == "mp3": return raw[:3] == b"ID3" or (len(raw) > 1 and raw[0] == 0xFF and raw[1] & 0xE0 == 0xE0) or (raw[:4] == b"RIFF" and raw[8:12] == b"WAVE")
    return (raw[:4] == b"RIFF" and raw[8:12] == b"WAVE") or hint.lower().startswith(("audio/l16", "audio/pcm")) or hint.lower().split("?")[0].endswith(".pcm")


def found(j, ext, sent=(), get=None):
    """The file of kind `ext` anywhere in a reply: inline base64, a data: address, or an https address that get() fetches under the normal
    path's own checks. Never one of the pictures we sent (`sent`), never a job address of fal, at most six addresses. None = there is none."""
    tried = 0
    for d in dicts(j):
        hint = str(d.get("content_type") or d.get("mime_type") or d.get("mimeType") or "")
        for k, v in d.items():
            if str(k).lower() in ECHO: continue
            for s in v if isinstance(v, list) else [v]:
                if not isinstance(s, str): continue
                raw, about = None, hint
                try:
                    if s.startswith("data:"):
                        head, _, body = s.partition(","); about = head[5:].split(";")[0]; raw = base64.b64decode(body, validate=True)
                    elif s.startswith("https://") and get and not s.startswith(FAL) and tried < 6:
                        tried += 1; about = hint or s; raw = get(s)
                    elif k in ("data", "b64_json", "base64", "bytesBase64Encoded") and len(s) > 20: raw = base64.b64decode(s, validate=True)
                except Exception: raw = None
                if raw and raw not in sent and _is(ext, raw, about): return raw
    return None


def _fetch_google(url, http, ext="mp4"):
    """Omni's clip given as a link: fetched ONCE, only over https from Google's own API host (no other host, port or user part), with the key
    in x-goog-api-key, no redirect followed, at most LINK_MOST bytes read. None = not fetched (the call stays unsettled at the bound)."""
    u = urlsplit(url) if isinstance(url, str) else None
    if u is None or u.scheme != "https" or u.hostname != GOOGLE_HOST or u.port not in (None, 443) or u.username is not None or u.password is not None: return None
    r = http.get(url, headers={"x-goog-api-key": _key("google")}, timeout=(10, 300), allow_redirects=False, stream=True)
    try:
        if r.status_code != 200 or int((r.headers or {}).get("Content-Length") or 0) > LINK_MOST: return None
        got = bytearray()
        for c in r.iter_content(1 << 20):
            got += c
            if len(got) > LINK_MOST: return None
        return bytes(got) if _is(ext, bytes(got[:16])) else None      # the file asked for - never a file's description or an error page
    finally:
        if callable(getattr(r, "close", None)): r.close()


def _png(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n": return b
    from PIL import Image
    out = io.BytesIO(); Image.open(io.BytesIO(b)).save(out, "PNG"); return out.getvalue()


def _wav(b, sr):
    if b[:4] == b"RIFF": return b
    out = io.BytesIO()
    with wave.open(out, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b[: len(b) // 2 * 2])
    return out.getvalue()


def _usage(j):
    """(output incl. thinking, input) tokens when the reply says them (tts_gemini.py:318-322 and the thinking count), else (None, None)."""
    u = j.get("usage") or j.get("usageMetadata") or {}
    out = next((u[k] for k in ("total_output_tokens", "output_tokens", "candidatesTokenCount") if isinstance(u.get(k), int)), None)
    if out is None: return None, None
    th = next((u[k] for k in ("total_thought_tokens", "thought_tokens", "thoughtsTokenCount") if isinstance(u.get(k), int)), 0)
    inp = next((u[k] for k in ("total_input_tokens", "input_tokens", "promptTokenCount") if isinstance(u.get(k), int)), 0)
    return out + th, inp


def _usd(kind, text, j):
    """THE SETTLE RULE: the real cost where the reply shows it, else the bound (None)."""
    if kind in FIXED_USD: return FIXED_USD[kind]
    if kind in RATE: return len(text) / 1000.0 * RATE[kind]
    if kind == "clip_h3max_768_3s":            # fal's page: the requested seconds x 0.08 at 768P; 4,096 reference tokens included, then 0.02 a 1,000
        rt = j.get("reference_tokens")
        return 3 * 0.08 + max(0, rt - 4096) * 0.02 / 1000 if isinstance(rt, int) and not isinstance(rt, bool) and rt >= 0 else None
    if kind in ("voice_google", "pic_google", "pic_google_wide", "pic_google_wide2k"):
        out, inp = _usage(j)
        if out is None: return None
        if kind == "voice_google": return out * 18e-6 + inp * 1e-6          # the 2027 rates, the higher (core.py:650-653)
        pic = min(out, 1680 if kind == "pic_google_wide2k" else 1120); return pic * 30e-6 + (out - pic) * 7.5e-6 + inp * 1.5e-6      # Google's page (25 Dec 2026): a 1K picture is 1,120 tokens at 30 a million, a 2K one 1,680, words and thinking 7.50, input 1.50
    return None                                 # H3 Turbo and Omni: their pages show no billed figure


def call(kind, text, start=None, refs=(), voice=None, http=None, seed=None, stability=None, model=None):
    """ONE paid call of `kind` -> {"state": "paid" | "unsettled" | "failed", "usd", "data", "extra", "model", "why"}.
    start and each of refs = (bytes, mime); seed = the seed of a seeded kind (None = SEED), so a second try is another take; stability = how steady an ElevenLabs take is spoken (None = the table's 0.5). failed = nothing billed (usd 0); unsettled = it may be billed (usd = the bound); paid = the file is
    in data (png / mp4 / wav as the table says) and usd is the settle rule's. Never raises for a provider or network fault; never books."""
    if kind not in KINDS: return {"state": "failed", "usd": 0.0, "data": None, "extra": None, "model": "", "why": "not a kind of the table"}
    refs = tuple(refs) if isinstance(refs, (list, tuple)) else refs
    why = _refused(kind, text, start, refs, voice, seed) or (unsteady(kind, stability) if stability is not None else "")
    if why: return _out(kind, "failed", why)
    k = KINDS[kind]
    mid = NEXT.get(model or k["model"], model or k["model"])      # K89C: a name a film keeps gives way when the seller ended it
    if model is None and kind.startswith("pic_"):
        try:
            from whatifs import newpainter as NP
            mid = NP.active_model(mid, kind=kind)
        except Exception:
            pass
    if kind == "voice_google":
        try: mid = _voice_model(http or requests)
        except Exception: mid = None
        if not mid: return _out(kind, "failed", "no Google voice model on Google's list by the pipeline's own pick")
    try: body = BODY[kind](text, start, refs, voice, SEED if seed is None else seed, mid)
    except Exception as e: return _out(kind, "failed", "the request could not be built (%s)" % type(e).__name__, model=mid)
    if stability is not None: body["stability"] = stability
    try:
        state, j, why = _fal(mid, body, http or requests, *([UNKEPT] if kind in NEXT_MAKERS else [])) if k["provider"] == "fal" else _gem(body, http or requests)
        if state != "paid": return _out(kind, state, why, model=mid)
        sent = [p[0] for p in ([start] if start is not None else []) + list(refs)]
        if k["provider"] == "fal":
            images = j.get("images")
            node = (images[0] if isinstance(images, list) and images else None) if k["ext"] == "png" else j.get("video" if k["ext"] == "mp4" else "audio")
            url = node.get("url") if isinstance(node, dict) else None
            raw = _fetch(url, http or requests) if url else found(j, k["ext"], sent, lambda u: _fetch(u, http or requests))
        else:
            raw = _part(j, {"png": "image", "mp4": "video", "wav": "audio", "mp3": "audio"}[k["ext"]])
            link = _link(j, "video") if not raw and kind in OMNI else None
            if link: raw = _fetch_google(link, http or requests)      # the documented link is asked once, as before
            elif not raw: raw = found(j, k["ext"], sent, (lambda u: _fetch_google(u, http or requests)) if kind in OMNI else None)
        if not raw and k["provider"] == "google" and (no := _declines(_says(j))): _SAID.why = no; return _out(kind, "unsettled", "declined: " + no, model=mid)      # it may be billed, but it is no lost answer
        if not raw: return _out(kind, "unsettled", "the answer holds no file that could be fetched", model=mid)
        data = _png(raw) if k["ext"] == "png" else _wav(raw, 48000 if kind == "music_1min" else 24000) if k["ext"] == "wav" else raw
        extra = {"timestamps": j.get("timestamps") or next((d["timestamps"] for d in dicts(j) if d.get("timestamps")), None)} if kind in RATE else None
        if mid != k["model"] and kind != "voice_google" or mid in NEXT.values():      # the Google voice names a role, never a model: its own rates stand (_usd)
            known_u = None
            try:
                from whatifs import newpainter as NP
                known_u = NP.known_price(mid)
            except Exception:
                pass
            return _out(kind, "paid", "", known_u, data, extra, model=mid)
        return _out(kind, "paid", "", _usd(kind, text, j), data, extra, model=mid)
    except Exception as e:
        return _out(kind, "unsettled", "an error after the request (%s)" % type(e).__name__, model=mid)
