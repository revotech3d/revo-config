#!/usr/bin/env bash
# Revo OS – zabezpieczenie maszyny (uruchom raz, pyta o hasło sudo):  bash ~/revo-config/tools/zabezpiecz.sh
#  1. nginx: logowanie przed Panelem Revo, API Moonrakera, kamerą i agentem (Orca – klucz API)
#  2. SSH: logowanie tylko kluczem (hasła wyłączone), jeśli na maszynie jest już klucz – inaczej pomijamy, żeby nie zablokować dostępu
set -euo pipefail
echo "== 1/3 Panel Revo za logowaniem (nginx)"
bash ~/revo-config/nginx/zainstaluj.sh

echo "== 2/3 Zaufane czynności serwisowe (zdalnie z konsoli: sudo revo-serwis …)"
bash ~/revo-config/tools/zainstaluj-serwis-root.sh

echo "== 3/3 SSH tylko kluczem"
if [ -s ~/.ssh/authorized_keys ]; then
  echo "PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no" | sudo tee /etc/ssh/sshd_config.d/10-revo.conf >/dev/null
  if sudo sshd -t; then sudo systemctl reload ssh 2>/dev/null || sudo systemctl reload sshd; echo "   SSH: tylko klucze"
  else sudo rm -f /etc/ssh/sshd_config.d/10-revo.conf; echo "!! błąd konfiguracji SSH – bez zmian"; fi
else
  echo "   brak ~/.ssh/authorized_keys – logowanie hasłem zostaje (dodaj klucz i uruchom ponownie)"
fi
echo "== Gotowe. Panel Revo: http://$(hostname -I | awk '{print $1}')/ – logowanie operatora albo kod z ekranu (Menu → Więcej → Operator)."
