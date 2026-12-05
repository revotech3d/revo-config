# [r]evo Desk – firmware

Moduł biurkowy z e-papierem 7,5" (800×480), bez przycisków. Pokazuje farmę Revonów i plan dnia z [r]evo Mission.

## Sprzęt

| Część | Wariant `waveshare` | Wariant `xiao_s3` |
|---|---|---|
| Sterownik | Waveshare e-Paper ESP32 Driver Board | Seeed XIAO ESP32-S3 + płytka XIAO ePaper |
| Panel | goły panel 7,5" V2 (800×480, czarno-biały) | ten sam |
| Zasilanie | Li-Po + moduł ładowania USB-C (TP4056) | Li-Po, ładowanie na płytce |
| Dioda | GPIO 2 (kreska Revo w podstawie) | GPIO 43 |
| Pomiar baterii | GPIO 35 przez dzielnik 1:2 | GPIO 1 przez dzielnik 1:2 |

Piny wariantu `xiao_s3` sprawdź ze schematem swojej płytki przed wgraniem (`platformio.ini`).

## Wgranie

```
pip install platformio
pio run -e waveshare -t upload
```

## Konfiguracja

Przy pierwszym starcie moduł wystawia sieć Wi-Fi `revo-desk-XXXX`. Połącz z nią telefon, wybierz swoją sieć i zapisz.
Adres huba i klucz API można zostawić puste: moduł sam znajdzie Revona z włączonym hubem farmy (inaczej pierwszego
znalezionego) i pobierze z niego klucz. Jeśli maszyna wymaga logowania kierownika, adres i klucz są w [r]evo Slicer:
Mission → [r]evo Desk.

Ponowna konfiguracja: dwa razy reset w ciągu 5 sekund.

Wybór drukarek: w portalu konfiguracji jest lista drukarek widzianych przy ostatnim odczycie. Zaznacz te, które moduł ma pokazywać; bez zaznaczenia pokazuje wszystkie (do 8). Lista pojawia się po pierwszym połączeniu z hubem, więc przy nowym module zrób konfigurację, poczekaj na pierwszy odczyt i wejdź w portal drugi raz (2× reset).

## Działanie

- Dane: `GET http://<hub>/revo/sesja/desk?k=<klucz>` (agent Revo OS 1.9.56+): maszyny farmy, bieżący wydruk, plan dnia.
- Ekrany: flota → drukarka najbliżej końca → kolejka z Mission, zmiana przy każdym obudzeniu.
- Alarm (błąd, pauza, kod REVO-xxxx) przejmuje ekran w negatywie i zapala diodę.
- Obudzenie co 2 min, gdy coś drukuje albo jest alarm; co 15 min, gdy nic się nie dzieje.
- Ekran odświeża się tylko wtedy, gdy zmieniła się jego treść.
