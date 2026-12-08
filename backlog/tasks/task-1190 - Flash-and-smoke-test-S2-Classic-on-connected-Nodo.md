---
id: TASK-1190
title: Flash and smoke-test S2 Classic on connected Nodo
status: In Progress
assignee:
  - '@codex'
created_date: '2026-10-01 18:39'
updated_date: '2026-10-02 12:50'
labels: []
dependencies: []
ordinal: 312000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The user connected the ESP32-S2 and now authorizes flashing and a hardware smoke test. Verify the actual module, preserve a recoverable pre-flash backup, write only the prepared ESP image and inspect boot/PSRAM/PIC status. Keep the PIC firmware unchanged.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The connected USB device is identified as ESP32-S2 with 4 MB flash and 2 MB PSRAM
- [x] #2 The original 4 MB flash is backed up outside the build directory and verified against the device
- [x] #3 The prepared S2 image is written at 0x1000 and verified against flash
- [x] #4 Firmware boot and PSRAM initialization are observed, or an exact runtime blocker is recorded
- [ ] #5 PIC communication and passive monitor readiness are checked, or missing carrier/network prerequisites are recorded
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Identify the connected ESP32-S2 and verify a full pre-flash backup. 2. Write the prepared S2 image at 0x1000 and verify flash contents. 3. Inspect USB boot, PSRAM and available PIC/network status without changing PIC firmware.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
USB /dev/cu.usbmodem01 is ESP32-S2FNR2 revision 1.0 with embedded 4 MB flash and 2 MB PSRAM. Original flash backed up to /Users/rvbcrs/Documents/Nodo-Board-backups/esp32-s2-20261001-9vnjv69e-before-flash.bin (4,194,304 bytes). esptool verify-flash at 0x0 confirms the backup digest matches the device. User authorized trying the connected board, including the prepared ESP firmware flash; PIC firmware is unchanged.

Prepared S2 full image written to ESP flash at 0x1000: 4,124,672 bytes, esptool reports Hash of data verified. Flash operation succeeded; only the ESP image was written, no PIC firmware update performed. Log: /tmp/nodo-s2-hardware-flash.log.

After a successful flash, esptool run triggered Hard resetting with a watchdog. The ROM USB device disappeared and no Espressif runtime USB port appeared during a 24-second observation. Firmware boot and runtime PSRAM initialization are therefore not confirmed. Requested a physical RESET with BOOT released, or unplug/replug without BOOT, plus LED observations. PIC communication and network setup remain untested until application startup is established.

Manual S2 reset restored the native firmware USB device: /dev/cu.usbmodem01, LOLIN-S2-MINI, VID/PID 303a:80c2 (previous ROM download endpoint was 303a:0002). A 12-second read-only USB serial capture received zero bytes. OTGW.local and otgw.local did not resolve. Network configuration and live PSRAM/PIC confirmation remain pending.

User configured WiFi; device received 192.168.0.251. Telnet port 23 confirmed exact flashed S2 version, fs:ok, WiFi active, SAT inactive. Runtime banner showed only 4196 bytes free internal heap, max block 3060, minimum 1824, with PIC not found and OT bus offline. Device/info returned 503; later HTTP, Telnet and ICMP attempts timed out while firmware USB still enumerated. Investigating runtime allocation pressure and UART pin initialization before considering code changes.

S2 runtime USB, saved WiFi, 2 MB PSRAM and PIC16F1847 gateway 6.8 verified after application-only flash. Both Web UIs load with internal RAM ~32 kB after PSRAM queue/allocator changes from TASK-1191. Queued PR=A response observed; software restart passed. Both thermostatconnected and boilerconnected remain false; asked user whether the bus wiring is currently connected. Simulation remains disabled. Full power-cycle and passive-monitor physical acceptance remain open.

