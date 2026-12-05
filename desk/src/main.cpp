// [r]evo Desk – moduł biurkowy e-papier 7,5" (800x480) dla farmy Revonów. Bez przycisków.
//
// Co 2 minuty (co 15 minut, gdy nic nie drukuje) moduł budzi się, czyta /revo/sesja/desk z huba farmy
// (agent Revo OS), wybiera ekran i usypia. Ekrany: flota, drukarka najbliżej końca, kolejka z [r]evo Mission.
// Błąd, pauza albo maszyna czekająca na człowieka przejmuje ekran (negatyw) i zapala diodę w podstawie.
//
// Konfiguracja: przy pierwszym starcie (albo po dwóch resetach w ciągu 5 s) moduł wystawia sieć Wi-Fi
// "revo-desk-XXXX" z formularzem: sieć, adres huba (puste = szukaj w sieci), klucz API (puste = pobierz z huba).

#include <Arduino.h>
#include <ArduinoJson.h>
#include <GxEPD2_BW.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <SPI.h>
#include <U8g2_for_Adafruit_GFX.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include <sys/time.h>
#include <time.h>

static constexpr uint32_t SLEEP_ACTIVE_S = 120;   // coś drukuje albo jest alarm
static constexpr uint32_t SLEEP_IDLE_S   = 900;   // nic się nie dzieje
static constexpr const char *TZ_PL       = "CET-1CEST,M3.5.0,M10.5.0/3";

GxEPD2_BW<GxEPD2_750_T7, GxEPD2_750_T7::HEIGHT> display(GxEPD2_750_T7(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY));
U8G2_FOR_ADAFRUIT_GFX u8;
Preferences prefs;

RTC_DATA_ATTR uint32_t rtc_screen    = 0;   // który ekran rotacji był ostatnio
RTC_DATA_ATTR uint32_t rtc_last_hash = 0;   // co jest na ekranie (bez zmian = bez odświeżania)
RTC_DATA_ATTR uint32_t rtc_resets    = 0;   // dwa resety w 5 s = konfiguracja

struct Machine {
    String name, model, state, file, kod, material;
    int    progress = 0, layer = -1, layers = -1, nozzle = 0, bed = 0;
    long   end      = 0;
    bool   pickup = false, offline = false, own = false;
};

// ------------------------------------------------------------------ ustawienia i sieć

static String cfg_hub, cfg_key, cfg_sel, cfg_known;   // sel: wybrane drukarki po przecinku (puste = wszystkie), known: ostatnio widziane

static void load_cfg()
{
    prefs.begin("desk", true);
    cfg_hub = prefs.getString("hub", "");
    cfg_key = prefs.getString("key", "");
    cfg_sel = prefs.getString("sel", "");
    cfg_known = prefs.getString("known", "");
    prefs.end();
}

static void save_cfg()
{
    prefs.begin("desk", false);
    prefs.putString("hub", cfg_hub);
    prefs.putString("key", cfg_key);
    prefs.putString("sel", cfg_sel);
    prefs.putString("known", cfg_known);
    prefs.end();
}

static bool http_get(const String &url, String &body, uint16_t timeout_ms = 4000)
{
    HTTPClient http;
    http.setTimeout(timeout_ms);
    http.setConnectTimeout(timeout_ms);
    if (!http.begin(url))
        return false;
    const int code = http.GET();
    if (code == 200)
        body = http.getString();
    http.end();
    return code == 200;
}

// Hub farmy w podsieci /24: pierwsza maszyna Revon z włączonym hubem, a bez huba pierwsza znaleziona.
static String find_hub()
{
    const IPAddress me = WiFi.localIP();
    String          first;
    for (int i = 1; i < 255; ++i) {
        if (i == me[3])
            continue;
        const String host = String(me[0]) + "." + me[1] + "." + me[2] + "." + i;
        String       body;
        if (!http_get("http://" + host + "/revo/sesja/odkryj", body, 250))
            continue;
        JsonDocument d;
        if (deserializeJson(d, body) || d["revo"] != 1)
            continue;
        if (d["hub"] | false)
            return host;
        if (first.isEmpty())
            first = host;
    }
    return first;
}

