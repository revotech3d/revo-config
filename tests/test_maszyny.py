"""Makra końca druku z plików maszyn (maszyny/*.cfg): anulowanie działa także na zimnej, niezbazowanej maszynie."""
import configparser
from pathlib import Path

import jinja2
import pytest

ROOT = Path(__file__).resolve().parents[1] / "maszyny"


def macros(name):
    cp = configparser.RawConfigParser(inline_comment_prefixes=("#", ";"), strict=False)
    cp.read(ROOT / name, encoding="utf-8")
    env = jinja2.Environment("{%", "%}", "{", "}")
    return {s.split(" ", 1)[1]: env.from_string(cp.get(s, "gcode", fallback="")) for s in cp.sections() if s.startswith("gcode_macro ")}


def printer(temp, homed, loop=False):
    return {
        "toolhead": {"position": {"x": 100, "y": 100, "z": 10}, "axis_maximum": {"x": 350, "y": 350, "z": 300},
                     "homed_axes": "xyz" if homed else "", "extruder": "extruder"},
        "extruder": {"temperature": temp},
        "configfile": {"settings": {"extruder": {"min_extrude_temp": 170}}},
        "gcode_macro FLAT_BELT": {"loop": loop},
    }


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_cancel_stops_the_file_before_anything_that_can_fail(cfg):
    out = macros(cfg)["CANCEL_PRINT"].render(printer=printer(21, False), params={})
    lines = [l.split(";")[0].strip() for l in out.splitlines() if l.split(";")[0].strip()]
    assert lines.index("BASE_CANCEL_PRINT") < lines.index("PRINT_END")
    assert lines.index("TURN_OFF_HEATERS") < lines.index("BASE_CANCEL_PRINT")


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_print_end_on_a_cold_unhomed_machine_neither_retracts_nor_moves(cfg):
    m = macros(cfg)["PRINT_END"]
    cold = m.render(printer=printer(21, False), params={})
    assert "G1 E-5.0" not in cold and "G0 X" not in cold and "TURN_OFF_HEATERS" in cold
    hot = m.render(printer=printer(215, True), params={})
    assert "G1 E-5.0" in hot and "G0 X" in hot


def test_cancel_of_a_belt_loop_ends_the_loop():
    out = macros("belt.cfg")["CANCEL_PRINT"].render(printer=printer(215, True, loop=True), params={})
    assert "UPDATE_DELAYED_GCODE ID=_FLAT_BELT_DESIST" in out
