---
id: TASK-1209
title: 'Fix duplicate HA discovery IDs, SAT select JSON and DHW flow unit on S2'
status: Done
assignee:
  - '@codex'
created_date: '2026-10-04 12:04'
updated_date: '2026-10-04 13:00'
labels:
  - mqtt
  - home-assistant
  - esp32-s2
dependencies: []
priority: high
ordinal: 315000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Home Assistant rejects OTGW discovery because boiler and thermostat configs share the same PIC unique_id, the SAT heating-system select omits cmd_t, and DHW flow uses l/min instead of L/min. Correct the shared discovery code and prepare the supported S2 update.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Single-device discovery emits each sensor and binary-sensor unique_id once and preserves optional source suffixes.
- [x] #2 SAT heating-system discovery is valid JSON with cmd_t and DHW flow uses L/min.
- [x] #3 Targeted regression checks and a clean S2 firmware build pass; unrelated S2 work remains intact.
- [x] #4 Running-device OTA capability and deployment limitations are recorded, with broker validation after a supported flash.
- [x] #5 The PIC Reset Gateway button also emits valid discovery JSON with its command topic, fixing the same missing cmd_t defect observed on the broker.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Remove duplicate bilateral base-discovery passes while retaining existing canonical IDs and optional source-qualified values, per ADR-140. 2. Restore the SAT select cmd_t JSON key and correct DHW discovery to L/min. 3. Exercise the real discovery composer and dispatcher with a focused host regression check, then run a clean S2 firmware build and quick evaluation. 4. Check the live firmware OTA slot and deploy only through the supported updater; capture and clean obsolete retained configs after deployment.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
User explicitly requested implementation and OTA deployment of the three diagnosed fixes. Preflight on 192.168.0.251 identifies ESP32-S2 Classic, firmware 2.0.0-alpha.395+23f1e55, 4 MB flash, 2 MB PSRAM and app_ota_available=false. Existing updater correctly rejects firmware OTA without a spare app slot. No USB serial port is currently connected. Firmware work proceeds; hardware deployment awaits a supported USB connection.

Focused host regression compiles actual PROGMEM tables, JSON composers and OT discovery dispatcher, covering legacy/new labels, legacy/modern topic paths and separate-source on/off. Two tests pass, including preserved DHWBurnerStarts canonical and source IDs. S2 Classic four tests and build/evaluate unit suites pass; evaluate.py --quick reports 70 pass, 0 warn, 0 fail (100%). Authenticated pre-change broker capture contains 633 retained config topics and 239 conflicting unique IDs. Invalid JSON occurs in sat_heating_system and resetgateway; both omit cmd_t. Added the sibling button fix to acceptance criteria before implementation. OTA is unavailable and no broker deletion has been attempted while the old firmware remains active.

S2 firmware clean build succeeds, followed by a successful rebuild including the additional Reset Gateway cmd_t fix; image-header verification passes. Firmware-only artifact is build/OTGW-firmware-esp32-s2-classic-2.0.0-alpha.395+23f1e55.ino.bin. Revised composer/dispatcher tests pass in all eight mode combinations. OTA was not attempted because the live updater reports no spare app slot. Asked the user to connect the S2 native USB-C port; deployment and post-flash broker/HA validation remain pending. Existing S2 recovery modifications are left intact and unstaged.

ESP32-S3 Classic shared-code build also succeeds with image verification. Reviewed docs/guides/pr-checklist.md; ESP8266 is absent on this S3-only branch, so S3 plus the local S2 target are the applicable compile targets. MQTT real-broker post-deployment and HA entity checks remain pending. S2 firmware SHA256 checked after the S3 build refreshed build/ and restored from the verified PlatformIO output; a separate copy is kept in /tmp/nodo-task1209-s2-firmware.bin. Build-generated version files reset to their pre-task state. Native S2 USB connection is still absent.

Flashed the verified S2 app image only at 0x10000 via the native USB port, without erasing NVS, LittleFS or PIC firmware. esptool confirms ESP32-S2FNR2, 4 MB embedded flash, 2 MB PSRAM and matching MAC cc:8d:a2:92:aa:46; write hash verified. Live /api/v2/debug confirms build 7059 and /api/v2/device/info compiled Oct 4 2026 14:15:23. Settings file before/after is byte-identical. WiFi/MQTT/PIC/thermostat/boiler health is UP. Removed exactly 239 obsolete thermostat-prefixed retained configs, each checked against its canonical partner and confirmed with QoS1 PUBACK. Forced discovery republish; interim capture has valid SAT select/Reset button cmd_t and L/min, no invalid JSON or duplicate IDs. Waiting for all pending IDs to drain. Browser OTGW page loads with All systems connected. HA UI is login-gated in this browser; user requested to check entities and fresh errors.

Final broker capture after the discovery drip drains contains exactly 394 retained configs: all 394 canonical pre-change baseline topics preserved, no additional topics, zero invalid JSON and zero duplicate unique IDs per MQTT domain. DHWBurnerStarts and lockout_reset canonical configs are present; flow unit is L/min; SAT select and Reset Gateway cmd_t are valid. /api/v2/health remains UP with fresh thermostat and boiler traffic, 32 kB internal free heap, build 7059 and no additional reboot over the six-minute observation. User confirms HA entities work and no new OTGW MQTT errors. PR checklist applicable checks complete: S2 and S3 clean builds/image verification, quick evaluation (100%), build/evaluate/S2/discovery regression suites, live broker comparison, browser root and user-confirmed HA entities. ESP8266 build is inapplicable on this S3-only branch, frontend assets/updater/settings/PIC were not changed. Branch has no configured upstream; preserved as local personal S2 work, consistent with the user decision not to upstream this port.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Fix MQTT Home Assistant discovery conflicts by publishing each canonical OT sensor and binary sensor once while preserving optional source-qualified entities. Restore cmd_t in SAT Heating System and Reset Gateway discovery JSON and use the Home Assistant-compatible L/min unit for DHW flow. Add a regression harness exercising the real tables, composers and dispatcher across eight setting combinations, plus deployment documentation. Verified clean S2/S3 firmware builds, image headers, unit suites and evaluate.py --quick (100%). Deployed the S2 app over native USB because its single-app 4 MB layout has no OTA slot, preserving byte-identical settings. Removed 239 paired obsolete retained configs; all 394 canonical configs remain with valid JSON and unique IDs. Live WiFi/MQTT/PIC/boiler/thermostat checks pass, and the user confirms working HA entities with no new OTGW errors.
<!-- SECTION:FINAL_SUMMARY:END -->
