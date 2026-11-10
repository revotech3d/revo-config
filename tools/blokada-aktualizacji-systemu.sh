#!/bin/bash
# Revo OS: system (Debian) nie aktualizuje się sam. Uruchom raz: sudo bash ~/revo-config/tools/blokada-aktualizacji-systemu.sh
set -e
systemctl disable --now apt-daily.timer apt-daily-upgrade.timer 2>/dev/null || true
cat > /etc/apt/apt.conf.d/99revo-bez-aktualizacji <<CFG
// Revo OS: żadnych automatycznych pobrań ani aktualizacji pakietów systemu
APT::Periodic::Enable "0";
APT::Periodic::Update-Package-Lists "0";
APT::Periodic::Download-Upgradeable-Packages "0";
APT::Periodic::Unattended-Upgrade "0";
CFG
# globalny pip (piwheels) – i tak przesłonięty przez no-index użytkownika; usuwamy dla porządku
[ -f /etc/pip.conf ] && sed -i "/piwheels/d" /etc/pip.conf || true
echo "GOTOWE – system nie pobiera ani nie instaluje aktualizacji samodzielnie."
