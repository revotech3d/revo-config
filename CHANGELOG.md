# Historia zmian

Każde wydanie na GitHubie ma ten sam opis w zakładce Releases.

## Jak wydajemy (linie maszyn)
- Rozwój na `main`. Wydanie = scalenie `main` do gałęzi linii (`belt` albo `stol`) i tag na tej gałęzi.
- Tytuł wydania: Belt `vX.Y.Z_belt`, maszyny standardowe (sztywny stół) `vX.Y.Z` bez dopisku. Tag (dla Moonrakera): Belt `vX.Y.Z`, standard `vX.Y.Z.1` (Moonraker nie przyjmuje dopisków w tagu). Gałąź standardu nazywa się `stol`.
- Maszyna pobiera wyłącznie ze swojej gałęzi (`revo-aktualizacje.conf`), więc linie się nie mieszają.
- Każde wydanie ma opis zmian (Nowe / Zmiany / Aktualizacja).
- **Po każdym wydaniu** dopisujemy wersję do „Historii wersji” na revo3d.pl/revo-os (język dla klienta, bez szczegółów technicznych), a nowe funkcje do sekcji „Nowe w ostatnich wersjach”.

## Revo OS 1.6.15 (all machines)
**New**
- Live print settings that stay until the end of the print: acceleration, fan, speed and flow per feature (outer wall, inner wall, infill, top, bridges, overhangs, supports), plus nozzle and bed temperature and corner smoothing. Set them in Revo Panel under "Until the end of the print"; settings from the G-code no longer override them.
- Pause at a chosen layer, set during the print.
- A log of live changes made during the print.
- `REVO_SHAPER_MAP_SHOW` prints the stored zonal input shaper map.

**Changes**
- Cancel works while the printer is heating: it no longer waits for the target temperature.
- Revon Belt template: square corner velocity 8, arc resolution 0.5 mm.

## Revo OS 1.6.14 (all machines)
**Changes**
- Saving a calibration tells you on the screen and in Revo Panel that the machine restarts, and confirms when it is back.

## Revo OS 1.6.13 (all machines)
**Changes**
- Motor calibration is shown on the machine screen and in Revo Panel while it runs.

## Revo OS 1.6.12 (all machines)
**New**
- Motor tuning: the accelerometer measures how evenly each XY motor turns and the driver settings are tuned for the smoothest motion (REVO_MOTION_TUNE, and a step in the machine test before the resonance map).

**Update**
- Security updates.

## Revo OS 1.6.11 (all machines)

_2026-12-05_

### New
- **Spool description in Revo Panel**: manufacturer, batch, production date, roll number and notes for the spool on the machine. The description goes into every print report; with an NFC tag it follows the spool to another machine.
- **[r]evo Mission → Quality**: defective parts from part removal grouped by spool, batch and preset, against the same material on the machine. A clearly worse spool, batch or preset is flagged, with a better preset when there is one. The manager can approve the better preset; [r]evo Slicer then offers it, and Quality shows the defect rate before and after the change.
- **Witness bar result**: the print report has a WITNESS BAR RESULT button. The breaking force goes into the report and its checksum, with the strength in MPa.
- **Batch passport in the order report**: for every print the preset, layer height, filament with batch and roll, and the witness bar result.
- **[r]evo Desk**: support for the e-paper desk module (fleet, print closest to the end, Mission queue with filament stock, alarm).

### Update
- Needs agent 1.9.56, which installs with this update.

## Revo OS 1.6.10 (Belt)

_2026-12-04_

### New
- **Belt height check after every advance**: at the start of a print, after the bed mesh, the probe measures two points on the clean belt 15 mm behind the print. After every belt advance it measures them again and scans the mesh under the print again, so a belt that rises behind the print after the advance is corrected point by point. A change larger than `variable_belt_zcheck_max` (0.5 mm) pauses the print with REVO-0104 (belt lifted by a stiff part, creased or slack). The console shows the change after every advance. Off: `variable_belt_zcheck: False` in `_REVO_CFG`.

### Changes
- **Mainsail: larger current print panel**: bigger values (time, layer, estimates), a thicker progress bar and a larger progress ring, readable from a distance.
- **Revo Panel in [r]evo Slicer no longer shows “No connection”** after the slicer window was in the background: when the page's timers were paused (macOS App Nap) the panel refreshes at once instead of reporting a lost connection.

## Revo OS 1.6.9 (all machines)

_2026-12-02_

### Changes
- **Revo Panel shows what the machine is doing outside a print**: during the machine test, a resonance measurement, bed probing or a calibration the dashboard no longer says READY. The state turns blue and says what is going on – RESONANCE MEASUREMENT, BED MEASUREMENT, CALIBRATION, MACHINE TEST or WORKING – with the latest step from the console (for example “Testing frequency 64 Hz”).

## Revo OS 1.6.8 (all machines)

_2026-12-02_

### Changes
- **Resonance map 5×5 by default**: 25 points, closer to the edges (8% instead of 15%), where the belt frequency changes fastest – a denser grid for position-dependent input shaping. For periodic service set `variable_resonance_points: 9` (3×3). The full machine test takes about 1.5–2 h.
- The mechanics report fits 25 points on the map.
- **Resonances measured with the Cartographer accelerometer** (templates): the ADXL345 on the Cartographer board sits low, next to the nozzle, so it shows what the nozzle does; `[resonance_tester] accel_chip: adxl345 cartographer`. The EBB36 accelerometer stays for comparison – it is mounted vertically, so without an `axes_map` its Y reading is the vertical axis. Installed machines get this at service.

## Revo OS 1.6.7 (all machines)

_2026-12-02_

### New
- **Machine test measures the mechanics**: three new steps. A resonance map – the head shakes in X and Y at 25 points of the bed (5×5, closer to the edges where the frequency changes fastest; 9 points = 3×3 for periodic service, `variable_resonance_points` in `_REVO_CFG`) and the accelerometer measures each one, because belts get longer or shorter as the head moves and the natural frequency changes across the bed. The nozzle heater model (MPC_CALIBRATE) on machines with MPC. The bed mesh on the heated bed, with a flatness limit (`variable_mesh_max_range`, 1.0 mm). At the end the test asks whether to save the new MPC calibration; the machine restarts after the test.
- **Vibration compensation that follows the head** (needs Revo Kalico with `SET_INPUT_SHAPER_MAP`): the agent turns the resonance map into a 5×5 (or 3×3) grid of input shaper frequencies, loads it into Kalico and keeps it in `revo_shaper_map`; Revo OS loads it again after every restart. Near the edges of the bed, where the belts are shorter or longer, the shaper is tuned to the frequency measured there.
- **Machine mechanics report** in Revo Panel (machine test → MECHANICS REPORT): resonance map per axis with the best input shaper frequency at each point and the spread across the bed, bed mesh heat map, MPC values. Printable as PDF for the customer. The Revo agent analyses the measurement and sends the report to Revotech.

### Changes
- **Machine templates**: the Revon 600 nozzle now uses MPC like the Belt (estimated values until the machine test calibrates them). Both templates get a nozzle `[verify_heater extruder]` with a wider tolerance, so quick changes of the target temperature do not trigger a heating error.

### Update
- Machines already installed keep their printer.cfg: MPC and `verify_heater` for the nozzle are added by service.

