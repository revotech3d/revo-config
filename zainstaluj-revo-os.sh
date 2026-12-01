#!/usr/bin/env bash
# =====================================================================
#  Revo OS – instalacja na maszynie z Klipperem, Moonrakerem, Mainsailem i KlipperScreenem.
#  Uruchom jako zwykły użytkownik maszyny (np. pi). Hasło sudo padnie 1–2 razy.
#
#  Zwykle uruchamiany przez revotech3d/revo-instalator (klucze do prywatnych repozytoriów):
#    bash <(curl -s https://raw.githubusercontent.com/revotech3d/revo-instalator/main/instaluj.sh) \
#         --id ID-MASZYNY --token rv_... --pin TWOJ-PIN
#
#  Opcje:  --id ID  --token TOKEN   (z panelu revo3d.pl → Maszyny → Nowa maszyna)
#          --pin 123456             PIN trybu serwisowego (zapisywany tylko jako skrót SHA-256)
#          --typ belt|stol          linia maszyn (domyślnie: belt, gdy w printer.cfg jest napęd pasa)
#          --bez-sudo               pomija usługę systemową agenta i nginx (do testów / aktualizacji)
#  Skrypt można uruchamiać wielokrotnie – niczego nie dubluje. Kopia konfiguracji: ~/kopia-przed-revo-os-*.tar.gz
# =====================================================================
set -euo pipefail
# skrypt podmienia własne repozytorium (gałąź linii maszyn) – działaj z kopii, żeby bash nie czytał zmienionego pliku
if [ -z "${REVO_KOPIA:-}" ]; then T=$(mktemp /tmp/revo-instalacja.XXXX.sh); cp "$0" "$T"; REVO_KOPIA=1 exec bash "$T" "$@"; fi

ORG=https://github.com/revotech3d
ID=""; TOKEN=""; PIN=""; SUDO=1; TYP=""
while [ $# -gt 0 ]; do
  case "$1" in
    --id) ID="$2"; shift 2 ;;
    --token) TOKEN="$2"; shift 2 ;;
    --pin) PIN="$2"; shift 2 ;;
    --bez-sudo) SUDO=0; shift ;;
    --typ) TYP="$2"; shift 2 ;;
    *) echo "Nieznana opcja: $1"; exit 1 ;;
  esac
done

D=~/printer_data
C=$D/config
krok() { echo; echo "== $*"; }

# linia maszyn: Belt (pas z silnikiem) albo sztywny stół – każda ma własne wydania
if [ -z "$TYP" ]; then
  if grep -qE '^\[manual_stepper ' $C/printer.cfg 2>/dev/null; then TYP=belt; else TYP=stol; fi
fi
case "$TYP" in belt|stol) ;; *) echo "Nieznany typ: $TYP (belt albo stol)"; exit 1 ;; esac
echo "== Linia maszyn: $TYP"

krok "1/9 Kopia konfiguracji"
tar czf ~/kopia-przed-revo-os-$(date +%Y%m%d-%H%M).tar.gz -C $D config 2>/dev/null || true

krok "2/9 Repozytoria Revo (ostatnie wydanie)"
for r in revo-agent revo-config revo-content; do
  url=git@github-$r:revotech3d/$r.git   # prywatne repozytorium, klucz z ~/.ssh/config
  if [ -d ~/$r/.git ]; then git -C ~/$r remote set-url origin $url; git -C ~/$r pull -q --ff-only || true
  else git clone -q $url ~/$r; fi
  git -C ~/$r fetch -q --tags
  if [ $r = revo-config ]; then git -C ~/$r checkout -q -B $TYP origin/$TYP && git -C ~/$r branch -q -u origin/$TYP; fi
  tag=$(git -C ~/$r describe --tags --abbrev=0 2>/dev/null || true)
  [ -n "$tag" ] && echo "   $r: $tag"
done

krok "3/9 Ekran (KlipperScreen Revo)"
if [ -d ~/KlipperScreen/.git ]; then
  cd ~/KlipperScreen
  if ! git remote get-url origin | grep -q revotech3d; then
    git remote rename origin upstream 2>/dev/null || true
    git remote add origin $ORG/revo-klipperscreen.git 2>/dev/null || git remote set-url origin $ORG/revo-klipperscreen.git
  fi
  git fetch -q origin $TYP --tags
  git checkout -q -B $TYP origin/$TYP
  git branch -q -u origin/$TYP
  cd ~
else
  echo "   !! Brak ~/KlipperScreen – zainstaluj KlipperScreen (KIAUH) i uruchom ponownie."
