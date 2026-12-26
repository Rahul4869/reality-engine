"""Inside a job of tools/livesim.py: the words an offline model answers, handed to the wire with the call, and the ready film that stands for the heavy ffmpeg work. See docs/CURRENT/SYSTEM.md."""
import base64, hashlib, json, os, re, sys, threading
from urllib.parse import urlsplit, parse_qs

TLS = threading.local()
ROLES = ("ask", "ask_batch", "ask_vision", "ask_video", "ask_sheet", "ask_watch")      # models' doors: called as they are; what each would say offline is kept beside the call


SAID = {}      # what each prompt of a half-price order is answered: several leave in one envelope, long after they were asked
def _now(kind, **k): TLS.ctx = dict(k, kind=kind)
def _args(names, a, k): return dict(dict(zip(names, a)), **k)

def words():
    """(text, blocks, ground) for the call this thread is making: whatifs/fakes.py's own answer to the same prompt, through the same parsing."""
    from whatifs import fakes as FK, models as M
    from tools import livesim_long as LL, livesim_words as LW
    c = getattr(TLS, "ctx", None) or {}; kind = c.get("kind"); blocks, ground = [], None
    if kind in ("ask", "ask_batch"):
        key, prompt = c.get("fake_key") or c.get("role"), c.get("prompt"); txt = LL.answer(key, prompt, c.get("system")) or LW.answer(key, prompt, c)
        if txt is None: txt = FK.fake_reply(key, prompt)
        if c.get("search"):
            cites, res = FK.fake_search(prompt)
            blocks = [{"type": "web_search_tool_result", "content": [dict(x, type="web_search_result") for x in res]}, {"type": "text", "text": "", "citations": [dict(x, type="web_search_result_location") for x in cites]}]
            ground = {"groundingChunks": [{"web": {"uri": x["url"], "title": x["title"]}} for x in res]}
        if c.get("want_json", True) and M.REPLY_TAPS:
            try: txt = json.dumps(FK.fake_cite(M.parse_json(txt), c.get("system")), ensure_ascii=False)
            except Exception: pass
        return txt, blocks, ground
    if kind == "ask_vision": return LL.look(c.get("prompt")) or LW.vision(c.get("prompt"), c.get("episode")) or FK.fake_reply("vision", c.get("prompt")), [], None
    if kind == "stranger":
        from whatifs import stranger as ST
        from tools.livesim_world import h01
        a = ST.fake_answer(c["premise"], c["title"], c["pic"])
        if c["pic"] and h01("stranger", c["ep"]) < 0.1: a.update(watch=4, watch_why="nothing new after the first seconds")      # one film in ten bores the stranger
        return json.dumps(a), [], None
    if kind == "ask_video": return (json.dumps(c["fake"]) if c.get("fake") is not None else FK.fake_reply("outlier_video", c.get("prompt"))), [], None
    if kind == "ask_sheet": return FK.fake_sheet(c.get("youtube_url")), [], None
    if kind == "ask_watch": return (FK.fake_look(c["prompt"], c["views"]) if str(c.get("prompt")).startswith("FILMS: ") else FK.fake_watch(c["prompt"], c["views"], c.get("role"))), [], None
    return "", [], None

FILM_ID = re.compile(r"[A-Z]{2,6}\d{8,}\w*$"); NAMES = ("ep", "episode", "sid", "fid", "film_id", "ep_id", "episode_id")
def film_of(fr):
    """The film a question is about: no request names it, so it is read from the variables of the pipeline's own functions that asked, the innermost first; else the job's own film."""
    while fr is not None:
        if str(fr.f_globals.get("__name__", "")).startswith("whatifs."):
            v = fr.f_locals
            for n in NAMES:
                if isinstance(v.get(n), str) and FILM_ID.match(v[n]): return v[n]
        fr = fr.f_back
    from whatifs import core
    return str(core.JOB.get("episode") or "")

def _user(params):
    c = params["messages"][-1]["content"]; return c if isinstance(c, str) else "".join(str(b.get("text") or "") for b in c)

