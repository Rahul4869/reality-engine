"""T0 (F51): no test can reach the internet - the suite's own guard refuses every connection that is not to this machine."""
import socket
import pytest
from tests import conftest as CF


def test_a_test_cannot_reach_the_internet():
    """If this fails, a test run could call a live service of the pipeline (and, with a key in the environment, spend his money) without anyone seeing it."""
    blocked = getattr(CF, "NetworkBlocked", None) or type("NetworkBlocked", (Exception,), {})
    with pytest.raises(blocked):
        socket.create_connection(("192.0.2.1", 443), timeout=0.5)          # TEST-NET-1: reaches nothing; without the guard this times out
