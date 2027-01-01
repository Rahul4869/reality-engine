"""A STAND-IN OF MODAL'S CLIENT for tests/test_freemotion.py: the free-motion child process finds it instead of the real one. It is as loud as the real
client can be: every run prints a link that holds the workspace's name, on both channels, and its errors hold it too. A function runs in a process of
its own (as a container does), so an os._exit inside it ends the machine and not the caller. FAKE_MODAL (JSON) says what goes wrong; FAKE_MODAL_LOG
is a file that gets one line for each machine started."""
import inspect, json, multiprocessing as mp, os, sys, time
from . import exception

WORKSPACE = "his-private-workspace"
LINK = f"https://modal.com/apps/{WORKSPACE}/main/ap-Zz12345"
CFG = json.loads(os.environ.get("FAKE_MODAL") or "{}")


if CFG.get("broken"): raise RuntimeError(f"a client that does not start, says {WORKSPACE}")


def _say(text):
    print(text, flush=True); print(text, file=sys.stderr, flush=True)
    for fd in (1, 2): os.write(fd, (text + "\n").encode())      # past Python's own streams, as the client's compiled part can


def _log(**k):
    p = os.environ.get("FAKE_MODAL_LOG")
    if p:
        with open(p, "a") as f: f.write(json.dumps(dict(k, env=sorted(os.environ))) + "\n")


class _Any:
    """Anything the image and the secrets are built with: every call gives it back."""
    def __getattr__(self, name): return lambda *a, **k: self


Image = _Any()


class _Entry:
    def __init__(self, path): self.path = path


SHELF = (os.environ.get("FAKE_MODAL_LOG") or "machines") + ".shelf"      # what lies on the volume of the takes: a real folder


class Volume:
    def __init__(self, name): self.name = name
    @classmethod
    def from_name(cls, name, **k): return cls(name)
    def with_mount_options(self, **k): return self
    def commit(self): pass
    def reload(self): pass
    def listdir(self, path, **k):
        _say(f"listing a volume of {WORKSPACE}")
        if self.name == "felt-takes":
            d = os.path.join(SHELF, *path.strip("/").split("/"))
            if not os.path.isdir(d): raise exception.NotFoundError(f"no {path} in {WORKSPACE}")
            return [_Entry(path.strip("/") + "/" + n) for n in sorted(os.listdir(d))]
        if CFG.get("no_weights") and not os.path.exists(os.environ["FAKE_MODAL_LOG"] + ".fetched"): return []
        main = sys.modules["__main__"]; return [_Entry(m) for m in (*getattr(main, "MARKS", {}), getattr(main, "MARK", "")) if m]
    def batch_upload(self, force=False):
        import contextlib, shutil, types
        def put(src, to): to = os.path.join(SHELF, *to.strip("/").split("/")); os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copy(src, to)
        return contextlib.nullcontext(types.SimpleNamespace(put_file=put))
    def read_file(self, path):
        if self.name == "felt-takes":
            with open(os.path.join(SHELF, *path.strip("/").split("/")), "rb") as f: yield f.read()
            return
        yield ("another commit" if CFG.get("old_weights") and not os.path.exists(os.environ["FAKE_MODAL_LOG"] + ".fetched") else sys.modules["__main__"].MARKS[path.strip("/")]).encode()


class Workspace:
    """The meter of the account (FELTM): FAKE_MODAL's meter = the dollars of this month's credit that are gone; without it the client may not read it."""
    @classmethod
    def from_context(cls): return cls()
    @property
    def billing(self): return self
    def summary(self, cycle=None):
        import types
        if "meter" not in CFG: raise exception.PermissionDeniedError(f"{WORKSPACE} may not read its bill")
        return types.SimpleNamespace(metered_cost=CFG["meter"] + 0.5, billed_cost=0, adjustments={"Credits": -CFG["meter"], "Free storage": -0.5})


def _anew(name, args, b):
    """One machine of a PC without fork: the file that asked is read again under its own name, and its function runs there."""
    try:
        out = getattr(sys.modules["__main__"], name).fn(*args)
        if hasattr(out, "__next__"):
            for x in out: b.send(("y", x))
        else: b.send(("r", out))
        b.send(("end", None)); b.close(); os._exit(0)
    except BaseException as e: b.send(("err", f"{type(e).__name__} in {LINK}")); os._exit(1)


def _stays(name, b):
    """One machine that takes order after order (single_use_containers False). Like a real one it is not told when the client is gone: it goes on standing there, and only its own code ends it. While it
    lives it writes the time into <log>.<its number>.alive."""
    import threading
    def beat():
        while True:
            try:
                with open(f"{os.environ['FAKE_MODAL_LOG']}.{os.getpid()}.alive", "w") as f: f.write(str(time.time()))
            except OSError: pass
            time.sleep(0.1)
    threading.Thread(target=beat, daemon=True).start(); fn = getattr(sys.modules["__main__"], name).fn
    time.sleep(0.1)      # a real one needs half a minute to load; here a quick PC was up in no measurable time and was called warm
    call = 0
    def send(x):
        try: b.send((call, *x))
        except (OSError, EOFError): pass
    while True:
        try: call, args = b.recv()
        except (OSError, EOFError):
            while True: time.sleep(1)
        try:
            for x in fn(*args): send(("y", x))
            send(("end", None))
        except BaseException as e: send(("err", f"{type(e).__name__} in {LINK}"))