static bool in_list(const String &list, const String &name)
{
    return ("," + list + ",").indexOf("," + name + ",") >= 0;
}

static bool shown(const String &name)
{
    return cfg_sel.isEmpty() || in_list(cfg_sel, name);
}

// Pola wyboru drukarek widzianych przy ostatnim odczycie; skrypt przepisuje zaznaczenie do pola „sel”.
static String select_html()
{
    if (cfg_known.isEmpty())
        return "<p>Lista drukarek pojawi się po pierwszym połączeniu z hubem. Do tego czasu moduł pokazuje wszystkie.</p>";
    String h = "<p><b>Które drukarki pokazywać</b> (nic nie zaznaczone = wszystkie)</p>";
    int    from = 0;
    while (from <= int(cfg_known.length())) {
        int to = cfg_known.indexOf(',', from);
        if (to < 0) to = cfg_known.length();
        const String n = cfg_known.substring(from, to);
        if (n.length())
            h += "<label style='display:block;margin:6px 0'><input type='checkbox' class='dsel' value='" + n + "'" +
                 (in_list(cfg_sel, n) ? " checked" : "") + " style='width:auto'> " + n + "</label>";
        from = to + 1;
    }
    h += "<script>document.querySelectorAll('.dsel').forEach(c=>c.onchange=()=>{document.getElementById('sel').value="
         "[...document.querySelectorAll('.dsel:checked')].map(x=>x.value).join(',')})</script>";
    return h;
}

static void portal(bool force)
{
    WiFiManager wm;
    WiFiManagerParameter p_hub("hub", "Adres huba farmy (puste = szukaj)", cfg_hub.c_str(), 40);
    WiFiManagerParameter p_key("key", "Klucz API (puste = pobierz z huba)", cfg_key.c_str(), 64);
    wm.addParameter(&p_hub);
    wm.addParameter(&p_key);
    const String         sel_html = select_html();
    WiFiManagerParameter p_list(sel_html.c_str());
    WiFiManagerParameter p_sel("sel", "Wybrane (po przecinku)", cfg_sel.c_str(), 200);
    wm.addParameter(&p_list);
    wm.addParameter(&p_sel);
    wm.setTitle("[r]evo Desk");
    wm.setConfigPortalTimeout(300);
    char ap[24];
    snprintf(ap, sizeof ap, "revo-desk-%04X", uint16_t(ESP.getEfuseMac() & 0xFFFF));
    const bool ok = force ? wm.startConfigPortal(ap) : wm.autoConnect(ap);
    if (force || String(p_hub.getValue()) != cfg_hub || String(p_key.getValue()) != cfg_key || String(p_sel.getValue()) != cfg_sel) {
        cfg_hub = p_hub.getValue();
        cfg_key = p_key.getValue();
        cfg_sel = p_sel.getValue();
        cfg_sel.replace(" ", "");
        save_cfg();
    }
    if (!ok)
        esp_deep_sleep(uint64_t(SLEEP_IDLE_S) * 1000000ULL);
}

// ------------------------------------------------------------------ dane

static String model_name(const String &model, const String &id)
{
    String n = model == "belt" ? "BELT 350" : model.length() ? model : "REVON";
    n.replace("x", "×");
    if (model != "belt" && id.length() >= 2)
        n += " #" + id.substring(id.length() - 2);
    return n;
}

static bool alarm_state(const Machine &m)
{
    return !m.offline && (m.state == "blad" || m.state == "pauza" || m.kod.length());
}

static String hhmm(long t)
{
    if (t <= 0)
        return "";
    const time_t tt = t;
    struct tm    lt;
    localtime_r(&tt, &lt);
    char b[8];
    strftime(b, sizeof b, "%H:%M", &lt);
    return b;
}

