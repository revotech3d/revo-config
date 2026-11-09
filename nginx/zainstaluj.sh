#!/usr/bin/env bash
# Revo OS: Panel Revo na porcie 80, Mainsail (admin, z logowaniem) na 8088.
# Uruchom: bash ~/revo-config/nginx/zainstaluj.sh   (pyta o hasło sudo)
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
M=/etc/nginx/sites-available/mainsail
[ -f $M.przed-revo ] || sudo cp $M $M.przed-revo
sudo sed -i -E 's/listen 80 default_server;/listen 8088;/' $M
# blok Revo (zgłaszanie logowań, wymuszone okno logowania) dołączany przez include – zmiany wymagają tylko reloadu
sudo python3 - "$M" "$DIR/mainsail-login.conf" <<'PY'
import re, sys
m, snip_path = sys.argv[1], sys.argv[2]
s = open(m).read()
s = re.sub(r"    location = /access/login \{.*?\n    location = /_revo_login \{.*?\n    \}\n\n?", "", s, flags=re.S)
inc = f"    include {snip_path};\n"
if inc not in s:
    i = s.index("    location /websocket")
    s = s[:i] + inc + "\n" + s[i:]
# Moonraker ma widzieć połączenie lokalne (zaufane) – dostęp pilnuje hasło w nginx
s = re.sub(r"\n[ \t]*proxy_set_header (X-Real-IP|X-Forwarded-For) [^\n]*", "", s)
open(m, "w").write(s)
PY
# hasło administratora Mainsaila (pyta raz; ponowna zmiana: REVO_NOWE_HASLO=1 bash zainstaluj.sh)
H=/etc/nginx/revo-admin.htpasswd
if [ ! -s $H ] || [ "${REVO_NOWE_HASLO:-0}" = 1 ]; then
  echo "== Ustaw hasło administratora Mainsaila (użytkownik: admin)"
  P=$(openssl passwd -apr1) || { echo "!! Hasła się różnią – uruchom ponownie"; exit 1; }
  echo "admin:$P" | sudo tee $H >/dev/null
  sudo chown root:www-data $H; sudo chmod 640 $H
fi
sudo cp "$DIR/revo-panel" /etc/nginx/sites-available/revo-panel
sudo ln -sfn /etc/nginx/sites-available/revo-panel /etc/nginx/sites-enabled/revo-panel
if sudo nginx -t; then sudo systemctl reload nginx; echo "== Gotowe: Panel Revo :80, Mainsail :8088 (logowanie zgłaszane)"
else echo "!! Błąd konfiguracji – przywracam"; sudo rm -f /etc/nginx/sites-enabled/revo-panel; sudo cp $M.przed-revo $M; sudo nginx -t && sudo systemctl reload nginx; exit 1; fi
