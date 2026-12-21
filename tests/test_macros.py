"""Sprawdza makra z revo/revo.cfg tak, jak renderuje je Klipper (Jinja z ogranicznikami { }), bez maszyny."""
import ast
import configparser
import re
from pathlib import Path

import jinja2
import pytest

CFG = Path(__file__).resolve().parents[1] / "revo" / "revo.cfg"


def load():
    cp = configparser.RawConfigParser(inline_comment_prefixes=("#", ";"), strict=False)
    cp.read([CFG, CFG.with_name("revo-live.cfg")], encoding="utf-8")
    env = jinja2.Environment("{%", "%}", "{", "}")
    macros, variables = {}, {}
    for sec in cp.sections():
        if sec.startswith(("gcode_macro ", "delayed_gcode ")):
            name = sec.split(" ", 1)[1]
            macros[name] = env.from_string(cp.get(sec, "gcode", fallback=""))
            variables[name] = {k[9:]: ast.literal_eval(v) for k, v in cp.items(sec) if k.startswith("variable_")}
    return macros, variables


MACROS, VARS = load()


def printer(step=0, results=None, nozzle=0.4, state="standby"):
    p = {f"gcode_macro {k}": dict(v) for k, v in VARS.items()}
    p["gcode_macro _REVO_TEST"].update(step=step, results=results or {}, t0=100.0)
    p.update({
        "extruder": {"temperature": 22.0}, "heater_bed": {"temperature": 21.0},
        "toolhead": {"estimated_print_time": 148.0}, "print_stats": {"state": state},
        "save_variables": {"variables": {"revo_nozzle_diameter": nozzle, "revo_selftest_run": 2}},
        "configfile": {"settings": {"probe": {}}},
    })
    return p


def render(name, params=None, **pk):
    return MACROS[name].render(printer=printer(**pk), params=params or {}, rawparams="")


def lines(text):
    return [l.strip() for l in text.splitlines() if l.strip()]


def values(text, var):
    out = []
    for l in lines(text):
        m = re.match(rf'(?:SET_GCODE_VARIABLE|SAVE_VARIABLE) .*VARIABLE={var} VALUE=(.*)$', l)
        if m:
            raw = m.group(1)
            out.append(ast.literal_eval(raw[1:-1] if raw.startswith('"') else raw))
    return out


def test_all_variables_are_python_literals():
    assert VARS["_REVO_TEST"]["plan"] == []
    assert VARS["_REVO_CFG"]["test_steppers"][0] == "stepper_x"


def test_komunikat():
    out = render("REVO_KOMUNIKAT", {"TYP": "alarm", "TYTUL": "Komora 71°", "TRESC": "Powyżej limitu."})
    assert 'RESPOND TYPE=error MSG="Komora 71°: Powyżej limitu."' in out and 'prompt_' not in out


def test_nozzle_check():
    assert "PAUSE" in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.6"})
    assert "PAUSE" not in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.4"})
    assert "PAUSE" not in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.6"}, nozzle=0)  # dysza nieustawiona
    assert values(render("REVO_SET_NOZZLE", {"DIAMETER": "0.6", "TYPE": "Wolfram"}), "revo_nozzle") == ["0.6 wolfram"]


CFG_BELT = {"test_steppers": ["stepper_x", "stepper_y", "stepper_z", "stepper_z1", "stepper_z2", "stepper_z3", "extruder"],
            "belt_stepper": "belt_drives", "qgl_macro": "CQGL"}


def tp(step=0, faza="run", plan=None, cfg=None, **kw):
    p = printer(step=step, **kw)
    p["gcode_macro _REVO_TEST"].update(faza=faza, plan=plan or [], tbed0=50.0)
    p["gcode_macro _REVO_CFG"].update(cfg or {})
    p["query_endstops"] = {"last_query": {"x": 1, "y": 0}}
    p["webhooks"] = {"state": "ready"}
    p["configfile"]["settings"].update({"stepper_x": {"endstop_pin": "^PG6"}, "stepper_y": {"endstop_pin": "^PG9"}})
    p["toolhead"].update({"axis_minimum": {"x": 0, "y": 0, "z": 0}, "axis_maximum": {"x": 351, "y": 351, "z": 300}})
    return p


def full_plan(cfg=CFG_BELT):
    out = MACROS["REVO_SELFTEST"].render(printer=tp(faza="idle", cfg=cfg), params={})
    return values(out, "plan")[0], out


def test_selftest_blocked_during_print_or_running():
    assert "cannot start" in MACROS["REVO_SELFTEST"].render(printer=tp(state="printing"), params={})
    assert "already running" in MACROS["REVO_SELFTEST"].render(printer=tp(faza="ask"), params={})


def test_full_plan_structure():
    plan, out = full_plan()
    names = [s[0] for s in plan]
    for st in CFG_BELT["test_steppers"]:
        assert f"Motor {st}" in names
    for n in ["Belt drive", "Endstop X", "Endstop Y", "Homing X Y Z", "Axis move X", "Axis move Z",
              "Belt travel 100 mm", "Gantry leveling", "Belt heating 60°C", "Touchscreen"]:
        assert n in names
    assert all(len(s) == 8 and s[5] > 0 and s[7] for s in plan)
    imgs = {s[0]: s[4] for s in plan}
    assert imgs["Motor stepper_z1"] == "motor_z1" and imgs["Motor stepper_z"] == "motor_z" and imgs["Endstop Y"] == "endstop_y"
    crit = {s[0] for s in plan if s[6]}
    assert {"Thermistors", "Motor stepper_x", "Endstop X", "Homing X Y Z", "Nozzle heating 200°C"} <= crit
    assert "Part cooling fan" not in crit
    assert "M140 S60" in out and values(out, "faza") == ["run"]  # pas grzeje się w tle
    assert 900 < sum(s[5] for s in plan) < 3600


def test_each_step_kind():
    plan, _ = full_plan()
    out = {s[0]: MACROS["_REVO_TEST_STEP"].render(printer=tp(i, plan=plan, cfg=CFG_BELT), params={}) for i, s in enumerate(plan)}
    assert "WYNIK=ok" in out["Electronics link"]
    assert "STEPPER_BUZZ STEPPER=stepper_z1" in out["Motor stepper_z1"] and "_REVO_TEST_ASK" in out["Motor stepper_z1"]
    assert "MANUAL_STEPPER STEPPER=belt_drives" in out["Belt drive"] and "MOVE=0" in out["Belt drive"]
    assert "_REVO_TEST_ENDSTOP ES=x" in out["Endstop X"]
    assert "G28" in out["Homing X Y Z"] and "G1 Z20 F600" in out["Axis move Z"]
    assert "CQGL" in out["Gantry leveling"] and "PROBE_ACCURACY" in out["Probe repeatability"]
    assert "TARGET=60" in out["Belt heating 60°C"] and "_REVO_TEST_HEATWAIT" in out["Belt heating 60°C"]
    assert "TEMPERATURE_WAIT" not in out["Nozzle heating 200°C"]  # PRZERWIJ musi działać w trakcie grzania
    assert "revo_selftest_live" in out["Thermistors"]
    assert "G1 E25.0 F150" in out["Extrude 50 mm"]
    assert "_REVO_TEST_FINISH" in MACROS["_REVO_TEST_STEP"].render(printer=tp(len(plan), plan=plan), params={})
    o = lines(out["ORBITA load test"])
    assert o.count("PROBE") == 2 and "REVO_TEST_ORBITA HOME=0" in o and o[-1] == "_REVO_ORBITA_EVAL PROBE=1"
    assert o.index("_REVO_ORBITA_MARK") < o.index("REVO_TEST_ORBITA HOME=0") < len(o) - 2


