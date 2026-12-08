---
id: ADR-181
title: "Local S2 dual-slot OTA with compact web assets"
status: Proposed
date: "2026-10-04"
binding: false
gate: null
documents_shipped: false
verified_in: []
supersedes: []
superseded_by: null
related: [ADR-139, ADR-147, ADR-163, ADR-166, ADR-180]
format: canonical
---

# ADR-181 Local S2 dual-slot OTA with compact web assets

## Status

Proposed. Structural/guideline-level local S2 amendment; hardware OTA validation
and human acceptance are required. S3 partitioning and asset policy stay intact.

## Context

Ramon requests firmware OTA for the installed 4 MB S2 Mini. Its 1,716,912-byte
app and 1.3 MB readable web assets cannot fit alongside an inactive app slot.
The existing updater correctly refuses to overwrite the running app. An offline
`mklittlefs` test fits both complete web interfaces and plain PIC16F1847 firmware
files in 512 KB when HTML/JS/CSS/SVG/JSON assets use deterministic gzip and the
unused PIC16F88 files are omitted. Preserving the installed settings and user
files requires 576 KB. The installed gateway uses PIC16F1847.

## Decision

Use `partitions_otgw_s2_ota.csv` for the local S2 target: two 0x1B0000 app slots,
576 KB LittleFS and the existing NVS and OTA metadata partitions. Reclaim the
64 KB coredump partition for LittleFS; USB and Telnet debugging remain available.
Stage compact assets through `scripts/compact_s2_assets.py`, without modifying
readable sources or S3 builds. Keep fonts, settings, hashes and PIC16F1847 hex
files plain. Omit PIC16F88 assets from this local image.

Gate compressed-file existence lookup with `HAS_COMPACT_WEB_ASSETS` in boards.h.
Pass the original path and MIME type to the existing AsyncFileResponse gzip
fallback. Let the library set Content-Encoding exactly once; keep ADR-163 ETag
revalidation and plain URL routing. Do not relax `hasSpareAppOtaSlot()`.

Perform initial partition migration over USB with a saved settings-file backup
and existing NVS preserved. Write app0, cleared OTA metadata, the new partition
table and the new compact filesystem; restore settings into the filesystem
image before writing. Subsequent firmware updates use the inactive OTA slot.

## Alternatives Considered

### Retain the existing single-app layout

Keeps generous app and filesystem growth budgets, but requires physical USB for
every firmware update and does not meet the user's OTA requirement.

### Replace the module with an 8 MB S3

Avoids compact asset packaging and gives larger OTA slots. This requires another
module; the current request concerns the S2 already installed.

### Overwrite the running app over WiFi

Rejected: this corrupts executing code, as documented in ADR-166. A warning or
an updater bypass cannot provide an inactive recovery slot.

## Consequences

Both web interfaces and the installed PIC firmware resources remain available.
Firmware OTA gets a real inactive app partition. S3 keeps its readable assets
and current partition layout.

The S2 app limit is 1,769,472 bytes, leaving only about 52 KB above the measured
app. Future builds and uploads must enforce that size limit. Filesystem growth
is also limited; buildfs must fail on overflow. PIC16F88 resources are absent;
this local package is intended for the installed PIC16F1847 carrier. Changing
the filesystem location requires one USB migration, a settings backup and a
verified recovery path. On-device editing uses decompressed replacement files
or a rebuilt filesystem rather than editing gzip bytes.

On-flash crash dumps are unavailable on this local S2 layout. The bundled IDF
logs the missing coredump partition and continues booting; it does not write a
dump into another partition. This trades post-crash flash analysis for enough
filesystem space to retain the installed configuration.

## Related Decisions

- ADR-180: local S2 Classic platform scope.
- ADR-139 and ADR-147: proposed S2-only exception to readable asset storage;
  unchanged on S3. The library streaming and concurrency guards are retained.
- ADR-163: always-revalidate ETag cache policy is retained.
- ADR-166: inactive-slot firmware OTA safety is retained.

## References

- TASK-1212: S2 OTA implementation and physical acceptance.
- `partitions_otgw_s2_ota.csv` and `build.py::TARGETS`.
- `scripts/compact_s2_assets.py::stageCompactWebAssets`.
- `tests/test_s2_ota.py`: geometry, lossless packing and bounded lookup checks.
- ESPAsyncWebServer 3.11.0 `AsyncFileResponse` constructor in WebResponses.cpp:
  native .gz fallback and Content-Encoding handling.
- `OTGW-ModUpdateServer-esp32.h::hasSpareAppOtaSlot`.
- [Espressif coredump flash implementation](https://github.com/espressif/esp-idf/blob/v5.5.1/components/espcoredump/src/core_dump_flash.c): missing-partition initialization returns without enabling flash dumps.
