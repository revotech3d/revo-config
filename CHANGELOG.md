# Historia zmian

Każde wydanie na GitHubie ma ten sam opis w zakładce Releases.

## Revo OS – makra i Panel Revo 1.3.0

### Nowe
- **Seria wydruków** – przy starcie druku wybierasz liczbę sztuk. Maszyna drukuje je po kolei, a między sztukami pas sam wysuwa gotowy wydruk (`REVO_SERIA_PRZERWA`, odległość `belt_eject_mm` w `revo-maszyna.cfg`, domyślnie 250 mm). Kolejka: `[job_queue]` w `moonraker-revo.conf`.
- **Panel Revo – zakładka Historia**: ostatnie 60 wydruków z miniaturą, czasem, filamentem i wynikiem, podsumowanie oraz „Drukuj ponownie” (też seriami).
- **Panel Revo – kalibracje w zakładce Serwis**: bazowanie, poziomowanie bramy, siatka stołu, PID dyszy i pasa, input shaper, przesuw pasa, zapis kalibracji. Każda czynność pyta o potwierdzenie.
- **Powiadomienia w panelu**: dźwięk, migający tytuł karty i komunikat przy końcu druku, błędzie, anulowaniu i pauzie.
- **Wgrywanie plików**: plik G-code można upuścić w dowolnym miejscu strony.
- **Wersja angielska** panelu (przełącznik PL · EN) – wspólny słownik z ekranem maszyny: `web/lang/en.json`.
- Licznik „w kolejce jeszcze N szt.” na karcie druku.

### Zmiany
- Przycisk pauzy w panelu nazywa się „WSTRZYMAJ” (odróżnia akcję od stanu PAUZA).
- Instalator ustawia wygaszacz ekranu na 5 min i dodaje `belt_eject_mm` do `revo-maszyna.cfg`.

### Test maszyny
- **Grzanie bez blokowania**: PRZERWIJ działa w trakcie grzania, podgląd temperatury na żywo („Dysza 120° / 200° · 45 s”), limit czasu wyłącza grzałkę i daje POWTÓRZ / ZAKOŃCZ TEST.
- **Zapis testu po awarii**: gdy Klipper zatrzyma się w trakcie testu (np. błąd grzałki), po restarcie wynik zapisuje się jako przerwany i trafia do Revotech.

### Mainsail (panel administratora, port 8088)
- Hasło administratora sprawdza nginx (okno logowania przeglądarki) – Mainsail nie ma własnego logowania i wcześniej wisiał na „Initializing”. Zmiana hasła: `REVO_NOWE_HASLO=1 bash ~/revo-config/nginx/zainstaluj.sh`.
- Każde wejście do panelu administratora jest zgłaszane do Revotech (bez hasła).

### Prywatne repozytoria
- Instalator i aktualizacje pobierają makra, agenta i Bibliotekę przez klucze tylko do odczytu (każda maszyna ma własne). Start instalacji nowej maszyny: publiczne repozytorium `revotech3d/revo-instalator`.

### Narzędzia
- `tools/porzadek_printer_cfg.py` – scala printer.cfg z plikami include w jeden uporządkowany plik.
- `tools/porownaj_cfg.py` – sprawdza, czy dwie konfiguracje znaczą dla Klippera to samo.

### Aktualizacja
Po aktualizacji Moonraker uruchamia się ponownie (nowa sekcja `[job_queue]`).

## Revo OS – makra i Panel Revo 1.2.1

### Zmiany w teście maszyny
- **Bazowanie czujnikowe (sensorless)**: osie X/Y bez fizycznych krańcówek są testowane dojazdem do końca zamiast wciskania krańcówki palcem. Test sam rozpoznaje `virtual_endstop` w konfiguracji.

## Revo OS – makra i Panel Revo 1.2.0

### Nowy test maszyny (hybrydowy)
- Jeden pełny test (Menu → Test maszyny), ok. 15–25 min, 27 kroków: elektronika, termistory, każdy silnik osobno (STEPPER_BUZZ), pas, krańcówki, bazowanie, ruch osi X/Y/Z, poziomowanie bramy, sonda, grzanie dyszy i pasa, wentylatory, wytłoczenie, czujnik filamentu, oświetlenie, ekran.
- Maszyna wykonuje krok, użytkownik potwierdza: DZIAŁA / PROBLEM / PRZERWIJ. Przy problemie wybór przyczyny (nie rusza, zły kierunek, hałas, inne) i POWTÓRZ albo DALEJ. Kroki krytyczne zatrzymują test.
- Obrazek do każdego kroku (widok maszyny z góry z podświetloną częścią), numer kroku, pozostałe kroki i szacowany czas do końca.
- Pas grzeje się w tle od początku testu.
- Wynik zapisywany w `revo_selftest` i przekazywany do Revotech.
- Karta „Test maszyny” w Panelu Revo – test można prowadzić z telefonu.

### Usunięte
- Osobne tryby „szybki” i „fabryczny” – zastąpione jednym pełnym testem.