def test_ask_sets_phase_and_question():
    out = MACROS["_REVO_TEST_ASK"].render(printer=tp(), params={"TYTUL": "Czy działa?"})
    assert values(out, "ask") == [{"t": "Czy działa?", "ok": "WORKS", "cmd": "REVO_TEST_ODP WYNIK=ok"}]
    assert values(out, "faza") == ["ask"]


def test_ok_answer_records_and_schedules_next():
    plan, _ = full_plan()
    p = tp(step=2, faza="ask", plan=plan, results={"Thermistors": "ok"})
    out = MACROS["REVO_TEST_ODP"].render(printer=p, params={"WYNIK": "ok"})
    assert "_REVO_TEST_SAVE WYNIK=ok" in out
    out = MACROS["_REVO_TEST_SAVE"].render(printer=p, params={"WYNIK": "ok"})
    assert values(out, "results") == [{"Thermistors": "ok", "Motor stepper_x": "ok"}]
    assert values(out, "step") == [3] and "UPDATE_DELAYED_GCODE ID=_REVO_TEST_NEXT" in out
    assert "_REVO_TEST_STEP" not in out  # bez rekurencji makr


def test_problem_flow_reason_repeat_continue():
    plan, _ = full_plan()
    fan = [s[0] for s in plan].index("Part cooling fan")
    assert values(MACROS["REVO_TEST_ODP"].render(printer=tp(fan, "ask", plan), params={"WYNIK": "problem"}), "faza") == ["reason"]
    out = MACROS["REVO_TEST_PRZYCZYNA"].render(printer=tp(fan, "reason", plan), params={"P": "nie rusza"})
    assert values(out, "last") == ["nie rusza"] and values(out, "faza") == ["repeat"]
    out = MACROS["REVO_TEST_POWTORZ"].render(printer=tp(fan, "repeat", plan), params={})
    assert values(out, "faza") == ["run"] and "_REVO_TEST_NEXT" in out
    p = tp(fan, "repeat", plan); p["gcode_macro _REVO_TEST"]["last"] = "hałas"
    assert '_REVO_TEST_SAVE WYNIK=problem OPIS="hałas" STOP=0' in MACROS["REVO_TEST_DALEJ"].render(printer=p, params={})
    p = tp(0, "repeat", plan); p["gcode_macro _REVO_TEST"]["last"] = "x"
    assert "STOP=1" in MACROS["REVO_TEST_DALEJ"].render(printer=p, params={})
    out = MACROS["_REVO_TEST_SAVE"].render(printer=tp(0, "repeat", plan), params={"WYNIK": "problem", "STOP": "1"})
    assert "_REVO_TEST_FINISH POWOD=" in out and "_REVO_TEST_NEXT" not in out


def test_auto_problem_asks_repeat():
    out = MACROS["_REVO_TEST_AUTO"].render(printer=tp(), params={"WYNIK": "problem", "OPIS": "brak sygnału"})
    assert values(out, "faza") == ["repeat"] and values(out, "last") == ["brak sygnału"]


def test_endstop_eval():
    assert "WYNIK=ok" in MACROS["_REVO_TEST_ENDSTOP_EVAL"].render(printer=tp(), params={"ES": "X"})
    assert "WYNIK=problem" in MACROS["_REVO_TEST_ENDSTOP_EVAL"].render(printer=tp(), params={"ES": "y"})


def test_heat_done_measures_time():
    assert "WYNIK=ok" in MACROS["_REVO_TEST_HEAT_DONE"].render(printer=tp(), params={"LIMIT": "180", "H": "extruder"})
    assert "WYNIK=problem" in MACROS["_REVO_TEST_HEAT_DONE"].render(printer=tp(), params={"LIMIT": "30", "H": "extruder"})
    assert 'OPIS="98 s' in MACROS["_REVO_TEST_HEAT_DONE"].render(printer=tp(), params={"LIMIT": "900", "H": "heater_bed"})


def test_finish_saves_result():
    plan, _ = full_plan()
    res = {s[0]: "ok" for s in plan}
    res["Lights"] = "problem · not lit"
    out = MACROS["_REVO_TEST_FINISH"].render(printer=tp(len(plan), plan=plan, results=res), params={})
    saved = values(out, "revo_selftest")[0]
    assert saved["ok"] == len(plan) - 1 and saved["total"] == len(plan) and saved["results"] == res and saved["stopped"] == ""
    assert values(out, "faza") == ["done"] and "M140 S0" in out
    out = MACROS["_REVO_TEST_FINISH"].render(printer=tp(3, plan=plan, results={}), params={"POWOD": "przerwany"})
    assert values(out, "faza") == ["stop"]


def test_sensorless_axes_home_instead_of_finger():
    p = tp(faza="idle", cfg=CFG_BELT)
    p["configfile"]["settings"]["stepper_x"]["endstop_pin"] = "tmc5160_stepper_x:virtual_endstop"
    plan = values(MACROS["REVO_SELFTEST"].render(printer=p, params={}), "plan")[0]
    names = [s[0] for s in plan]
    assert "Sensorless homing X" in names and "Endstop X" not in names and "Endstop Y" in names
    i = names.index("Sensorless homing X")
    out = MACROS["_REVO_TEST_STEP"].render(printer=tp(i, plan=plan, cfg=CFG_BELT), params={})
    assert "G28 X" in out and "_REVO_TEST_ASK" in out


def test_heat_check_polls_and_times_out():
    plan, _ = full_plan()
    i = [s[0] for s in plan].index("Nozzle heating 200°C")
    p = tp(i, plan=plan); p["extruder"]["temperature"] = 120.0
    out = MACROS["_REVO_TEST_HEATCHK"].render(printer=p, params={})
    assert "HEATWAIT DURATION=1" in out and values(out, "info") == ["Nozzle 120° / 200° · 48 s"]
    p["extruder"]["temperature"] = 198.0
    assert "_REVO_TEST_HEAT_DONE H=extruder" in MACROS["_REVO_TEST_HEATCHK"].render(printer=p, params={})
    p["extruder"]["temperature"] = 22.0; p["toolhead"]["estimated_print_time"] = 400.0
    out = MACROS["_REVO_TEST_HEATCHK"].render(printer=p, params={})
    assert "WYNIK=problem" in out and "TARGET=0" in out
    assert MACROS["_REVO_TEST_HEATCHK"].render(printer=tp(i, faza="idle", plan=plan), params={}).strip() == ""


def test_recover_after_klipper_shutdown():
    p = tp(faza="idle")
    p["save_variables"]["variables"]["revo_selftest_live"] = {"name": "Nozzle heating 200°C", "total": 27, "results": {"A": "ok", "B": "ok"}}
    out = MACROS["_REVO_TEST_RECOVER"].render(printer=p, params={})
    sm = values(out, "revo_selftest")[0]
    assert sm["ok"] == 2 and sm["done"] == 3 and "Nozzle heating" in sm["stopped"] and values(out, "faza") == ["stop"]
    assert MACROS["_REVO_TEST_RECOVER"].render(printer=tp(faza="idle"), params={}).strip() == ""


def test_series_break_ejects_belt():
    p = tp(cfg=CFG_BELT)
    out = MACROS["REVO_SERIA_PRZERWA"].render(printer=p, params={})
    assert "MANUAL_STEPPER STEPPER=belt_drives SET_POSITION=0 MOVE=250.0 SPEED=50" in out
    p["gcode_macro _REVO_CFG"]["belt_eject_mm"] = 400
    assert "MOVE=400.0" in MACROS["REVO_SERIA_PRZERWA"].render(printer=p, params={})


