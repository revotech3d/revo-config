#!/usr/bin/env bash
# Instaluje zaufany skrypt serwisowy (root) + regułę sudo tylko dla niego. Uruchom raz (pyta o hasło sudo):
#   bash ~/revo-config/tools/zainstaluj-serwis-root.sh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
sudo install -o root -g root -m 0755 "$DIR/root/revo-serwis" /usr/local/sbin/revo-serwis
U="$(id -un)"
T=$(mktemp)
echo "$U ALL=(root) NOPASSWD: /usr/local/sbin/revo-serwis" > "$T"
sudo visudo -cf "$T" >/dev/null && sudo install -o root -g root -m 0440 "$T" /etc/sudoers.d/revo-serwis
rm -f "$T"
sudo -n /usr/local/sbin/revo-serwis status >/dev/null && echo "== revo-serwis gotowy: sudo revo-serwis pomoc"