static String left(long t, long now)
{
    if (t <= now)
        return "";
    const long m = (t - now) / 60;
    return String(m / 60) + ":" + (m % 60 < 10 ? "0" : "") + String(m % 60);
}

static String state_label(const Machine &m)
{
    if (m.offline) return "BRAK SIECI";
    if (m.kod.length()) return m.kod;
    if (m.state == "drukowanie" || m.state == "nagrzewanie") return String(m.progress) + "%";
    if (m.state == "pauza") return "PAUZA";
    if (m.state == "blad") return "BŁĄD";
    if (m.state == "gotowa") return m.pickup ? "ODBIÓR" : "GOTOWA";
    return m.state.length() ? m.state : "?";
}

// ------------------------------------------------------------------ rysowanie

static void text(int x, int y, const uint8_t *font, const String &s, bool inv = false)
{
    u8.setFont(font);
    u8.setForegroundColor(inv ? GxEPD_WHITE : GxEPD_BLACK);
    u8.setBackgroundColor(inv ? GxEPD_BLACK : GxEPD_WHITE);
    u8.setCursor(x, y);
    u8.print(s);
}

// Logisoso (duże cyfry) ma tylko znaki ASCII i Latin-1: słowa z polskimi literami idą zwykłym krojem.
static const uint8_t *big(const String &s, const uint8_t *logisoso)
{
    for (size_t i = 0; i < s.length(); ++i)
        if (uint8_t(s[i]) >= 0xC4) return u8g2_font_helvB24_te;
    return logisoso;
}

static int text_w(const uint8_t *font, const String &s)
{
    u8.setFont(font);
    return u8.getUTF8Width(s.c_str());
}

static void header(const String &l, const String &r, bool inv = false)
{
    text(28, 40, u8g2_font_helvB14_te, l, inv);
    text(800 - 28 - text_w(u8g2_font_helvB14_te, r), 40, u8g2_font_helvB14_te, r, inv);
}

static void bar(int x, int y, int w, int h, int pct)
{
    display.drawRect(x, y, w, h, GxEPD_BLACK);
    display.fillRect(x, y, w * constrain(pct, 0, 100) / 100, h, GxEPD_BLACK);
}

static void screen_fleet(const Machine *ms, int n, long now)
{
    header("[r] HALA  ·  " + String(n) + (n == 1 ? " REVON" : " REVONY"), hhmm(now));
    const int cols = n > 4 ? 3 : 2, rows = (n + cols - 1) / cols;
    const int gw = (800 - 56 - (cols - 1) * 16) / cols, gh = (480 - 70 - 28 - (rows - 1) * 16) / max(rows, 1);
    for (int i = 0; i < n; ++i) {
        const Machine &m = ms[i];
        const int      x = 28 + (i % cols) * (gw + 16), y = 62 + (i / cols) * (gh + 16);
        const bool     inv = alarm_state(m) || (m.state == "gotowa" && m.pickup);
        if (inv)
            display.fillRect(x, y, gw, gh, GxEPD_BLACK);
        else {
            display.drawRect(x, y, gw, gh, GxEPD_BLACK);
            display.drawRect(x + 1, y + 1, gw - 2, gh - 2, GxEPD_BLACK);
        }
        text(x + 16, y + 30, u8g2_font_helvB12_te, model_name(m.model, m.name), inv);
        text(x + 16, y + 30 + (gh > 160 ? 62 : 44), big(state_label(m), gh > 160 ? u8g2_font_logisoso42_tf : u8g2_font_logisoso28_tf), state_label(m), inv);
        if (!inv && (m.state == "drukowanie" || m.state == "nagrzewanie"))
            bar(x + 16, y + gh - 52, gw - 32, 12, m.progress);
        String sub = m.end > now ? "koniec " + hhmm(m.end) + "  ·  zostało " + left(m.end, now) : m.material;
        if (m.state == "gotowa" && m.pickup) sub = "zdejmij wydruk ze stołu";
        if (m.kod.length() || m.state == "pauza") sub = "podejdź do maszyny";
        text(x + 16, y + gh - 16, u8g2_font_helvR12_te, sub, inv);
    }
}