def test_rigid_bed_plan():
    cfg = {"test_steppers": ["stepper_x", "stepper_y", "stepper_z", "extruder"], "belt_stepper": "", "machine_type": "stol",
           "qgl_macro": "", "bed_heat_limit": 1500}
    plan, out = full_plan(cfg)
    names = [s[0] for s in plan]
    assert "Bed heating 60°C" in names and not any("belt" in n.lower() for n in names)
    assert "Limit: 25 min" in plan[names.index("Bed heating 60°C")][7]
    assert "The probe measures the bed" in plan[names.index("Probe repeatability")][7]


def _tl(state="printing", layer=None, dur=100.0, enable=True, me=None):
    p = printer()
    p["gcode_macro TIMELAPSE_TAKE_FRAME"] = {"enable": enable}
    p["print_stats"] = {"state": state, "print_duration": dur, "info": {"current_layer": layer, "total_layer": None}}
    p["gcode_macro _REVO_TL"].update(me or {})
    return MACROS["_REVO_TL_WATCH"].render(printer=p, params={})


def test_timelapse_frames():
    assert "TIMELAPSE_TAKE_FRAME" in _tl(layer=3, me={"layer": 2})          # nowa warstwa
    assert "TIMELAPSE_TAKE_FRAME" not in _tl(layer=3, me={"layer": 3})      # ta sama warstwa
    assert "TIMELAPSE_TAKE_FRAME" in _tl(dur=100, me={"t_last": 60})        # bez warstw – co 30 s
    assert "TIMELAPSE_TAKE_FRAME" not in _tl(dur=100, me={"t_last": 90})
    assert "TIMELAPSE_TAKE_FRAME" not in _tl(layer=3, enable=False)         # wyłączony
    out = _tl(state="complete", me={"layer": 7})
    assert "TIMELAPSE_TAKE_FRAME" not in out and values(out, "layer") == [-1]
    assert "UPDATE_DELAYED_GCODE ID=_REVO_TL_WATCH DURATION=3" in _tl(state="standby")
    p = printer(); p["print_stats"] = {"state": "printing", "print_duration": 5, "info": {}}
    assert "TIMELAPSE" not in MACROS["_REVO_TL_WATCH"].render(printer=p, params={})  # brak timelapse.cfg


def test_queue_break_rigid_bed_stops_queue():
    p = tp(cfg=CFG_BELT)
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = ""

    class Stop(Exception):
        pass

    def raise_error(msg):
        raise Stop(msg)
    with pytest.raises(Stop, match="clear bed"):
        MACROS["REVO_SERIA_PRZERWA"].render(printer=p, params={}, action_raise_error=raise_error)


def test_service_position():
    p = printer()
    p["toolhead"] = {"homed_axes": "xyz", "axis_minimum": {"x": 0, "y": -5, "z": 0}, "axis_maximum": {"x": 600, "y": 600, "z": 400}}
    p["gcode_move"] = {"gcode_position": {"z": 390}}
    out = lines(MACROS["REVO_POZYCJA_SERWISOWA"].render(printer=p, params={}))
    assert "G28" not in out and "G1 Z395 F900" in out and "G1 X300.0 Y55 F6000" in out
    p["gcode_macro _REVO_CFG"]["serwis_xy"] = [100, 20]
    p["toolhead"]["homed_axes"] = ""
    out = lines(MACROS["REVO_POZYCJA_SERWISOWA"].render(printer=p, params={}))
    assert out.index("G28") < out.index("G1 Z30 F900") and "G1 X100 Y20 F6000" in out


def test_remote_view_answer():
    out = MACROS["_REVO_PODGLAD"].render(printer=printer(), params={"ODP": "1"})
    assert values(out, "odp") == [1] and "prompt_end" in out


def render_belt(name, p, **params):
    c = p["gcode_macro _REVO_CFG"]
    if not c.get("machine_type") and not c.get("belt_stepper"):
        c["machine_type"] = "belt"   # belt macros run with the Belt module on
    return MACROS[name].render(printer=p, params=params)


class Stop(Exception):
    pass


def _raise(msg):
    raise Stop(msg)


@pytest.mark.parametrize("name", ["BELT_ADVANCE", "FLAT_BELT_START", "FLAT_BELT_INFO", "BELT_CALIBRATE", "FLAT_BELT_EJECT"])
def test_belt_macros_refuse_with_the_module_off(name):
    p = printer()
    p["gcode_macro _REVO_CFG"].update(machine_type="stol", belt_stepper="belt_drives")
    with pytest.raises(Stop, match="REVO-0103"):
        MACROS[name].render(printer=p, params={"DIST": "10", "MODE": "fixed"}, action_raise_error=_raise)


def test_belt_module_switch_saves_and_sets_the_type():
    p = printer()
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    p["configfile"]["settings"]["manual_stepper belt_drives"] = {}
    out = MACROS["REVO_BELT_MODULE"].render(printer=p, params={"ENABLE": "1"}, action_raise_error=_raise)
    assert "SAVE_VARIABLE VARIABLE=revo_belt_module VALUE=True" in out
    assert "VARIABLE=machine_type VALUE=\"'belt'\"" in out
    out = MACROS["REVO_BELT_MODULE"].render(printer=p, params={"ENABLE": "0"}, action_raise_error=_raise)
    assert "VALUE=False" in out and "'stol'" in out


def test_belt_module_needs_the_belt_drive_and_a_standing_machine():
    p = printer()
    with pytest.raises(Stop, match="belt drive"):
        MACROS["REVO_BELT_MODULE"].render(printer=p, params={"ENABLE": "1"}, action_raise_error=_raise)
    p = printer(state="printing")
    with pytest.raises(Stop, match="not printing"):
        MACROS["REVO_BELT_MODULE"].render(printer=p, params={"ENABLE": "0"}, action_raise_error=_raise)


def test_belt_module_state_is_restored_after_a_restart():
    p = printer()
    p["save_variables"]["variables"]["revo_belt_module"] = False
    assert "VALUE=\"'stol'\"" in MACROS["_REVO_BELT_MODULE_INIT"].render(printer=p)
    del p["save_variables"]["variables"]["revo_belt_module"]
    assert "SET_GCODE_VARIABLE" not in MACROS["_REVO_BELT_MODULE_INIT"].render(printer=p)


def test_belt_advance_moves_the_belt_and_counts_segments():
    p = printer()
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    out = render_belt("BELT_ADVANCE", p, DIST="275")
    assert "MANUAL_STEPPER STEPPER=belt_drives SET_POSITION=0 MOVE=275.0" in out
    assert "VARIABLE=segments VALUE=1" in out


def test_belt_advance_without_belt_drive_is_an_error():
    with pytest.raises(Exception):
        render_belt("BELT_ADVANCE", printer(), DIST="275")


def test_flat_belt_finish_needs_sdcard_loop():
    p = printer()
    p["configfile"]["config"] = {}
    assert "SDCARD_LOOP_DESIST" not in render_belt("FLAT_BELT_FINISH", p)
    # an empty [sdcard_loop] section is only in config, not in settings
    p["configfile"]["config"]["sdcard_loop"] = {}
    assert "SDCARD_LOOP_DESIST" in render_belt("FLAT_BELT_FINISH", p)


def test_flat_belt_start_clears_the_belt_unless_the_queue_just_did():
    p = printer()
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    assert "MOVE=350.0" in render_belt("FLAT_BELT_START", p)
    p["gcode_macro FLAT_BELT"]["cleared"] = True
    assert "MOVE=" not in render_belt("FLAT_BELT_START", p)


