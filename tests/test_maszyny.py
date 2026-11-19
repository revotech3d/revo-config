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


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_pause_on_an_unhomed_machine_pauses_without_moving(cfg):
    # the nozzle check (REVO_CHECK_NOZZLE) pauses the file before PRINT_START homes the machine
    p = state("printing", False)
    p["toolhead"]["homed_axes"] = ""
    out = gcode(macros(cfg)["PAUSE"].render(printer=p, params={}, action_respond_info=lambda m: ""))
    assert "BASE_PAUSE" in out and "SAVE_GCODE_STATE NAME=PAUSEPARK" in out
    assert not any(l.startswith(("G1", "G91")) for l in out)
    assert "SET_GCODE_VARIABLE MACRO=RESUME VARIABLE=zhop VALUE=0" in out
    homed = gcode(macros(cfg)["PAUSE"].render(printer=state("printing", False), params={}, action_respond_info=lambda m: ""))
    assert "G1 Z10 F900" in homed and any(l.startswith("G1 X") for l in homed)


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_print_start_heats_the_bed_before_leveling_and_mesh(cfg):
    out = gcode(macros(cfg)["PRINT_START"].render(printer=state("printing", False), params={"BED": "90", "EXTRUDER": "240"}))
    i = lambda cmd: next(n for n, l in enumerate(out) if l == cmd or l.startswith(cmd + " "))
    assert i("M190 S90") < i("CQGL") < i("BED_MESH_CALIBRATE") < i("M109 S240")
    assert i("M104 S150") < i("M190 S90")
    # Belt (since 1.4.95): the nozzle heats to print temperature during the contactless mesh scan
    if cfg == "belt.cfg":
        assert i("CQGL") < i("M104 S240") < i("BED_MESH_CALIBRATE")
    else:
        assert "M104 S240" not in out


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_park_is_absolute(cfg):
    out = gcode(macros(cfg)["PARK"].render(printer=state("standby", False), params={}))
    assert out[0] == "G90"


def test_belt_buttons_power_the_belt_motor():
    for name in ["CLEAR_BELT", "CLEAR_BELT_200"]:
        out = gcode(macros("belt.cfg")[name].render(printer={}, params={}))
        assert out[0] == "MANUAL_STEPPER STEPPER=belt_drives ENABLE=1"


@pytest.mark.parametrize("cfg", ["belt.cfg", "stol-600x600x600.cfg"])
def test_test_speed_restores_the_limits_this_klipper_knows(cfg):
    p = state("standby", False)
    p["configfile"]["settings"]["printer"] = {"max_velocity": 500, "max_accel": 5000, "minimum_cruise_ratio": 0.5}
    p["toolhead"]["axis_minimum"] = {"x": 0, "y": 0, "z": 0}
    out = gcode(macros(cfg)["TEST_SPEED"].render(printer=p, params={"SMALLPATTERNSIZE": "40"}, action_respond_info=lambda m: ""))
    assert out[1] == "G90" and "ACCEL_TO_DECEL" not in " ".join(out)
    assert out[-1] != "" and any("MINIMUM_CRUISE_RATIO=0.5" in l for l in out)
    assert "G0 X155.0 Y155.0 F30000" in out   # 40 mm box around the 175 mm centre
