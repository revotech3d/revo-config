# revo-config

Konfiguracja Revo OS dla maszyn Revotech: makra Klippera, źródła aktualizacji Moonrakera, proxy dla Mainsaila, G-code startowy Orca.

## Instalacja na maszynie
```bash
cd ~ && git clone https://github.com/revotech3d/revo-config.git
ln -s ~/revo-config/revo ~/printer_data/config/revo
```
1. W `printer.cfg` dopisz `[include revo/revo.cfg]`. Jeśli nie ma sekcji `[save_variables]`, dodaj:
   ```
   [save_variables]
   filename: ~/printer_data/config/revo/variables.cfg
   ```
2. Ustaw nazwy w makrze `_REVO_CFG` (czujnik komory, wentylator, oświetlenie, czujnik drzwi).
3. Zapisz zamontowaną dyszę: `REVO_SET_NOZZLE DIAMETER=0.4 TYPE=stal`.
4. W `moonraker.conf` dopisz `[include revo/moonraker-revo.conf]`, usuń stare sekcje `[update_manager mainsail]` i `[update_manager KlipperScreen]`, a w sekcji `[update_manager]` ustaw `enable_system_updates: False`.
5. Wklej `nginx-revo.conf` do konfiguracji nginx Mainsaila.
6. Wklej klucz publiczny Revotech do `revo/revo-public.key`.

## Makra
| makro | co robi |
|-------|---------|
| `REVO_SELFTEST` | test w 9 krokach; kroki wymagające oka pytają OK / PROBLEM; wynik w zmiennej `revo_selftest` |
| `REVO_SELFTEST_ANULUJ` | przerywa test i wyłącza grzanie |
| `REVO_SET_NOZZLE DIAMETER= TYPE=` | zapisuje zamontowaną dyszę |
| `REVO_CHECK_NOZZLE NOZZLE=` | porównuje dyszę z pliku z zamontowaną; przy niezgodności pauza i pytanie |
| `REVO_KOMUNIKAT TYP= TYTUL= TRESC=` | okno komunikatu na ekranie i w Mainsailu (używa go agent Revo) |
| `_REVO_DOOR_CHECK` | blokada startu przy otwartych drzwiach, gdy czujnik jest włączony |

## Wydania
Maszyny klientów biorą tylko wersje oznaczone tagiem (`channel: stable`). Najpierw sprawdź zmianę na maszynie testowej,
potem podnieś numer w `revo/VERSION` i dodaj tag, np. `v1.0.1`.