def test_flat_belt_info_sets_endless():
    out = render_belt("FLAT_BELT_INFO", printer(), ENDLESS="1", ADVANCE="270", SEGMENTS="0")
    assert "VARIABLE=endless VALUE=True" in out and "VARIABLE=advance VALUE=270.0" in out


def test_belt_calibrate_gives_the_formula():
    p = printer()
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    p["configfile"]["settings"]["manual_stepper belt_drives"] = {"rotation_distance": 40.0}
    assert "40.0 × M / 100.0" in render_belt("BELT_CALIBRATE", p)


def test_flat_belt_eject_waits_then_turns_the_belt_once():
    p = printer()
    p["gcode_macro _REVO_CFG"].update(belt_stepper="belt_drives", belt_length=1160)
    out = render_belt("FLAT_BELT_EJECT", p, WAIT="600", BED_TEMP="0")
    assert out.index("G4 P600000") < out.index("MOVE=1160.0")
    out = render_belt("FLAT_BELT_EJECT", p, WAIT="0", BED_TEMP="35")
    assert "TEMPERATURE_WAIT SENSOR=heater_bed MAXIMUM=35" in out and "MOVE=1160.0" in out
    assert "VARIABLE=cleared VALUE=True" in out


def test_flat_belt_eject_without_belt_length_leaves_the_belt():
    p = printer()
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    out = render_belt("FLAT_BELT_EJECT", p, WAIT="600", BED_TEMP="0")
    assert "MOVE=" not in out and "belt_length" in out


def belt_printer(**fb):
    p = printer()
    p["print_stats"]["print_duration"] = 1000.0
    p["gcode_macro FLAT_BELT"].update(fb)
    return p


def test_flat_belt_info_sets_mode_target_and_loop():
    out = render_belt("FLAT_BELT_INFO", belt_printer(), MODE="plates", TARGET="3", LOOP="1", FILE_UNITS="1",
                      ADVANCE="120", UNIT="plate")
    assert "VARIABLE=mode VALUE='\"plates\"'" in out
    assert "VARIABLE=target VALUE=3" in out and "VARIABLE=loop VALUE=True" in out
    assert "VARIABLE=file_units VALUE=1" in out and "VARIABLE=unit_mark VALUE=1000.0" in out
    assert "VARIABLE=min_target VALUE=1" in out
    out = render_belt("FLAT_BELT_INFO", belt_printer(), MODE="endless", TARGET="0", LOOP="1", START="340", ADVANCE="140")
    assert "VARIABLE=endless VALUE=True" in out and "VARIABLE=min_target VALUE=2" in out
    assert "VARIABLE=start_len VALUE=340.0" in out


def test_flat_belt_unit_done_counts_and_times():
    out = render_belt("FLAT_BELT_UNIT_DONE", belt_printer(done=2, target=59, loop=True, unit="piece",
                                                          unit_mark=400.0, unit_sum=380.0))
    assert "VARIABLE=done VALUE=3" in out and "VARIABLE=last_unit VALUE=600.0" in out
    assert "VARIABLE=unit_sum VALUE=980.0" in out and "VARIABLE=unit_mark VALUE=1000.0" in out
    assert "Piece 3 of 59 done" in out and "_FLAT_BELT_DESIST" not in out


def test_flat_belt_unit_done_ends_the_loop_at_the_target():
    out = render_belt("FLAT_BELT_UNIT_DONE", belt_printer(done=2, target=3, loop=True))
    assert "UPDATE_DELAYED_GCODE ID=_FLAT_BELT_DESIST" in out and "M400" in out
    # until stopped, or a file without a loop: never
    assert "_FLAT_BELT_DESIST" not in render_belt("FLAT_BELT_UNIT_DONE", belt_printer(done=2, target=0, loop=True))
    assert "_FLAT_BELT_DESIST" not in render_belt("FLAT_BELT_UNIT_DONE", belt_printer(done=2, target=3, loop=False))
    assert "SDCARD_LOOP_DESIST" in MACROS["_FLAT_BELT_DESIST"].render(printer=belt_printer(), params={})


def test_flat_belt_set_target_quantity():
    p = belt_printer(done=10, target=59, loop=True, unit="piece")
    assert "VARIABLE=target VALUE=70" in render_belt("FLAT_BELT_SET_TARGET", p, TARGET="70")
    # never below the piece being printed
    out = render_belt("FLAT_BELT_SET_TARGET", p, TARGET="5")
    assert "VARIABLE=target VALUE=11" in out and "VARIABLE=finishing VALUE=True" in out
    assert "VARIABLE=target VALUE=0" in render_belt("FLAT_BELT_SET_TARGET", p, TARGET="0")
    with pytest.raises(Exception):
        render_belt("FLAT_BELT_SET_TARGET", belt_printer(loop=False), TARGET="5")


def test_flat_belt_set_target_length():
    p = belt_printer(done=3, target=0, loop=True, unit="segment", mode="endless", advance=140.0, start_len=340.0,
                     min_target=2)
    # 10 m = 340 + 69 × 140 → 70 segments
    assert "VARIABLE=target VALUE=70" in render_belt("FLAT_BELT_SET_TARGET", p, LENGTH="10")
    assert "VARIABLE=target VALUE=0" in render_belt("FLAT_BELT_SET_TARGET", p, LENGTH="0")
    p["gcode_macro FLAT_BELT"]["done"] = 0
    assert "VARIABLE=target VALUE=2" in render_belt("FLAT_BELT_SET_TARGET", p, LENGTH="0.1")


def test_flat_belt_finish_sets_the_target_in_a_loop_file():
    out = render_belt("FLAT_BELT_FINISH", belt_printer(done=4, target=0, loop=True))
    assert "FLAT_BELT_SET_TARGET TARGET=5" in out and "SDCARD_LOOP_DESIST" not in out


def test_belt_advance_sums_the_belt_out():
    p = belt_printer(advanced=280.0)
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    assert "VARIABLE=advanced VALUE=420.0" in render_belt("BELT_ADVANCE", p, DIST="140")


def test_flat_belt_info_takes_the_quantity_chosen_before_the_start():
    p = belt_printer()
    p["gcode_macro FLAT_BELT_NEXT"].update(target=20, length=-1.0, at=100.0)
    out = render_belt("FLAT_BELT_INFO", p, MODE="sequential", TARGET="59", LOOP="1", UNIT="piece")
    assert "VARIABLE=target VALUE=20" in out and "MACRO=FLAT_BELT_NEXT VARIABLE=target VALUE=-1" in out
    # a file without a loop keeps its own count
    out = render_belt("FLAT_BELT_INFO", p, MODE="long", TARGET="3", LOOP="0", UNIT="segment")
    assert "MACRO=FLAT_BELT VARIABLE=target VALUE=3" in out
    # older than 10 min: forgotten
    p["gcode_macro FLAT_BELT_NEXT"].update(at=148.0 - 900)
    out = render_belt("FLAT_BELT_INFO", p, MODE="sequential", TARGET="59", LOOP="1", UNIT="piece")
    assert "MACRO=FLAT_BELT VARIABLE=target VALUE=59" in out


