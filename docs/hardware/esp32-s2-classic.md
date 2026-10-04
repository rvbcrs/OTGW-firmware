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
Native USB debug uses TinyUSB CDC (`ARDUINO_USB_MODE=0`,
`ARDUINO_USB_CDC_ON_BOOT=1`) on GPIO19/20. The PIC has a separate hardware
UART on GPIO37/39 at 9600 baud, 8N1. AsyncTCP runs on core 0 because the S2
has one CPU core. BLE, NimBLE and SAT BLE sensor support are excluded; Wi-Fi,
MQTT, Web UI, Home Assistant discovery and the PIC serial bridge remain.

Board settings follow the [pinned pioarduino manifest](https://github.com/pioarduino/platform-espressif32/blob/55.03.35/boards/lolin_s2_mini.json)
and [WEMOS specifications](https://www.wemos.cc/en/latest/s2/s2_mini.html).

The S2 target **requires working 2 MB PSRAM**. TinyUSB plus the full SAT
histories exceed the S2's static internal-memory budget. With
`HAS_PSRAM_BUFFERS=1`, the large SAT histories and HTTP request-body buffer
keep their full capacities but allocate zeroed external memory at runtime,
after Arduino initializes PSRAM. Failed allocation aborts; it does not fall
back to internal memory. S3 builds retain their existing static buffers.

## Initial ESP flash

This is a manual procedure; no device has been flashed as part of the port.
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
Reset the module after flashing and select its USB CDC port for monitoring.
See [Espressif's native USB procedure](https://docs.espressif.com/projects/arduino-esp32/en/latest/tutorials/cdc_dfu_flash.html).
This procedure writes the ESP32-S2 only; do not start a PIC firmware upgrade.

## Firmware updates after installation

This 4 MB target inherits the single-app partition table: one 2.375 MB app slot
and a 1.5 MB LittleFS partition. Firmware OTA needs a second app slot and is
therefore unavailable (`app_ota_available=false` in `/api/v2/device/info`). The
updater rejects app OTA before writing. For an existing installation, write the
S2 firmware-only `.ino.bin` over USB at `0x10000` to preserve
LittleFS settings and WiFi credentials. Filesystem OTA is a separate operation.

## Physical verification still required

- Confirm the installed module matches this schematic, its outer headers have
  the correct orientation, and 5V/GND/3V3 power positions and 3.3V UART logic
  match the carrier. Check supply stability before connecting thermostat/boiler.
- Verify USB CDC remains separate from the PIC link. Observe valid PIC traffic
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
