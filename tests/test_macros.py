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
    assert VARS["_REVO_TEST"]["names"][0] == "Połączenie z płytą"
    assert VARS["_REVO_CFG"]["steppers"] == ["stepper_x", "stepper_y"]


def test_komunikat():
    out = render("REVO_KOMUNIKAT", {"TYP": "alarm", "TYTUL": "Komora 71°", "TRESC": "Powyżej limitu."})
    assert 'action:prompt_begin Komora 71°' in out and "OK|_REVO_ZAMKNIJ|error" in out and "prompt_show" in out


def test_nozzle_check():
    assert "PAUSE" in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.6"})
    assert "PAUSE" not in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.4"})
    assert "PAUSE" not in render("REVO_CHECK_NOZZLE", {"NOZZLE": "0.6"}, nozzle=0)  # dysza nieustawiona
    assert values(render("REVO_SET_NOZZLE", {"DIAMETER": "0.6", "TYPE": "Wolfram"}), "revo_nozzle") == ["0.6 wolfram"]


def test_selftest_start_blocked_during_print():
    assert "nie może ruszyć" in render("REVO_SELFTEST", state="printing")
    out = render("REVO_SELFTEST")
    assert values(out, "results") == [{}] and "_REVO_TEST_NEXT" in out


def test_answer_records_and_schedules_next():
    out = render("REVO_TEST_ODP", {"WYNIK": "problem", "OPIS": "nie kręci się"}, step=4, results={"Termistory": "ok"})
    assert values(out, "results") == [{"Termistory": "ok", "Wentylatory": "problem · nie kręci się"}]
    assert values(out, "step") == [5]
    assert "UPDATE_DELAYED_GCODE ID=_REVO_TEST_NEXT" in out
    assert "_REVO_TEST_STEP" not in out  # bez rekurencji makr


@pytest.mark.parametrize("step,expect", [
    (0, "REVO_TEST_ODP WYNIK=ok"), (1, "REVO_TEST_ODP WYNIK=ok"), (2, "TEMPERATURE_WAIT SENSOR=extruder"),
    (3, "TEMPERATURE_WAIT SENSOR=heater_bed"), (4, "M106 S255"), (5, "STEPPER_BUZZ STEPPER=stepper_y"),
    (6, "G28"), (7, "PROBE_ACCURACY"), (8, "Czy oświetlenie"), (9, "_REVO_TEST_FINISH"),
])
def test_each_step(step, expect):
    assert expect in render("_REVO_TEST_STEP", step=step)


def test_heat_done_measures_time():
    out = render("_REVO_TEST_HEAT_DONE", {"LIMIT": "180", "OFF": "M104 S0"}, step=2)
    assert "M104 S0" in out and 'WYNIK=ok OPIS="48 s"' in out
    out = render("_REVO_TEST_HEAT_DONE", {"LIMIT": "30", "OFF": "M104 S0"}, step=2)
    assert "WYNIK=problem" in out


def test_finish_saves_result():
    res = {n: "ok" for n in VARS["_REVO_TEST"]["names"]}
    res["Wentylatory"] = "problem"
    out = render("_REVO_TEST_FINISH", step=9, results=res)
    saved = values(out, "revo_selftest")[0]
    assert saved == {"finished_at": 3, "ok": 8, "total": 9, "results": res}
    assert values(out, "revo_selftest_run") == [3]
    assert "Test maszyny 8/9" in out and "TYP=alarm" in out