def test_flat_belt_info_takes_the_length_chosen_before_the_start():
    p = belt_printer()
    p["gcode_macro FLAT_BELT_NEXT"].update(target=-1, length=10.0, at=140.0)
    out = render_belt("FLAT_BELT_INFO", p, MODE="endless", TARGET="0", LOOP="1", ADVANCE="140", START="340", UNIT="segment")
    assert "MACRO=FLAT_BELT VARIABLE=target VALUE=70" in out   # 340 mm + 69 × 140 mm = 10 m
    p["gcode_macro FLAT_BELT_NEXT"].update(length=0.0)
    out = render_belt("FLAT_BELT_INFO", p, MODE="endless", TARGET="70", LOOP="1", ADVANCE="140", START="340", UNIT="segment")
    assert "MACRO=FLAT_BELT VARIABLE=target VALUE=0" in out


def test_flat_belt_next_stores_the_choice():
    out = render_belt("FLAT_BELT_NEXT", belt_printer(), TARGET="12")
    assert "VARIABLE=target VALUE=12" in out and "VARIABLE=at VALUE=148.0" in out


def test_series_break_skips_the_push_after_an_eject():
    p = printer()
    p["gcode_macro _REVO_CFG"]["belt_stepper"] = "belt_drives"
    p["gcode_macro FLAT_BELT"]["cleared"] = True
    out = MACROS["REVO_SERIA_PRZERWA"].render(printer=p, params={})
    assert "MANUAL_STEPPER" not in out and "already ejected" in out


def watch(ps, paused, smart=False):
    p = printer(state=ps)
    p.update({"pause_resume": {"is_paused": paused}, "filament_motion_sensor encoder_sensor": {"smart": smart}})
    return lines(MACROS["_REVO_PAUSE_WATCH"].render(printer=p, params={}, rawparams=""))


def test_pause_watch_makes_the_sensor_react_only_while_printing():
    assert "SET_FILAMENT_SENSOR SENSOR=encoder_sensor SMART=1" in watch("standby", False)
    assert not any(l.startswith("SET_FILAMENT_SENSOR") for l in watch("standby", False, smart=True))


def test_pause_watch_clears_only_a_pause_left_without_a_print():
    for ps in ["standby", "complete", "cancelled", "error"]:
        assert "CLEAR_PAUSE" in watch(ps, True, smart=True)
    for ps, paused in [("paused", True), ("printing", False), ("printing", True), ("standby", False)]:
        assert "CLEAR_PAUSE" not in watch(ps, paused, smart=True)
    assert watch("standby", False, smart=True)[-1] == "UPDATE_DELAYED_GCODE ID=_REVO_PAUSE_WATCH DURATION=5"


def test_belt_moves_power_the_belt_motor_first():
    p = printer()
    p["gcode_macro _REVO_CFG"].update(belt_stepper="belt_drives")
    p["gcode_macro FLAT_BELT"]["cleared"] = False
    out = lines(MACROS["REVO_SERIA_PRZERWA"].render(printer=p, params={}, rawparams="", action_raise_error=lambda m: ""))
    assert out.index("MANUAL_STEPPER STEPPER=belt_drives ENABLE=1") < next(i for i, l in enumerate(out) if "MOVE=" in l)
    t = tp(step=0, plan=[["Belt drive", "belt", 20, "", "belt", 20, 0, ""]], cfg=CFG_BELT)
    out = lines(MACROS["_REVO_TEST_STEP"].render(printer=t, params={}, rawparams=""))
    assert out[1] == "MANUAL_STEPPER STEPPER=belt_drives ENABLE=1" and "MOVE=20" in out[2]


def test_nozzle_change_position_on_an_unhomed_machine_rises_after_homing():
    def run(homed):
        p = printer()
        p["toolhead"].update(homed_axes=homed, axis_minimum={"x": 0, "y": 0, "z": 0}, axis_maximum={"x": 350, "y": 350, "z": 300})
        p["gcode_move"] = {"gcode_position": {"z": 280}}
        return lines(MACROS["REVO_POZYCJA_SERWISOWA"].render(printer=p, params={}, rawparams=""))
    cold = run("")
    assert cold.index("G28") < cold.index("G91") < cold.index("G1 Z30 F900")
    hot = run("xyz")
    assert "G28" not in hot and "G1 Z295 F900" in hot


def test_load_filament_takes_the_screen_speed_within_limits():
    def f(params):
        p = printer(); p["extruder"]["temperature"] = 220
        return [l for l in lines(MACROS["LOAD_FILAMENT"].render(printer=p, params=params, rawparams="")) if l.startswith("G1")]
    assert f({})[0].endswith("F125.0") and f({"SPEED": "240"})[0].endswith("F240.0")
    assert f({"SPEED": "3000"})[0].endswith("F300") and f({"SPEED": "0"})[0].endswith("F30")


def test_quantity_chosen_on_the_screen_survives_a_long_warm_up():
    # the screen sends FLAT_BELT_NEXT, PRINT_START claims it (FLAT_BELT_START), FLAT_BELT_INFO comes after heating
    p = belt_printer()
    p["gcode_macro FLAT_BELT_NEXT"].update(target=20, length=-1.0, at=140.0)
    assert "MACRO=FLAT_BELT_NEXT VARIABLE=armed VALUE=True" in render_belt("FLAT_BELT_START", p)
    p["gcode_macro FLAT_BELT_NEXT"].update(armed=True, at=148.0 - 1500)   # 25 min of heating and measuring
    out = render_belt("FLAT_BELT_INFO", p, MODE="sequential", TARGET="59", LOOP="1", UNIT="piece")
    assert "MACRO=FLAT_BELT VARIABLE=target VALUE=20" in out and "MACRO=FLAT_BELT_NEXT VARIABLE=armed VALUE=False" in out
    # a choice left from a print that never started is not claimed by a later one
    p["gcode_macro FLAT_BELT_NEXT"].update(armed=True, at=148.0 - 1500)
    assert "MACRO=FLAT_BELT_NEXT VARIABLE=armed VALUE=False" in render_belt("FLAT_BELT_START", p)


# ---------- test serwisowy ORBITA ----------
def _orbita_printer(size, zmax, vz, vmax, belt):
    p = printer()
    p["gcode_macro _REVO_CFG"].update(machine_type="belt" if belt else "stol", belt_stepper="belt_drives" if belt else "")
    p["toolhead"] = {"axis_minimum": {"x": 0, "y": 0, "z": 0}, "axis_maximum": {"x": size, "y": size, "z": zmax},
                     "max_velocity": vmax, "position": {"z": zmax * 0.23}}
    p["configfile"] = {"settings": {"printer": {"max_z_velocity": vz}, "gcode_arcs": {"resolution": 1.0}}}
    return p


def _orbita_moves(p, rundy=3):
    """Rozwija makra ORBITA w ruchy i sprawdza łuki: start/koniec na tym samym promieniu, w osiach, Z w granicach."""
    import math
    ax = p["toolhead"]["axis_maximum"]
    z_lo = ax["z"] * 0.08
    x, y, z, f = ax["x"] / 2, ax["y"] / 2, z_lo, 6000
    vz_max, belt = 0.0, []
    zs = [round(ax["z"] * (0.13 + 0.033 * r), 1) for r in range(1, rundy + 1)]
    text = "".join(MACROS["_REVO_ORBITA_RUNDA"].render(printer=p, params={"R": r, "F": [6000, 12000, 18000][r - 1], "Z": zz})
                   for r, zz in zip(range(1, rundy + 1), zs))
    text += MACROS["_REVO_ORBITA_FINAL"].render(printer=p, params={})
    for l in lines(text):
        if l.startswith("MANUAL_STEPPER"):
            belt.append(l)
            continue
        if not l.startswith(("G1 ", "G2 ", "G3 ")):
            continue
        w = {t[0]: float(t[1:]) for t in l.split()[1:] if t[0] in "XYZIJF" and len(t) > 1}
        f = w.get("F", f)
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if l[1] != "1":
            cx, cy = x + w["I"], y + w.get("J", 0)
            r0, r1 = math.hypot(x - cx, y - cy), math.hypot(nx - cx, ny - cy)
            assert abs(r0 - r1) < 0.01, l
            assert cx - r0 >= 0 and cx + r0 <= ax["x"] and cy - r0 >= 0 and cy + r0 <= ax["y"], l
            length = math.pi * r0 if math.hypot(nx - x, ny - y) > 1 else 2 * math.pi * r0
            vz_max = max(vz_max, abs(nz - z) / (length / (f / 60)))
        assert 0 < nz < ax["z"], l
        x, y, z = nx, ny, nz
    return vz_max, belt, text


