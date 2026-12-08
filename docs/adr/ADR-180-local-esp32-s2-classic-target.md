---
id: "ADR-180"
title: "Add a local ESP32-S2 Classic target without changing the PIC protocol"
status: "Proposed"
date: "2026-10-01"
binding: false
gate: null
documents_shipped: false
verified_in: []
supersedes: []
superseded_by: null
format: "canonical"
topics:
  - "esp32-s2 classic"
  - "local platform scope"
components:
  - "Platform"
  - "OTGWSerial"
  - "build.py"
context_scope: "selective"
---

# ADR-180 Add a local ESP32-S2 Classic target without changing the PIC protocol

## Status

Proposed. Date: 2026-10-01. Structural/guideline-level decision; manual review,
not a new binding rule. Physical validation and upstream maintainer acceptance
are pending; a compiling local port does not establish supported hardware.

**Decision Maker:** User: Ramon requested adapting the installed S2 Mini;
Codex selected the minimal implementation within that request.

## Context

Ramon's Nodo OTGW (OpenTherm Gateway) V2.13 carrier has the existing
PIC (gateway microcontroller) and a
Lolin/Wemos S2 Mini (ESP32-S2FN4R2) in its D1-mini socket. ADR-128 restricted
the 2.0.0 line to ESP32-S3 when removing ESP8266. The S2 runs the same Arduino,
FreeRTOS and asynchronous networking stack, but has one CPU (central processing
unit) core, no Bluetooth, and a different GPIO (general-purpose input/output)
map behind the same socket positions. Wemos specifies
4 MB flash and 2 MB external PSRAM (pseudo-static random-access memory). These constraints
require board configuration, not another OpenTherm implementation.

The initial S2 link exceeds static internal-memory capacity with TinyUSB and
the large SAT (Smart Autotune Thermostat) histories. The first physical boot
also leaves only 4196 bytes of free internal heap and returns HTTP (Hypertext Transfer Protocol) 503 from
`/api/v2/device/info` (task 1191). Reducing those histories
would change retained data
capacity. The installed S2 module already provides external memory, but it
must be initialized before use.

## Decision

Extend the local 2.0.0 platform scope with a fixed `esp32-s2-classic` build
that reuses the Classic PIC path and leaves the PIC protocol and control
settings unchanged.

This is a narrow proposed amendment to ADR-128's S3-only platform scope;
its ESP8266 removal and the S3 builds remain in force. It does not announce
upstream S2 support. The new target inherits the existing build path, selects
the official S2 Mini socket map, excludes BLE (Bluetooth Low Energy) and
NimBLE through `HAS_SAT_BLE=0`, retains native USB (Universal Serial Bus)
CDC (communications device class) for debugging and uploads, and pins AsyncTCP to
the available core 0. The PIC UART (universal asynchronous receiver/transmitter)
opens on GPIO37/39 at 9600 baud after Arduino startup assigns UART0 console
pins. Both UART initialization and PIC reset run during application setup rather
than global construction. Native CDC and ROM (read-only memory) USB flashing
remain on GPIO19/20; firmware debug uses Telnet on port 23. WiFiManager verbose
serial debug is compiled out on S2 with `WM_NODEBUG`.
Firmware image packaging
uses chip `esp32s2` and the S2 bootloader offset `0x1000`.

On S2 only, `HAS_PSRAM_BUFFERS=1` places the large SAT histories and
HTTP (Hypertext Transfer Protocol) request-body buffer in zeroed runtime
PSRAM allocations after Arduino's
PSRAM initialization. Capacities remain unchanged. This is a scoped local
exception to ADR-053's static-buffer rule; S3 buffers remain static. The
target requires the matching 2 MB PSRAM module: allocation failure aborts,
with no fallback that could exhaust internal memory.

S2 queue payload storage uses required PSRAM through `xQueueCreateStatic`,
with queue control structures allocated in internal memory. Capacities and
value-copy ordering remain unchanged. The three PIC queues release 13,584
bytes of internal RAM (random-access memory); queues are created during setup and live until restart.
S3 retains its existing `xQueueCreate` allocation path.

At setup, S2 calls `heap_caps_malloc_extmem_enable(0)` so ordinary allocations
prefer PSRAM instead of using the SDK (software development kit) default
4096-byte internal-memory preference. This moves route objects, network buffers
and response snapshots away from scarce internal memory. Explicit memory capability
requests remain authoritative; S3 keeps the SDK default policy.

Monitor mode and SAT (Smart Autotune Thermostat) settings retain their current
defaults and behavior. Passive monitoring is configured through the existing
PIC command queue (`GW=0`) with SAT disabled, not a new startup override.

## Alternatives Considered

### Keep S3-only and replace the installed module

This retains upstream's tested platform and avoids another build target.
It requires a hardware replacement. Not chosen for this local work because
the user's explicit request is to adapt the installed S2 Mini.

### Build the S3 binary for the S2 without a board definition

