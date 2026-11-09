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
    cp.read(CFG, encoding="utf-8")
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
    assert 'action:prompt_begin Komora 71°' in out and "OK|_REVO_ZAMKNIJ|error" in out and "prompt_show" in out


def test_nozzle_check():
    assert "PAUSE" in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.6"})
    assert "PAUSE" not in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.4"})
    assert "PAUSE" not in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.6"}, nozzle=0)  # dysza nieustawiona
    assert values(render("REVO_SET_NOZZLE", {"DIAMETER": "0.6", "TYPE": "Wolfram"}), "revo_nozzle") == ["0.6 wolfram"]


def plan_for(mode, cfg=None):
    p = printer()
    p["gcode_macro _REVO_CFG"].update(cfg or {})
    out = MACROS["REVO_SELFTEST"].render(printer=p, params={"TRYB": mode})
    return values(out, "plan")[0], out


def test_selftest_start_blocked_during_print():
    assert "nie może ruszyć" in render("REVO_SELFTEST", state="printing")
    plan, out = plan_for("szybki")
    assert [s[0] for s in plan][:3] == ["Połączenie z płytą", "Termistory", "Silniki X i Y"]
    assert "_REVO_TEST_NEXT" in out and len(plan) == 8


def test_factory_plan_has_every_motor_endstop_axis_and_belt():
    cfg = {"test_steppers": ["stepper_x", "stepper_y", "stepper_z", "stepper_z1", "stepper_z2", "stepper_z3", "extruder"],
           "belt_stepper": "belt_drives", "qgl_macro": "CQGL"}
    plan, _ = plan_for("fabryczny", cfg)
    names = [s[0] for s in plan]
    for st in cfg["test_steppers"]:
        assert f"Silnik {st}" in names
    for n in ["Napęd pasa", "Krańcówka X", "Krańcówka Y", "Bazowanie Z", "Ruch osi X", "Ruch osi Z",
              "Przesuw pasa 100 mm", "Poziomowanie bramy", "Ekran dotykowy"]:
        assert n in names


def run_step(plan, i, cfg=None, **kw):
    p = printer(step=i, **kw)
    p["gcode_macro _REVO_TEST"]["plan"] = plan
    p["gcode_macro _REVO_CFG"].update(cfg or {})
    p["query_endstops"] = {"last_query": {"x": 1, "y": 0}}
    return MACROS["_REVO_TEST_STEP"].render(printer=p, params={})


def test_each_step_kind():
    cfg = {"test_steppers": ["stepper_x", "stepper_z1"], "belt_stepper": "belt_drives", "qgl_macro": "CQGL"}
    plan, _ = plan_for("fabryczny", cfg)
    out = {s[0]: run_step(plan, i, cfg) for i, s in enumerate(plan)}
    assert "STEPPER_BUZZ STEPPER=stepper_z1" in out["Silnik stepper_z1"]
    assert "MANUAL_STEPPER STEPPER=belt_drives" in out["Napęd pasa"] and "MOVE=0" in out["Napęd pasa"]
    assert "_REVO_TEST_ENDSTOP ES=x" in out["Krańcówka X"]
    assert "G28 Y" in out["Bazowanie Y"] and "G1 Z20 F600" in out["Ruch osi Z"]
    assert "CQGL" in out["Poziomowanie bramy"] and "PROBE_ACCURACY" in out["Sonda – powtarzalność"]
    assert "TEMPERATURE_WAIT SENSOR=heater_bed MINIMUM=57" in out["Grzanie pasa 60°C"]
    assert "G1 E25.0 F150" in out["Wytłoczenie 50 mm"]
    assert "_REVO_TEST_FINISH" in run_step(plan, len(plan), cfg)


def test_endstop_eval():
    p = printer(step=0)
    p["gcode_macro _REVO_TEST"]["plan"] = [["Krańcówka X", "endstop", "x", ""]]
    p["query_endstops"] = {"last_query": {"x": 1, "y": 0}}
    assert "WYNIK=ok" in MACROS["_REVO_TEST_ENDSTOP_EVAL"].render(printer=p, params={"ES": "X"})
    assert "WYNIK=problem" in MACROS["_REVO_TEST_ENDSTOP_EVAL"].render(printer=p, params={"ES": "y"})


def test_answer_records_and_schedules_next():
    plan, _ = plan_for("szybki")
    p = printer(step=2, results={"Termistory": "ok"})
    p["gcode_macro _REVO_TEST"]["plan"] = plan
    out = MACROS["REVO_TEST_ODP"].render(printer=p, params={"WYNIK": "problem", "OPIS": "nie brzęczy"})
    assert values(out, "results") == [{"Termistory": "ok", "Silniki X i Y": "problem · nie brzęczy"}]
    assert values(out, "step") == [3] and "UPDATE_DELAYED_GCODE ID=_REVO_TEST_NEXT" in out
    assert "_REVO_TEST_STEP" not in out  # bez rekurencji makr


def test_heat_done_measures_time():
    assert 'WYNIK=ok OPIS="48 s"' in render("_REVO_TEST_HEAT_DONE", {"LIMIT": "180"}, step=2)
    assert "WYNIK=problem" in render("_REVO_TEST_HEAT_DONE", {"LIMIT": "30"}, step=2)


def test_finish_saves_result():
    plan, _ = plan_for("szybki")
    res = {s[0]: "ok" for s in plan}
    res["Oświetlenie"] = "problem"
    p = printer(step=len(plan), results=res)
    p["gcode_macro _REVO_TEST"].update(plan=plan, mode="szybki")
    out = MACROS["_REVO_TEST_FINISH"].render(printer=p, params={})
    saved = values(out, "revo_selftest")[0]
    assert saved == {"finished_at": 3, "mode": "szybki", "ok": 7, "total": 8, "results": res}
    assert "Test szybki 7/8" in out and "TYP=alarm" in out