## Revo OS 1.6.6 (all machines)

_2026-12-01_

### Security
- **Moonraker trusts only the machine itself**: the installer now sets `trusted_clients` to 127.0.0.1 / ::1. From the network the machine is reached only through nginx – Revo Panel, Mainsail with its password and the slicer with the API key. Before, a fresh install kept Mainsail's default and trusted the whole local network, so anyone on the customer's network could control the printer directly on port 7125.

## Revo OS 1.6.5 (all machines)

_2026-11-25_

### New
- **Revo Panel in 7 languages**: English (default), Polish, German, French, Spanish, Italian and Czech – pick the language in the top bar; each browser remembers its choice. Texts not yet translated show in English.
- **Documents and [r]evo Mission in the chosen language**: print reports, order sheet and order report, labels, the machine test protocol and the Mission page (orders, queue, clients, shops) follow the panel language, dates and numbers included. In Polish the documents stay bilingual (Polish / English) as before.

### Changes
- **Revo Panel – lights**: the light switch moved from next to START PRINT to a bulb in the top bar (yellow when the light is on); tapping LIGHT on the machine drawing switches it too. START PRINT now takes the whole width.

## Revo OS 1.6.4 (all machines)

_2026-11-25_

### Fixes
- **Revo Panel bottom bar**: Mission now has its icon like the other items and opens the Mission page again (the tap was taken by the tab switch and did nothing).

## Revo OS 1.6.3 (all machines)

_2026-11-20_

### New
- **[r]evo Mission → Queue → FARM**: make one machine the hub and give every machine of the farm the same farm key – the hub sends queued prints to free machines of the Fleet list with the right material, and the good parts come back to the order. A queued print can be limited to one machine. Prints start remotely only on machines whose plate the operator confirmed clear. Needs Revo agent 1.9.47 and screen 1.4.93.

## Revo OS 1.6.2 (all machines)

_2026-11-20_

### New
- **QR codes verify online**: scanning the QR on a report or label opens revo3d.pl and shows whether the report is authentic. Settings in History → PRINT REPORTS → COMPANY ON REPORTS (on by default; the part name only if you allow it).
- **Order report** in [r]evo Mission: items with ordered and good quantities and every print report with its QR code and checksum – one document for the client.
- **SEND TO REVOTECH SERVICE** on the full report sends it with your note to Revotech service.
- Needs Revo agent 1.9.46.

## Revo OS 1.6.1 (all machines)

_2026-11-20_

### New
- **[r]evo Mission – messages on an order**: internal notes for the team with @name, e-mails to the client from your company mailbox with templates (order received, due date, ready), client replies back in the order. The client card shows a timeline of messages across orders.
- **Shift handover note** at the top of [r]evo Mission and on the machine screen.
- **Mission → Shops → E-mail**: company mailbox (SMTP for sending, IMAP for replies), template language, test e-mail. Needs Revo agent 1.9.45 and screen 1.4.92.

## Revo OS 1.6.0 (all machines)

_2026-11-20_

### New
- **[r]evo Mission → Shops**: connect Base.com (BaseLinker) with the API token, choose which order status the machine takes and which status it sets when the order is ready, and map SKUs to parts and G-code files. Orders from Allegro, WooCommerce, Shopify and other shops in Base.com appear as [r]evo Mission orders with the client.
- **Notifications**: up to 5 webhook addresses (Make, Zapier, n8n, Slack, Discord) for print finished, paused, failed, order ready and new shop order, with a test button.
- Manager only. Needs Revo agent 1.9.44.

## Revo OS 1.5.9 (all machines)

_2026-11-20_

### New
- **[r]evo Mission in Revo Panel** (MISSION button): orders, print queue and clients on the machine, without cloud. An order has a client, automatic or own number, client PO, due date, label mode, notes and items (part, quantity, material, G-code file); progress counts the good parts confirmed on the screen. From an item you queue its prints; the queue can be reordered and the next print started from the panel or the machine screen. Option: the next print only after part removal is confirmed.
- **Order sheet** – A4 to start production: items with a "ready ___ / n" field, planned prints from the queue, machine time and filament from the files, material to prepare with 10% reserve, client contact, notes, signatures and a QR code that opens the order.
- Reports, labels and order sheets are reachable from the order. Needs Revo agent 1.9.43 and screen 1.4.91.

## Revo OS 1.5.8 (all machines)

_2026-11-20_

### New
- **Labels with a QR code** – Revo Panel → History → PRINT REPORTS → LABELS: a batch label for the box and/or one label per part, for the label printer you have on your computer – Dymo LabelWriter (89×36, 57×32), Brother QL (62×40, 54×17), Zebra / TSC / Xprinter / Munbyn / Rollo (102×51, 50×30) and the 100×150 shipping label. Part name, quantity or part number, parameter pill (layer height, infill, walls, material), date and report number. The QR code opens and verifies the print report. The chosen printer and mode are remembered.
- Reports show the print settings from the slicer file (process profile, print sequence, walls, infill, top/bottom layers, supports, outer wall speed) and, in the full report, the filament profile (temperatures, flow ratio, pressure advance, max volumetric speed). The report for the recipient fits one A4 page.
- Needs Revo agent 1.9.42.

## Revo OS 1.5.7 (all machines)

_2026-11-20_

### New
- **Print reports** – Revo Panel → History → PRINT REPORTS lists every print with its report number, quantity confirmed on the screen and status. BASIC opens the report for the parts' recipient (operator shown as an internal ID, no costs or machine data), FULL the internal report for the operator and service (camera photos, pauses, filament runout and waiting time, door openings, temperature curves, cooling and part removal, events, machine state). Both print on A4 or save as PDF from the browser and carry a QR code and the report's SHA-256 checksum.
- **Company on reports** – company name, address, VAT ID, contact and own logo (PNG, JPEG or SVG); without a logo reports carry the revo3d logo. Manager only.
- Needs Revo agent 1.9.41 and screen 1.4.90 (part removal confirmation).

## Revo OS 1.5.6 (all machines)

_2026-11-20_

### New
- **Revo Panel → Fleet** – all the client's Revon machines in this network in one view: number, model, nozzle, state (ready, printing with progress, paused, error) and Revo OS version, with OPEN to go to that machine's own Revo Panel. SEARCH THE NETWORK finds Revon machines in the local network; the manager adds or removes them (or types an IP address). Only each machine's public card is shown – files and controls stay behind that machine's login. Needs Revo agent 1.9.38.

## Revo OS 1.5.5 (all machines)

_2026-11-20_

### New
- **Inline filament dryer** – a heated chamber the filament passes through right before the extruder. PRINT_START sets its temperature from the material sent by [r]evo Slicer (PLA 45, PETG 60, ABS/ASA 70, PA/PC 80, TPU 50 °C; a family such as PA-CF uses its base; an unknown material is not dried), never above the heater's limit minus 5 °C. It keeps heating after the print (the next one usually uses the same spool) and turns off after 10 min without printing. By hand: `REVO_DRYER MATERIAL=PETG`, `TEMP=60` or `OFF=1`. Needs a `[heater_generic]` and `dryer` in `_REVO_CFG`; without them nothing happens.
- **Chamber air: filter, cold air in, warm air out** – PRINT_START picks the mode for the material: PLA, PETG, TPU and PVA keep the chamber below their limit (35–45 °C) with intake and exhaust fans that ramp up smoothly above it (full speed 5 °C over); ABS, ASA, PC, PA and PP keep the warm chamber with intake and exhaust off and the HEPA + carbon filter on; anything else runs the filter at 50 % and cools only above 50 °C. After the print the filter cleans the air for 10 more minutes, then everything turns off. By hand: `REVO_AIR MATERIAL=PLA` or `OFF=1`. Fans that are not configured are skipped.
- Machine templates: PRINT_START calls both, and commented blocks show the dryer heater and the three fans to fill in after fitting.