static void screen_one(const Machine &m, long now)
{
    header("[r] " + model_name(m.model, m.name) + "  ·  NAJBLIŻEJ KOŃCA", hhmm(now));
    const int cx = 170, cy = 270, r = 120;
    for (int w = 0; w < 18; ++w)
        display.drawCircle(cx, cy, r - w, GxEPD_BLACK);
    display.fillCircle(cx, cy, r - 18, GxEPD_WHITE);
    // zamalowanie łuku postępu: część pierścienia, której jeszcze nie ma, zostaje cienka
    for (int a = m.progress * 360 / 100; a < 360; ++a) {
        const float t = (a - 90) * DEG_TO_RAD;
        for (int w = 3; w < 18; ++w)
            display.drawPixel(cx + (r - w) * cos(t), cy + (r - w) * sin(t), GxEPD_WHITE);
    }
    const String pct = String(m.progress) + "%";
    text(cx - text_w(u8g2_font_logisoso42_tf, pct) / 2, cy + 22, u8g2_font_logisoso42_tf, pct);
    const int x = 340;
    { const String t = m.end > now ? "KONIEC " + hhmm(m.end) : state_label(m); text(x, 150, big(t, u8g2_font_logisoso42_tf), t); }
    if (m.end > now) text(x, 200, u8g2_font_helvR18_te, "za " + left(m.end, now));
    if (m.file.length()) text(x, 250, u8g2_font_helvR18_te, m.file);
    if (m.layer >= 0) text(x, 295, u8g2_font_helvR18_te, "warstwa " + String(m.layer) + " / " + String(m.layers));
    if (m.nozzle) text(x, 340, u8g2_font_helvR18_te, "dysza " + String(m.nozzle) + " °C  ·  stół " + String(m.bed) + " °C");
    if (m.material.length()) text(x, 385, u8g2_font_helvR18_te, m.material);
}

static void screen_mission(JsonObject mi, long now)
{
    const int otwarte = mi["otwarte"] | 0, gotowe = mi["gotowe"] | 0, po = mi["po_terminie"] | 0;
    header("[r] MISSION  ·  ZLECENIA", String(gotowe) + " GOTOWE  ·  " + String(otwarte) + " OTWARTE");
    bar(28, 56, 744, 14, otwarte + gotowe ? gotowe * 100 / (otwarte + gotowe) : 0);
    int y = 112;
    for (JsonObject n : mi["nastepne"].as<JsonArray>()) {
        const String l = String((const char *) (n["numer"] | "")) + "  ·  " + (const char *) (n["klient"] | "");
        String       r = String((const char *) (n["nazwa"] | "")) + "  ×" + String(int(n["sztuk"] | 0));
        if (strlen(n["termin"] | "")) r += "  ·  " + String((const char *) n["termin"]);
        text(28, y, u8g2_font_helvB18_te, l);
        text(800 - 28 - text_w(u8g2_font_helvR18_te, r), y, u8g2_font_helvR18_te, r);
        display.drawFastHLine(28, y + 16, 744, GxEPD_BLACK);
        y += 66;
        if (y > 340) break;
    }
    if (y == 112) text(28, y, u8g2_font_helvR18_te, "Kolejka pusta.");
    // stan filamentu z magazynu szpul NFC: najmniej na początku, poniżej 500 g dopisek „zamów”
    String fil;
    for (JsonObject f : mi["filament"].as<JsonArray>()) {
        const int g = f["g"] | 0;
        String    e = String((const char *) (f["material"] | "")) + " " + (const char *) (f["kolor"] | "") + " " +
                   (g >= 1000 ? String(g / 1000.0f, 1) + " kg" : String(g) + " g") + (g < 500 ? " zamów" : "");
        e.trim();
        if (text_w(u8g2_font_helvR14_te, "filament: " + fil + "  ·  " + e) > 744) break;
        fil += (fil.length() ? "  ·  " : "") + e;
    }
    if (fil.length()) text(28, 420, u8g2_font_helvR14_te, "filament: " + fil);
    if (po) text(28, 455, u8g2_font_helvB14_te, String(po) + " po terminie");
    text(800 - 28 - text_w(u8g2_font_helvR12_te, hhmm(now)), 455, u8g2_font_helvR12_te, hhmm(now));
}

