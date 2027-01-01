"""the first and the last picture of a piece come from its own shot, wherever its seconds fall between two pictures"""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.environ.get("OWN", HERE))
def test_every_piece_begins_and_ends_with_its_own_picture():
    from clock import span
    for lens in ((3.1, 3.0, 3.4, 4.7, 5.4, 5.3, 4.0, 2.8), (1.62, .77, 2.013, 9.3, 1 / 3, .5)):
        t = 0.; cuts = [0.]
        for q in lens: t += q; cuts.append(t)
        seen = []
        for a, b in zip(cuts, cuts[1:]):
            n0, n1 = span(a, b); assert n1 > n0; seen += range(n0, n1)
            for i in (n0, n1 - 1): assert a <= i / 24 + 1e-4 < b, (a, b, i / 24)
        assert seen == list(range(seen[0], seen[-1] + 1))      # and no picture twice, none missing