## Revo OS 1.5.4 (all machines)

_2026-11-19_

### New
- **Machine test ends with ORBITA** – the last steps of REVO_SELFTEST are the ORBITA load test (3 rounds, all axes at once) and a motor temperature check. Before and after ORBITA the probe measures Z at the same spot: more than 0.05 mm of drift fails the step (lost Z steps). During ORBITA the motor drivers are sampled for TMC warnings (over-temperature pre-warning, short to ground and the like); any warning fails the step and is named in the result. The test now takes about 25–35 min.
- **Test report for signature** – Revo Panel → Machine test → REPORT opens a printable report (Polish / English): machine, machine ID, Revo OS version, verdict, every step with its result and details, the ORBITA result, notes and signature fields for Revotech and the client.
- `REVO_TEST_ORBITA` reports TMC driver warnings in the console at the end; `HOME=0` skips its own homing (used by the machine test).

### Changes
- **Revon Belt template = the Revotech Belt as it runs now**: all four Z motors 17HS19-2004S1 with a 10:1 gearbox at 0.4 A, no hold current, spreadCycle; Z front left on socket S5 and front right on S6; `max_z_velocity` 15, `max_z_accel` 50; X/Y autotune in performance (spreadCycle) with `driver_SGT: -2` on X; belt `rotation_distance` 14.56 from BELT_CALIBRATE; belt PID heating with the Revotech Belt values and the gentle `verify_heater`. Applies to new installations.

### Fixes
- Test of the Belt template's PRINT_START brought up to date with 1.4.95 (the nozzle heats during the mesh scan).

## Revo OS 1.5.3 (all machines)

_2026-11-19_

### New
- **ORBITA service load test** – `REVO_TEST_ORBITA [RUNDY=1..3]` moves all axes at once without heating or filament: tilted orbits, a climbing spiral, transfer orbits, a figure eight and a helix down, all as G2/G3 arcs with Z moving along the arc; on a Belt with the Belt module on, belt manoeuvres too. Ends with a spiral re-entry, a gantry bow and G28 XY. Rounds at 100 / 200 / 300 mm/s (never above the machine limit). The geometry comes from the machine's axes and every Z change is spread over the arcs so Z stays under 80 % of `max_z_velocity` and XY never slows down for Z. Needs `[gcode_arcs]` (both machine templates have it). Run it at the machine; stop with E-STOP.

## Revo OS 1.5.2 (all machines)

_2026-11-17_

### New
- **Revo Panel telemetry: live speed and flow** – while printing, TELEMETRY shows the toolhead speed (mm/s) and the volumetric flow (mm³/s), refreshed every second.

### Fixes
- **Revon Belt template: Z, Z1, Z3 back in stealthChop** – at 48 V the small 0.4 A Z motors were loud, vibrated and jumped in spreadCycle. stealthChop with the lowered run and hold current keeps them quiet and cool; Z2 (2 A motor) stays in spreadCycle. Applies to new installations; the Revotech Belt got it in printer.cfg.

## Revo OS 1.5.1 (all machines)

_2026-11-17_

### Fixes
- **Revon Belt template: Z motors in spreadCycle** – in stealthChop the Z motors overheated. `stealthchop_threshold` is left out: in Kalico 0 still keeps stealthChop at standstill. Applies to new installations; the Revotech Belt got it in printer.cfg.

## Revo OS 1.5.0 (all machines)

_2026-11-17_

### Fixes
- **Revon Belt template: Z motors no longer energised all the time** – `idle_timeout` was 991800 s (11.5 days), so the Z motors held current non-stop and overheated. Now after 15 min idle the heaters and motors go off (the gantry does not drop); during a pause they stay on so the print can resume. Z hold current 0.10 A (17HS13), Z2 (17HS19 with a 10:1 gearbox) 0.6 / 0.3 A, the same torque as the other corners. Applies to new installations; the Revotech Belt got it in printer.cfg.

## Revo OS 1.4.99 (all machines)

_2026-11-17_

### Changes
- **Revon Belt template: G28 with X/Y not homed first backs off 10 mm** in −X and −Y (pretend position for that move only), then homes – sensorless homing never starts pressed against the edge, which pressed the gantry. With X/Y homed, G28 starts from the middle as in 1.4.97.

## Revo OS 1.4.98 (all machines)

_2026-11-17_

### New
- **Emergency Z lift** – Revo Panel → Motion → EMERGENCY Z LIFT: LIFT Z +50 MM (with confirmation) raises the Z gantry by 50 mm also when the machine is not homed, e.g. the nozzle stuck in a part or after an E-STOP and restart (REVO_Z_UP DIST=…). Without homing it sets Z=0 for the move only and leaves Z unhomed afterwards; when homed, it stops at the Z limit. Not while printing.

## Revo OS 1.4.97 (all machines)

_2026-11-17_

### Fixes
- **Revon Belt template: sensorless X/Y homing from the edge** – when X and Y were already homed and the head stood at the edge (e.g. Y max after a print), G28 started against the edge and StallGuard did not feel the hit. G28 now first moves to the middle (and Z up to 10 mm when low), so the motor has a run-up; `min_home_dist: 15` backs off and homes again when a homing move stops after less than 15 mm. Applies to new installations; the Revotech Belt got it in printer.cfg.

## Revo OS 1.4.96 (all machines)

_2026-11-17_

### New
- **Revo Panel: TA-DAAM! when a print finishes** – a blinking green window with the Belt mode (e.g. SEQUENTIAL PRINT FINISHED) and how many pieces, plates or metres were made, with the sound as before. OK closes it.

## Revo OS 1.4.95 (all machines)

_2026-11-17_

### Changes
- **Revon Belt template: shorter print start** – CQGL in PRINT_START no longer parks (the head went up to Z30 and back down for nothing; CQGL from the screen still parks); the bed mesh scans only the area under the objects (BED_MESH_CALIBRATE ADAPTIVE=1, objects from the slicer); the nozzle heats to print temperature during the scan (Cartographer measures without touching) and waits where the scan ended, low over the print area; gantry leveling moves at 300 mm/s at Z5 (was 150 mm/s at Z8). Applies to new installations; running Belts get it in printer.cfg separately.

## Revo OS 1.4.94 (all machines)

_2026-11-17_

### Fixes
- **Revo Panel, Belt series: percent and REMAINING** – the panel took them from the file position, which means nothing when the file repeats one piece (e.g. piece 9 / 9 showed 20 % and 3 h 38 min left). Now they come from the pieces: done + the current one against the quantity, and the measured time per piece. With no limit (∞): SPOOL x % and the time until the spool is empty.
- **Revo Panel: the stage after PRINTING** only shows start steps – a leftover filament sensor message (Runout Detected) no longer sticks there.

## Revo OS 1.4.93 (all machines)