Connected-bus inspection on 2026-10-02: live device reports thermostat and boiler present, simulation disabled, SAT inactive, MQTT connected, Power on boot 9, and stable internal free RAM around 32 kB. Dashboard and REST status epochs for MsgID 0 remain zero and temperatures are absent. A 30-second WebSocket capture contains only T80730000 and B40730000 (MsgID 115 OEMDiagnosticCode) at roughly one request/reply per second. PIC reports reset cause L (same message loop). Sent GW=0 via the normal queued REST command route as the passive-monitor diagnostic; acknowledgement GW: P and subsequent PR: M=M confirm monitor mode. A further 25-second capture still contains only MsgID 115. No PIC firmware, boiler setpoints, SAT settings or saved ESP boot commands changed. Saved otgwcommands remains GW=1, so an ESP restart would restore gateway mode. Physical hot-water operation, Honeywell bridge LED state and controller model were requested from the user; acceptance remains open. Capture files: /tmp/nodo-connected-otlog.txt and /tmp/nodo-monitor-otlog.txt.

User confirms the boiler produces hot tap water, the controller is Evohome, and the Honeywell bridge changed from green to three short red flashes followed by a longer pause. A temporary read-only capture on legacy TCP 25238 collected 570 raw PIC UART bytes in 25 seconds: 26 T80730000 requests and 25 B40730000 replies, with no status or temperature frames. This agrees with the decoded WebSocket stream. Restored LegacyPort25238Enabled=false and verified the REST setting. Restored the original gateway mode using queued GW=1; observed GW: 1 and PR: M=G acknowledgements, with device mode ON. Only MsgID 115 still appears after restoration. No USB connection is needed for these WiFi checks; no ESP or PIC firmware was flashed. Asked whether the bridge LED recovered after restoring gateway mode. Hardware bus acceptance remains open.

User power-cycled the USB supply; the Honeywell bridge still flashes red three times. WiFi inspection confirms the ESP rebooted successfully (bootcount 10, uptime 1 minute, free internal heap 32116 bytes), both OT peers are detected, and gateway mode is ON. A 12-second post-reboot WebSocket capture now contains 12 T00030000 requests and 10 B4003410B replies (MsgID 3 slave configuration), with no status/temperature frames. The repeated transaction changed after a real power cycle, while the lack of normal polling and bridge fault remain. Next physical isolation step is temporarily reconnecting the bridge directly to the boiler in the previously working topology, with both boiler and Nodo unpowered during rewiring, and checking whether the bridge recovers. No firmware or further configuration changes made.

