#!/usr/bin/env bash
# Instaluje zaufany skrypt serwisowy (root) + regułę sudo tylko dla niego. Uruchom raz (pyta o hasło sudo):
#   bash ~/revo-config/tools/zainstaluj-serwis-root.sh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
sudo install -o root -g root -m 0755 "$DIR/root/revo-serwis" /usr/local/sbin/revo-serwis
# strażnik Wi-Fi: samoczynne przywracanie połączenia + Wi-Fi bez oszczędzania energii (mniej zrywania)
sudo install -o root -g root -m 0755 "$DIR/root/revo-wifi-straznik" /usr/local/sbin/revo-wifi-straznik
sudo install -o root -g root -m 0644 "$DIR/root/revo-wifi-straznik.service" "$DIR/root/revo-wifi-straznik.timer" /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now revo-wifi-straznik.timer >/dev/null
for c in $(nmcli -t -f NAME,TYPE con show 2>/dev/null | awk -F: '$2=="802-11-wireless"{print $1}'); do sudo nmcli con mod "$c" 802-11-wireless.powersave 2 2>/dev/null || true; done
echo "== strażnik Wi-Fi włączony (dziennik: journalctl -t revo-wifi)"
U="$(id -un)"
T=$(mktemp)
echo "$U ALL=(root) NOPASSWD: /usr/local/sbin/revo-serwis" > "$T"
sudo visudo -cf "$T" >/dev/null && sudo install -o root -g root -m 0440 "$T" /etc/sudoers.d/revo-serwis
rm -f "$T"
sudo -n /usr/local/sbin/revo-serwis status >/dev/null && echo "== revo-serwis gotowy: sudo revo-serwis pomoc"