_2026-11-17_

### New
- **Belt series: end of the spool** – when the Revo agent sees the spool will not last for the next whole piece, plate or segment, the series is set to end after the current one, so only full units are made (REVO-0204, FLAT_BELT_SPOOL_LOW). A question on the screen and in the Revo Panel offers FINISH (default, also with no answer) or NEW SPOOL: the machine then pauses after the current unit (REVO-0205), the screen opens Filament, and after the spool change and RESUME the series continues with the previous quantity. A runout in the middle of a unit still pauses the print as before (REVO-0203).

## Revo OS 1.4.92 (all machines)

_2026-11-17_

### New
- **Revo Panel: filament against the Belt series** – the print bar shows FILAMENT x % and whether the spool lasts to the end of the series ("enough for the rest"), or how many pieces / plates / metres it covers and when to change the spool (highlighted). With no quantity limit (∞): how many pieces / plates / metres the loaded spool is enough for and when it runs out. Based on the spool kept by the Revo agent and the filament per unit from the file.

## Revo OS 1.4.91 (all machines)

_2026-11-17_

### Changes
- **Machine templates: the filament sensor no longer writes "Runout Detected" / "Insert Detected" to the display message** – the message stayed on the print screen after resuming. The REVO-0203 alarm stays. Applies to new installations; running machines get it in printer.cfg separately.

## Revo OS 1.4.90 (all machines)

_2026-11-17_

### Changes
- **Motion → LIMITS is a hard limit** – the slicer sends its own acceleration for every feature (SET_VELOCITY_LIMIT ACCEL=…, M204), which used to overwrite a value set in the Revo Panel at once. A limit set in the panel (REVO_LIMIT) now caps every value from the print file: max velocity, max acceleration, square corner velocity; a set minimum cruise ratio replaces the file's value. Lower values from the file still apply. 🔒 MAX next to the value shows a limit is set. RESET TO MACHINE CONFIG removes it; a machine restart too.

### Update
- Klipper restarts after the update (new macros in revo/revo.cfg).

## Revo OS 1.4.89 (all machines)

_2026-11-17_

### Changes
- **Belt quantity in the Revo Panel print bar is easier to read** – labelled "PIECES TO PRINT" (PLATES / LENGTH TO PRINT), the number shows its unit ("10 PIECES", "1.20 M"), "∞ NO LIMIT" is highlighted when active and "STOP AFTER THIS PIECE" says what it does. The control has its own row.

## Revo OS 1.4.88 (all machines)

_2026-11-17_

### New
- **Start sequence block in the Revo Panel** – while the print is starting (clearing the belt, heating the belt/bed, homing and leveling the gantry, measuring the bed, heating the nozzle) a separate block above the print bar lists the steps: done ✓, current ▶ with temperature now → target and time in this step, next ○. It disappears when the actual print begins.
- **Heater power in the temperature hexagons** – a second, inner ring of red dots in the NOZZLE and BELT/BED hexagons shows how much power the heater is using right now (0–100 %).

## Revo OS 1.4.87 (all machines)

_2026-11-17_

### Changes
- **Revo Panel file library: Belt mode in its own column** – SEQUENTIAL · 10 PCS, PLATES, LONG PARTS, ENDLESS are shown in a BELT MODE column next to the name instead of at the end of a long file name, where they were cut off. The column is hidden on machines without the Belt module.

## Revo OS 1.4.86 (all machines)

_2026-11-17_

### New
- **Print speed and flow in the Revo Panel print bar** – SPEED − / + in 10 % steps and 100 % (M220), FLOW − / + in 1 % steps (M221), like Fine Tuning on the machine screen.
- **Motion → LIMITS** – max velocity, max acceleration, minimum cruise ratio and square corner velocity: current value, a field and SET (SET_VELOCITY_LIMIT), also during a print; RESET TO MACHINE CONFIG. Changes last until the machine restarts.

## Revo OS 1.4.85 (all machines)

_2026-11-17_

### New
- **Change the quantity during a belt print in Revo Panel** – − / + / ∞ and FINISH AFTER PIECE (PLATE, SEGMENT) in the print bar, the same as on the machine screen.
- **Start stages visible** – PRINT_START reports what the machine is doing: clearing the belt, heating the belt / bed, homing and leveling the gantry, measuring the bed, heating the nozzle; shown in the Revo Panel print bar and on the machine screen. Machines already in use get it with the next printer.cfg service update.

## Revo OS 1.4.84 (all machines)

_2026-11-17_

### New
- **Belt mode in the Revo Panel print bar** – during a belt print: the mode (SEQUENTIAL, PLATES, LONG PARTS, ENDLESS, FIXED BED), which piece / plate / segment is printing out of how many (e.g. PIECE 4 / 10), how many are done, the measured time per piece and when the series will be ready; Endless shows the metres printed.

## Revo OS 1.4.83 (all machines)

_2026-11-17_

### Changes
- **Bigger print bar on the Revo Panel dashboard** – larger preview, file name (21 px), percent (44 px), thicker progress bar, larger remaining / elapsed / layer and bigger PAUSE / CANCEL buttons.

## Revo OS 1.4.82 (all machines)

_2026-11-17_

### Changes
- **Revo Panel telemetry shows the target temperature** – NOZZLE TEMP and BELT / BED show "now→target" (e.g. 136→150°) while heating, and the field next to them shows the current target ("target 150°C"); before, the target was not visible anywhere.

## Revo OS 1.4.81 (all machines)

_2026-11-17_

### Changes
- **Revo Panel alarm: loud at first, then reminders** – for an error, pause or question from the machine the bell rings loudly for 10 s, then a 2-second bell every 5 s (up to 10 minutes) until someone clicks in the panel or the window closes; after a click a short reminder once a minute while the window stays open. Plays evenly also in a background tab.

## Revo OS 1.4.80 (all machines)

_2026-11-17_

### Changes
- Error codes recognise the English machine messages (chamber temperature, PIN reset, machine locked).
- Machine screen 1.4.72: a pause for a question (e.g. REVO-0101) no longer opens the Filament screen – only a filament sensor pause does; the Filament screen fits above the bottom bar. Revo agent 1.9.33: operator messages in English.

## Revo OS 1.4.79 (all machines)

_2026-11-17_

### Changes
- **Sounds in Safari keep working** – Safari (and sometimes Chrome) puts the page sound to sleep after it plays or when the tab is in the background; Revo Panel now wakes it before every sound instead of staying silent.

## Revo OS 1.4.78 (all machines)

_2026-11-17_

### Changes
- **A question from the machine (e.g. REVO-0101) also rings the bell** – a little lower than for an error – for up to 10 s or until a click on the panel, because the print waits for the answer.
- Revo Panel tries to turn the sound on as soon as the page opens (browsers allow it on sites used often); otherwise "SOUND OFF · CLICK" pulses in the header until one click on the page.

## Revo OS 1.4.77 (all machines)

_2026-11-17_

### New
- **Revo Panel rings a bell for errors and pauses** – a double bell strike every 1.25 s for up to 10 s, or until the first click or key press on the panel page. It plays evenly also in a background tab.
- **The browser tab blinks until you come back to it** – the title alternates with the message and the tab icon turns red with "!", also when the tab is in the background.

## Revo OS 1.4.76 (all machines)

_2026-11-17_

