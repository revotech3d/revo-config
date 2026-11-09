"""Scala printer.cfg + hosts/macros/stealthburner_leds w jeden uporządkowany printer.cfg.
Użycie: python3 porzadek.py <katalog_config> <plik_wyjsciowy>"""
import re, sys, os
from collections import OrderedDict

D, OUT = sys.argv[1], sys.argv[2]
BANNER = re.compile(r"^\s*#+\s*(#{4,}|={4,}|tutaj niżej nie dotykamy).*$|^\s*#{5,}.*$|^\s*#+\s*$")
SAVE = "#*# <---------------------- SAVE_CONFIG ---------------------->"

def blocks(path):
    """[(name, lead_comments, lines)] w kolejności z pliku; name=None dla wyłączonych (#[...])."""
    out, cur, lead = [], None, []
    txt = open(path).read()
    if SAVE in txt:
        txt = txt[:txt.index(SAVE)]
    for raw in txt.expandtabs(4).splitlines():
        line = raw.rstrip()
        m = re.match(r"^\[([^\]]+)\]", line)
        if m:
            if m.group(1).startswith("include "):
                cur = None; continue
            cur = [m.group(1).strip(), lead, []]; out.append(cur); lead = []; continue
        dm = re.match(r"^#\s*\[([^\]]+)\]", line)
        if dm and not dm.group(1).startswith("include"):
            cur = [None, lead, [line]]; out.append(cur); lead = []; continue
        if cur is None:
            if line.strip() and not BANNER.match(line) and line.lstrip().startswith("#"):
                lead.append(line.strip())
            continue
        if cur[0] is None:                       # wyłączona sekcja: zbieraj linie z '#'
            if line.startswith("#") and not BANNER.match(line):
                cur[2].append(line); continue
            cur = None
            continue
        if not line.strip():
            cur[2].append(""); continue
        if BANNER.match(line):
            continue
        if not line.startswith((" ", "\t")) and line.lstrip().startswith("#"):
            lead.append(line.strip()); continue  # komentarz w 1. kolumnie = opis następnej sekcji
        cur[2].append(line)
    for b in out:
        while b[2] and not b[2][-1].strip():
            b[2].pop()
    return out

NOTES = {
    "stepper_z": "# Z – przedni lewy, gniazdo S6", "stepper_z1": "# Z1 – tylny lewy, gniazdo S7",
    "stepper_z2": "# Z2 – tylny prawy, gniazdo S8", "stepper_z3": "# Z3 – przedni prawy, gniazdo S5",
    "neopixel sb_leds": "# Diody Stealthburner: logo (3) i dysza (1,2). Kolory w makrze _sb_vars.",
    "temperature_sensor enclosure_temp": "# Temperatura komory",
    "manual_stepper belt_drives": "# Silnik pasa; przekładnia 1:3",
}
files = ["hosts.cfg", "macros.cfg", "stealthburner_leds.cfg", "printer.cfg"]
sections, disabled = OrderedDict(), []
for f in files:
    for name, lead, lines in blocks(os.path.join(D, f)):
        if name is None:
            disabled.append(lines); continue
        is_macro = name.startswith(("gcode_macro", "delayed_gcode"))
        # komentarze: w sekcjach sprzętowych wszystkie precz (stare PID, dokumentacja z przykładów),
        # w makrach zostają tylko wcięte (opisy kroków w G-code)
        lines = [l for l in lines if not (re.match(r"^\s*#", l) and (not is_macro or not l[:1].isspace()))]
        lines = [l for i, l in enumerate(lines) if l.strip() or (i and lines[i-1].strip())]
        while lines and not lines[-1].strip():
            lines.pop()
        lead = [NOTES[name]] if name in NOTES else []
        if name in sections:
            old = sections[name]
            if [l for l in old["lines"] if l.strip()] != [l for l in lines if l.strip()]:
                old.setdefault("conflict", []).append((f, lines))
            continue
        sections[name] = {"lines": lines, "lead": lead, "src": f}