fi
mkdir -p ~/.local/share/fonts && cp ~/revo-config/fonts/*.ttf ~/.local/share/fonts/ && fc-cache -f >/dev/null 2>&1 || true

krok "4/9 Makra i ustawienia maszyny"
ln -sfn ~/revo-config/revo $C/revo
[ -f $C/revo-zmienne.cfg ] || touch $C/revo-zmienne.cfg
if [ ! -f $C/revo-maszyna.cfg ]; then
  cat > $C/revo-maszyna.cfg <<'EOF'
# Revo OS – ustawienia TEJ maszyny. Plik lokalny, aktualizacje go nie nadpisują. Sprawdź nazwy z printer.cfg!
[save_variables]
filename: ~/printer_data/config/revo-zmienne.cfg

[gcode_macro _REVO_CFG]
variable_chamber: "temperature_sensor chamber"
variable_part_fan: "fan"
variable_light_pin: ""
variable_steppers: ["stepper_x", "stepper_y"]
variable_door_sensor: False
variable_door_block_start: False
variable_test_steppers: ["stepper_x", "stepper_y", "stepper_z", "extruder"]
variable_test_endstops: ["x", "y"]
variable_belt_stepper: ""
variable_qgl_macro: ""
variable_belt_eject_mm: 250
variable_machine_type: "stol"
variable_bed_heat_limit: 900
gcode:
EOF
  # podpowiedzi z printer.cfg
  ch=$(grep -oE '^\[temperature_sensor [a-zA-Z_]*(chamber|enclosure|komora)[a-zA-Z_]*\]' $C/printer.cfg | head -1 | tr -d '[]' || true)
  [ -n "$ch" ] && sed -i "s/^variable_chamber: .*/variable_chamber: \"$ch\"/" $C/revo-maszyna.cfg
  lp=$(grep -oE '^\[output_pin [a-zA-Z_]*(light|led|swiatlo)[a-zA-Z_]*\]' $C/printer.cfg | head -1 | sed 's/\[output_pin //; s/\]//' || true)
  [ -n "$lp" ] && sed -i "s/^variable_light_pin: .*/variable_light_pin: \"$lp\"/" $C/revo-maszyna.cfg
  zs=$(grep -oE '^\[stepper_z[0-9]*\]' $C/printer.cfg | tr -d '[]' | tr '\n' ' ')
  st="\"stepper_x\""; grep -q '^\[stepper_x1\]' $C/printer.cfg && st="$st, \"stepper_x1\""
  st="$st, \"stepper_y\""; grep -q '^\[stepper_y1\]' $C/printer.cfg && st="$st, \"stepper_y1\""
  for z in $zs; do st="$st, \"$z\""; done; st="$st, \"extruder\""
  sed -i "s/^variable_test_steppers: .*/variable_test_steppers: [$st]/" $C/revo-maszyna.cfg
  bs=$(grep -oE '^\[manual_stepper [a-zA-Z_]*\]' $C/printer.cfg | head -1 | sed 's/\[manual_stepper //; s/\]//' || true)
  [ -n "$bs" ] && sed -i "s/^variable_belt_stepper: .*/variable_belt_stepper: \"$bs\"/" $C/revo-maszyna.cfg
  sed -i "s/^variable_machine_type: .*/variable_machine_type: \"$TYP\"/" $C/revo-maszyna.cfg
  [ $TYP = stol ] && sed -i "s/^variable_bed_heat_limit: .*/variable_bed_heat_limit: 1500/" $C/revo-maszyna.cfg
  grep -q '^\[quad_gantry_level\]' $C/printer.cfg && sed -i 's/^variable_qgl_macro: .*/variable_qgl_macro: "QUAD_GANTRY_LEVEL"/' $C/revo-maszyna.cfg
  echo "   utworzono revo-maszyna.cfg (sprawdź nazwy czujników)"
fi
if ! grep -q 'include revo/revo.cfg' $C/printer.cfg; then
  last=$(grep -n '^\[include ' $C/printer.cfg | tail -1 | cut -d: -f1 || true)
  if [ -n "$last" ]; then sed -i "${last}a [include revo/revo.cfg]\n[include revo-maszyna.cfg]" $C/printer.cfg
  else sed -i '1i [include revo/revo.cfg]\n[include revo-maszyna.cfg]\n' $C/printer.cfg; fi
fi

krok "5/9 Ekran: motyw Revo, język polski"
K=$C/KlipperScreen.conf; touch $K
grep -q '^theme: revo' $K || sed -i '1i [main]\ntheme: revo\nlanguage: pl\nscreen_blanking: 300\n' $K
# monitor nie usypia (DPMS) – po 5 min widać wygaszacz Revo ze stanem maszyny, a nie czarny ekran
grep -q '^use_dpms' $K || sed -i '0,/^theme: revo/s//theme: revo\nuse_dpms: False/' $K