### New
- **Revo Panel: mute button next to the power button** – a speaker icon (amber with a cross when muted); one click mutes or turns the sounds back on (with a short test sound). The setting is remembered in this browser.
- "Mute sounds" also in the error, pause and question window, because the window covers the rest of the panel.

## Revo OS 1.4.75 (all machines)

_2026-11-17_

### Changes
- **Revo Panel keeps the connection in a background tab** – it checks the machine every 2 s also when its tab is in the background.
- **No more "reconnecting" after returning to the tab or waking the computer** – the panel asks the machine at once and waits 10 s for the network before it shows the bar.
- **After a reconnect the data refreshes in place, without reloading the page**; the page reloads only when the machine has a new panel version.

## Revo OS 1.4.74 (all machines)

_2026-11-17_

### New
- **Revo Panel: a different sound for each kind of message** – error: two sharp falling triples; pause: falling ding-dong; question from the machine: two rising tones; print finished: short rising fanfare; print cancelled: two low falling tones. While an error, pause or question window stays open, its sound repeats every minute.
- **Sounds and windows also in a background tab** – the panel keeps checking the machine every 2 s when its tab is in the background (the browser no longer slows it down to once a minute).
- "SOUND OFF · CLICK" in the header until the browser allows sound (one click anywhere on the page).

## Revo OS 1.4.73 (all machines)

_2026-11-17_

### New
- **Revo Panel never hides a pause or an error** – every pause, print error and machine stop opens a window on top with the reason (e.g. REVO-0203 "Filament ran out or is stuck" from the filament sensor), also when the panel is opened after it happened. Several errors queue up, each until OK, with the count of waiting ones.
- **Last machine message in the header** on every tab (errors in red, information in blue); a click opens the console.
- A question from the machine can be put off with "Later – remind me in a minute" instead of being hidden for good.
- Error code REVO-0203 (filament ran out or is stuck) in the error list.
- Machine screen 1.4.69: errors queue up, each until OK; filament runout pause shows REVO-0203.

## Revo OS 1.4.72 (all machines)

_2026-11-17_

### New
- **Revo Panel shows every machine error on top** – REVO-coded errors (e.g. REVO-0501 "Chamber door is open") and plain machine errors: red header ERROR · CHECK THE MACHINE, the code with a link to the error list, the message and what to do. The window stays until OK.
- Machine screen 1.4.68: every error and warning in the Revo OS window on top, stays until OK.

## Revo OS 1.4.71 (all machines)

_2026-11-17_

### New
- **Revo Panel shows questions from the machine** – e.g. REVO-0101 "File prepared for nozzle 0.4 – Installed nozzle is 0.6. Print anyway?": the same window as on the machine screen (code, question, what to do) with the answers; the answer goes to the machine. The window closes by itself when the question is answered on the machine.
- Machine screen 1.4.65–1.4.67: the question stays on the screen when a print pauses, messages stay until tapped, questions in the Revo OS look.

## Revo OS 1.4.70 (all machines)

_2026-11-16_

### New
- **Revo Panel: power button in the top-right corner** (like the machine screen 1.4.60): SHUT DOWN MACHINE / RESTART, each with a confirmation. Not available while printing.

## Revo OS 1.4.69 (all machines)

_2026-11-16_

### Changes
- **E-STOP: hold for 1 second** (was 3 seconds) – on the machine screen (home screen, Move screen) and in Revo Panel. Machine screen 1.4.59.
- Machine screen, Belt print modes: the print screen fits again with the bottom bar and E-STOP – the quantity row (− value + ∞, FINISH AFTER …) is one compact row; elapsed time is short ("9h 46m").

## Revo OS 1.4.68 (all machines)

_2026-11-16_

**One Revo OS for every machine.** Revon Belt and rigid-bed machines get the same version; the Belt module is a switch.

### New
- **Belt module switch**: `REVO_BELT_MODULE ENABLE=1|0` – in Service mode on the machine screen, in Revo Panel (service session) and remotely from the Revotech fleet panel. Kept across restarts (`revo_belt_module` in save_variables). On: Belt modes, belt controls and Eject. Off: rigid-bed printer; files sliced in a Belt mode stop with **REVO-0103**. Switching on needs the belt drive in printer.cfg; switching is refused while printing.
- Without a saved switch the machine keeps what `revo-maszyna.cfg` says (`machine_type`, or a belt drive set in `belt_stepper`).

### For rigid-bed machines (first update since 1.4.55)
- Filament sensor only reacts while a file prints; a pause made on a standing machine is cleared.
- Cancel always stops the print (heaters off and the file stopped first); a cold or unhomed machine cancels too.
- The nozzle check before the print asks again instead of cancelling.
- Nozzle change position on an unhomed machine: the head rises 30 mm after homing. Load / unload filament use the speed chosen on the screen.
- Machine-stop codes in Revo Panel (REVO-0801…0809), Revo Panel E-STOP held for 3 seconds.
- Machine template `maszyny/stol-600x600x600.cfg`: safer PAUSE / RESUME, PRINT_START heats the bed fully before gantry leveling and the mesh. Existing machines keep their own printer.cfg – copy these macros once (service).

## Revo OS 1.4.67 (Belt)

_2026-11-16_

### Changed
- **Revo Panel E-STOP: hold for 3 seconds**, the same as on the machine screen (was 1 second). The description says the hotend fan keeps cooling and that FULL RESTART on the machine screen brings the machine back.

## Revo OS 1.4.66 (Belt)

_2026-11-16_

### New
- **Machine-stop codes in Revo Panel**: REVO-0801 emergency stop, REVO-0802 temperature sensor, REVO-0803 board connection lost, REVO-0804 board overload, REVO-0805 motor driver, REVO-0806 move out of range, REVO-0807 configuration error, REVO-0808 firmware mismatch, REVO-0809 other stop – each with what happened, the usual causes and what to do. The same texts are on the machine screen (KlipperScreen 1.4.55) and on revo3d.pl/kody-bledow.

## Revo OS 1.4.65 (Belt)

_2026-11-16_

### Fix
- **The quantity chosen at the start is kept after a long warm-up**: the pieces, plates or metres chosen in the start window used to be dropped when heating and measuring took more than 10 minutes, and the print used the number from the file. PRINT_START now assigns the choice to the print it starts.
- Machine templates: TEST_SPEED works with the current Klipper limits (minimum cruise ratio), uses absolute moves and takes the SMALLPATTERNSIZE parameter.

## Revo OS 1.4.64 (Belt)

_2026-11-16_

### Fix
- **Nozzle check before the print asks again instead of cancelling**: when the file was sliced for another nozzle, the pause before homing no longer tries to lift Z on an unhomed machine (that error cancelled the print).
- **Bed at temperature before leveling and mesh**: PRINT_START heats the bed fully first, so gantry leveling and the bed mesh match the hot bed; the nozzle waits at 150 °C until the mesh is done, so it does not ooze on the bed.
- **Belt motor is powered before every belt move**: the belt step of the machine test and the eject between queued prints work right after the machine starts.
- Nozzle change position on an unhomed machine: the head rises 30 mm after homing.
- Load / unload filament use the speed chosen on the screen (30–300 mm/min).
- Machine templates: PARK in absolute mode; CLEAR_BELT buttons power the belt motor.