This appears to reuse the build unchanged. It selects the wrong chip,
bootloader offset, USB mode and socket GPIOs. Not chosen because the S2 needs
its own target configuration even when the application path is shared.

### Create a separate S2 firmware or replace the PIC

A separate implementation could select a smaller feature set, but duplicates
working protocol and integration code and requires new hardware assumptions.
Not chosen because the existing Classic PIC path already matches this carrier.

## Consequences

**Benefits**

- Reuses the existing PIC parser, serial bridge, command queue,
  MQTT (Message Queuing Telemetry Transport) and Web UI.
- Keeps S2-specific differences in board/platform/build configuration.
- Produces a distinct S2 image while retaining the S3 Classic build.

**Trade-offs**

- Adds one local build target and regression surface beyond ADR-128's scope.
- Bluetooth sensor support is unavailable, and the single CPU core shares
  protocol and network work. Compilation cannot establish runtime headroom.
- Initial flashing uses a target-specific USB image and a different bootloader
  address from the S3.
- A failed application boot may require Boot/Reset to enter ROM USB flashing.
  Native USB CDC remains available during normal operation.
- S2 operation depends on working external memory, and required buffer
  allocation failures stop the firmware instead of reducing feature capacity.

**Risks and mitigations**

- Wrong clone pinout or header orientation could bind a signal incorrectly.
  Verify the physical carrier/module against the official schematic and power
  positions before inserting or energizing the assembly.
- Network load could starve the PIC task on the single core. Build both S2 and
  S3 Classic, then measure PIC traffic, heap and watchdog behavior on the S2.
- Missing or unusable PSRAM prevents the required buffers from allocating.
  Require `psram_found=1`, `psram_size=2097152`, and stable external/internal
  heap telemetry during Web UI and history use on the actual module.
- Incoming PIC traffic could disguise broken transmission to the PIC. Require an actual
  `PR=A` reply and `GW=0` mode readback through the existing command queue.
- A full image includes LittleFS. Back up settings before flashing and verify
  configuration, ROM USB flashing and passive monitoring after power cycling.

Acceptance requires the physical checks in the [S2 guide](../hardware/esp32-s2-classic.md),
including Home Assistant/MQTT telemetry, and an upstream maintainer decision
before the module can be described as officially supported.

## Related Decisions

- **Amends locally:** [ADR-128](ADR-128-drop-esp8266-support-from-2-0-0.md),
  only the S3-only platform scope; ESP8266 support remains removed.
- **Scoped local exception:** [ADR-053](ADR-053-large-feature-buffer-static-allocation.md),
  S2 runtime PSRAM for the specified large buffers; S3 static allocation stays.
- **Reuses:** [ADR-123](ADR-123-2-0-0-concurrency-model-async-modernization.md),
  the asynchronous networking and FreeRTOS model.
- **Reuses:** [ADR-130](ADR-130-pic-uart-dedicated-task-sole-serial-owner.md),
  the dedicated PIC UART task and sole serial owner.
- **Preserves:** [ADR-177](ADR-177-keep-the-pic-byte-stream-verbatim-from-the-serial-task-to-every-consumer.md),
  the verbatim PIC byte stream contract.
- **S3-specific context:** [ADR-168](ADR-168-pic-serial-native-uart0-and-idf-console-mute.md),
  the GPIO43/44 UART0 diagnosis does not supply the S2 socket map.

## References

- Tasks 1188 and 1191, local ESP32-S2 Classic adaptation and runtime validation.
- `platformio.ini:270`, S2 Classic environment inheriting the S3 Classic path.
- `src/libraries/Platform/src/boards.h:161`, S2 socket map and BLE capability.
- `src/libraries/Platform/src/platform_esp32.h:102`, required zeroed PSRAM allocator.
- `src/OTGW-firmware/webServerCompat.h:97`, S2 HTTP request-body storage.
- `src/libraries/OTGWSerial/OTGWSerial.cpp:869`, PIC serial constructor.
- [S2 build and physical verification guide](../hardware/esp32-s2-classic.md).
- [Wemos S2 Mini specifications](https://www.wemos.cc/en/latest/s2/s2_mini.html).
- [Wemos S2 Mini schematic](https://www.wemos.cc/en/latest/_static/files/sch_s2_mini_v1.0.0.pdf).
- [Arduino 3.3.5 S2 variant](https://github.com/espressif/arduino-esp32/blob/3.3.5/variants/lolin_s2_mini/pins_arduino.h).
- [pioarduino 55.03.35 S2 manifest](https://github.com/pioarduino/platform-espressif32/blob/55.03.35/boards/lolin_s2_mini.json).
- [Espressif ESP32-S2 specifications](https://www.espressif.com/en/products/socs/esp32-s2).
- [Espressif native USB CDC setup](https://docs.espressif.com/projects/arduino-esp32/en/latest/tutorials/cdc_dfu_flash.html).
