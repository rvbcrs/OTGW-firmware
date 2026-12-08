---
id: TASK-1212
title: Enable dual-slot firmware OTA on local 4MB S2 Classic
status: In Progress
assignee:
  - '@codex'
created_date: '2026-10-04 13:22'
updated_date: '2026-10-04 13:46'
labels:
  - esp32-s2
  - ota
  - filesystem
dependencies: []
priority: high
ordinal: 316000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The user requested OTA updates and is frustrated that the recent USB update retained the single-app layout. Provide a compact S2-only web filesystem and dual app slots, preserving both web interfaces, PIC16F1847 support, settings and existing S3 behavior. Validate the complete build before asking for the one-time USB migration needed to change partitions.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 S2 image fits two app slots with a working compact filesystem containing both web interfaces and installed PIC16F1847 firmware assets.
- [ ] #2 Compressed assets are served with the correct MIME type and Content-Encoding; ordinary S3 files and updater safety remain unchanged.
- [x] #3 S2 build, image verification and focused build/serving checks pass, with documented slot limits and settings-preserving USB migration.
- [ ] #4 After the one-time supported USB migration, live app_ota_available is true and a subsequent firmware OTA boots with WiFi, MQTT and PIC working.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Add a local S2 dual-slot partition table and matching build geometry. 2. Stage deterministic gzip web assets for S2 only, leaving installed PIC16F1847 hex files plain and omitting other PIC models. Reuse ESPAsyncWebServer native gzip fallback with compatible existence guards. 3. Add focused partition/packaging/serving regression checks and record the local architecture exception in a Proposed ADR. 4. Build and verify the complete S2 app/filesystem, prepare backed-up settings migration, then request physical USB only once artifacts are ready. 5. Verify app_ota_available and complete a real OTA round-trip with MQTT/PIC/HA health checks.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Original user authorization requests firmware OTA. The first firmware-only USB update addressed MQTT but retained the inherited single-app layout; user explicitly objects to the additional physical access burden. Offline fit test packs both complete web interfaces plus plain PIC16F1847 firmware assets in 512 KB LittleFS using deterministic gzip (421536 payload bytes), while the installed app is 1716912 bytes and fits a 0x1B0000 slot. No partition writes attempted; USB is currently disconnected. Repartitioning requires one supported USB migration; executing app overwrite remains prohibited.

Complete S2 build and image-header verification pass with the new dual-slot table. App size 1716960 bytes fits each 1769472-byte slot (52512-byte margin); LittleFS image is 524288 bytes and includes both web interfaces and plain PIC16F1847 images. S3 Classic firmware build also passes. Three new OTA geometry/packaging/real lookup tests, four S2 regression tests, MQTT discovery tests, build/evaluate suites and evaluate.py --quick (100%, 0 failures) pass. ADR-181 is Proposed and passes adr-kit lint. A separate private artifact copy is retained before further builds overwrite build/; no device partition change or OTA test yet.

Including the live settings/user files overflowed the initial 512 KiB filesystem. The final layout uses 576 KiB LittleFS by reclaiming the 64 KiB coredump partition; app slots and NVS/otadata addresses stay intact. Espressif core_dump_flash.c safely returns when that partition is absent. On-flash crash dump storage is unavailable; USB/Telnet debugging remains. The private settings-preserving image fits 576 KiB; rebuilding and revalidating final geometry before any USB request.

Final 576 KiB S2 build and header verification pass. App 1716960 / 1769472 bytes, leaving 52512 bytes. The private migration image packs all 38 files, including 5 saved configuration/user files (6566 bytes); unpacked content is byte-identical to staging and saved settings. New geometry/packaging/lookup tests, 12 build tests, 71 evaluate tests and quick evaluation (100%) pass. Corrected the direct FSexplorer route to recognize gzip too. USB connection has now been requested only after complete validated migration artifacts; AC2 live MIME/encoding and AC4 real OTA remain pending.

Final S3 Classic firmware build also succeeds with the completed shared gzip lookup changes. Binary migration partition table was parsed and matches the final 576 KiB geometry exactly; cleared otadata is verified all-FF. Generated version.h/version.hash reset after preserving S2 artifacts. No device write has occurred; waiting for the physical USB connection for full backup, migration and OTA validation.
<!-- SECTION:NOTES:END -->
