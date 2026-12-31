"""The tests' pretend YouTube channel, marked as Setup marks the owner's: its id into the cell YT_CHANNEL_OURS, then publish.mark_channel. See docs/CURRENT/SYSTEM.md."""
from whatifs import core, publish as PUB


def mark_our_channel():
    """What a test that uploads stands on. The lock itself stays: without this mark nothing is sent."""
    core.set_setting("YT_CHANNEL_OURS", str(PUB._fault("youtube", "channel", "ours")))
    why = PUB.mark_channel(); assert why == "", f"the pretend channel was not marked: {why}"