### Update (existing machines, once)
- `printer.cfg` keeps its own PAUSE, PRINT_START and PARK: copy them from `maszyny/belt.cfg` or `maszyny/stol-600x600x600.cfg` (the Revon Belt at Revotech is already updated).

## Revo OS 1.4.63 (Belt)

_2026-11-16_

### Fix
- **Filament sensor only reacts while a file prints**: loading, unloading or moving filament by hand outside a print no longer triggers a pause.
- **No pause is left behind without a print**: a pause made on a standing machine is cleared, so the next print can still be paused by the sensor or the screen, and RESUME never moves the head back to an old pause position.
- Machines set up from `maszyny/belt.cfg` or `maszyny/stol-600x600x600.cfg` also get safer PAUSE/RESUME macros (PAUSE does nothing outside a print, RESUME only resumes a paused print, the full 2.5 mm prime after resume) and PRINT_START clears any pause left over.

## Revo OS 1.4.62 (Belt)

_2026-11-15_

### Fix
- **Cancel always stops the print**: CANCEL_PRINT first switches the heaters off and stops the file, then parks. On a cold or unhomed machine the end routine no longer retracts or moves (that refused command used to leave the print running). A Belt print in a loop leaves no loop behind for the next file.
- Machines set up from `maszyny/belt.cfg` or `maszyny/stol-600x600x600.cfg` get the fix in their printer.cfg template; an existing printer.cfg keeps its own copy (the Revon Belt at Revotech is already updated).

## Revo OS 1.4.61 (Belt)

_2026-11-15_

### Fix
- Revo Panel: the pre-flight check shows the Belt mode, time per piece and for the whole series also for the first file selected.

## Revo OS 1.4.60 (Belt)

_2026-11-15_

### New
- **Belt mode in the file list**: Revo Panel shows the mode and quantity of every [r]evo Slicer file (e.g. SEQUENTIAL · 59 PCS, ENDLESS · 10.00 M) and, for a series, the time per piece and for the whole series.
- **Quantity before the start**: for Sequential, Plates and Endless the start window asks how many pieces or plates, or how many metres (0 = until stopped). `FLAT_BELT_NEXT TARGET=<n>` / `LENGTH=<m>` before the start replaces the target in the file.
- **Fixed bed with Eject in a series**: after each part the bed cools, the belt drops the part and the next one starts; the series no longer pushes the belt a second time.

## Revo OS 1.4.59 (Belt)

_2026-11-15_

### New
- **Belt print status on the printer screen**: the mode, pieces / plates done of the total, time per piece and time to the end; Endless shows the metres printed and the target length.
- **Change the quantity during the print**: `FLAT_BELT_SET_TARGET TARGET=<n>` (pieces, plates) or `LENGTH=<m>` (Endless), `0` = until stopped. Needs files from [r]evo Slicer 1.0.9 or later, which repeat the piece, plate or segment in a loop and report each finished one with `FLAT_BELT_UNIT_DONE`.
- **Eject after the print** (Fixed bed, [r]evo Slicer option Eject): `FLAT_BELT_EJECT WAIT=<s> BED_TEMP=<°C>` waits for the part to cool, then turns the belt once and drops it off the front.

### Update
- Set the belt length (one full turn, mm) in `_REVO_CFG` `variable_belt_length`; without it Eject asks to remove the part by hand.

## Revo OS 1.4.58 (Belt)

_2026-11-15_

### New
- **Plates and copies** from [r]evo Slicer: the screen counts plates (Plates mode) or pieces (Sequential with copies) as well as segments, e.g. "Plate 4 / 7"; `FLAT_BELT_INFO UNIT=segment|plate|piece`.
- **Finish after plate / piece** for prints that repeat until stopped.

## Revo OS 1.4.57 (Belt)

_2026-11-14_

### Changes
- **Finish after segment** now works: `FLAT_BELT_FINISH` did not find `[sdcard_loop]` on machines that have it and showed an alarm instead of ending the Endless print.

## Revo OS 1.4.56 (Belt)

_2026-11-14_

### New
- **Flat belt printing with [r]evo Slicer**: `BELT_ADVANCE DIST=…` moves the belt between objects (Sequential) and segments (Long parts), with a segment counter.
- **Endless printing**: `[sdcard_loop]` on the Belt; **Finish after segment** (`FLAT_BELT_FINISH`) ends the print with a complete segment.
- **Clean belt at start**: `FLAT_BELT_START` (in `PRINT_START`) resets the segment counter and clears the belt (`belt_clear_mm`, default 350 mm); after a queue eject it does not clear twice.
- **Belt calibration**: `BELT_CALIBRATE DIST=100` moves the belt and gives the new `rotation_distance` for the measured travel.
- **Screen**: segment counter, for Endless the belt length printed instead of percent and time left.

### Changes
- **Pause on the Belt** parks the toolhead at the rear, away from the parts the belt carried forward (`belt_park_rear`).

### Update (existing Belt machines, once)
- In `printer.cfg`: add `[sdcard_loop]`, call `FLAT_BELT_START` in `PRINT_START` (before `CQGL`), park at the rear in `PAUSE` – see `maszyny/belt.cfg`.
- In `revo-maszyna.cfg`: `variable_belt_stepper: 'belt_drives'`.

## Revo OS 1.4.55

### Changes
- One product name everywhere, also in Polish texts: **Revo Panel**.
- The panel upload hint lists **[r]evo Slicer and Orca Slicer**.
- Revo agent 1.9.30 (Revo Panel naming, correct version number).

## Revo OS 1.4.54

### Changes
- **Revo Panel – slicer connection**: the Slicer Link card shows the machine address and API key; [r]evo Slicer docks by itself (Main Launch Control → Dock), Orca Slicer is optional. The old installer commands were removed.
- **Screen keyboard** closes with a tap outside the text field; Report a problem, Wi-Fi and licence screens scroll so the whole keyboard fits.
- **Panel camera** is black and white; **telemetry** fits on one line (material name only).
- One product name everywhere: **Revo Panel**. "Other" material shows as OTHER, the spool card is in English, upload hints list [r]evo Slicer and Orca Slicer.

## Revo OS 1.4.53

_2026-11-12_

Wycofanie powiadomień na telefon (ntfy).

## Revo OS 1.4.52

_2026-11-12_

Wycofanie powiadomień na telefon (ntfy).

## Revo OS 1.4.51

_2026-11-12_

Powiadomienia na telefon (aplikacja ntfy): koniec wydruku, błędy z kodem REVO, kończący się filament. Włączasz w Panelu Revo → Serwis.

## Revo OS 1.4.50

_2026-11-12_

Nowa czynność serwisowa „wersja”; test automatycznej aktualizacji części systemowych.

## Revo OS 1.4.49

_2026-11-12_

Kody błędów REVO-xxxx: każdy znany komunikat ma kod, w Panelu kod otwiera instrukcję naprawy (revo3d.pl/kody-bledow).

## Revo OS 1.4.48

_2026-11-12_

Aktualizacje bez terminala: części systemowe (SSH, dziennik, optymalizacja, strażnik Wi-Fi, Panel) instalują się same po każdej aktualizacji Revo OS – tylko pliki podpisane przez Revotech. Jednorazowe włączenie: bash ~/revo-config/tools/zabezpiecz.sh

## Revo OS 1.4.47

_2026-11-12_

