# ESP32-S2 Mini in the Nodo Classic socket

`esp32-s2-classic` is a local build for a Nodo OpenTherm Gateway V2.13 with its
existing PIC and a LOLIN/WEMOS S2 Mini (ESP32-S2FN4R2) in the D1-mini socket.
The PIC still handles OpenTherm. This target changes the ESP module support;
it does not change the PIC protocol or firmware, SAT defaults, or monitor mode.
Upstream's documented supported Classic module remains the ESP32-S3.

## Socket mapping

Use the **outer D1-mini-compatible header rows**. Match the power pins and
header orientation before inserting the board; a matching footprint alone
does not verify a clone's wiring.

| D1-mini hole | S2 GPIO | Signal |
|---|---:|---|
| TX | 39 | ESP TX to PIC RX |
| RX | 37 | ESP RX from PIC TX |
| D1 | 35 | I2C SCL, watchdog and optional OLED |
| D2 | 33 | I2C SDA |
| D3 | 18 | Config button, active LOW |
| D4 | 16 | LED1, active LOW |
| D5 | 7 | PIC reset |
| D0 | 5 | LED2, active LOW |

These positions come from the [WEMOS S2 Mini schematic](https://www.wemos.cc/en/latest/_static/files/sch_s2_mini_v1.0.0.pdf).
The [Arduino 3.3.5 variant](https://github.com/espressif/arduino-esp32/blob/3.3.5/variants/lolin_s2_mini/pins_arduino.h)
also confirms TX=39, RX=37, SDA=33 and SCL=35. They differ from the S3 map.

## Build

From the repository root:

```sh
python3 build.py --target esp32-s2-classic --no-archive
```

The target uses `lolin_s2_mini`, 4 MB flash, DIO flash access and 2 MB PSRAM.
Native USB CDC remains enabled (`ARDUINO_USB_CDC_ON_BOOT=1`) on GPIO19/20
for debugging and uploads. Firmware debug output uses Telnet on port 23;
WiFiManager verbose serial logging is compiled out with `WM_NODEBUG`.
The PIC UART opens on GPIO37/39 at 9600 baud, 8N1, in `setup()` after Arduino
assigns UART0 to its default pins. PIC reset runs in the existing detection
step during `setup()`; global construction performs no UART I/O on ESP32. AsyncTCP runs on core 0 because the S2
has one CPU core. BLE, NimBLE and SAT BLE sensor support are excluded; Wi-Fi,
MQTT, Web UI, Home Assistant discovery and the PIC serial bridge remain.

Board settings follow the [pinned pioarduino manifest](https://github.com/pioarduino/platform-espressif32/blob/55.03.35/boards/lolin_s2_mini.json)
and [WEMOS specifications](https://www.wemos.cc/en/latest/s2/s2_mini.html).

The S2 target **requires working 2 MB PSRAM**. The full SAT histories stay in
external memory to preserve internal RAM for the network services. With
`HAS_PSRAM_BUFFERS=1`, the large SAT histories and HTTP request-body buffer
keep their full capacities but allocate zeroed external memory at runtime,
after Arduino initializes PSRAM. Failed allocation aborts; it does not fall
back to internal memory. Queue payload storage also uses PSRAM, freeing
13,584 bytes of internal RAM for the PIC frame, TX and raw RX queues without
reducing their capacities. Queue control structures remain in internal RAM;
these queues live until restart. S3 builds retain their existing allocations.
At setup, S2 ordinary heap allocations prefer PSRAM, including small route
and response objects. Explicit internal-memory allocations keep their required
capabilities. The S3 allocator policy remains unchanged.

The local 2026-10-01 smoke test confirmed native USB CDC, saved WiFi reconnect,
2,097,152 bytes of PSRAM, a queued `PR=A` reply from PIC16F1847 gateway 6.8,
and both Web UIs loading. With the UI open, internal free memory was about
32 kB with a 23 kB largest block. A software restart retained connectivity.
The existing REST concurrency guard can still return temporary busy responses
during page-load bursts; subsequent idle requests succeeded. Full power-cycle,
MQTT integration and connected boiler/thermostat acceptance remain separate
physical checks.

## Initial ESP flash

Back up existing settings before using the full image, which includes LittleFS.
Use the generated **S2** `merged-full.bin` from `build/` and substitute its
version and the detected USB serial port:

```sh
python3 -m esptool --chip esp32s2 --port "<USB_PORT>" --baud 460800 \
  write_flash 0x1000 "build/OTGW-firmware-esp32-s2-classic-<VERSION>-merged-full.bin"
```

The merged image starts at the S2 bootloader address `0x1000`; write it at
`0x1000`. An S3 merged image starts at `0x0` and cannot be used here.
For the first upload, hold the S2 Mini's **BOOT/0** button, press and release
**RESET**, then release BOOT/0. Select the USB bootloader port that appears.
Reset the module after flashing. The ROM bootloader port reconnects as the
native USB CDC application port. If an upload cannot enter the bootloader,
use BOOT/RESET again. A firmware-only `.ino.bin` can be written at
`0x10000` to preserve LittleFS and saved WiFi credentials in NVS.
See [Espressif's native USB procedure](https://docs.espressif.com/projects/arduino-esp32/en/latest/tutorials/cdc_dfu_flash.html).
This procedure writes the ESP32-S2 only; do not start a PIC firmware upgrade.

## Firmware updates after installation

The local S2 target now uses `partitions_otgw_s2_ota.csv`: two 1,769,472-byte
app slots and a 576 KB LittleFS partition. The 64 KB coredump region is reclaimed
for LittleFS, so crash dumps are not saved in flash; USB and Telnet debugging
remain available.
Both complete web interfaces ship as deterministic gzip files; fonts, settings,
hashes and PIC16F1847 firmware files stay plain. PIC16F88 firmware resources are
omitted from this local package. Source web files and S3 packages stay readable.
The web server uses the library's gzip fallback with the original MIME type and
a single Content-Encoding header.

An already-installed single-app image still reports `app_ota_available=false`.
Changing that partition table requires **one USB migration**, not an app-only
upload. Before migration, back up the full 4 MB flash and saved LittleFS files.
Pack saved settings and user files into the compact filesystem image, preserve
NVS, and write the new partition table at `0x8000`, app0 at `0x10000`, and the
compact filesystem at `0x370000`. Clear the 8 KB OTA metadata at `0xE000` so the
bootloader selects app0. Do not use the generic factory-erase script for this
settings-preserving migration. Keep the USB recovery connection until both web
interfaces and an actual OTA round-trip have been verified.

After migration, `/api/v2/device/info` must report `app_ota_available=true`.
Upload the S2 **firmware-only `.ino.bin`** through `/update`; merged/factory
images are not the update payload. Firmware OTA writes the inactive slot. Both
build-time and updater size checks enforce the 1,769,472-byte slot limit; the
current build leaves about 52 KB of application growth room. Filesystem OTA is
a separate operation and must use the S2 576 KB compact image.

This local layout and packaging decision is recorded in
[ADR-181](../adr/ADR-181-local-s2-dual-slot-ota-with-compact-web-assets.md).

## Physical verification still required

- Confirm the installed module matches this schematic, its outer headers have
  the correct orientation, and 5V/GND/3V3 power positions and 3.3V UART logic
  match the carrier. Check supply stability before connecting thermostat/boiler.
- Verify runtime debug does not reach the PIC UART. Observe valid PIC traffic
  at 9600 baud and a reply to `PR=A` through the existing command UI/API and
  queue; incoming frames alone do not prove ESP-to-PIC transmission.
- Check `/api/v2/device/info` reports `psram_found=1` and
  `psram_size=2097152`. Observe `psram_free`, `internal_free` and
  `internal_maxblk` while using the Web UI and histories; require stable
  operation without allocation aborts or watchdog resets.
- For passive monitoring, keep SAT disabled and submit `GW=0` through the
  existing command queue. Confirm the reported PIC mode is Monitor and that
  the thermostat continues controlling the boiler. This port does not force
  monitor mode or change the existing SAT/monitor configuration.
- Check MQTT/Home Assistant telemetry against the OT log, Web UI and port
  25238 bridge. Test with USB disconnected and after a full power cycle;
  confirm settings and the desired PIC mode survive, then observe sustained
  traffic, free heap and watchdog behavior.

The scoped platform decision and acceptance gates are recorded in
[ADR-180](../adr/ADR-180-local-esp32-s2-classic-target.md).
