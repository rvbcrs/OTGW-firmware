---
id: TASK-1188
title: Add LOLIN S2 Mini target for the classic PIC gateway
status: In Review
assignee: []
created_date: '2026-10-01 15:43'
updated_date: '2026-10-01 16:11'
labels: []
dependencies: []
ordinal: 311000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Port the existing ESP32-S3 Classic target to the LOLIN/WEMOS S2 Mini ESP32-S2FN4R2 installed in the Nodo V2.13 D1-mini socket. Preserve PIC firmware, OpenTherm behavior and existing S3 targets. Local build and review only; no device flashing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 S2 socket GPIOs are sourced from the official WEMOS schematic and native USB is separate from PIC UART
- [x] #2 esp32-s2-classic builds with PSRAM configured, BLE excluded and single-core task placement
- [x] #3 Existing S3 Classic builds and evaluation and relevant host tests remain green
- [x] #4 S2 firmware, LittleFS and merged image are packaged with the correct chip and bootloader offset
- [x] #5 Exact flashing instructions and unverified physical-board checks are documented
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Validated the local software port: esp32-s2-classic firmware and LittleFS build, merged image headers, manifest and flash ZIP pass; RAM 95,868/327,680 bytes and flash 1,733,018/2,490,368 bytes. Merged segments were checked at 0x1000, 0x8000, 0x10000 and 0x270000; ZIP integrity passes. The linked S2 ELF contains no NimBLE/Bluetooth controller symbols. S3 Classic firmware and LittleFS regression build passes with unchanged RAM/flash sizes (112,764 and 1,923,847 bytes). evaluate.py --quick remains 100%, 0 failures/warnings; 71 evaluator tests, 12 build tests and 3 S2 C++ host checks pass. bash -n and git diff --check pass. S2 retains full SAT capacities using 25,224 bytes of lazy zeroed PSRAM plus a 2,560-byte HTTP body buffer; missing PSRAM aborts without internal fallback. ADR-180 records the narrow local exceptions to ADR-128 and ADR-053. Reviewed docs/guides/pr-checklist.md: ESP8266 builds are inapplicable to dev after ADR-128; physical USB/PIC/PSRAM, browser/MQTT/HA and OTA smoke tests are deferred under this task's explicit local-build/review-only, no-flash scope. Windows BAT syntax/routing reviewed but not executed on macOS. Task stays In Review pending physical acceptance; no device flashed and no upstream support claim.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Add an opt-in esp32-s2-classic PlatformIO target for LOLIN/WEMOS S2 Mini in the Nodo Classic PIC socket. Select official S2 GPIOs, TinyUSB CDC and core 0, exclude BLE, preserve the PIC protocol and S3 defaults, and use full-capacity PSRAM buffers to fit S2 internal memory. Package S2 images and flash helpers with chip esp32s2 and offset 0x1000. Both S2 and S3 Classic builds, evaluator/build/S2 host checks and offline image/ZIP checks pass. Manual device checks remain unverified because this task explicitly excludes flashing; see the S2 hardware guide.
<!-- SECTION:FINAL_SUMMARY:END -->