Panel Revo pilnuje połączenia: gdy maszyna nie odpowiada, widać czerwony pasek „łączę ponownie”, a po jej powrocie (np. po restarcie) strona sama się odświeża. Lista plików sama ponawia wczytywanie.

## Revo OS 1.4.46

_2026-11-12_

Timelapse znów działa (zdjęcia prosto z kamery), klatki na karcie zamiast w RAM – seria wydruków nie zapcha pamięci; sklejanie filmu z niskim priorytetem. Optymalizacja systemu: priorytet Klippera, stały takt procesora, +RAM. Włączenie: bash ~/revo-config/tools/zabezpiecz.sh i restart maszyny.

## Revo OS 1.4.45

_2026-11-12_

Panel Revo tylko po angielsku (bez przełącznika PL/EN), brakujące tłumaczenia komunikatów.

## Revo OS 1.4.44

_2026-11-12_

Panel: przełącznik wymogu logowania kierownika w [r]evo Slicer (SLICER LINK).

## Revo OS 1.4.43

_2026-11-11_

Nowe: strażnik Wi-Fi. Gdy maszyna traci połączenie z routerem, sama je przywraca (po ~3 min ponowne łączenie, po ~5 min restart Wi-Fi, po ~8 min restart NetworkManagera). Druk nie jest przerywany. Wi-Fi bez oszczędzania energii. Włączenie: bash ~/revo-config/tools/zabezpiecz.sh

## Revo OS 1.4.42

_2026-11-11_

Poprawka trwałego dziennika systemu: ustawienie Raspberry Pi OS (dziennik w pamięci) nie nadpisuje już ustawienia Revo OS.

## Revo OS 1.4.41

_2026-11-11_

Trwały dziennik systemu (do 50 MB): po zawieszeniu maszyny widać przyczynę. Włączenie: bash ~/revo-config/tools/zabezpiecz.sh

## Revo OS 1.4.40

_2026-11-11_

Limity przepływu przy wytłaczaniu (EXTRUDE) dla hotendu neXtG UHF: dysza 0.4 – 25, 0.6 – 35, 0.8/1.0/1.2 – 45 mm³/s. Wcześniej dysze 1.0 i 1.2 miały zbyt niski limit 25, a 0.8 zbyt wysoki 60.

## Revo OS 1.4.39

_2026-11-11_

SSH: z sieci lokalnej logowanie hasłem pi lub kluczem (serwis na miejscu zawsze wejdzie), z internetu tylko klucz. Włączenie: bash ~/revo-config/tools/zabezpiecz.sh (zawiera też nowy limit nginx dla kopii ustawień).

## Revo OS 1.4.38

_2026-11-11_

Nowe: Panel Revo → Service → BACKUP: pobranie kopii ustawień maszyny i przywrócenie z pliku (wymaga Agenta Revo 1.9.14). nginx przyjmuje plik kopii do 8 MB (ponowne uruchomienie nginx/zainstaluj.sh).

## Revo OS 1.4.37

_2026-11-11_

Tłumaczenie kreatora wymiany dyszy: tylko klucz 7 mm.

## Revo OS 1.4.36

_2026-11-11_

- Karta trwającego wydruku na pulpicie nie nachodzi już na temperatury i opisy schematu
- Wszystkie komunikaty telemetrii i logowania po angielsku (m.in. zapis dyszy, cele temperatur, konto bez PIN-u)
- Przetłumaczone pola formularza operatorów

## Revo OS 1.4.35

_2026-11-11_

- Miniatury modeli w bibliotece plików i duży podgląd w kontroli przed drukiem
- Pulpit poprawnie ułożony na mniejszych ekranach (laptop, tablet) i na telefonie
- Poprawione przepełnione przyciski w zakładce Serwis

## Revo OS 1.4.34

_2026-11-11_

Biblioteka w Panelu Revo ułożona w dwóch równych kolumnach.

## Revo OS 1.4.33

_2026-11-11_

- Naprawione nakładanie się okien w zakładce Serwis Panelu Revo
- Przyciski zgłoszenia problemu i formularz operatorów w stylu OrionUI

## Revo OS 1.4.32

_2026-11-11_

Schemat maszyny na pulpicie Panelu Revo pokazuje na żywo: dyszę (średnica, temperatura → cel), oświetlenie (włączone/wyłączone), komorę, nadmuch wydruku, czujnik filamentu oraz temperaturę stołu/pasa przy analizie stołu.

## Revo OS 1.4.31

_2026-11-11_

- Biblioteka w Panelu Revo podzielona na okna: Manuals, Guides, Revotech articles, Materials and profiles, Model library; działające linki
- Analiza stołu na pulpicie odsunięta od rysunku maszyny – czytelniejsza

## Revo OS 1.4.30

_2026-11-11_

Telemetria na pulpicie Panelu Revo: przy każdym parametrze można go od razu ustawić – dyszę z listy, temperaturę dyszy i stołu/pasa, preset materiału i ilość filamentu na szpuli.

## Revo OS 1.4.29

_2026-11-11_

Logo Revo3D w górnym pasku Panelu Revo, obok identyfikatora maszyny i operatora.

## Revo OS 1.4.28

_2026-11-11_

Panel Revo w przeglądarce dostał pełny wygląd OrionUI według makiet:
- Pulpit: status systemu, schemat maszyny z analizą stołu, temperatury w sześciokątach, kamera i telemetria
- Pliki: tabela plików i kontrola przed drukiem (dysza, filament, materiał, czas, slicer)
- Historia: dziennik ostatnich 24 h, statystyki 30 dni i ostatnie zadania
- Ruch, filament, mapa stołu, konsola z makrami, serwis i logowanie w nowym układzie
- Większe ikony nawigacji i wyraźniejsze pola temperatury docelowej

## Revo OS 1.4.27

_2026-11-11_

Ekran operatora i O systemie po angielsku.

## Revo OS 1.4.26

_2026-11-11_

Ekran maszyny w całości po angielsku: wymiana dyszy, szpula, licencja, operator, ruch, zgłoszenie problemu, tryb ekranu, przeglądy, obrazki testu maszyny.

## Revo OS 1.4.25

_2026-11-11_

Nowy wygaszacz OrionUI: zegar, stan maszyny, przygaszony schemat i temperatury w heksagonach. Słownik pojęć PL w Bibliotece Revo. Nazwa wyglądu: OrionUI.

## Revo OS 1.4.24

_2026-11-11_

Nowy wygląd Hermes na ekranie maszyny i w Panelu Revo: okna z paskiem tytułu, heksagony temperatur z kropek, czcionki Rajdhani i Share Tech Mono, dolne menu z ikonami. Interfejs, komunikaty, test maszyny i Biblioteka Revo tylko po angielsku.

## Revo OS 1.4.23

_2026-11-11_

Jedna wersja Revo OS na ekranie i w Panelu Revo.

## Revo OS 1.4.21

_2026-11-11_

Nowy panel Sieć i Wyłącz w wyglądzie Revo. Wspólne konto Operator bez PIN-u obok kierownika.

## Revo OS 1.4.18

_2026-11-11_

Panel Revo: przy wgrywaniu plików informacja – tylko [r]evo Slicer i Orca Slicer.

## Revo OS 1.4.17

_2026-11-11_

