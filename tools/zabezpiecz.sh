#!/usr/bin/env bash
# Revo OS – zabezpieczenie maszyny (uruchom raz, pyta o hasło sudo):  bash ~/revo-config/tools/zabezpiecz.sh
#  1. nginx: logowanie przed Panelem Revo, API Moonrakera, kamerą i agentem (Orca – klucz API)
#  2. SSH: z sieci lokalnej hasło pi lub klucz (serwis na miejscu zawsze wejdzie), z internetu tylko klucz
set -euo pipefail
echo "== 1/3 Panel Revo za logowaniem (nginx)"
bash ~/revo-config/nginx/zainstaluj.sh

echo "== 2/3 Zaufane czynności serwisowe (zdalnie z konsoli: sudo revo-serwis …)"
bash ~/revo-config/tools/zainstaluj-serwis-root.sh

echo "== 3/3 SSH: z sieci lokalnej hasło lub klucz, z internetu tylko klucz"
sudo /usr/local/sbin/revo-serwis ssh

echo "== Dziennik systemu zapisywany na karcie (do 50 MB)"
sudo /usr/local/sbin/revo-serwis dziennik
echo "== Optymalizacja: priorytet Klippera, stały takt procesora, +RAM (działa w pełni po restarcie maszyny)"
sudo /usr/local/sbin/revo-serwis optymalizuj
echo "== Gotowe. Panel Revo: http://$(hostname -I | awk '{print $1}')/ – logowanie operatora albo kod z ekranu (Menu → Więcej → Operator)."
