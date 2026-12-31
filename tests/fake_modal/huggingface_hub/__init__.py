"""The stand-in of the weights' download (tests/test_freemotion.py): it leaves a mark that the weights are there now."""
import os


def snapshot_download(repo, **k): open(os.environ["FAKE_MODAL_LOG"] + ".fetched", "w").close()
