#!/usr/bin/env bash
# Revo OS: Panel Revo na porcie 80, Mainsail (admin) na 8088. Uruchom: bash ~/revo-config/nginx/zainstaluj.sh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
sudo cp /etc/nginx/sites-available/mainsail /etc/nginx/sites-available/mainsail.przed-revo 2>/dev/null || true
sudo sed -i -E 's/listen 80 default_server;/listen 8088;/' /etc/nginx/sites-available/mainsail
sudo cp "$DIR/revo-panel" /etc/nginx/sites-available/revo-panel
sudo ln -sfn /etc/nginx/sites-available/revo-panel /etc/nginx/sites-enabled/revo-panel
if sudo nginx -t; then sudo systemctl reload nginx; echo "== Gotowe: Panel Revo na :80, Mainsail na :8088"
else echo "!! Błąd konfiguracji – przywracam"; sudo rm -f /etc/nginx/sites-enabled/revo-panel; sudo cp /etc/nginx/sites-available/mainsail.przed-revo /etc/nginx/sites-available/mainsail; sudo nginx -t && sudo systemctl reload nginx; exit 1; fi
