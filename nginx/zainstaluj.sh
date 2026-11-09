#!/usr/bin/env bash
# Revo OS: Panel Revo na porcie 80, Mainsail (admin, z logowaniem) na 8088.
# Uruchom: bash ~/revo-config/nginx/zainstaluj.sh   (pyta o hasło sudo)
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
M=/etc/nginx/sites-available/mainsail
[ -f $M.przed-revo ] || sudo cp $M $M.przed-revo
sudo sed -i -E 's/listen 80 default_server;/listen 8088;/' $M
# zgłaszanie logowań (raz)
if ! sudo grep -q "_revo_login" $M; then
  sudo python3 - "$M" "$DIR/mainsail-login.conf" <<'PY'
import sys
m, snip = sys.argv[1], open(sys.argv[2]).read()
s = open(m).read()
i = s.index("    location /websocket")
open(m, "w").write(s[:i] + snip + "\n" + s[i:])
PY
fi
sudo cp "$DIR/revo-panel" /etc/nginx/sites-available/revo-panel
sudo ln -sfn /etc/nginx/sites-available/revo-panel /etc/nginx/sites-enabled/revo-panel
if sudo nginx -t; then sudo systemctl reload nginx; echo "== Gotowe: Panel Revo :80, Mainsail :8088 (logowanie zgłaszane)"
else echo "!! Błąd konfiguracji – przywracam"; sudo rm -f /etc/nginx/sites-enabled/revo-panel; sudo cp $M.przed-revo $M; sudo nginx -t && sudo systemctl reload nginx; exit 1; fi