@pytest.mark.parametrize("size,zmax,vz,vmax,belt", [(351, 300, 15, 500, True), (600, 600, 5, 300, False), (351, 300, 15, 150, False)])
def test_orbita_fits_the_machine_and_keeps_z_under_its_limit(size, zmax, vz, vmax, belt):
    vz_max, belt_moves, text = _orbita_moves(_orbita_printer(size, zmax, vz, vmax, belt))
    assert vz_max <= vz * 0.95
    assert bool(belt_moves) == belt
    assert max(int(m) for m in re.findall(r" F(\d+)", text)) <= vmax * 60


def test_orbita_refuses_while_printing_and_without_arcs():
    p = _orbita_printer(351, 300, 15, 500, True)
    p["print_stats"] = {"state": "printing"}
    with pytest.raises(Exception):
        MACROS["REVO_TEST_ORBITA"].render(printer=p, params={})
    p = _orbita_printer(351, 300, 15, 500, True)
    del p["configfile"]["settings"]["gcode_arcs"]
    with pytest.raises(Exception):
        MACROS["REVO_TEST_ORBITA"].render(printer=p, params={})


def test_selftest_ends_with_orbita_and_motor_temperature():
    plan, _ = full_plan()
    assert [p[0] for p in plan[-2:]] == ["ORBITA load test", "Motor temperature"]
    assert plan[-2][1] == "orbita" and plan[-1][1] == "ask" and "belt manoeuvres" in plan[-2][7]


def test_orbita_collects_tmc_warnings_and_evaluates():
    p = printer()
    p["configfile"]["settings"].update({"tmc5160 stepper_z": {}, "tmc5160 stepper_x": {}, "autotune_tmc stepper_x": {}})
    p["tmc5160 stepper_z"] = {"drv_status": {"otpw": 1, "cs_actual": 9}}
    p["tmc5160 stepper_x"] = {"drv_status": None}
    p["gcode_macro _REVO_ORBITA"] = {"tmc": {"stepper_z:otpw": 2}, "z0": 1.0}
    assert values(MACROS["_REVO_ORBITA_TMC"].render(printer=p, params={}), "tmc") == [{"stepper_z:otpw": 3}]
    p["probe"] = {"last_z_result": 1.03}
    p["gcode_macro _REVO_ORBITA"]["tmc"] = {}
    out = MACROS["_REVO_ORBITA_EVAL"].render(printer=p, params={"PROBE": "1"})
    assert "WYNIK=ok" in out and "Z drift 0.03 mm" in out and "no warnings" in out
    p["probe"] = {"last_z_result": 1.2}
    assert "WYNIK=problem" in MACROS["_REVO_ORBITA_EVAL"].render(printer=p, params={"PROBE": "1"})
    p["probe"] = {"last_z_result": 1.0}
    p["gcode_macro _REVO_ORBITA"]["tmc"] = {"stepper_z:otpw": 1}
    out = MACROS["_REVO_ORBITA_EVAL"].render(printer=p, params={"PROBE": "1"})
    assert "WYNIK=problem" in out and "stepper_z:otpw" in out


# ---------- suszarka przelotowa ----------
def _dryer_printer(installed=True, target=0.0, state="standby", idle=0):
    p = printer(state=state)
    p["gcode_macro _REVO_CFG"]["dryer"] = "filament_dryer" if installed else ""
    p["gcode_macro _REVO_DRYER"].update(idle=idle)
    if installed:
        p["configfile"]["settings"]["heater_generic filament_dryer"] = {"max_temp": 95.0}
        p["heater_generic filament_dryer"] = {"target": target, "temperature": 30.0}
    return p


def test_dryer_heats_for_the_material_and_its_family():
    out = MACROS["REVO_DRYER"].render(printer=_dryer_printer(), params={"MATERIAL": "PETG"})
    assert "SET_HEATER_TEMPERATURE HEATER=filament_dryer TARGET=60" in out
    out = MACROS["REVO_DRYER"].render(printer=_dryer_printer(), params={"MATERIAL": "pa-cf"})
    assert "TARGET=80" in out
    out = MACROS["REVO_DRYER"].render(printer=_dryer_printer(), params={"MATERIAL": "PEEK"})
    assert "TARGET=0" in out and "no drying set for PEEK" in out
    out = MACROS["REVO_DRYER"].render(printer=_dryer_printer(), params={"TEMP": "120"})
    assert "TARGET=90.0" in out  # nigdy powyżej max_temp - 5


def test_dryer_does_nothing_without_one():
    assert "not installed" in MACROS["REVO_DRYER"].render(printer=_dryer_printer(False), params={"MATERIAL": "PLA"})
    assert "REVO_DRYER" not in MACROS["_REVO_DRYER_START"].render(printer=_dryer_printer(False), params={"MATERIAL": "PLA"})
    assert 'REVO_DRYER MATERIAL="PLA"' in MACROS["_REVO_DRYER_START"].render(printer=_dryer_printer(), params={"MATERIAL": "PLA"})


def test_dryer_turns_off_after_ten_idle_minutes():
    out = MACROS["_REVO_DRYER_WATCH"].render(printer=_dryer_printer(target=60, idle=3), params={})
    assert "VARIABLE=idle VALUE=4" in out and "TARGET=0" not in out
    out = MACROS["_REVO_DRYER_WATCH"].render(printer=_dryer_printer(target=60, idle=9), params={})
    assert "TARGET=0" in out
    out = MACROS["_REVO_DRYER_WATCH"].render(printer=_dryer_printer(target=60, idle=9, state="printing"), params={})
    assert "TARGET=0" not in out and "VALUE=0" in out


# ---------- powietrze w komorze ----------
def _air_printer(mode="", limit=0, after=0, chamber=40.0, state="printing"):
    p = printer(state=state)
    p["gcode_macro _REVO_CFG"].update(air_filter="air_filter", air_exhaust="air_exhaust", air_intake="air_intake")
    p["gcode_macro _REVO_AIR"].update(mode=mode, limit=limit, after=after)
    p["temperature_sensor chamber"] = {"temperature": chamber}
    return p


def test_air_modes_by_material():
    out = MACROS["REVO_AIR"].render(printer=_air_printer(), params={"MATERIAL": "PLA"})
    assert values(out, "mode") == ["cool"] and values(out, "limit") == [35] and "keep below 35" in out
    out = MACROS["REVO_AIR"].render(printer=_air_printer(), params={"MATERIAL": "ASA"})
    assert values(out, "mode") == ["warm"] and "FAN=air_filter SPEED=1.0" in out and "FAN=air_exhaust SPEED=0" in out
    out = MACROS["REVO_AIR"].render(printer=_air_printer(), params={"MATERIAL": "PA-CF"})
    assert values(out, "mode") == ["warm"]
    out = MACROS["REVO_AIR"].render(printer=_air_printer(), params={"MATERIAL": "PEEK"})
    assert values(out, "mode") == ["mixed"] and "FAN=air_filter SPEED=0.5" in out


