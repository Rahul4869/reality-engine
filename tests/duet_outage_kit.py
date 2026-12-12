"""JOB 15 (the outage sweep): the shared kit of tests/test_duet_outage_*.py - a network that answers only what a test plants, a counter of every
request, a counter of every wait, and answers of each kind of failure. Nothing here reaches a real service: every request the product sends goes to
`Net`, and a request no test planted an answer for fails the test."""
import time, json
import requests


class Resp:
    """A stand-in HTTP answer: status, body (dict -> JSON, str -> text), headers."""
    def __init__(self, status=200, body=None, headers=None):
        self.status_code = status
        self.text = body if isinstance(body, str) else ("" if body is None else json.dumps(body))
        self._body = body; self.headers = dict(headers or {}); self.content = self.text.encode()
    def json(self):
        if isinstance(self._body, (dict, list)): return self._body
        return json.loads(self.text)          # a text body that is not JSON raises ValueError (requests' JSONDecodeError is one)
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(f"{self.status_code}")
    def iter_content(self, n):
        yield self.content
    def __enter__(self): return self
    def __exit__(self, *a): return False


class Net:
    """Every request of the product, by method and URL. `answer(method, url, kw)` returns a Resp or raises (a time-out, a cut connection)."""
    def __init__(self, answer):
        self.answer = answer; self.calls = []
    def _go(self, method, url, **kw):
        self.calls.append((method, str(url)))
        return self.answer(method, str(url), kw)
    def count(self, part="", method=None):
        return sum(1 for m, u in self.calls if part in u and (method is None or m == method))


def install(monkeypatch, answer):
    """Plant the network: requests.get/post/put/delete/request and Session.request all go to one Net. Returns it."""
    net = Net(answer)
    for verb in ("get", "post", "put", "delete", "patch"):
        monkeypatch.setattr(requests, verb, lambda url, *a, _v=verb.upper(), **kw: net._go(_v, url, **kw))
    monkeypatch.setattr(requests, "request", lambda method, url, *a, **kw: net._go(str(method).upper(), url, **kw))
    monkeypatch.setattr(requests.sessions.Session, "request", lambda self, method, url, *a, **kw: net._go(str(method).upper(), url, **kw))
    import urllib.request as UR
    def _no(*a, **k): raise AssertionError("JOB 15: urllib reached for the network - no real service may be called")
    monkeypatch.setattr(UR, "urlopen", _no)
    return net


def waits(monkeypatch, clock=False):
    """Every time.sleep from here on is counted (seconds), never slept. Returns the list of waits. clock=True: time.time moves by every wait too
    (a loop that runs until a time limit ends at once instead of spinning on the real clock), and by one second at each reading."""
    got = []
    monkeypatch.setattr(time, "sleep", lambda s: got.append(float(s)))
    if clock:
        t0 = time.time(); ticks = [0]
        def now():
            ticks[0] += 1; return t0 + sum(got) + ticks[0]
        monkeypatch.setattr(time, "time", now)
    return got


def real(monkeypatch, *mods):
    """The named modules run their REAL path (their module-level FAKE off); every request still goes to the planted Net."""
    for m in mods: monkeypatch.setattr(m, "FAKE", False)


def owner_rows():
    """The rows of tab Owner_Actions (every card or note he is given)."""
    from whatifs.core import store
    return store().rows("Owner_Actions")


def cost_rows(provider=None):
    from whatifs import core
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if provider is None or r.get("provider") == provider]


# the failures of JOB 15, as each service answers them
def timeout(*a, **k): raise requests.exceptions.ReadTimeout("read timed out (planted)")
def cut(*a, **k): raise requests.exceptions.ConnectionError("connection reset by peer (planted)")
