"""The film agent's stand-ins (no network, no money), and the proof that they are as strict as the real service: a Claude that refuses a changed earlier turn, a tool call without its answer, a
schema keyword of its own and a cut in the wrong place with a 400, and that counts tokens, the prompt cache and its lifetimes by the rules of the official pages (read 23 Dec 2026)."""
import base64, copy, hashlib, json, os, types
import cv2, numpy as np
import pytest
from whatifs import core, filmagent as FA

@pytest.fixture(autouse=True)
def priced():
    """The model and its price as the runner hands them in (the price page's figures of 23 Dec 2026, under stand-in names)."""
    row = lambda i, o: {"in": i, "out": o, "read": 0.05, "w5": 1.25, "w1h": 2.0}
    with pytest.MonkeyPatch.context() as m: m.setattr(FA, "MODEL", "fake-opus"); m.setattr(FA, "PRICES", {"fake-opus": row(4.0, 20.0), "fake-sonnet": row(2.0, 10.0)}); yield

CHARS_A_TOKEN = 2.5          # the models overview: one million tokens is about 2.5 million characters on the current tokenizer
SCRIPT = {"title": "Mudflat Zanzibar", "lines": ["If crimson walruses swallow your trousers,", "never applaud beneath the lighthouse.", "Paddle sideways until breakfast."], "facts": ["Walruses weigh plenty"]}
EYE_SAYS = "Shot 1: a man falls. WORST: shot 2 reads as standing."
ON = {"FILM_AGENT_ON": "TRUE", "FELT_FILM_USD": "4.0"}


class Clock:
    """A clock that moves only when a stand-in moves it."""
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t
    def sleep(self, s): self.t += s


def bare(x):
    """A block or a message without its cache markers: they are no content."""
    if isinstance(x, dict): return {k: bare(v) for k, v in x.items() if k != "cache_control"}
    return [bare(v) for v in x] if isinstance(x, list) else x

def digest(*parts): return hashlib.sha256(json.dumps(bare(list(parts)), sort_keys=True).encode()).hexdigest()

def tools_of(body): return sorted(bare(body.get("tools") or []), key=lambda t: t["name"])