UP = []                                  # the machines of this app that stay up


class Function:
    def __init__(self, fn, opts): self.fn, self.opts, self.name, self.box = fn, opts, fn.__name__, None

    def _warm(self, args):
        """The machine that is still up, or a new one; FAKE_MODAL's reaped = it was taken away while nobody asked."""
        if self.box and CFG.get("reaped"): self.box[0].kill(); self.box[0].join()
        if not self.box or not self.box[0].is_alive():
            _log(name=self.name, gpu=self.opts.get("gpu"), timeout=self.opts.get("timeout"), retries=None, max_containers=self.opts.get("max_containers"), memory=self.opts.get("memory"), window=self.opts.get("scaledown_window"))
            ctx = mp.get_context("spawn"); a, b = ctx.Pipe(); p = ctx.Process(target=_stays, args=(self.name, b), daemon=True); p.start(); b.close(); self.box = (p, a); UP.append(p)
        a = self.box[1]; self.call = getattr(self, "call", 0) + 1; a.send((self.call, args))
        while True:
            try: call, kind, x = a.recv()
            except (OSError, EOFError): raise exception.RemoteError(f"the container of {LINK} is gone")
            if call != self.call: continue                               # of a call nobody listens to any more
            if kind == "end": return
            if kind == "err": raise exception.RemoteError(x)
            yield x

    def _machine(self, args):
        _log(name=self.name, gpu=self.opts.get("gpu"), timeout=self.opts.get("timeout"), retries=self.opts.get("retries"), max_containers=self.opts.get("max_containers"), memory=self.opts.get("memory"))
        fork = "fork" in mp.get_all_start_methods(); ctx = mp.get_context("fork" if fork else "spawn"); a, b = ctx.Pipe(duplex=False)
        if not fork: p = ctx.Process(target=_anew, args=(self.name, args, b), daemon=True); p.start(); b.close(); return p, a      # a PC without fork: a fresh Python reads the file again, as a container does
        def run():
            a.close(); out = self.fn(*args)
            if hasattr(out, "__next__"):
                for x in out: b.send(("y", x))
            else: b.send(("r", out))
            b.send(("end", None)); b.close(); os._exit(0)
        def safe():
            try: run()
            except BaseException as e: b.send(("err", f"{type(e).__name__} in {LINK}")); os._exit(1)
        p = ctx.Process(target=safe, daemon=True); p.start(); b.close()
        return p, a

    def _read(self, args):
        if CFG.get("refuse"): raise getattr(exception, CFG["refuse"])(f"{WORKSPACE} may not start this")
        while CFG.get("busy"): time.sleep(0.05)
        if self.opts.get("single_use_containers") is False: yield from self._warm(args); return
        p, a = self._machine(args); sent = 0
        try:
            while True:
                try: kind, x = a.recv()
                except EOFError: raise exception.RemoteError(f"the container of {LINK} is gone")
                if kind == "end": return
                if kind == "err": raise exception.RemoteError(x)
                yield x; sent += 1
                if CFG.get("restart_after") == sent:                    # Modal restarts an interrupted run by itself on the same input
                    p.kill(); p.join(); p, a = self._machine(args)
        finally: p.kill(); p.join()

    def remote_gen(self, *args): return self._read(args)
    def map(self, inputs, order_outputs=True, return_exceptions=False):
        """One machine an input, one after another here."""
        for i in inputs:
            try: yield from self._read((i,))
            except exception.Error as e:
                if not return_exceptions: raise
                yield e
    def remote(self, *args):
        for x in self._read(args): return x


class App:
    def __init__(self, name, **k): self.name = name
    def function(self, **opts):
        def made(fn):                                                   # what the real client 1.7.1 refuses at once (modal/_functions.py `_from_local`)
            if inspect.isgeneratorfunction(fn) and opts.get("retries") is not None: raise exception.InvalidError("Generator Functions do not support retries.")
            return Function(fn, opts)
        return made
    def run(self, **k):
        import contextlib
        @contextlib.contextmanager
        def ctx():
            _say(f"Initialized. View run at {LINK}")
            if CFG.get("start_error"): raise getattr(exception, CFG["start_error"])(f"no such workspace {WORKSPACE}")
            if CFG.get("hang"):
                import signal
                signal.signal(signal.SIGINT, signal.SIG_IGN); signal.signal(signal.SIGTERM, signal.SIG_IGN)
                while True: time.sleep(0.05)
            try: yield self
            except KeyboardInterrupt: _say(f"App aborted. View run at {LINK}")
            finally:
                for p in UP: p.kill()                                    # the app is closed: its machines with it
                _say(f"App completed. View run at {LINK}")
        return ctx()
