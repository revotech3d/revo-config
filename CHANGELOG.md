# Historia zmian

Każde wydanie na GitHubie ma ten sam opis w zakładce Releases.

## Jak wydajemy (linie maszyn)
- Rozwój na `main`. Wydanie = scalenie `main` do gałęzi linii (`belt` albo `stol`) i tag na tej gałęzi.
- Tytuł wydania: Belt `vX.Y.Z_belt`, maszyny standardowe (sztywny stół) `vX.Y.Z` bez dopisku. Tag (dla Moonrakera): Belt `vX.Y.Z`, standard `vX.Y.Z.1` (Moonraker nie przyjmuje dopisków w tagu). Gałąź standardu nazywa się `stol`.
- Maszyna pobiera wyłącznie ze swojej gałęzi (`revo-aktualizacje.conf`), więc linie się nie mieszają.
- Każde wydanie ma opis zmian (Nowe / Zmiany / Aktualizacja).
- **Po każdym wydaniu** dopisujemy wersję do „Historii wersji” na revo3d.pl/revo-os (język dla klienta, bez szczegółów technicznych), a nowe funkcje do sekcji „Nowe w ostatnich wersjach”.

## Revo OS 1.4.8

### Nowe
- **Licencja maszyny**: numer licencji (24 znaki) od Revotech aktywuje maszynę i [r]evo Slicer. 14 dni na aktywację od pierwszego uruchomienia; pasek na ekranie głównym pokazuje, ile zostało. Numer wpisuje się na ekranie (Menu → Więcej → Licencja) albo w Panelu Revo (karta Licencja, kierownik).
- Blokada (brak aktywacji albo zablokowanie przez Revotech) anuluje nowe wydruki – **nigdy nie przerywa trwającego**. Ekran, Panel Revo, serwis i zdalny serwis działają zawsze.
- Maszyny sprzedane przed wprowadzeniem licencji dostają licencję aktywną automatycznie.

### Zmiany
- Agent Revo 1.8.0. Licencja podpisana kluczem Revotech (Ed25519); cofnięcie zegara nie wydłuża okresu próbnego.

## Revo OS 1.4.7

### Nowe
- **Operatorzy**: logowanie loginem i PIN-em na ekranie i w Panelu Revo; kierownik zarządza operatorami; w historii i zgłoszeniach widać, kto drukował i kto zgłosił problem.
- **Bezpieczeństwo sieci**: Panel Revo, API Moonrakera, kamera i agent wymagają logowania (operator, serwis albo kod parowania z ekranu). Orca Slicer wysyła pliki z kluczem API. Uruchom raz: `bash ~/revo-config/tools/zabezpiecz.sh` (nginx z logowaniem, SSH tylko kluczem).
- **Reset PIN-u**: kierownik/serwis lokalnie albo Revotech zdalnie – PIN 0000 bez dostępu, nowy PIN wymagany przy pierwszym logowaniu.
- **Autodiagnostyka codziennie**: sterowniki silników, komunikacja z płytkami, szum termistorów, trend nagrzewania, wentylatory, Raspberry Pi.
- **Koszt wydruku** (szacunek): filament + prąd z mierzonej mocy grzałek; ceny ustawia klient.
- **Aktualizacje floty z panelu Revotech**: najpierw nasze zaufane maszyny, potem klienci; podpisane polecenia z commitem, przywracanie poprzedniej wersji.
- Test maszyny: przycisk POMIŃ przy grzaniu (żółta flaga, bez oblania testu).

### Zmiany
- Token maszyny i skróty PIN-ów poza katalogami Moonrakera (`~/.config/revo/revo.conf`), PIN-y w PBKDF2.
- Mniej danych do Revotech: synchronizacja co 30 min w spoczynku, części stanu tylko po zmianie.
- MPC (Kalico) w konfiguracji Belta – kalibracja do wykonania po podłączeniu grzałki.

## Revo OS 1.4.6

### Nowe
- **Kalico** zamiast Klippera (fork Revotech, bez telemetrii i nieużywanych modułów).
- **Wszystkie aktualizacje wyłącznie z GitHuba Revotech**: Kalico, Moonraker, Mainsail, Crowsnest, Cartographer; biblioteki Pythona z własnego lustra (revo-pip), bez PyPI i bez aktualizacji pakietów systemu.
- Wersja Revo OS na ekranie głównym i w Panelu Revo (karta SYSTEM w Serwisie).
- LAN / Wi-Fi i adres IP obok zegara.
- Nowy wygaszacz: pasek stanu, poświata w kolorze stanu, galaktyka gwiazd układająca się w logo Revo.

### Zmiany
- Ekran nie usypia monitora (DPMS wyłączone) – zamiast czarnego ekranu widać wygaszacz.
- Schemat Belta: pas biegnie w głąb maszyny i wysuwa wydruk przodem.

## Revo OS – makra i Panel Revo 1.4.0 · linia BELT

### Nowe
- **Osobne linie maszyn**: Belt i sztywny stół dostają aktualizacje z własnych gałęzi (`belt`, `stol`). Wydanie dla stołu nigdy nie trafi na Belta i odwrotnie.
- Typ maszyny w `revo-maszyna.cfg`: `variable_machine_type: "belt"`; limit czasu grzania stołu/pasa w teście: `variable_bed_heat_limit` (s).
- Kanał aktualizacji tej maszyny w `revo-aktualizacje.conf` (tworzy instalator, opcja `--typ belt|stol`).

### Zmiany
- Test maszyny: teksty kroków dopasowane do typu maszyny (pas / stół).
- Instalator działa z kopii skryptu i sam przełącza repozytoria na gałąź linii maszyn.

### Dla tej maszyny nic się nie zmienia w działaniu – Belt ma te same funkcje co w 1.3.0.

## Revo OS – makra i Panel Revo 1.4.0 · standard (600×600 / 1200×600, Z400 / Z600)

Pierwsze wydanie dla maszyn ze sztywnym stołem. Zawiera wszystko z Revo OS 1.3.0 (Belt) poza funkcjami pasa.

### W tej linii
- Test maszyny bez kroków pasa; grzanie **stołu** z limitem `variable_bed_heat_limit` (np. 1500 s dla 1200×600), obrazki kroków ze sztywnym stołem.
- Panel Revo: kafelek **STÓŁ**, bez sterowania pasem, bez serii wydruków (wydruk zdejmuje się ręcznie).
- Typ maszyny w `revo-maszyna.cfg`: `variable_machine_type: "stol"`.
- Aktualizacje wyłącznie z gałęzi `stol` (`revo-aktualizacje.conf`).

### Wspólne z linią Belt
Test maszyny z obrazkami i potwierdzaniem, Panel Revo (historia, kalibracje, powiadomienia, PL/EN), panel administratora z hasłem, prywatne repozytoria z kluczami tylko do odczytu.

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
