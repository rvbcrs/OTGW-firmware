---
id: TASK-1195
title: Diagnose Honeywell-Remeha OpenTherm signal through Nodo V2.13
status: In Progress
assignee:
  - '@codex'
created_date: '2026-10-02 12:58'
updated_date: '2026-10-02 14:56'
labels: []
dependencies: []
references:
  - 'https://otgw.tclcode.com/diagnose.html'
  - 'https://domoticaforum.eu/viewtopic.php?p=101107'
type: spike
ordinal: 314000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The Honeywell bridge works directly with the Remeha boiler but reports three red flashes through the Nodo, including without the S2. VR=2 and VR=3 cold starts did not restore communication. The user has installed PIC16F1847 diagnose 2.2 to measure signal levels and timing; use existing firmware diagnostics and restore gateway 6.8 after the diagnostic work.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Capture and assess voltage levels and pulse timing from both connected interfaces
- [x] #2 Identify the next hardware test or a supported correction from measured evidence
- [ ] #3 Restore gateway 6.8 and verify PIC settings and ongoing OpenTherm traffic
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Use the existing diagnose 2.2 menu and REST transmitter, capture the PIC USB output, accept the suggested reference 5, then measure thermostat and boiler bit timings. Compare measurements with the official limits. Run an isolated loopback test only if required and after the user reconnects the low-voltage wires. Restore the existing gateway 6.8 image and verify settings, traffic and physical bridge behavior.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
User independently flashed diagnose 2.2 using the built-in PIC updater; live API confirms PIC16F1847 diagnose 2.2 and successful flash at 100%. Screenshot test 5: Vdd 3.313 V, reference 1.446 V, Thermostat 0.889/2.135 V, Boiler 0.000/2.682/2.698 V, suggested reference setting 5. Both signal ranges straddle the current comparator reference.

Accepted reference setting 5 through the existing guarded diagnose REST input; USB captured the returned menu. Test 2 captured 12 thermostat messages, 732 pulse intervals: half-bit 498..505 us, full-bit 999..1006 us, no interval outside official limits, all frames start with a half-bit. Test 3 captured 12 boiler messages, 684 intervals: half-bit 499..502 us, full-bit 1000..1002 us, no out-of-range interval, all frames start with a half-bit. Captures: /tmp/nodo-diagnose-thermostat-timing.txt and /tmp/nodo-diagnose-boiler-timing.txt. These verify incoming comparator timing only; delivery back to the thermostat is not verified. Both tests stopped with CR and the diagnostic menu returned. Requested bridge LED state under diagnose before choosing loopback test 4 or gateway firmware/settings analysis.

Test 6 captured idle intervals B 32.873..36.422 ms and T 901.550..903.944 ms, showing timely boiler-side activity followed by approximately 1 Hz thermostat retries. A normal gateway command CS=0 was also sent by the running system during this diagnostic test and terminated it with Invalid test; no CS command was sent by our diagnostic driver. This is test interference, not evidence of the underlying hardware cause. Diagnostic menu was restored with CR. Capture: /tmp/nodo-diagnose-idle-times.txt.

User confirms the Honeywell bridge still gives three red flashes under diagnose 2.2. Voltage threshold and incoming timings pass, while direct bridge-to-boiler works and the failure also occurs with S2 removed. Next supported test is official diagnose test 4 (delay symmetry), with actual boiler and thermostat disconnected and the two Nodo interfaces connected together by two short wires. This checks the analog transfer paths; no defective component has yet been established. Gateway restoration remains pending until the isolated test is completed.

User reported loop installed. Test 4 via guarded diagnose REST input returned Interfaces do not appear to be looped, before any CS=0 interference and without delay measurements. Loop test 5 then measured Vdd 3.313 V, reference 1.446 V, Thermostat single level 2.112 V, Boiler single level 0.000 V. Left at reference prompt [5]. Official published diagnose source 2.1.1 (6.8 source bundle) checks both comparator outputs after driving RA3 and RA4 low and times out after roughly 65 ms; source version differs from installed diagnose 2.2, so not asserted as exact current binary behavior. Requested DC voltage across both connector pairs to verify the external loop electrically. New photo shows separate black/red wires on both connector pairs; cable ends and their join are outside frame, so photo alone cannot verify the loop. Asked whether black ends are joined together and red ends together with boiler and bridge disconnected.