static void screen_alarm(const Machine &m, long now)
{
    display.fillScreen(GxEPD_BLACK);
    header("[r] " + model_name(m.model, m.name) + "  ·  " + (m.state == "pauza" ? "PAUZA" : "ALARM"), hhmm(now), true);
    { const String t = m.kod.length() ? m.kod : state_label(m); text(28, 200, big(t, u8g2_font_logisoso58_tf), t, true); }
    text(28, 270, u8g2_font_helvR24_te, m.state == "pauza" ? "Maszyna czeka. Podejdź i wznów z ekranu." : "Podejdź do maszyny.", true);
    String s = m.file.length() ? m.file + "  ·  " + String(m.progress) + "%" : String(m.progress) + "%";
    text(28, 330, u8g2_font_helvR18_te, s + "  ·  nic nie jest stracone", true);
}

static void screen_message(const String &l1, const String &l2)
{
    header("[r] DESK", "");
    text(28, 220, big(l1, u8g2_font_logisoso42_tf), l1);
    text(28, 280, u8g2_font_helvR18_te, l2);
}

// ------------------------------------------------------------------ zasilanie

static int battery_pct()
{
#ifdef BATT_PIN
    const float v = analogReadMilliVolts(BATT_PIN) * 2 / 1000.f;   // dzielnik 1:2
    return constrain(int((v - 3.3f) / (4.15f - 3.3f) * 100), 0, 100);
#else
    return -1;
#endif
}

static void led(bool on)
{
#ifdef LED_PIN
    gpio_hold_dis(gpio_num_t(LED_PIN));
    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, on);
    gpio_hold_en(gpio_num_t(LED_PIN));   // świeci także w uśpieniu
    gpio_deep_sleep_hold_en();
#endif
}

static void sleep_for(uint32_t s)
{
    display.hibernate();
    WiFi.disconnect(true);
    esp_deep_sleep(uint64_t(s) * 1000000ULL);
}

static uint32_t fnv(const String &s)
{
    uint32_t h = 2166136261u;
    for (size_t i = 0; i < s.length(); ++i) h = (h ^ uint8_t(s[i])) * 16777619u;
    return h;
}

// ------------------------------------------------------------------ start

