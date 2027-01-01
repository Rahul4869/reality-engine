"""LOOKS SIDE BY SIDE: a page's looks wait for their half-price answers together, and one hand works at a time. See docs/CURRENT/SYSTEM.md."""
# LOOKS SIDE BY SIDE (2 Jan 2027). A page's look waits one to four minutes for its half-price answer; asked one after the other, two dozen of them eat the job's clock and the last ones are asked at the normal price.
# One hand works at a time, as ever: a page is ordered, cut and written down by one thread while all others stand still. Only while a look is out at Google does its thread step aside (apart), and the next page is taken up.
# So the film's paper, its money and its store are never touched by two at once, and the pages are still bought in their order.
from __future__ import annotations
import contextlib, threading

MOST = 6                  # so many pages are in hand at once
_MINE = threading.local() # .crew = the crew this thread works in


class Crew:
    def __init__(self, most=MOST):
        self.most, self.turn, self.threads, self.out, self.broke = max(1, int(most)), threading.Lock(), [], 0, None

    def __enter__(self): self.was = getattr(_MINE, "crew", None); _MINE.crew = self; self.turn.acquire(); return self

    def __exit__(self, kind, *_x):
        try: self._wait()                                  # whatever was asked is heard and kept, also when the visit ends in an error
        finally: self.turn.release(); _MINE.crew = self.was
        if kind is None: self._tell()
        return False

    def _wait(self, left=0):
        """Until at most `left` pages are still in hand."""
        while len(live := [t for t in self.threads if t.is_alive()]) > left:
            self.turn.release()
            try: live[0].join(.05 if left else None)
            finally: self.turn.acquire()
        self.threads = live if left else []

    def _tell(self):
        if self.broke is not None: x, self.broke = self.broke, None; raise x

    def all_home(self):
        """Every page in hand is done; what broke one of them breaks the visit here, as it would have in its own place."""
        self._wait(); self._tell()

    def do(self, fn):
        """fn() at once, until it is done or its look is out; then the caller goes on. An error of any page so far is raised here, once the others are home."""
        if self.most < 2: fn(); return
        self._wait(self.most - 1)
        if self.broke is not None: self.all_home()
        aside, marks = threading.Event(), _marks()
        def run():
            self.turn.acquire(); _MINE.crew, _MINE.aside = self, aside; _put(marks)
            try: fn()
            except BaseException as x: self.broke = self.broke or x
            finally: aside.set(); self.turn.release()
        t = threading.Thread(target=run, name="page-in-hand", daemon=True); self.threads.append(t); self.turn.release()
        try: t.start(); aside.wait()
        finally: self.turn.acquire()
        if self.broke is not None: self.all_home()


def _marks():
    """What this thread's bills are booked under: a page's look is booked as it was when it was asked in the row."""
    from whatifs import core as C, governor as G, models as M
    return [(x, dict(x.__dict__)) for x in (C.COST_MARK, M.COST_AS, M._CUR, M.FORCED, G._ASSUME)]

def _put(marks):
    for x, d in marks: x.__dict__.update(d)


@contextlib.contextmanager
def apart():
    """Round the one call that waits for an answer: the other pages have their turn meanwhile. Outside a crew's page it is nothing."""
    crew, aside = getattr(_MINE, "crew", None), getattr(_MINE, "aside", None)
    if crew is None or aside is None: yield; return
    crew.out += 1; aside.set(); crew.turn.release()
    try: yield
    finally: crew.turn.acquire(); crew.out -= 1


def looks_out():
    """So many looks of this film are out and not yet on its bill: the next one's money is asked for together with theirs."""
    crew = getattr(_MINE, "crew", None); return crew.out if crew is not None else 0