User confirms black-to-black/red-to-red loop, supplied full photo showing the complete loop with boiler and bridge detached, and measured 16.9 V DC across BOTH Therm and Boiler pairs. Repeated guarded test 4 returned the same no-loop error with no normal-command interference. User independently ran test 4 in the UI and obtained the identical error. This is reproducible failure of the standalone Nodo hardware test, beyond mere terminal appearance. Official creator forum thread https://otgw.tclcode.com/support/forumpost/1c68530c0e explicitly recommends Nodo repair for test 4 failing with a correct loop; it concerns Nodo V2.13. Component fault not identified. Device gateway.hex was downloaded read-only, Intel HEX checksums and EOF validated, and compared byte-for-byte against official PIC16F1847 gateway 6.8: identical 27180 bytes, SHA256 55316ebc48ed6470c103e57927546e3a3881eeda7c8dd7588866d4788895fd6b. Restoring the existing verified gateway image using the built-in local PIC updater; not OTmonitor over WiFi.

Gateway restoration DID NOT START: prerequisite device/info GET failed with host down before the upgrade request could be made. A second HTTP check and ping also failed; CH340/ESP USB enumeration is now empty. No PIC write or erase was requested. Last verified running PIC firmware remains diagnose 2.2; restoration AC #3 remains unchecked. Requires the Nodo to be reachable again before any restore attempt.

User physically removed S2 and explicitly requested repeating test 4. CH340 USB reappeared as /dev/cu.usbserial-10. Used direct wired diagnostic-menu input only (CR to request menu, then 4+CR); confirmed diagnose 2.2 banner and test prompt BEFORE sending the test. Test 4 with S2 absent again returned Interfaces do not appear to be looped, with no S2 command interference. Complete transcript /tmp/nodo-diagnose-delay-symmetry-without-s2.txt. Demonstrates this standalone test failure also occurs without the S2 installed; does not establish a specific defective component or the historical cause of damage. PIC remains diagnose 2.2, diagnostic menu idle. No firmware flash requested in this repeat.

After user removed the loop and left only USB connected, both CH340 and S2 HTTP became reachable again; device/info confirmed diagnose 2.2 on PIC16F1847. Restored the previously verified gateway.hex 6.8 via the built-in local UART updater. Progress reached 100% with PIC upgrade was successful; subsequent device/info reports gateway 6.8 and unchanged ESP bootcount 19/freeheap 32116. Direct USB stream confirms actual OpenTherm Gateway 6.8 boot banner, Thermostat disconnected and repeated R00000000 standalone status requests. No boiler or thermostat is connected, so these generated requests verify PIC boot/UART operation only, not working physical boiler integration. Querying PR=V and PR=M through the existing command queue to verify the restored settings.

Restoration verification complete: queued PR=M returned PR: M=G (gateway mode); separately queued PR=V returned PR: V=5. Live device/info reports gateway 6.8, otgwmode ON, thermostatconnected false, boilerconnected false, freeheap 32224. Captured 22 consecutive R00000000 requests in 22 seconds with only USB and empty interfaces, as expected. PIC firmware restoration and standalone runtime are verified; working bidirectional boiler/bridge integration remains unverified and the reproduced independent loopback hardware fault remains unresolved. Evidence: /tmp/nodo-gateway-restored-settings-usb.txt and /tmp/nodo-gateway-restored-reference-usb.txt.

Additional public OTGW forum research: https://otgw.tclcode.com/support/forumpost/99ce149338 (Michel, Oct 2025) reports Nodo V2.13 + Honeywell T87M2018 + Remeha Tzerra Ace 28C with the identical correctly-looped diagnose test 4 error. OTGW author explicitly identifies this result as broken hardware and recommends contacting Nodo for repair. This is independent of Sjaak Dec 2025 in https://otgw.tclcode.com/support/forumpost/1c68530c0e, whose diode repair did not resolve his recurring test 4 failure. Another independent report https://otgw.tclcode.com/support/forumpost/19ecda86a3 (Pete, Aug 2026, Nodo V2.11 + Evohome + ATAG) was resolved by reflowing PIC socket and OT terminal solder joints, but his loop test passed, so this is a different failure mechanism and not proof of the cause on this board. Read-only research; device firmware/settings unchanged.
<!-- SECTION:NOTES:END -->
