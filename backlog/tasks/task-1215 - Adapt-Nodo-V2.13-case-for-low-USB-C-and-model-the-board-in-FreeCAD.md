---
id: TASK-1215
title: Adapt Nodo V2.13 case for low USB-C and model the board in FreeCAD
status: In Progress
assignee:
  - '@codex'
created_date: '2026-10-05 13:30'
updated_date: '2026-10-05 19:03'
labels: []
dependencies: []
ordinal: 317000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Adapt the existing WEMOS click-in case to the low USB-C on the Nodo V2.13 using FreeCAD MCP. Preserve the original references and internal board supports and lid mating geometry, add an editable board fit model, and provide a modern rounded case with a closed USB-shaped port and printable exports. Distinguish geometric checks at estimated dimensions from physical fit acceptance.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The original case is preserved as a reference and the modified USB opening clears the board socket and cable housing.
- [x] #2 Editable FreeCAD board model includes the PCB, mounting holes, terminal block, USB-C socket and major component envelopes, with measured and estimated dimensions distinguished.
- [x] #3 Saved FCStd and printable STL exports are inspected in FreeCAD and checked for valid watertight geometry and board/cable clearance.
- [x] #4 A modern case variant has rounded outside corners, a softened lid rim and a simpler ventilation pattern while preserving the existing PCB supports, clips and low USB access.
- [x] #5 The modern case uses a closed rounded USB opening, without the original large upper notch, that clears the estimated cable housing at the documented socket height.
- [ ] #6 The revised base omits one short-side PCB clip and retains the accepted USB, walls, lid, mounting supports and remaining clips; valid CAD/STL exports are provided for insertion testing.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Follow the user correction: retain the accepted case geometry, with no wall or flex-pocket changes. 2. Remove only the PCB clip on the short S2-side wall so the PCB can slide under the opposite clip and lower into the base. 3. Verify the removed region, unchanged USB/lid/supports and valid watertight exports. 4. Deliver the revised base and native CAD for physical insertion confirmation.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Source base and lid located in Downloads/OCMEROS/opentherm-gateway-click-in-case-wemos. FreeCAD was closed; opened the installed application and confirmed MCP healthy (addon 0.1.25). Source meshes are closed solids: base 4296 facets, 105.3 x 58.7 x 17.6 mm; lid 1350 facets, assembled Z 9.6..29.25 mm. Awaiting clarification of which USB port; original assembly photos indicate the low main-board USB-C port.

User confirms the obstructed connector is USB-C on the main Nodo board. The source case notch is 10 mm wide with its bottom at Z=7.6 mm, originally intended for USB-B. Board support surface is Z=4.6 mm, case floor Z=1.6 mm, support peg centers (10.5,9.6), (95.1,9.6), (10.5,49.2), (95.1,49.2). The FreeCAD MCP headless helper now works after exposing the installed freecadcmd through /opt/homebrew/bin; no MCP config changes needed.

Created editable assembly and standalone board FCStd through FreeCAD MCP, plus STEP board/base and watertight STL base/lid. Original case STL reference retained byte-identically. New opening 16 mm wide, lower edge Z=0.8 mm vs original Z=7.6 mm, top Z=12 mm. Tested nominal USB center Z=7.8 mm and plug 12.5 x 7.5 mm: old case overlap 86.80 mm3, new case/lid overlap 0; PCB/component envelopes clear both. Native parameter expressions were exercised and restored; CAD reopened and exports verified. README distinguishes STL-derived supports/slot from estimated PCB/component/USB/plug dimensions. Physical dimensions question remains unanswered, so AC1 and task completion are pending hardware measurements; no fit guarantee. PR checklist reviewed: firmware/browser/MQTT/build tests are inapplicable to this CAD-only task, which adds CAD and its README without changing firmware, build tools or web assets. Existing unrelated OTA/runtime changes left untouched. Branch has no configured upstream; no publication attempted.

User extends the design scope: modern rounded exterior and a neat closed USB-shaped opening instead of the wide open notch. New styling is a separate variant; USB fit remains provisional until socket height and plug dimensions are measured.

Modern variant saved as Nodo_V213_modern_case.FCStd. Outer 109.3 x 62.8 x 29.25 mm, corners R5, lid rim R1, nine rounded vents and 0.35 mm recessed NODO inscription. Original supports and internal lid mating retained. Closed USB opening 16 x 9.5 mm, R4, center Z7.8, bottom Z3.05; old upper notch restored. No overlap with lid, PCB, model components, USB socket or estimated 12.5 x 7.5 mm cable housing. Base and lid are valid single solids; STL meshes watertight, STEP and FCStd reopened, native center parameter verified. Modern previews, printable exports and modern_fit_check.json saved. AC1 remains pending real USB/socket and plug measurements. Firmware PR checklist gates do not apply to CAD-only files; task stays In Progress and is not committed/pushed as completed.

User printed/tested the modern case and confirms the USB opening and overall case are good. PCB insertion is very difficult at the clips, especially the short sidewalls; investigate clip deflection blocked by the added outer jacket. Previous zero seated-overlap checks did not cover insertion or flex.

Geometry confirms original short-wall clip faces are unchanged, but backing wall at the clips grew from 1.65 to 3.65 mm. The seated model check also used a PCB envelope inside the clip lips, so it could not verify insertion. Plan hidden relief pockets with 1.0 mm exterior skin, isolated flexible clip tongues, 0.5 mm outward relocation of each short-wall clip and reduced retaining overhang, preserving all support pins and accepted USB/lid geometry.

User explicitly rejects broader wall/relief changes and prefers either omitting one short-side clip or trimming both slightly. Chosen minimal repair: omit the S2-side short-wall clip. Discard the unissued relief-pocket candidate; do not wait for PCB measurements or resize the case.

V2 removes only the S2-side short-wall PCB clip (49.69 mm3), with all other base geometry retained. Confirmed zero geometric difference at the accepted USB region, opposite clip and four support regions; unchanged lid; base valid single solid; STL watertight; saved FCStd reopened and inspected in FreeCAD. Revised base exported as Nodo_V213_modern_bottom_v2.stl. Physical insertion confirmation remains pending; discarded relief-pocket variant was overwritten by this minimal revision.
<!-- SECTION:NOTES:END -->
