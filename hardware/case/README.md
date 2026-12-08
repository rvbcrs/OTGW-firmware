# Nodo V2.13 case and board fit model

## Clip-fit revision v2

The printed modern case and USB opening were accepted by the user, but inserting
the PCB between the short-side clips was difficult. V2 removes **only the PCB
clip on the short wall next to the S2 module**. The opposite end clip and three
long-side clips remain, so the PCB can be slid under the retained end clip and
lowered onto its supports. There are no wall, flex-pocket, USB or lid changes.

- `Nodo_V213_modern_bottom_v2.stl`: revised base; print this with the existing lid.
- `Nodo_V213_modern_case_v2.FCStd`: editable revised assembly.
- `Nodo_V213_modern_bottom_v2.step`: revised solid base.
- `v2_fit_check.json`: checks for this revision.

The change removes 49.69 mm3 within the one clip's footprint. FreeCAD verified
that the USB region, opposite clip, mounting supports and lid are unchanged.
The base is a valid single solid and the STL is watertight. The revised PCB
insertion still needs a print test; the board model's dimensions remain estimates.

## Modern rounded variant

`Nodo_V213_modern_case.FCStd` is the updated editable assembly. It retains the
original internal supports and lid mating geometry, with 5 mm rounded outside
corners, a 1 mm rounded lid rim, nine rounded ventilation slots and a shallow
NODO inscription. Overall size is 109.3 x 62.8 x 29.25 mm. The additional exterior
material leaves the board and mounting positions unchanged. The dark base and
light lid are preview colors; both parts can be printed in any color.

The USB opening is a **closed rounded opening**, 16 x 9.5 mm with a 4 mm corner
radius, centered at X 60.65 / Z 7.8 mm. It extends from Z 3.05 to 12.55 mm.
The original upper USB notch is filled, preserving the lid's mating clearance.
The extra exterior wall is also opened through, so it does not obstruct the plug.

- `Nodo_V213_modern_bottom.stl` and `Nodo_V213_modern_lid.stl`: printable parts.
  The lid is exported with its outside top on the bed.
- `Nodo_V213_modern_bottom.step` and `Nodo_V213_modern_lid.step`: solid exports.
- `Nodo_modern_closed_preview.png`: assembled preview.
- `Nodo_modern_open_preview.png`: board fit-model preview inside the base.
- `modern_fit_check.json`: recorded geometric checks.

Both parts are valid single solids and their STL meshes are watertight. The
case halves, PCB, estimated components, USB socket and test cable housing have
zero volumetric overlap. The support positions are retained. Reopened FCStd and
STEP files were checked, and changing the native USB center parameter moves
both the opening and socket as expected.

For this variant, edit `Dimensions.UsbCenterZ`, `UsbCenterX`, `UsbOpeningWidth`
and `PlugHeight`. Opening height is `PlugHeight + 2 mm`; corner radius is edited
on `RoundedUsbPort`. `UsbOpeningBottom` and `UsbOpeningTop` belong to the earlier
open-notch variant below. Recompute and export after changing dimensions.

**Physical USB/socket, cable and component measurements remain unconfirmed.**
The rounded port clears the current estimated 12.5 x 7.5 mm rectangular cable
housing; this is a provisional fit model, not a confirmed fit on the real board.

## Earlier USB-fit variant

Created and inspected through FreeCAD MCP for the installed Nodo V2.13 and S2 Mini.
The original WEMOS click-in base is retained, with a wider opening extended down
for the main-board USB-C cable. The matching lid geometry is unchanged.

## Files

- `Nodo_V213_USBC_case.FCStd`: editable assembly, original base/lid references,
  modified base, board model and a hidden cable-housing test envelope.
- `Nodo_V213_board.FCStd`: standalone editable board fit model, including the S2
  Mini envelope. It uses the same assembly datum as the case.
- `Nodo_V213_case_bottom_USBC.stl`: modified base, ready to import into a slicer
  for a **provisional fit test**.
- `Nodo_case_lid.stl`: unchanged lid, flipped with its outer top face on the bed.
- `Nodo_V213_case_bottom_USBC.step` and `Nodo_V213_board.step`: solid CAD exports.
- `fit_check.json`: geometry-check snapshot for the dimensions below.

Open either FCStd file in FreeCAD and select `Dimensions` to edit its properties.
The case opening and USB position use native expressions. Recompute and export
a fresh STL after changing a dimension; the existing exports/report do not
update automatically. The S2 Mini is a separate group that can be hidden.

## Dimensions and confidence

| Dimension | Value (mm) | Basis |
| --- | ---: | --- |
| Base outer size | 105.3 x 58.7 x 17.6 | Original STL |
| Inner floor height | 1.6 | Original STL |
| PCB support height | 4.6 | Original STL |
| Support centers | X 10.5 / 95.1, Y 9.6 / 49.2 | Original STL |
| Old USB opening | 10 wide, lower edge Z 7.6 | Original STL |
| New access opening | 16 wide, Z 0.8 to 12.0 | Design choice |
| Local floor remaining below opening | 0.8 | Design choice |
| PCB fit envelope | 97.8 x 51.4 x 1.6 | Inferred from original clips/supports |
| USB-C center | X 60.65, Z 7.8 | X from old slot; Z estimated |
| Test cable plastic housing | 12.5 wide x 7.5 high | Estimate, not measured |

Coordinates refer to the case's outside bottom at Z=0. The USB center estimate
is therefore 6.2 mm above the **inside** floor. Both are explicitly provisional.
Confirm the real USB center height and plastic plug width/height before claiming
the print fits. Case changes remove about 253 mm3 of plastic, leaving the existing
support pegs, clip layout and outer dimensions intact.

The board is a mechanical **fit model**, not an exact PCB or electrical design.
Major parts and their approximate positions come from the supplied V2.13 photos:
PCB, four mounting holes, PIC/socket, USB-C socket, terminal block, reset button,
status LEDs, interface chips, module headers and the S2 Mini. Component dimensions
and silkscreen are approximate. In particular, the terminal-block and daughterboard
envelopes have not been measured on the hardware.

## Verification

FreeCAD reopened both documents and verified that the native expressions move
the USB socket and adjust the opening, then restored the exported dimensions.
The base is a valid single solid; the base and lid STL files are watertight.
The modelled plastic plug overlaps the original base by 86.80 mm3 and overlaps
the modified base/lid by 0 mm3. The inferred PCB envelope and estimated component
envelopes have no overlap with the case/lid at these settings. This is a CAD check
of the stated estimates, not a physical fit measurement.

## Original design

The source is **OpenTherm Gateway Click-In Case WEMOS**, downloaded in the OCMEROS
archive: <https://cults3d.com/en/3d-model/gadget/opentherm-gateway-click-in-case-wemos>.
The original base and lid are preserved under `reference/`. This local adaptation
does not establish a new license for those source files; retain the original
creator's attribution and check the listing's terms before redistributing.

The older Nodo assembly manual in `../Assembly_and_use_OTGWV2.3_1x4_EN_NL.pdf`
describes the USB-B carrier used as a reference by the old case. The installed
V2.13 has USB-C; its supplied photos were used for the new component layout.