def test_air_watch_cools_proportionally_and_purges_after_print():
    out = MACROS["_REVO_AIR_WATCH"].render(printer=_air_printer("cool", 35, chamber=37.5), params={})
    assert "FAN=air_exhaust SPEED=0.5" in out and "FAN=air_intake SPEED=0.5" in out
    out = MACROS["_REVO_AIR_WATCH"].render(printer=_air_printer("cool", 35, chamber=30), params={})
    assert "FAN=air_exhaust SPEED=0" in out
    out = MACROS["_REVO_AIR_WATCH"].render(printer=_air_printer("warm", state="standby"), params={})
    assert "FAN=air_filter SPEED=1" in out and "VARIABLE=after VALUE=1" in out
    out = MACROS["_REVO_AIR_WATCH"].render(printer=_air_printer("warm", after=59, state="standby"), params={})
    assert "REVO_AIR OFF=1" in out


CFG_SETTINGS_FULL = {"resonance_tester": {}, "bed_mesh": {}, "extruder": {"control": "mpc"}}


def plan_with(settings, cfg=CFG_BELT):
    p = tp(faza="idle", cfg=cfg)
    p["configfile"]["settings"].update(settings)
    out = MACROS["REVO_SELFTEST"].render(printer=p, params={})
    return values(out, "plan")[0]


def step_out(plan, name, cfg=CFG_BELT, settings=None, **extra):
    i = [s[0] for s in plan].index(name)
    p = tp(i, plan=plan, cfg=cfg)
    p["configfile"]["settings"].update(settings or CFG_SETTINGS_FULL)
    p.update(extra)
    return MACROS["_REVO_TEST_STEP"].render(printer=p, params={})


def test_selftest_calibration_steps_order():
    names = [s[0] for s in plan_with(CFG_SETTINGS_FULL)]
    for n in ["Resonance map", "Nozzle MPC calibration", "Belt mesh", "Save calibration"]:
        assert n in names
    # rezonans na zimno przed grzaniem, MPC przed testem grzania dyszy, siatka po nagrzaniu pasa
    assert names.index("Probe repeatability") < names.index("Resonance map") < names.index("Nozzle MPC calibration") < names.index("Nozzle heating 200°C")
    assert names.index("Belt heating 60°C") < names.index("Belt mesh")
    assert names[-1] == "Save calibration"


def test_selftest_steps_skipped_without_hardware():
    names = [s[0] for s in plan_with({"extruder": {"control": "pid"}})]
    assert not {"Resonance map", "Nozzle MPC calibration", "Belt mesh", "Save calibration"} & set(names)
    names = [s[0] for s in plan_with(CFG_SETTINGS_FULL, cfg=dict(CFG_BELT, resonance_points=0))]
    assert "Resonance map" not in names


def test_resonance_map_points():
    plan = plan_with(CFG_SETTINGS_FULL, cfg=dict(CFG_BELT, resonance_points=5))
    o = lines(step_out(plan, "Resonance map", cfg=dict(CFG_BELT, resonance_points=5)))
    tests = [l for l in o if l.startswith("TEST_RESONANCES")]
    assert len(tests) == 10 and "AXIS=X POINT=175.5,175.5,20.0" in tests[0] and "NAME=revomap0" in tests[0]
    assert "POINT=52.6,52.6,20.0" in tests[2] and all("HZ_PER_SEC=2" in t for t in tests)
    assert values("\n".join(o), "revo_resonance_map")[0]["points"][4] == [298.3, 298.3, 20.0]
    assert o[-1].startswith("_REVO_TEST_AUTO WYNIK=ok")
    plan9 = plan_with(CFG_SETTINGS_FULL, cfg=dict(CFG_BELT, resonance_points=9))
    assert sum(l.startswith("TEST_RESONANCES") for l in lines(step_out(plan9, "Resonance map", cfg=dict(CFG_BELT, resonance_points=9)))) == 18
    plan25 = plan_with(CFG_SETTINGS_FULL)   # domyślnie 5×5
    o25 = [l for l in lines(step_out(plan25, "Resonance map")) if l.startswith("TEST_RESONANCES")]
    assert len(o25) == 50 and "POINT=28.1,28.1,20.0" in o25[0] and "POINT=322.9,322.9,20.0" in o25[-1]


def test_mpc_and_mesh_steps():
    plan = plan_with(CFG_SETTINGS_FULL)
    assert lines(step_out(plan, "Nozzle MPC calibration"))[1:] == ["MPC_CALIBRATE HEATER=extruder TARGET=200", "_REVO_TEST_MPC_EVAL"]
    assert lines(step_out(plan, "Belt mesh"))[1:] == ["BED_MESH_CALIBRATE PROFILE=revo_selftest", "_REVO_TEST_MESH_EVAL"]


def test_mpc_eval():
    p = tp()
    p["configfile"]["save_config_pending_items"] = {"extruder": {"block_heat_capacity": "14.2", "sensor_responsiveness": "0.11", "ambient_transfer": "0.08"}}
    assert "WYNIK=ok" in MACROS["_REVO_TEST_MPC_EVAL"].render(printer=p, params={})
    assert "WYNIK=problem" in MACROS["_REVO_TEST_MPC_EVAL"].render(printer=tp(), params={})


def test_mesh_eval():
    p = tp()
    p["bed_mesh"] = {"profiles": {"revo_selftest": {"points": [[0.1, -0.2], [0.3, 0.0]], "mesh_params": {"min_x": 10, "max_x": 340, "min_y": 10, "max_y": 340}}}}
    out = MACROS["_REVO_TEST_MESH_EVAL"].render(printer=p, params={})
    m = values(out, "revo_selftest_mesh")[0]
    assert m["range"] == 0.5 and m["points"][0] == [0.1, -0.2] and m["x"] == [10, 340]
    assert "BED_MESH_PROFILE REMOVE=revo_selftest" in out and "WYNIK=ok" in out
    p["gcode_macro _REVO_CFG"]["mesh_max_range"] = 0.3
    assert "WYNIK=problem" in MACROS["_REVO_TEST_MESH_EVAL"].render(printer=p, params={})
    p["bed_mesh"] = {"profiles": {}}
    assert "no mesh" in MACROS["_REVO_TEST_MESH_EVAL"].render(printer=p, params={})


def test_save_calibration_step_and_finish():
    plan = plan_with(CFG_SETTINGS_FULL)
    i = [s[0] for s in plan].index("Save calibration")
    p = tp(i, plan=plan, cfg=CFG_BELT)
    p["configfile"]["save_config_pending_items"] = {"extruder": {"block_heat_capacity": "14"}}
    out = MACROS["_REVO_TEST_STEP"].render(printer=p, params={})
    assert "REVO_TEST_ZAPISZ" in out and "_REVO_TEST_ASK" in out
    assert "nothing to save" in step_out(plan, "Save calibration")
    p = tp(i, faza="ask", plan=plan)
    out = MACROS["REVO_TEST_ZAPISZ"].render(printer=p, params={})
    assert values(out, "savecfg") == [1] and "_REVO_TEST_SAVE WYNIK=ok" in out
    p = tp(len(plan), plan=plan)
    p["gcode_macro _REVO_TEST"]["savecfg"] = 1
    assert "UPDATE_DELAYED_GCODE ID=_REVO_TEST_SAVECFG" in MACROS["_REVO_TEST_FINISH"].render(printer=p, params={})
    p["gcode_macro _REVO_TEST"]["savecfg"] = 0
    assert "_REVO_TEST_SAVECFG" not in MACROS["_REVO_TEST_FINISH"].render(printer=p, params={})


