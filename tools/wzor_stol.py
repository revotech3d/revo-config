"""Robi wzorcowy printer.cfg dla maszyny ze sztywnym stołem z uporządkowanego printer.cfg Revo Belt.
Użycie: python3 wzor_stol.py <printer.cfg Belta> <X> <Y> <Z> > stol.cfg"""
import re, sys

src, X, Y, Z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
txt = open(src).read()
txt = txt[:txt.index("#*# <---------------------- SAVE_CONFIG")].rstrip() + "\n"

# podział na bloki sekcji (z komentarzami nad nimi)
parts = re.split(r"(?m)^(?=(?:#[^\n]*\n)*\[|# ={10,}\n#  )", txt)
DROP = re.compile(r"^\[(motor_constants belt_motor|manual_stepper belt_drives|tmc5160 manual_stepper belt_drives|autotune_tmc manual_stepper belt_drives|gcode_macro CLEAR_BELT(_200)?)\]", re.M)
out = []
for p in parts:
    if DROP.search(p):
        continue
    if p.lstrip().startswith("# ======") and "Pas (napęd taśmy)" in p and "[" not in p.split("Pas (napęd taśmy)")[1][:200]:
        continue
    out.append(p)
t = "".join(out)
t = re.sub(r"# =+\n#  Pas \(napęd taśmy\)\n# =+\n", "", t)

cx, cy = X // 2, Y // 2
def sec(name, fn):
    global t
    m = re.search(r"(?ms)^\[" + re.escape(name) + r"\]\n(.*?)(?=^\[|^# =|\Z)", t)
    if m:
        t = t[:m.start(1)] + fn(m.group(1)) + t[m.end(1):]
def opt(body, k, v):
    return re.sub(r"(?m)^" + re.escape(k) + r"\s*:.*$", f"{k}: {v}", body)

sec("stepper_x", lambda b: opt(opt(b, "position_endstop", X), "position_max", X))
sec("stepper_y", lambda b: opt(opt(b, "position_endstop", Y), "position_max", Y))
sec("stepper_z", lambda b: opt(b, "position_max", Z))
sec("safe_z_home", lambda b: opt(b, "home_xy_position", f"{cx},{cy}"))
sec("bed_mesh", lambda b: opt(opt(opt(b, "zero_reference_position", f"{cx},{cy}"), "mesh_min", "50,50"), "mesh_max", f"{X-50},{Y-50}"))
sec("resonance_tester", lambda b: opt(b, "probe_points", f"{cx}, {cy}, 20"))
def qgl(b):
    b = re.sub(r"(?m)^gantry_corners:\n(?:[ \t]+\S.*\n)+", f"gantry_corners:\n   -60,-10\n   {X+60},{Y+70}\n", b)
    b = re.sub(r"(?m)^points:\n(?:[ \t]+\S.*\n)+", f"points:\n   50,25\n   50,{Y-75}\n   {X-50},{Y-75}\n   {X-50},25\n", b)
    return b
sec("quad_gantry_level", qgl)

# CoreXY 4WD: drugi silnik X (S3) i Y (S4) na Krakenie
awd = f"""# Drugie silniki osi (CoreXY 4WD). KIERUNEK (dir_pin) sprawdź testem maszyny: STEPPER_BUZZ ma ruszać
# głowicą w tę samą stronę co stepper_x / stepper_y. Gdy jest odwrotnie – dodaj lub usuń „!” w dir_pin.
[stepper_x1]
step_pin: PE2
dir_pin: !PE1
enable_pin: !PE0
microsteps: 16
rotation_distance: 40
full_steps_per_rotation: 200

[tmc5160 stepper_x1]
cs_pin: PD4
spi_software_sclk_pin: PC6
spi_software_mosi_pin: PC8
spi_software_miso_pin: PC7
run_current: 1.5
sense_resistor: 0.05
stealthchop_threshold: 999999
interpolate: false

[autotune_tmc stepper_x1]
motor: omc-17hs19-2504s-h
voltage: 48
tuning_goal: silent

[stepper_y1]
step_pin: PB9
dir_pin: !PB8
enable_pin: !PB7
microsteps: 16
rotation_distance: 40
full_steps_per_rotation: 200

[tmc5160 stepper_y1]
cs_pin: PD3
spi_software_sclk_pin: PC6
spi_software_mosi_pin: PC8
spi_software_miso_pin: PC7
run_current: 1.5
sense_resistor: 0.05
stealthchop_threshold: 999999
interpolate: false

[autotune_tmc stepper_y1]
motor: omc-17hs19-2504s-h
voltage: 48
tuning_goal: silent

"""
t = t.replace("# " + "=" * 70 + "\n#  Oś Z", awd + "# " + "=" * 70 + "\n#  Oś Z", 1)
t = t.replace("#  Oś X i Y (CoreXY, bazowanie czujnikowe)", "#  Oś X i Y (CoreXY 4WD: X=S1, Y=S2, X1=S3, Y1=S4; bazowanie czujnikowe)")

# duży stół 230 V grzeje się wolniej – łagodniejsza kontrola nagrzewania (inaczej „not heating at expected rate”)
t = re.sub(r"(?ms)(^\[heater_bed\]\n.*?)(?=^\[|^# =|\Z)", lambda m: m.group(1).rstrip() + "\n\n[verify_heater heater_bed]\ncheck_gain_time: 180\nheating_gain: 1\nhysteresis: 8\n\n", t, count=1)

# nagłówek i identyfikatory płyt (każda maszyna ma własne)
t = re.sub(r"(?m)^#  Revo Belt – konfiguracja Klippera \(jeden plik\)$", f"#  Revo {X}×{Y}×{Z} (sztywny stół) – WZÓR konfiguracji Klippera", t)
t = re.sub(r"(?m)^canbus_uuid: \w+$", "canbus_uuid: UZUPELNIJ   # ~/klippy-env/bin/python ~/klipper/scripts/canbus_query.py can0", t)
t = t.replace("[include revo-maszyna.cfg]", "[include revo-maszyna.cfg]\n# Przed pierwszym uruchomieniem: wpisz canbus_uuid trzech płyt (MCU, EBBCan, cartographer),\n# potem PID dyszy i stołu, kalibracja sondy i input shaper – wyniki zapisze SAVE_CONFIG na dole pliku.")
print(t.rstrip() + "\n")