void setup()
{
    Serial.begin(115200);
    setenv("TZ", TZ_PL, 1);
    tzset();

    // dwa resety w ciągu 5 s = formularz konfiguracji
    const bool cold = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_UNDEFINED;
    bool       force_portal = false;
    if (cold) {
        force_portal = ++rtc_resets >= 2;
        if (force_portal) rtc_resets = 0;
    }

    SPI.begin(EPD_SCK, -1, EPD_MOSI, EPD_CS);
    display.init(115200, cold, 2, false);
    display.setRotation(0);
    u8.begin(display);

    load_cfg();
    if (force_portal) {
        display.setFullWindow();
        display.firstPage();
        do { display.fillScreen(GxEPD_WHITE); screen_message("KONFIGURACJA", "Połącz telefon z siecią revo-desk-… i wpisz Wi-Fi."); } while (display.nextPage());
        rtc_last_hash = 0;
    }
    if (cold && !force_portal) {
        delay(5000);           // okno na drugi reset
        rtc_resets = 0;
    }
    portal(force_portal);

    if (cfg_hub.isEmpty()) {
        cfg_hub = find_hub();
        if (cfg_hub.length()) save_cfg();
    }
    if (cfg_hub.length() && cfg_key.isEmpty()) {
        String body;
        JsonDocument d;
        if (http_get("http://" + cfg_hub + "/revo/sesja/klucz-slicer", body) && !deserializeJson(d, body) && d["klucz"].is<const char *>()) {
            cfg_key = (const char *) d["klucz"];
            save_cfg();
        }
    }

    String       body;
    JsonDocument doc;
    const bool   ok = cfg_hub.length() && http_get("http://" + cfg_hub + "/revo/sesja/desk?k=" + cfg_key, body) && !deserializeJson(doc, body);

    Machine ms[8];
    int     n = 0;
    long    now = doc["teraz"] | 0L;
    if (now > 0) {
        timeval tv{now, 0};
        settimeofday(&tv, nullptr);
    }
    String known;
    for (JsonObject m : doc["maszyny"].as<JsonArray>()) {
        const String id = (const char *) (m["machine_id"] | "");
        known += (known.length() ? "," : "") + id;
        if (n >= 8 || !shown(id)) continue;
        Machine &x = ms[n++];
        x.name     = id;
        x.state    = (const char *) (m["state"] | "");
        x.file     = (const char *) (m["plik"] | "");
        x.kod      = (const char *) (m["kod"] | "");
        x.material = (const char *) (m["material"] | "");
        x.progress = m["postep"] | 0;
        x.end      = m["koniec"] | 0L;
        x.layer    = m["warstwa"] | -1;
        x.layers   = m["warstw"] | -1;
        x.nozzle   = m["dysza_c"] | 0;
        x.bed      = m["stol_c"] | 0;
        x.pickup   = m["czeka_na_odbior"] | false;
        x.offline  = m["offline"] | false;
        x.own      = true;
        x.model    = (const char *) (m["model"] | "");
    }

    if (ok && known.length() && known != cfg_known) {   // nowa lista do wyboru w portalu
        cfg_known = known;
        save_cfg();
    }

    // wybór ekranu: alarm przejmuje, inaczej rotacja flota → najbliżej końca → Mission
    int alarm = -1, soonest = -1;
    bool printing = false;
    for (int i = 0; i < n; ++i) {
        if (alarm < 0 && alarm_state(ms[i])) alarm = i;
        if (ms[i].end > now && (soonest < 0 || ms[i].end < ms[soonest].end)) soonest = i;
        printing |= ms[i].state == "drukowanie" || ms[i].state == "nagrzewanie";
    }
    int screen = alarm >= 0 ? 9 : int(rtc_screen++ % 3);
    if (screen == 1 && soonest < 0) screen = 2;
    if (screen == 2 && !doc["mission"].is<JsonObject>()) screen = 0;

    const String key = String(ok) + ":" + screen + ":" + body.substring(0, 2000) + (screen == 9 ? "" : hhmm(now));
    const uint32_t h = fnv(key);
    if (h != rtc_last_hash) {
        rtc_last_hash = h;
        display.setFullWindow();
        display.firstPage();
        do {
            display.fillScreen(GxEPD_WHITE);
            if (!ok)
                screen_message(cfg_hub.isEmpty() ? "SZUKAM HUBA" : "BRAK POŁĄCZENIA",
                               cfg_hub.isEmpty() ? "Nie znalazłem Revona w tej sieci." : "Hub " + cfg_hub + " nie odpowiada.");
            else if (n == 0 && screen != 2) screen_message("BRAK DRUKAREK", cfg_sel.length() ? "Żadna z wybranych nie odpowiada. Zmień wybór: 2× reset." : "Hub nie zgłasza żadnej maszyny.");
            else if (screen == 9) screen_alarm(ms[alarm], now);
            else if (screen == 0) screen_fleet(ms, n, now);
            else if (screen == 1) screen_one(ms[soonest], now);
            else screen_mission(doc["mission"].as<JsonObject>(), now);
            const int b = battery_pct();
            if (b >= 0 && b < 15 && screen != 9) text(28, 470, u8g2_font_helvB10_te, "bateria " + String(b) + "% · podłącz USB-C");
        } while (display.nextPage());
    }
    led(alarm >= 0);
    sleep_for(alarm >= 0 || printing ? SLEEP_ACTIVE_S : SLEEP_IDLE_S);
}

void loop() {}