_SIZES = {}
def tokens(b):
    """The tokens of one block: a picture by its patches of 28 pixels, anything else by its characters."""
    if b.get("type") == "image":
        d = b["source"]["data"]; k = hashlib.md5(d.encode()).hexdigest()
        if k not in _SIZES: h, w = cv2.imdecode(np.frombuffer(base64.b64decode(d), np.uint8), cv2.IMREAD_COLOR).shape[:2]; _SIZES[k] = -(-w // 28) * -(-h // 28)
        return _SIZES[k]
    if b.get("type") == "tool_result" and isinstance(b.get("content"), list): return 20 + sum(tokens(c) for c in b["content"])
    if b.get("type") == "thinking": return b.get("n", 0)
    return max(1, int(len(b.get("text") or json.dumps(bare(b))) / CHARS_A_TOKEN))


class Claude:
    """The stand-in for the service. `steps`: a list, or a function (body, n) -> step; a step is a dict: use = [(tool, arguments)], stop, out (tokens written), status and error (a refused call),
    model. After the last step it goes on with the last one. Every request is kept in `bodies`, every usage block in `usages`, every 400 it gave by its own rules in `faults`."""
    def __init__(self, steps, clock=None, call_s=30, out=1500):
        self.steps, self.clock, self.call_s, self.out = steps, clock or Clock(), call_s, out
        self.ready = {"stop": "end_turn", "out": 60, "text": "READY"}; self.bodies, self.usages, self.faults, self.entries, self.n, self.last = [], [], [], {}, 0, None

    def fault(self, body):
        """The 400 of the real service for this request, or None."""
        for k in ("temperature", "top_p", "top_k"):
            if k in body: return f"{k} is not supported for this model"
        if (body.get("thinking") or {"type": "adaptive"}).get("type") != "adaptive": return "thinking.type: only adaptive is supported for this model"
        if (body.get("tool_choice") or {}).get("type") in ("any", "tool"): return 'tool_choice: type "tool" and "any" are not supported for this model.'
        def odd(s, props=False):
            if isinstance(s, list): return next((x for x in map(odd, s) if x), None)
            if not isinstance(s, dict): return None
            return next((x for k, v in s.items() for x in [None if props or k in FA.SCHEMA_WORDS else k, None if k in ("enum", "const", "default", "examples") else odd(v, props=not props and k in ("properties", "$defs"))] if x), None)
        if any(b["type"] == "tool_use" for m in body["messages"] if isinstance(m["content"], list) for b in m["content"]) and not body.get("tools"): return "tools: Field required"
        for t in body.get("tools") or []:
            if odd(t["input_schema"]): return f"tools.{t['name']}.input_schema: '{odd(t['input_schema'])}' is not permitted"
            if t["input_schema"].get("type") != "object": return "input_schema.type: must be object"
        marks = [b["cache_control"].get("ttl", "5m") for b in body["system"] if b.get("cache_control")] + [b["cache_control"].get("ttl", "5m") for m in body["messages"] if isinstance(m["content"], list) for b in m["content"] if b.get("cache_control")]
        if len(marks) > 4: return "A maximum of 4 blocks with cache_control may be provided"
        if "1h" in marks[marks.index("5m"):] if "5m" in marks else False: return "a ttl='1h' cache_control block must not come after a ttl='5m' block"
        ms = body["messages"]
        if not ms or ms[0]["role"] != "user" or ms[-1]["role"] != "user": return "the conversation must start and end with a user message"
        for i, m in enumerate(ms):
            c = m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]
            if not c: return f"messages.{i}: content must not be empty"
            if any(b.get("type") == "text" and not b["text"].strip() for b in c): return f"messages.{i}: text content blocks must be non-empty"
            asked = [b["id"] for b in c if b["type"] == "tool_use"]; got = [b["tool_use_id"] for b in (ms[i + 1]["content"] if i + 1 < len(ms) and isinstance(ms[i + 1]["content"], list) else []) if b["type"] == "tool_result"]
            if asked and sorted(asked) != sorted(got): return f"messages.{i}: tool_use ids were found without tool_result blocks immediately after"
            res = [b["tool_use_id"] for b in c if b["type"] == "tool_result"]; before = [b["id"] for b in ms[i - 1]["content"] if b.get("type") == "tool_use"] if i and isinstance(ms[i - 1]["content"], list) else []
            if sorted(res) != sorted(before): return f"messages.{i}: unexpected tool_use_id found in tool_result blocks"
            kinds = [b["type"] for b in c]
            if "tool_result" in kinds and kinds != sorted(kinds, key=lambda k: k != "tool_result"): return f"messages.{i}: tool_result blocks must come first"
            for b in c:
                if b["type"] == "thinking" and b["signature"] != digest(body["system"], tools_of(body), ms[:i]): return f"messages.{i}.content.0: Invalid `signature`: the block is bound to a different conversation"
            if m["role"] == "assistant" and "thinking" not in kinds: return f"messages.{i}: the thinking of an open tool loop was left out"      # stricter than the service, which only asks for it
        return None

    def usage(self, body, out):
        """The usage block: reads and writes of the prompt cache in the order tools, system, messages; at most 20 places looked back; five minutes or an hour from the last use."""
        now = self.clock(); h = hashlib.sha256(); total = 0; pos = []; prev = ""
        for kind, blocks in [("tools", [{"type": "x", "text": json.dumps(tools_of(body)), "cache_control": None}]), ("system", body["system"])] + [(m["role"], m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]) for m in body["messages"]]:
            for b in blocks:
                h.update(json.dumps(bare(b), sort_keys=True).encode()); total += tokens(b); cc = b.get("cache_control"); same = b.get("type") in ("tool_use", "tool_result") and b["type"] == prev and pos
                if same: pos.pop()
                pos.append((total, h.copy().hexdigest(), cc)); prev = b.get("type", "")
        self.entries = {k: v for k, v in self.entries.items() if v[0] > now}; marks = [i for i, p in enumerate(pos) if p[2] and p[0] >= 512]; read = 0; hit = -1
        for i in marks:
            for j in range(i, max(-1, i - 20), -1):
                if pos[j][1] in self.entries:
                    if pos[j][0] > read: read, hit = pos[j][0], j
                    e = self.entries[pos[j][1]]; self.entries[pos[j][1]] = (now + e[1], e[1]); break
        w1 = w5 = 0; at = read
        for i in marks:
            if i <= hit: continue
            life = 3600 if pos[i][2].get("ttl") == "1h" else 300
            if life == 3600: w1 += pos[i][0] - at
            else: w5 += pos[i][0] - at
            at = pos[i][0]; self.entries[pos[i][1]] = (now + life, life)
        return {"input_tokens": total - at, "cache_read_input_tokens": read, "cache_creation_input_tokens": w1 + w5, "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}, "output_tokens": out}

    def send(self, body, timeout):
        self.bodies.append(copy.deepcopy(body)); why = self.fault(body)
        if why: self.faults.append(why); return 400, {"type": "error", "error": {"type": "invalid_request_error", "message": why}}, 0
        first = body["messages"][0]["content"]
        if "tools" not in body: step = {"text": EYE_SAYS, "stop": "end_turn", "out": 900, "s": 15}
        elif "READY" in first[0].get("text", ""): step = self.ready
        else: step = self.steps(body, self.n) if callable(self.steps) else self.steps[min(self.n, len(self.steps) - 1)]; self.n += 1
        if step.get("hang"): self.clock.sleep(timeout); return 0, {"error": {"type": "ReadTimeout"}}, 0
        if step.get("status", 200) != 200: return step["status"], {"type": "error", "error": {"type": "x", "message": step.get("error", "")}}, step.get("after", 0)
        self.clock.sleep(step.get("s", self.call_s)); out = min(step.get("out", self.out), body["max_tokens"]); u = self.usage(body, out); self.usages.append(u); self.last = u
        think = {"type": "thinking", "thinking": "", "signature": digest(body["system"], tools_of(body), body["messages"]), "n": int(out * 0.6)}
        use = [{"type": "tool_use", "id": f"toolu_{len(self.bodies)}_{i}", "name": n, "input": a} for i, (n, a) in enumerate(step.get("use") or [])]
        return 200, {"model": step.get("model", body["model"]), "stop_reason": step.get("stop", "tool_use" if use else "end_turn"), "stop_details": step.get("details"), "content": [think] + ([{"type": "text", "text": step["text"]}] if step.get("text") else []) + use, "usage": u}, 0


class Kit:
    """Stand-ins for the tools of the seam: they write small files, move the clock and give the bill the test wants."""
    def __init__(self, wd, clock, usd=None, secs=None, broken=(), side=1200, chatty=False):
        self.wd, self.clock, self.usd, self.secs, self.broken, self.side, self.chatty = str(wd), clock, dict({"pictures": 0.10, "edit": 0.05, "clips": 0.40, "sharpen": 0.10}, **(usd or {})), dict({"pictures": 150, "clips": 420, "sharpen": 60}, **(secs or {})), broken, side, chatty
        self.asked, self.n = [], 0
    def picture(self, name, w, h):
        p = os.path.join(self.wd, name); os.makedirs(os.path.dirname(p), exist_ok=True); self.n += 1
        cv2.imwrite(p, cv2.resize(np.random.default_rng(self.n).integers(0, 255, (6, 6, 3)).astype(np.uint8), (w, h))); return p
    def fn(self, name):
        def go(job, **a):
            self.asked.append((name, a, getattr(job, "left_usd", None))); self.clock.sleep(self.secs.get(name, 3)); k = len(self.asked)
            if self.chatty: print("order", a, SCRIPT["lines"]); os.system("echo " + SCRIPT["lines"][1])
            if name in self.broken: raise ValueError("it broke on " + SCRIPT["lines"][0])
            if name == "sheet": files = [self.picture(f"sheets/s{k}.jpg", self.side, self.side)]
            elif name == "join":
                p = os.path.join(self.wd, "joined.mp4"); open(p, "wb").write(b"film" + json.dumps(a).encode()); files = [p, self.picture(f"sheets/j{k}.jpg", self.side, self.side)]
            elif name in ("pictures", "edit"): files = [self.picture(f"takes/{name}{k}_{i}.png", 72, 128) for i in range(len(a.get("orders") or [1]))]
            else:
                files = [os.path.join(self.wd, "takes", f"{name}{k}_{i}.mp4") for i in range(len(a.get("orders") or [1]))]; os.makedirs(os.path.join(self.wd, "takes"), exist_ok=True)
                for p in files: open(p, "wb").write(b"clip")
            return {"ok": True, "usd": self.usd.get(name, 0.0), "files": files, "note": f"{len(files)} came home for {SCRIPT['title']}"}
        return go
    def tools(self, names=("pictures", "edit", "clips", "sharpen", "sheet", "measure", "mark", "fall", "rise", "dark", "dye", "black_clock", "shake", "crop", "strain", "layer", "caption", "sound", "join")):
        order = {"type": "object", "properties": {"orders": {"type": "array", "items": {"type": "object", "properties": {"words": {"type": "string"}, "seeds": {"type": "integer"}}, "required": ["words"]}}}, "required": ["orders"]}
        takes = {"type": "object", "properties": {"takes": {"type": "array", "items": {"type": "string"}}}}; cut = {"type": "object", "properties": {"cut_list": {"type": "array", "items": {"type": "object"}}}, "required": ["cut_list"]}
        return {n: {"schema": order if n in FA.MACHINE else cut if n == "join" else takes, "say": f"the tool {n}", "fn": self.fn(n)} for n in names}



class NoWall:
    up, code = False, "no_wall"
    def run(self, command, secs=60): raise AssertionError("the shell ran without its wall")

class GoodWall:
    up, code = True, "ok"
    def __init__(self): self.ran = []
    def run(self, command, secs=60): self.ran.append(command); return {"ok": True, "note": "done"}


CUT = {"cut_list": [{"file": "takes/a.mp4", "from": 0, "to": 2}]}
def work(tmp_path):
    d = tmp_path / "wd"; (d / "takes").mkdir(parents=True); (d / "takes" / "a.mp4").write_bytes(b"clip"); return str(d)

def film(tmp_path, steps, monkeypatch, cells=None, wall=None, **kit):
    """One stand-in film: (result, the stand-in Claude, the stand-in tools)."""
    monkeypatch.setattr(core, "FORCED", dict(ON, **(cells or {}))); wd = work(tmp_path); clk = Clock(); k = Kit(wd, clk, **kit); c = steps if isinstance(steps, Claude) else Claude(steps, clk); c.clock = clk
    job = types.SimpleNamespace(wd=wd, script=SCRIPT, left_usd=0.0, topic="walruses")
    return FA.run(job, k.tools(), client=c, clock=clk, sleep=clk.sleep, wall=wall or NoWall()), c, k


# ------------------------------------------------------------------ the stand-in is as strict as the service
def _talk():
    c = Claude([{"use": [("ledger", {})]}]); s = [{"type": "text", "text": "s" * 4000, "cache_control": {"type": "ephemeral", "ttl": "1h"}}]
    b = {"model": "m", "max_tokens": 4000, "system": s, "tools": [{"name": "ledger", "description": "d", "input_schema": {"type": "object"}}], "messages": [{"role": "user", "content": [{"type": "text", "text": "go"}]}]}
    r = c.send(b, 9)[1]; b["messages"] += [{"role": "assistant", "content": r["content"]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": r["content"][1]["id"], "content": "x"}]}]; return c, b

def test_the_stand_in_takes_an_honest_replay_and_refuses_a_changed_earlier_turn():
    c, b = _talk(); assert c.send(b, 9)[0] == 200 and c.faults == []
    for change in (lambda x: x["messages"][0]["content"][0].update(text="went"), lambda x: x["system"][0].update(text="other"), lambda x: x["tools"].append({"name": "z", "input_schema": {"type": "object"}}), lambda x: x["tools"][0].update(description="new")):
        c, b = _talk(); change(b); st, j, _ = c.send(b, 9); assert st == 400 and "bound to a different conversation" in j["error"]["message"]
    c, b = _talk(); b["system"][0].pop("cache_control"); assert c.send(b, 9)[0] == 200          # a cache marker is no content

def test_the_stand_in_refuses_a_lone_tool_call_an_odd_schema_and_a_setting_the_model_lacks():
    c, b = _talk(); b["messages"][-1]["content"] = [{"type": "text", "text": "no answer"}]; assert "without tool_result" in c.send(b, 9)[1]["error"]["message"]
    c, b = _talk(); b["messages"] = b["messages"][:1]; b["tools"][0]["input_schema"] = {"type": "object", "properties": {"a": {"type": "string", "nullable": True}}}; assert "nullable" in c.send(b, 9)[1]["error"]["message"]
    c, b = _talk(); b["tools"][0]["input_schema"] = {"type": "object", "properties": {"nullable": {"type": "string"}}}; b["messages"] = b["messages"][:1]; assert c.send(b, 9)[0] == 200      # a name of an argument is no keyword
    for k, v in (("temperature", 0.5), ("tool_choice", {"type": "any"}), ("thinking", {"type": "disabled"})): c, b = _talk(); b[k] = v; assert c.send(b, 9)[0] == 400

def test_the_stand_in_counts_the_cache_by_the_rules():
    c, b = _talk(); assert c.usages[0]["cache_creation"]["ephemeral_1h_input_tokens"] > 1500 and c.usages[0]["cache_read_input_tokens"] == 0
    c.send(b, 9); assert c.usages[1]["cache_read_input_tokens"] == c.usages[0]["cache_creation_input_tokens"]
    c.clock.sleep(3700); c.send(b, 9); assert c.usages[2]["cache_read_input_tokens"] == 0          # an hour without a use: gone
    assert tokens(FA.picture(_png(560, 280), 1568)[0]) == 20 * 10

def _png(w, h, _d={}):
    import tempfile
    p = os.path.join(tempfile.gettempdir(), f"fa_{w}_{h}.png"); cv2.imwrite(p, np.zeros((h, w, 3), np.uint8)); return p


# ------------------------------------------------------------------ the money of one call
def test_a_call_is_priced_as_the_pipeline_prices_it(monkeypatch):
    from whatifs import models as M
    u = {"input_tokens": 1000, "cache_read_input_tokens": 50000, "cache_creation_input_tokens": 9000, "cache_creation": {"ephemeral_5m_input_tokens": 5000, "ephemeral_1h_input_tokens": 4000}, "output_tokens": 2000}
    for mid, fam in (("fake-opus", "opus"), ("fake-sonnet", "sonnet")):
        monkeypatch.setattr(core, "FORCED", {"DRIFT_ON": "TRUE", "MODEL_PRICES": json.dumps({mid: FA.PRICES[mid]})}); assert FA.usd_of(u, mid) == pytest.approx(M.claude_usd(fam, u, mid)[0])
    assert FA.usd_of(u, "fake-opus") == pytest.approx((1000 * 4 + 50000 * 0.2 + 5000 * 5 + 4000 * 8 + 2000 * 20) / 1e6)          # the price table of the overview page, by hand
    whole = dict(u); whole.pop("cache_creation"); assert FA.usd_of(whole, "fake-opus") > FA.usd_of(u, "fake-opus")          # a write whose life is not told is counted at the dearer rate

def test_the_real_client_is_never_reached_in_fake_mode():
    with pytest.raises(RuntimeError): FA.Api().send({}, 5)