def test_shaper_map_restored_after_start():
    p = tp()
    p["configfile"]["settings"]["input_shaper"] = {}
    p["gcode"] = {"commands": {"SET_INPUT_SHAPER_MAP": {}}}
    p["save_variables"]["variables"]["revo_shaper_map"] = {"x": {"typ": "mzv", "size": [3, 3], "min": [52.6, 52.6], "max": [298.3, 298.3], "freqs": [40, 41, 42, 43, 44, 45, 46, 47, 48]}}
    out = lines(MACROS["_REVO_SHAPER_MAP"].render(printer=p, params={}))
    assert out == ["SET_INPUT_SHAPER_MAP AXIS=X SIZE=3,3 MIN=52.6,52.6 MAX=298.3,298.3 FREQS=40,41,42,43,44,45,46,47,48"]
    p["gcode"] = {"commands": {}}   # starsze Kalico bez mapy
    assert lines(MACROS["_REVO_SHAPER_MAP"].render(printer=p, params={})) == []


def live(**kw):
    p = printer()
    p["gcode_macro _REVO_LIVE"].update(kw)
    p["toolhead"]["max_accel"] = 20000
    p["configfile"]["settings"].update(extruder={"max_temp": 300}, heater_bed={"max_temp": 120})
    p["print_stats"]["filename"] = "a.gcode"
    return p


def test_live_category_setting_kept_and_applied():
    out = MACROS["REVO_LIVE"].render(printer=live(), params={"CAT": "infill", "KEY": "accel", "VALUE": "8000"}, rawparams="")
    assert values(out, "cat") == [{"infill": {"accel": 8000.0}}]
    p = live(cat={"infill": {"accel": 8000.0, "fan": 50.0}}, type="infill")
    out = MACROS["SET_VELOCITY_LIMIT"].render(printer=p, params={"ACCEL": "3000"}, rawparams="")
    assert "_REVO_SET_VELOCITY_LIMIT ACCEL=8000.0" in out
    out = MACROS["M106"].render(printer=p, params={"S": "255"}, rawparams="S255")
    assert "M106.1 S127" in lines(out)
    out = MACROS["M106"].render(printer=live(type="infill"), params={"S": "255"}, rawparams="S255")
    assert "M106.1 S255" in lines(out)


def test_live_limits_and_reset():
    with pytest.raises(Exception):
        MACROS["REVO_LIVE"].render(printer=live(), params={"KEY": "nozzle", "VALUE": "400"}, rawparams="")
    out = MACROS["REVO_LIVE"].render(printer=live(cat={"top": {"fan": 80.0}}), params={"CAT": "top", "RESET": "1"}, rawparams="")
    assert values(out, "cat") == [{}]
    out = MACROS["M104"].render(printer=live(glob={"nozzle": 225.0}), params={"S": "210"}, rawparams="S210")
    assert "M104.1 S225.0" in out


def test_live_pause_at_layer_and_new_print_resets():
    out = MACROS["_REVO_LAYER"].render(printer=live(pause_layer=80, file="a.gcode"), params={"N": "80"}, rawparams="")
    assert "PAUSE" in lines(out)
    out = MACROS["_REVO_LAYER"].render(printer=live(file="old.gcode"), params={"N": "1"}, rawparams="")
    assert "_REVO_LIVE_RESET" in out


def _mesh_printer():
    p = printer(state="printing")
    p["configfile"]["settings"].update(cartographer={"x_offset": 0.0, "y_offset": 20.0},
                                       bed_mesh={"mesh_min": [10.0, 10.0], "mesh_max": [340.0, 340.0]})
    return p


def test_belt_mesh_scans_only_the_next_print_area_behind_the_part():
    out = render_belt("_BELT_MESH", _mesh_printer(), AREA="50,30,150,130")
    # nozzle from 15 mm behind the moved part (y 30 + margin), probe 20 mm further back (its offset)
    assert "BED_MESH_CALIBRATE MESH_MIN=50.0,65.0 MESH_MAX=150.0,150.0" in out
    assert "ADAPTIVE" not in out


def test_belt_mesh_without_area_stays_adaptive_and_tiny_area_keeps_the_last_mesh():
    assert "BED_MESH_CALIBRATE ADAPTIVE=1" in render_belt("_BELT_MESH", _mesh_printer(), AREA="")
    out = render_belt("_BELT_MESH", _mesh_printer(), AREA="50,30,55,40")
    assert "BED_MESH_CALIBRATE" not in out and "keeping the last mesh" in out


def test_belt_height_may_drift_slowly_but_not_jump_between_advances():
    def apply(ref, last, m):
        p = _mesh_printer()
        p["gcode_macro _BELT_ZCHECK"].update(ref=ref, last=last, z0=m, z1=m, mesh="50,30,150,130")
        return render_belt("_BELT_ZCHECK_APPLY", p, MODE="CHECK")
    slow = apply(0.0, 0.9, 1.0)        # 1 mm from the start after many advances, 0.1 mm since the last one
    assert "PAUSE" not in slow and "_BELT_MESH AREA=50,30,150,130" in slow and values(slow, "last") == [1.0]
    assert "PAUSE" in apply(0.0, 0.0, 0.5)   # 0.5 mm jump after one advance


def test_belt_check_without_start_reference_still_scans_the_mesh():
    p = printer()
    p["toolhead"] = {"homed_axes": "xyz", "axis_minimum": {"x": 0, "y": 0, "z": 0}, "axis_maximum": {"x": 351, "y": 351, "z": 300}}
    p["print_stats"] = {"state": "printing"}
    p["gcode_macro _BELT_ZCHECK"] = {"has_ref": False}
    p["probe"] = {"last_z_result": 0}
    p["gcode_macro _REVO_CFG"] = {**p.get("gcode_macro _REVO_CFG", {}), "belt_zcheck": True}
    out = render_belt("_BELT_ZCHECK", p, MODE="CHECK", MESH="50,30,150,130")
    assert "_BELT_ZCHECK_REF" in out and "_BELT_ZCHECK MODE=REF" not in out and "_BELT_MESH AREA=50,30,150,130" in out


def test_no_macro_calls_itself():
    """Klipper refuses a gcode_macro that calls itself ("Macro ... called recursively")."""
    import re
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "revo" / "revo.cfg").read_text()
    for m in re.finditer(r"^\[gcode_macro (\S+)\]\n(.*?)(?=^\[|\Z)", text, re.S | re.M):
        name, body = m.group(1), m.group(2)
        code = "\n".join(l.split(";")[0] for l in body.splitlines() if not l.strip().startswith(("#", ";")))
        assert not re.search(rf"^\s*{re.escape(name)}(\s|$)", code, re.M), name


def test_belt_check_is_off_by_default():
    p = printer()
    p["toolhead"] = {"homed_axes": "xyz", "axis_minimum": {"x": 0, "y": 0, "z": 0}, "axis_maximum": {"x": 351, "y": 351, "z": 300}}
    p["print_stats"] = {"state": "printing"}
    p["gcode_macro _BELT_ZCHECK"] = {"has_ref": False}
    p["probe"] = {"last_z_result": 0}
    out = render_belt("_BELT_ZCHECK", p, MODE="CHECK", MESH="50,30,150,130")
    assert "_BELT_ZCHECK_REF" not in out and "_BELT_MESH" not in out