Physical comparison: user reconnects the Honeywell OpenTherm bridge directly to the Remeha boiler and confirms normal operation returns. Failure is therefore specific to the topology with Nodo inserted; this does not distinguish carrier electronics, wiring, PIC firmware/settings, or ESP interactions. User requested searching Nodo/community forums for Honeywell plus Remeha reports. Found an exact Evohome/Nodo/three-red-flashes report from December 2022 on Tweakers (https://gathering.tweakers.net/forum/list_messages/2161066), referring to an answer at https://domoticaforum.eu/viewtopic.php?p=101107#p101107. Browser reached the real Domoticaforum login page: registration and login are required to read that forum; the linked answer has not been inspected. Also found a September/October 2025 Evohome R8810A plus Bosch report with the same red-flash symptom, where the author reports recovery after replacing/reloading PIC firmware; our PIC gateway 6.8 identity has already been verified and that report is not proof of the same cause here. No hardware or firmware modifications performed during research.

Latest head-on user photo confirms four wires in four separate spring terminals: each thermostat and boiler wire has its own terminal. The earlier suspicion of two boiler wires sharing one terminal was incorrect and withdrawn. User performed the isolation test with the S2 module physically removed and reports that the Honeywell bridge still flashes red three times. Active S2 firmware is therefore not required for the failure; PIC firmware and persisted PIC settings remain present. Combined with direct bridge-to-boiler recovery and the previous unsuccessful GW=0 monitor-mode test, the official OTGW troubleshooting guide points the next investigation toward the OpenTherm line-driver hardware/power levels, without yet proving a defective component. No source, ESP firmware, or PIC firmware changes made.

With the S2 still removed and both OpenTherm peers connected, user reports DC voltage Therm=7.1 V and Boiler=6.0 V. These loaded DC readings do not show a missing bus supply, but cannot verify pulse levels, current modulation, timing, or successful communication. Next non-invasive electrical check is the unloaded Therm terminal voltage with the Honeywell pair temporarily disconnected and Nodo USB-powered; the official OTGW troubleshooting guide specifies approximately 18-24 V unloaded.

Unloaded Therm measurement: user disconnected the Honeywell pair, left the S2 removed, powered Nodo by USB with the boiler off, and reports 23.6 V at the empty Therm terminals. This is within the official 18-24 V unloaded range. It supports the presence of the Therm-side high-voltage supply but does not verify the two current levels, optocoupler delays, or return-message delivery. Next preparation is a direct wired USB connection to the Nodo carrier with the S2 absent, to observe the PIC independently. PIC firmware remains unchanged; any diagnostic firmware programming would require a separately reviewed plan because TASK-1190 explicitly preserves the PIC image.

Direct carrier USB is detected as /dev/cu.usbserial-10 (CH340, VID/PID 1A86:7523). A 25-second read-only 9600 8N1 capture contains 25 T00030000 / 25 B4003410B pairs and unsolicited PR reports. The S2 HTTP interface still answered at 192.168.0.251; user confirms S2 has been reinstalled, so this USB capture is not an independent S2-absent test. Submitted GW=0 through the existing REST command queue; direct USB confirms GW: 0 followed by PR: M=M from queued PR=M. Mode is therefore now Monitor; persisted ESP boot command remains GW=1 and must not run during the forthcoming no-S2 comparison. A subsequent 18-second USB capture contains only T80730000 and BC073041E (OEMDiagnosticCode 1054), with no status or temperature polling. User screenshot shows flow/return 37.6 C and pressure 1.20 bar and reports two green bridge flashes at startup followed by red. Current REST otmonitor has no temperature/pressure fields and MsgID0 epochs remain zero, so the screenshot does not establish sustained current polling. PIC firmware remains unchanged. Next matched physical test is cold start in confirmed monitor mode with S2 removed, observing bridge LED and the direct USB stream.

User obtained the previously inaccessible Domoticaforum answer as a screenshot: hvxl/Schelte recommends VR=3 (1.216 V), or VR=2 (1.088 V), for a PIC16F1847 whose measured boiler high level is below the default comparator reference; Akatar confirms this solved his Evohome case. This is a calibration hypothesis for our board, not proof of a faulty component. The S2 is currently still present and REST command queue available. Queued PR=V and direct USB confirms the original reference setting is 5; rollback is VR=5. Trying VR=3 first in the current confirmed monitor mode, checking acknowledgement and PR=V readback before judging the subsequent bus traffic. No PIC or ESP firmware flashing and no source changes.

VR=3 is acknowledged and independently read back as PR: V=3. During 41 seconds in monitor mode, USB still contains only T80730000 / BC073041E and no status/temperature messages; user confirms bridge remains three-red. Restored desired gateway mode through queued GW=1; USB acknowledges GW: 1 and PR: M=G. Another 33 seconds in gateway mode still contains only the same MsgID115 request/reply. Trying the second comparator calibration from the supplied forum answer, VR=2, with acknowledgement/readback and subsequent capture. Original setting remains documented as VR=5 for rollback. Firmware remains unchanged.

VR=2 is acknowledged and read back as PR: V=2; current PIC mode is confirmed Gateway (PR: M=G). A 49-second capture before any full power cycle still contains only T80730000 / BC073041E. This establishes no immediate recovery after either threshold change, but neither VR=3 nor VR=2 has yet been tested from a fresh bridge power-up. User asks whether Nodo should restart between tests. The VR command applies directly and persists in EEPROM, but a full Nodo USB power cycle also restarts the bus-powered Honeywell bridge and gives a clean initial handshake. Requested one USB power cycle with the current VR=2/Gateway setting; retain S2 and wiring for a matched test. Await bridge LED and renewed USB/REST traffic after reboot.

User completed the full Nodo USB power cycle with the boiler left on: bridge again gives two green flashes at startup, then three fast red flashes. ESP bootcount is now 14. Queued read-only PR=V and PR=M, confirmed through direct USB as V=2 and M=G. A 29-second capture contains only repeated T80730000 / BC073041E. VR=2 is therefore persisted but has not restored communication from a fresh bridge boot. VR=3 has only been tested without a full bridge power cycle so far; restore VR=3 and confirm readback before requesting a single comparable Nodo-only USB cycle. Boiler restart is unnecessary for this comparison. No firmware/source changes.
<!-- SECTION:NOTES:END -->