Panel Revo: przy wgrywaniu plików widać, że drukarka przyjmuje tylko pliki z [r]evo Slicer lub Orca Slicer.

## Revo OS 1.4.16

_2026-11-11_

Komunikaty Revo OS pojawiają się jako chmurka i znikają same – nic nie trzeba klikać.

## Revo OS 1.4.15

_2026-11-11_

Drukarki Revon przyjmują wydruki tylko z [r]evo Slicer i Orca Slicer z profilami Revotech. Panel Revo oznacza pliki z innych slicerów.

## Revo OS 1.4.14

_2026-11-11_

Panel Revo pokazuje, z jakiego slicera przyszedł plik ([r]evo Slicer lub Orca Slicer). Licencja dotyczy tylko maszyny.

## Revo OS 1.4.13

_2026-11-11_

Licencję wpisujesz tylko na ekranie drukarki (Menu → Więcej → Licencja) – działa także bez internetu. Panel Revo pokazuje sam stan licencji.

## Revo OS 1.4.12

_2026-11-11_

Na ekranie i w Panelu Revo widać, że trwa kalibracja grzania (pasa, stołu lub dyszy) – zamiast mylącego „Brak aktywnego zadania”.

## Revo OS 1.4.5

_2026-11-10_

### Co nowego

- **Prowadzona wymiana dyszy** – Menu → Więcej → Wymiana dyszy (albo przycisk „Wymieniam dyszę” w oknie Dysza): głowica w wygodne miejsce, wyładowanie filamentu, nagrzanie do 250°, odkręcenie i dokręcenie na gorąco. Na koniec zapis nowej dyszy, wyzerowany przegląd „Dysza” i wniosek o reset licznika do Revotech.
- **Wymiana filamentu krok po kroku** z wyborem materiału (temperatura ustawia się sama).
- **Szpula filamentu** – ile zostało (na ekranie głównym, w czasie druku, w zakładce Filament i w Panelu Revo); nowa szpula, wpisanie dowolnej wartości, reset. Ostrzeżenie przed drukiem, gdy może zabraknąć filamentu.
- **Kamera w czasie druku** – zdjęcie pierwszej warstwy (Panel Revo → Historia, dołączane do zgłoszeń) i ostrzeżenie o nagłej zmianie obrazu (np. oderwany wydruk).
- **Zdalny podgląd kamery i ekranu dla serwisu Revotech** – tylko po zgodzie klienta na ekranie, maks. 30 min, zakończenie jednym przyciskiem.

### Zmiany

- Nowe makra: REVO_POZYCJA_SERWISOWA, _REVO_PODGLAD.
- Uzupełnione tłumaczenia angielskie.
- Wymaga agenta Revo 1.5.0.

## Revo OS 1.4.4

_2026-11-10_

### Co nowego

- **Podgląd z kamery na ekranie druku** – przełącznik MODEL / KAMERA, dotknięcie otwiera obraz na cały ekran.
- **Blokada ekranu PIN-em** (opcjonalna) – Menu → Więcej → Blokada ekranu. Czas bezczynności 1–60 min, STOP AWARYJNY na ekranie blokady, PIN serwisowy Revotech też odblokowuje.
- **Kolejka wydruków** – różne pliki po kolei z Panelu Revo (+ KOLEJKA, zmiana kolejności, usuwanie). Między wydrukami pas wysuwa gotowy wydruk.
- **Statystyki maszyny** w zakładce Historia – godziny, filament i procent udanych wydruków miesiąc po miesiącu, z wykresem.
- **Czyszczenie listy „Ostatnie komunikaty”** w Panelu Revo.

### Zmiany

- Uzupełnione tłumaczenia angielskie.
- Wymaga agenta Revo 1.4.0.

## Revo OS 1.4.3

_2026-11-10_

### Co nowego

- **Kreator pierwszego uruchomienia** na ekranie: język, sieć (z kodem QR), zgody, zamontowana dysza i test maszyny, krok po kroku.
- **Panel na telefonie**: Menu → Więcej → kod QR, który otwiera Panel Revo na telefonie.
- **Przeglądy okresowe**: dysza co 200 h, pasy i osie co 500 h, pełny serwis co 1000 h. Przypomnienie na ekranie i w Panelu Revo, przycisk ZROBIONE zeruje licznik.
- **Timelapse**: film z każdego druku, zdjęcie przy każdej warstwie bez zmian w slicerze. Włącznik przed drukiem, filmy w zakładce Historia.
- **Mam problem**: zgłoszenie do serwisu Revotech z ekranu i z Panelu Revo, razem z ostatnim błędem, logiem i zdjęciem z kamery.

### Zmiany

- Test maszyny przeniesiony do Menu → Więcej (bez hasła), w Panelu Revo do zakładki Serwis.
- Uzupełnione tłumaczenia angielskie.
- Wymaga agenta Revo 1.3.0.

## Revo OS 1.4.2

_2026-11-09_

### Revo OS – makra i Panel Revo 1.4.2 · BELT

### Nowe
- **Narzędzia serwisowe w Panelu Revo** (zakładka Serwis): wszystkie ważne komendy jako przyciski – bazowanie, poziomowanie bramy, STEPPER BUZZ z wyborem silnika, stan sterowników TMC, krańcówki, czujnik filamentu, PID dyszy i stołu z wyborem temperatury, sonda, siatka, input shaper, test prędkości, pas, zapis kalibracji, restarty. Wynik komendy widać pod przyciskami.
- Katalog komend `web/komendy.json` – wspólny z ekranem maszyny. Pokazują się tylko komendy, które dana maszyna zna.
- Słownik EN dla nowych przycisków.

## Revo OS 1.4.1

_2026-11-09_

### Revo OS – makra i Panel Revo 1.4.1 · linia BELT

### Zmiany
- Test maszyny rozpoznaje drugie silniki osi X/Y (CoreXY 4WD) – opis i obrazek dla `stepper_x1` / `stepper_y1`.
- Instalator: silniki 4WD w teście, dla linii stół limit grzania stołu 25 min.
- Wzór konfiguracji `maszyny/stol-600x600x600.cfg` (dla linii stół; na Belta nie wpływa).
- Słownik EN: nowe teksty.

## Revo OS 1.4.0

_2026-11-09_

### Revo OS – makra i Panel Revo 1.4.0 · linia BELT

### Nowe
- **Osobne linie maszyn**: Belt i sztywny stół dostają aktualizacje z własnych gałęzi (`belt`, `stol`). Wydanie dla stołu nigdy nie trafi na Belta i odwrotnie.
- Typ maszyny w `revo-maszyna.cfg`: `variable_machine_type: "belt"`; limit czasu grzania stołu/pasa w teście: `variable_bed_heat_limit` (s).
- Kanał aktualizacji tej maszyny w `revo-aktualizacje.conf` (tworzy instalator, opcja `--typ belt|stol`).

### Zmiany
- Test maszyny: teksty kroków dopasowane do typu maszyny (pas / stół).
- Instalator działa z kopii skryptu i sam przełącza repozytoria na gałąź linii maszyn.

### Dla tej maszyny nic się nie zmienia w działaniu – Belt ma te same funkcje co w 1.3.0.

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
- **Reset PIN-u**: kierownik/serwis lokalnie albo Revotech zdalnie – PIN 1234 bez dostępu, nowy PIN wymagany przy pierwszym logowaniu.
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