GROUPS = [
    ("Płyty (MCU)", [r"^mcu", r"^board_pins$"]),
    ("Maszyna", [r"^printer$", r"^force_move$", r"^idle_timeout$"]),
    ("Oś X i Y (CoreXY, bazowanie czujnikowe)", [r"^stepper_[xy]$", r"^tmc\d+ stepper_[xy]$", r"^autotune_tmc stepper_[xy]$"]),
    ("Pas (napęd taśmy)", [r"^motor_constants belt", r"belt_drives$", r"^gcode_macro CLEAR_BELT"]),
    ("Oś Z – 4 silniki (Kraken S5–S8, StepperOnline 17HS13-0404S-MG10, przekładnia 10:1, koło GT2 20T)", [r"^stepper_z\d?$", r"^tmc\d+ stepper_z\d?$"]),
    ("Głowica (EBB CAN): ekstruder, wentylatory, akcelerometr", [r"^extruder$", r"^tmc\d+ extruder$", r"^fan$", r"^heater_fan", r"^adxl345", r"^resonance_tester$", r"^input_shaper$", r"^firmware_retraction$"]),
    ("Sonda Cartographer", [r"^cartographer", r"^temperature_sensor cartographer"]),
    ("Stół / pas grzany", [r"^heater_bed$"]),
    ("Bazowanie, poziomowanie bramy, siatka stołu", [r"^safe_z_home$", r"^quad_gantry_level$", r"^bed_mesh$"]),
    ("Czujniki temperatury i filamentu", [r"^temperature_sensor", r"^filament_", r"^delayed_gcode DISABLEFILAMENTSENSOR$"]),
    ("Oświetlenie komory i diody głowicy (Stealthburner)", [r"^output_pin caselight$", r"^neopixel", r"^gcode_macro (_sb_vars|_set_|set_|status_)"]),
    ("Druk z pliku, pauza, obiekty", [r"^virtual_sdcard$", r"^pause_resume$", r"^display_status$", r"^respond$", r"^exclude_object$", r"^gcode_arcs$"]),
    ("Makra druku", [r"^gcode_macro (PRINT_START|PRINT_END|PAUSE|RESUME|CANCEL_PRINT|M600|PARK)$"]),
    ("Makra serwisowe", [r"^gcode_macro"]),
]
placed, outg = set(), []
for title, pats in GROUPS:
    names = [n for n in sections if n not in placed and any(re.search(p, n) for p in pats)]
    placed.update(names); outg.append((title, names))
rest = [n for n in sections if n not in placed]
if rest:
    outg.append(("Inne", rest))

def bar(t):
    return f"# {'=' * 70}\n#  {t}\n# {'=' * 70}\n"

o = []
o.append("# " + "=" * 70)
o.append("#  Revo Belt – konfiguracja Klippera (jeden plik)")
o.append("#  Uporządkowane przez Revo OS. Ustawienia Revo OS: revo/revo.cfg (aktualizowane)")
o.append("#  i revo-maszyna.cfg (lokalne). Kalibracje (PID, input shaper, sonda, siatka)")
o.append("#  zapisuje Klipper na samym dole pliku – tego bloku nie edytuj ręcznie.")
o.append("# " + "=" * 70)
o.append("")
o.append("[include revo/revo.cfg]")
o.append("[include revo-maszyna.cfg]")
o.append("")
for title, names in outg:
    if not names:
        continue
    o.append(bar(title))
    for n in names:
        s = sections[n]
        for c in s["lead"]:
            o.append(c)
        o.append(f"[{n}]")
        o.extend(s["lines"])
        o.append("")
if disabled:
    o.append(bar("Wyłączone (do włączenia: usuń # na początku linii)"))
    for d in disabled:
        o.extend(d); o.append("")
txt = open(os.path.join(D, "printer.cfg")).read()
o.append(txt[txt.index(SAVE):].rstrip() + "\n")
open(OUT, "w").write("\n".join(o))
for n, s in sections.items():
    for f, lines in s.get("conflict", []):
        print("KONFLIKT", n, "w", f)
print("sekcji:", len(sections), "wyłączonych:", len(disabled), "inne:", rest)