krok "6/9 Mainsail: motyw Revo"
ln -sfn ~/revo-config/mainsail-theme $C/.theme
curl -s -X POST http://127.0.0.1:7125/server/database/item -H 'Content-Type: application/json' \
  -d '{"namespace":"mainsail","key":"uiSettings.primary","value":"#C9CDD2"}' >/dev/null || true
curl -s -X POST http://127.0.0.1:7125/server/database/item -H 'Content-Type: application/json' \
  -d '{"namespace":"mainsail","key":"uiSettings.mode","value":"dark"}' >/dev/null || true

krok "7/9 Aktualizacje z kanału Revotech"
M=$C/moonraker.conf
python3 - "$M" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
# wszystkie zewnętrzne źródła aktualizacji precz – nasze są w revo-aktualizacje.conf
for sec in ("KlipperScreen", "mainsail", "crowsnest", "cartographer_plugin", "sonar", "Klipper-Adaptive-Meshing-Purging",
            "mainsail-config", "timelapse", "moonraker-timelapse"):
    s = re.sub(r"(?ms)^\[update_manager %s\]\n.*?(?=^\[|\Z)" % re.escape(sec), "", s)
s = re.sub(r"(?ms)^\[announcements\]\n.*?(?=^\[|\Z)", "", s)
if "enable_system_updates" not in s:
    s = re.sub(r"(?m)^\[update_manager\]\n", "[update_manager]\nenable_system_updates: False\n", s, count=1)
# Moonraker ufa wyłącznie samej maszynie: z sieci wchodzi się tylko przez nginx (Revo Panel, Mainsail z hasłem,
# slicer z kluczem API). Domyślny Mainsail ufa całej sieci lokalnej – wtedy każdy w sieci klienta steruje maszyną.
ZAUFANE = "trusted_clients:\n    127.0.0.0/8\n    ::1/128\n"
if not re.search(r"(?m)^\[authorization\]", s):
    s += "\n[authorization]\n" + ZAUFANE
else:
    sek = re.search(r"(?ms)^\[authorization\]\n.*?(?=^\[|\Z)", s)
    b = re.sub(r"(?m)^trusted_clients:[^\n]*\n(?:[ \t]+[^\n]*\n|[ \t]*\n(?=[ \t]))*", "", sek.group(0))
    b = b.replace("[authorization]\n", "[authorization]\n" + ZAUFANE, 1)
    s = s[:sek.start()] + b + s[sek.end():]
for inc in ("revo/moonraker-revo.conf", "revo-aktualizacje.conf"):
    if inc not in s:
        s += f"\n[include {inc}]\n"
open(p, "w").write(s)
PY
sed "s/{TYP}/$TYP/g" ~/revo-config/revo/aktualizacje.wzor > $C/revo-aktualizacje.conf
# źródła składników od innych twórców → nasze kopie w revotech3d (klucze z revo-instalatora)
export GIT_SSH_COMMAND="ssh -o StrictHostKeyChecking=accept-new"
# biblioteki Pythona wyłącznie z lustra Revotech – pip nigdy nie łączy się z PyPI ani piwheels
[ -d ~/revo-pip ] || git clone -q git@github-revo-pip:revotech3d/revo-pip.git ~/revo-pip
mkdir -p ~/.config/pip
printf "# Revo OS: biblioteki Pythona wyłącznie z lustra Revotech\n[global]\nno-index = true\nfind-links = %s/revo-pip/wheels\ndisable-pip-version-check = true\n" "$HOME" > ~/.config/pip/pip.conf
git -C ~/moonraker remote set-url origin git@github-revo-moonraker:revotech3d/revo-moonraker.git
if [ -d ~/crowsnest/.git ]; then
  git -C ~/crowsnest remote set-url origin git@github-revo-crowsnest:revotech3d/revo-crowsnest.git
  git -C ~/crowsnest fetch -q origin && git -C ~/crowsnest checkout -q -B master origin/master
fi
if [ ! -d ~/mainsail/.git ]; then
  git clone -q -b dist git@github-revo-mainsail:revotech3d/revo-mainsail.git ~/mainsail.revo && rm -rf ~/mainsail.stary && { [ -d ~/mainsail ] && mv ~/mainsail ~/mainsail.stary; mv ~/mainsail.revo ~/mainsail; }
