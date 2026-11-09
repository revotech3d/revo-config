# Wzory konfiguracji maszyn Revotech

| Plik | Maszyna | Linia aktualizacji |
|---|---|---|
| `stol-600x600x600.cfg` | Revo 600×600, Z 600, CoreXY 4WD, Kraken + EBB CAN + Cartographer, stół 230 V przez SSR | `stol` |

Revo Belt nie ma wzoru – jego `printer.cfg` jest na maszynie (jedna sztuka).

## Nowa maszyna ze sztywnym stołem
1. Skopiuj wzór jako `~/printer_data/config/printer.cfg`.
2. Wpisz `canbus_uuid` trzech płyt: `~/klippy-env/bin/python ~/klipper/scripts/canbus_query.py can0`.
3. Uruchom instalator Revo OS z `--typ stol` (sam ustawi linię aktualizacji i `revo-maszyna.cfg`).
4. Test maszyny (Menu → Test maszyny) – sprawdza m.in. kierunek drugich silników X1/Y1.
5. Kalibracje z Panelu Revo → Serwis: PID dyszy, PID stołu, siatka, input shaper → ZAPISZ KALIBRACJĘ.
6. Kalibracja sondy Cartographer zgodnie z jej instrukcją.

Inne rozmiary (1200×600, Z400): `python3 tools/wzor_stol.py <printer.cfg Belta> X Y Z` albo popraw w kopii
wzoru 600: `position_max`/`position_endstop` X i Y, `position_max` Z, `safe_z_home`, `quad_gantry_level`,
`bed_mesh`, `resonance_tester`.
