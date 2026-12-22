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


class Volume:
    def __init__(self, name): self.name = name
    @classmethod
    def from_name(cls, name, **k): return cls(name)
    def with_mount_options(self, **k): return self
    def commit(self): pass
    def reload(self): pass
    def listdir(self, path, **k):
        _say(f"listing a volume of {WORKSPACE}")
        if CFG.get("no_weights") and not os.path.exists(os.environ["FAKE_MODAL_LOG"] + ".fetched"): return []
        import __main__
        return [_Entry(__main__.MARK)]


class Function:
    def __init__(self, fn, opts): self.fn, self.opts, self.name = fn, opts, fn.__name__

    def _machine(self, args):
        _log(name=self.name, gpu=self.opts.get("gpu"), timeout=self.opts.get("timeout"), retries=self.opts.get("retries"), max_containers=self.opts.get("max_containers"))
        ctx = mp.get_context("fork"); a, b = ctx.Pipe(duplex=False)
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
            finally: _say(f"App completed. View run at {LINK}")
        return ctx()
