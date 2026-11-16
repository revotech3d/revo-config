"""Linia stol (sztywny stół) nie ma makr płaskiego pasa w revo/revo.cfg – testy pasa są tam pomijane."""
from pathlib import Path

import pytest

CFG = Path(__file__).resolve().parents[1] / "revo" / "revo.cfg"
BELT = "[gcode_macro FLAT_BELT]" in CFG.read_text(encoding="utf-8")
BELT_ONLY = {"test_quantity_chosen_on_the_screen_survives_a_long_warm_up", "test_series_break_skips_the_push_after_an_eject"}


def pytest_collection_modifyitems(config, items):
    if BELT:
        return
    skip = pytest.mark.skip(reason="no flat-belt macros in this line (stol)")
    for it in items:
        if it.module.__name__.endswith("test_macros") and ("belt" in it.name or it.name in BELT_ONLY):
            it.add_marker(skip)