def hint(method, url, body):
    """What goes to the world with a request (asked before the wire's lock: the words may read the Sheet)."""
    u = urlsplit(url); h = u.hostname or ""; out = {}
    if h == "sheets.googleapis.com":
        if ":batchGet" in u.path: out["ranges"] = parse_qs(u.query).get("ranges") or []
    elif (h == "api.anthropic.com" and "/messages" in u.path or h == "generativelanguage.googleapis.com" and ":generateContent" in u.path) and method == "POST":
        if getattr(TLS, "in_words", False): return out
        if u.path.endswith("/batches") and body:
            out["texts"] = [SAID.get(_user(r["params"])) for r in json.loads(body)["requests"]]
            if all(out["texts"]): return out
        c = getattr(TLS, "ctx", None) or {}
        if c.get("kind") == "judge": out.update(judge=c["what"], film=c.get("film") or "", ours=c.get("ours")); return out
        out["role"] = str(c.get("fake_key") or c.get("role") or c.get("kind") or ""); TLS.in_words = True
        try: out["text"], out["blocks"], out["ground"] = words()
        except Exception as e: out["text"] = '{"ok": true}'; print(f"LIVESIM: no words for {c.get('kind')} {c.get('role')}: {type(e).__name__} {str(e)[:120]}")
        finally: TLS.in_words = False
        if not out["text"]: print(f"LIVESIM: a model call with no words beside it: {str(c)[:100]} at {sys._getframe(6).f_code.co_name}")
    elif h == "generativelanguage.googleapis.com" and method == "POST": out["tts"] = str(getattr(TLS, "tts", "") or "")
    elif "/upload/youtube/" in u.path and body:
        m = re.search(rb"LIVESIM:([\w-]+):([\d.]+):", body[-2000:])
        if m: out.update(film=m.group(1).decode(), sec=float(m.group(2)))
    return out


def carry():
    """A half-price look leaves on a thread of its own (models._flex_post): who asked goes with it, or the world would not know what to answer."""
    real = threading.Thread.start
    def start(self):
        if str(self.name).startswith("gemini-flex-"):
            kept, run = dict(TLS.__dict__), self.run
            def go(): TLS.__dict__.update(kept); run()
            self.run = go
        return real(self)
    threading.Thread.start = start

def install(life, job, clock):
    """Put the notes beside models' doors and the judge's, and the ready film in place of the heavy work. Every other line of the pipeline stays as it is."""
    from whatifs import models as M, filmjudge as FJ
    carry(); names = {"ask": ("role", "system", "prompt", "want_json", "max_tokens", "temperature", "search", "episode", "fake_key"), "ask_batch": ("role", "system", "prompt", "want_json", "max_tokens", "episode", "fake_key"),
             "ask_vision": ("system", "prompt", "images", "episode"), "ask_video": ("system", "prompt", "youtube_url", "seconds", "episode", "role", "fake"), "ask_sheet": ("system", "prompt", "youtube_url", "seconds"),
             "ask_watch": ("role", "system", "prompt", "views")}
    def beside(kind, real):
        def f(*a, **k):
            was = getattr(TLS, "ctx", None); _now(kind, **_args(names[kind], a, k))
            if kind == "ask_video" and getattr(TLS, "held", None): TLS.ctx = TLS.held
            if kind == "ask_batch" and TLS.ctx.get("later"): SAID[str(TLS.ctx.get("prompt"))] = words()[0]
            try: return real(*a, **k)
            finally: TLS.ctx = was
        f.__wrapped__ = real; return f
    mods = [m for n, m in list(sys.modules.items()) if n.split(".")[0] == "whatifs" and m is not None]
    def put(real, new):          # the same function under every name a module took it by
        for m in mods:
            for k, v in list(vars(m).items()):
                if v is real: setattr(m, k, new)
    for k in ROLES: r = getattr(M, k); put(r, beside(k, r))
    asked = FJ._asked
    def judged(src, question, road, fake, clean, episode=None):
        was = getattr(TLS, "ctx", None); two = isinstance(src, tuple); fl = [os.path.isfile(str(x)) for x in (src if two else (src,))]
        _now("judge", what="pair" if two else "look", film=(str(episode or "") if any(fl) else ""), ours=("first" if fl[0] else "second") if two and any(fl) else "first")
        try: return asked(src, question, road, fake, clean, episode)
        finally: TLS.ctx = was
    put(asked, judged)
    from whatifs import stranger as ST
    real_ask = ST._ask
    def stranger(kind, path, premise, title, ep):
        was = getattr(TLS, "ctx", None); TLS.held = {"kind": "stranger", "premise": premise, "title": title, "pic": kind not in ("ear", "ear_long"), "ep": str(ep)}
        try: return real_ask(kind, path, premise, title, ep)
        finally: TLS.ctx = was; TLS.held = None
    put(real_ask, stranger)
    if life.special.get("film", True):
        from tools import livesim_ready as R
        R.install(life, job, clock, put)
        if life.special.get("story"):
            from tools import livesim_words as LW
            R.story(life, put); LW.MISSED.update(life.special.get("missed", {}))
