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


def state(ps, paused):
    p = printer(215, True)
    p.update({"print_stats": {"state": ps}, "pause_resume": {"is_paused": paused},
              "gcode_macro _REVO_CFG": {"belt_park_rear": True}, "gcode_move": {"position": {"z": 10}}})
    p["toolhead"]["axis_minimum"] = {"x": 0, "y": 0, "z": 0}
    return p


def gcode(out):
    return [l.split(";")[0].strip() for l in out.splitlines() if l.split(";")[0].strip()]


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
@pytest.mark.parametrize("ps", ["standby", "complete", "cancelled", "error"])
def test_pause_outside_a_print_leaves_no_pause_and_does_not_move(cfg, ps):
    out = gcode(macros(cfg)["PAUSE"].render(printer=state(ps, False), params={}, action_respond_info=lambda m: ""))
    assert out[0] == "CLEAR_PAUSE" and "BASE_PAUSE" not in out and not any(l.startswith("G1") for l in out)


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_pause_during_a_print_parks_and_a_second_pause_changes_nothing(cfg):
    m = macros(cfg)["PAUSE"]
    out = gcode(m.render(printer=state("printing", False), params={}, action_respond_info=lambda m: ""))
    assert "BASE_PAUSE" in out and "CLEAR_PAUSE" not in out
    assert gcode(m.render(printer=state("paused", True), params={}, action_respond_info=lambda m: "")) == []


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
@pytest.mark.parametrize("ps", ["printing", "standby", "complete"])
def test_resume_of_a_pause_left_without_a_print_never_moves(cfg, ps):
    out = gcode(macros(cfg)["RESUME"].render(printer=state(ps, True), params={}, action_respond_info=lambda m: "", zhop=10, etemp=215))
    assert out[0] == "CLEAR_PAUSE" and "BASE_RESUME" not in out
    assert not any(l.startswith(("G1", "RESTORE_GCODE_STATE", "M109")) for l in out)


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_resume_of_a_paused_print_primes_the_full_amount(cfg):
    p = state("paused", True)
    p["configfile"]["settings"]["idle_timeout"] = {"timeout": 600}
    p["toolhead"]["extruder"] = "extruder"
    out = gcode(macros(cfg)["RESUME"].render(printer=p, params={}, action_respond_info=lambda m: "", zhop=10, etemp=215))
    assert "BASE_RESUME" in out and "G1 Z-10 E2.5 F900" in out


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_print_start_clears_a_left_pause_and_the_sensor_only_reacts_while_printing(cfg):
    assert "CLEAR_PAUSE" in gcode(macros(cfg)["PRINT_START"].render(printer=state("printing", False), params={}, action_respond_info=lambda m: ""))
    cp = configparser.RawConfigParser(inline_comment_prefixes=("#", ";"), strict=False)
    cp.read(ROOT / cfg, encoding="utf-8")
    assert cp.get("filament_motion_sensor encoder_sensor", "smart") == "True"