fi
[ -d ~/revo-cartographer ] || git clone -q git@github-revo-cartographer:revotech3d/revo-cartographer.git ~/revo-cartographer
SP=$(~/klippy-env/bin/python -c "import site;print(site.getsitepackages()[0])")
~/klippy-env/bin/pip uninstall -q -y cartographer3d-plugin 2>/dev/null || true
echo "$HOME/revo-cartographer/src" > "$SP/revo-cartographer.pth"
# Kalico: pobrany obok Klippera; przełączenie (z firmware płyt) – scripts/revo-przelacz.sh, patrz revo-kalico/scripts/revo-firmware.md
[ -d ~/revo-kalico ] || git clone -q -b master git@github-revo-kalico:revotech3d/revo-kalico.git ~/revo-kalico
# timelapse: komponent Moonrakera + makro TIMELAPSE_TAKE_FRAME (klatki robi _REVO_TL_WATCH z revo.cfg)
[ -d ~/moonraker-timelapse ] || git clone -q https://github.com/mainsail-crew/moonraker-timelapse.git ~/moonraker-timelapse
ln -sf ~/moonraker-timelapse/component/timelapse.py ~/moonraker/moonraker/components/timelapse.py
grep -qx "moonraker/components/timelapse.py" ~/moonraker/.git/info/exclude 2>/dev/null || echo "moonraker/components/timelapse.py" >> ~/moonraker/.git/info/exclude
ln -sf ~/moonraker-timelapse/klipper_macro/timelapse.cfg $C/timelapse.cfg
mkdir -p ~/printer_data/timelapse
grep -q "^\[include timelapse.cfg\]" $C/printer.cfg || sed -i "0,/^\[include revo\/revo.cfg\]/s//[include revo\/revo.cfg]\n[include timelapse.cfg]/" $C/printer.cfg
python3 - "$M" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s = re.sub(r"\n\[timelapse\]\n(?:[^\[\n][^\n]*\n)*", "\n", s)   # [timelapse] jest w revo/moonraker-revo.conf
open(p, "w").write(s)
PY
echo "   kanał aktualizacji: $TYP"

krok "8/9 Agent Revo"
# token i skrót PIN-u poza katalogami Moonrakera (te są widoczne przez sieć)
mkdir -p ~/.config/revo && chmod 700 ~/.config/revo
[ -f $C/revo.conf ] && [ ! -f ~/.config/revo/revo.conf ] && mv $C/revo.conf ~/.config/revo/revo.conf
rm -f $C/revo.conf
A=~/.config/revo/revo.conf
if [ -n "$ID" ] && [ -n "$TOKEN" ]; then
  umask 077
  cat > $A <<EOF
[revo_agent]
machine_id: $ID
token: $TOKEN
server: https://revo3d.pl
service_pin_hash:
chamber_sensor: $(sed -n 's/^variable_chamber: "\(.*\)"/\1/p' $C/revo-maszyna.cfg)
sync_interval: 300
EOF
  umask 022
fi
if [ -n "$PIN" ] && [ -f $A ]; then   # PBKDF2 z solą tej maszyny
  H=$(REVO_PIN="$PIN" python3 -c 'import os,hashlib,secrets;s=secrets.token_hex(16);print("pbkdf2$200000$"+s+"$"+hashlib.pbkdf2_hmac("sha256",os.environ["REVO_PIN"].encode(),bytes.fromhex(s),200000).hex())')
  sed -i "s|^service_pin_hash:.*|service_pin_hash: $H|" $A
fi
if [ $SUDO = 1 ]; then bash ~/revo-agent/install.sh
else
  python3 -m venv ~/revo-agent-env 2>/dev/null && ~/revo-agent-env/bin/pip -q install -r ~/revo-agent/requirements.txt || true
  echo "   (--bez-sudo) usługa systemowa pominięta"
fi
[ -f $A ] || echo "   !! Brak $A – podaj --id i --token z panelu revo3d.pl i uruchom ponownie."

krok "9/9 Panel Revo (www) i restart usług"
[ $SUDO = 1 ] && bash ~/revo-config/nginx/zainstaluj.sh
curl -s -X POST http://127.0.0.1:7125/printer/restart >/dev/null || true
curl -s -X POST "http://127.0.0.1:7125/machine/services/restart?service=moonraker" >/dev/null || true
sleep 8
curl -s -X POST "http://127.0.0.1:7125/machine/services/restart?service=KlipperScreen" >/dev/null || true

echo
echo "== Revo OS zainstalowany."
echo "   Panel Revo:  http://$(hostname).local     Mainsail (admin): http://$(hostname).local:8088"
echo "   Sprawdź ~/printer_data/config/revo-maszyna.cfg, potem uruchom na ekranie: Menu → Test maszyny."
