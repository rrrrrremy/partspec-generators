"""StepperOnline motors by model number."""
from __future__ import annotations

import math
from typing import Any, NamedTuple

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polygon,
    RectangleRounded,
    Shape,
    extrude,
    fillet,
    insert,
)

from ..domains import GENERATOR_DOMAINS
from ..metadata import utc_now_iso
from ..dimensions import CitationDerivation, Dimension, Invariant, PartSpec


def _license() -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": "Generated from public engineering standards by PartSpec.",
    }


def _closed(count: int = 1) -> tuple[Invariant, ...]:
    return (Invariant(("closed_solids",), 1), Invariant(("solid_count",), count))


def _frame(origin_feature: str, primary: str, mating: str, placement=(0.0, 0.0, 0.0)) -> dict[str, Any]:
    return {
        "units": "mm",
        "handedness": "right",
        "origin_feature": origin_feature,
        "placement_origin_mm": list(placement),
        "primary_axis": primary,
        "mating_axis": mating,
    }


def _hole(hole_id: str, x: float, y: float, z: float, axis_z: float, diameter: float,
          depth: float, thread: str | None = None) -> dict[str, Any]:
    hole = {
        "id": hole_id,
        "center_mm": [round(x, 3), round(y, 3), round(z, 3)],
        "axis": [0.0, 0.0, axis_z],
        "diameter_mm": diameter,
        "depth_mm": depth,
        "hole_type": "threaded" if thread else "through",
    }
    if thread:
        hole["thread_depth_mm"] = depth
        hole["thread_spec"] = thread
        hole["recommended_fastener"] = thread.split("x")[0]
    return hole


def _manifest(
    *,
    part_id: str,
    name: str,
    summary: str,
    category: str,
    subcategory: str,
    tags: list[str],
    standards: list[str],
    supplier: dict[str, Any],
    provenance_notes: str,
    frame: dict[str, Any],
    mating_faces: list[dict[str, Any]],
    holes: list[dict[str, Any]],
    shafts: list[dict[str, Any]],
    patterns: list[dict[str, Any]] | None = None,
    critical: list[dict[str, Any]] | None = None,
    mass_g: float | None = None,
    generator: str,
    params: dict[str, Any],
    tolerance: float = 0.1,
) -> dict[str, Any]:
    envelope: dict[str, Any] = {"critical_protrusions": critical or []}
    if mass_g is not None:
        envelope["mass_g_est"] = round(mass_g, 1)
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": category,
        "subcategory": subcategory,
        "tags": tags,
        "standards": standards,
        "supplier": supplier,
        "license": _license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": f"PartSpec {subcategory.replace('_', ' ')} parametric generator (build123d)",
            "tolerance_mm": tolerance,
            "verified_at": utc_now_iso(),
            "notes": provenance_notes,
        },
        "frame": frame,
        "envelope": envelope,
        "datums": {
            "mating_faces": mating_faces,
            "mounting_patterns": patterns or [],
            "mounting_holes": holes,
            "ports_and_shafts": shafts,
        },
        "keepout_zones": [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.3,
            "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.1,
        },
        "parametric": {"generator": generator, "params": params},
    }


# ---------------------------------------------------------------------------
# StepperOnline drawings
# ---------------------------------------------------------------------------

class Flat(NamedTuple):
    across: float
    length: float
    double: bool = False  # Two perpendicular flats on 34HS27-4004S


class Keyway(NamedTuple):
    width: float
    length: float
    depth: float


class FittedKey(NamedTuple):
    width: float
    length: float
    over_key: float


class StepperDimensions(NamedTuple):
    face: float
    pitch: float
    hole: float
    thread: str | None
    tap_depth: float | None
    pilot: float
    pilot_height: float
    diameter: float
    shaft: float
    body: float
    feature: Flat | Keyway | FittedKey | None = None


# Nominal dimensions in mm from StepperOnline drawings.
# The shaft projection starts at the mounting face and includes the pilot.
STEPPERONLINE_MODELS = {
    "8HS11-0204S": StepperDimensions(20.3, 15.4, 2, "M2x0.4", 2.5, 16, 1.5, 4, 10, 27.3, Flat(3.5, 7.0)),
    "8HS13-0604S": StepperDimensions(20.3, 15.4, 2, "M2x0.4", 2.5, 16, 1.5, 4, 10, 33, Flat(3.5, 7.0)),
    "8HS15-0304S": StepperDimensions(20.3, 15.4, 2, "M2x0.4", 2.5, 16, 1.5, 4, 20, 38, Flat(3.5, 15.0)),
    "8HS15-0604S": StepperDimensions(20.3, 15.4, 2, "M2x0.4", 2.5, 16, 1.5, 4, 10, 38, Flat(3.5, 7.0)),
    "11HS12-0674S": StepperDimensions(28.2, 23, 2.5, "M2.5x0.45", 4.0, 22, 2, 5, 20, 31.5),
    "11HS18-0674S": StepperDimensions(28.2, 23, 2.5, "M2.5x0.45", 4.0, 22, 2, 5, 20, 44.5, Flat(4.5, 15.0)),
    "11HS20-0674S": StepperDimensions(28.2, 23, 2.5, "M2.5x0.45", 4.0, 22, 2, 5, 20, 51, Flat(4.5, 15.0)),
    "14HS08-0404S": StepperDimensions(35.2, 26, 3, "M3x0.5", 4.5, 22, 2, 5, 12.5, 20),
    "14HS11-1004S": StepperDimensions(35.2, 26, 3, "M3x0.5", 4.0, 22, 2, 5, 24, 28, Flat(4.5, 15.0)),
    "14HS13-0804S": StepperDimensions(35.2, 26, 3, "M3x0.5", 4.5, 22, 2, 5, 24, 34, Flat(4.5, 16.5)),
    "14HS20-1504S": StepperDimensions(35.2, 26, 3, "M3x0.5", 4.5, 22, 2, 5, 24, 52, Flat(4.5, 15.0)),
    "17HS08-1004S-H": StepperDimensions(42.3, 31, 3, "M3x0.5", 2.5, 22, 2, 5, 20, 21.5, Flat(4.5, 16.5)),
    "17HS10-0704S": StepperDimensions(42.3, 31, 3, "M3x0.5", 4.5, 22, 2, 5, 20, 25),
    "17HS13-0404S": StepperDimensions(42.3, 31, 3, "M3x0.5", 4.5, 22, 2, 5, 20, 34, Flat(4.5, 15.0)),
    "17HS15-1504S1": StepperDimensions(42.3, 31, 3, "M3x0.5", 4.5, 22, 2, 5, 24, 39, Flat(4.5, 15.0)),
    "17HS19-2004S1": StepperDimensions(42.3, 31, 3, "M3x0.5", 4.5, 22, 2, 5, 24, 48, Flat(4.5, 15.0)),
    "17HS24-2104S": StepperDimensions(42.3, 31, 3, "M3x0.5", 4.5, 22, 2, 5, 24, 60, Flat(4.5, 15.0)),
    "23HS16-0884S": StepperDimensions(57, 47, 5.1, None, None, 38.1, 1.6, 6.35, 20.6, 42, Flat(5.85, 15.0)),
    "23HS20-2004S": StepperDimensions(57, 47, 5.1, None, None, 38.1, 1.6, 6.35, 21, 52, Flat(5.85, 15.0)),
    "23HS22-2804S": StepperDimensions(57, 47, 5, None, None, 38.1, 1.6, 6.35, 21, 56, Flat(5.85, 15.0)),
    "23HS30-2804S": StepperDimensions(57, 47, 5.1, None, None, 38.1, 1.6, 6.35, 21, 76, Flat(5.85, 15.0)),
    "23HS41-1804S": StepperDimensions(57.3, 47.14, 5.2, None, None, 38.1, 1.6, 8, 20.6, 102, Flat(7.0, 15.0)),
    "23HS45-4204S": StepperDimensions(57, 47, 5.1, None, None, 38.1, 1.6, 10, 24, 113, Flat(9.5, 20.0)),
    "34HS27-4004S": StepperDimensions(85.8, 69.6, 6.5, None, None, 73, 1.6, 14, 32, 68, Flat(13, 25, double=True)),
    "34HS31-5504S": StepperDimensions(85.8, 69.6, 6.5, None, None, 73, 1.6, 14, 35, 80, Keyway(5, 25, 3)),
    "34HS38-5204S": StepperDimensions(86, 69.5, 6.5, None, None, 73, 1.6, 14, 34, 97.5, Flat(13, 25)),
    "34HS46-6004S1": StepperDimensions(86, 69.6, 6.5, None, None, 73, 1.6, 14, 32, 118, FittedKey(5, 25, 16)),
    "34HS59-6004S": StepperDimensions(86, 69.6, 6.5, None, None, 73, 2, 14, 37, 151.5, FittedKey(5, 25, 16)),
}


STEPPERONLINE_PRODUCT_URLS = {
    "8HS11-0204S": "https://www.omc-stepperonline.com/nema-8-bipolar-1-8deg-1-4ncm-1-98oz-in-0-2a-20x20x28mm-4-wires-8hs11-0204s",
    "8HS13-0604S": "https://www.omc-stepperonline.com/nema-8-bipolar-1-8deg-1-8ncm-2-55oz-in-0-6a-20x20x34mm-4-wires-8hs13-0604s",
    "8HS15-0304S": "https://www.omc-stepperonline.com/nema-8-bipolar-1-8deg-3ncm-4-25oz-in-0-3a-12v-20x20x38mm-4-wires-8hs15-0304s",
    "8HS15-0604S": "https://www.omc-stepperonline.com/nema-8-bipolar-1-8deg-4ncm-5-7oz-in-0-6a-6v-20x20x38mm-4-wires-8hs15-0604s",
    "11HS12-0674S": "https://www.omc-stepperonline.com/nema-11-bipolar-1-8deg-7ncm-9-91oz-in-0-67a-3-8v-28x28x31mm-4-wires-11hs12-0674s",
    "11HS18-0674S": "https://www.omc-stepperonline.com/nema-11-bipolar-1-8deg-9-5ncm-13-5oz-in-0-67a-4-6v-28x28x45mm-4-wires-11hs18-0674s",
    "11HS20-0674S": "https://www.omc-stepperonline.com/nema-11-bipolar-1-8deg-12ncm-17oz-in-0-67a-6-2v-28x28x51mm-4-wires-11hs20-0674s",
    "14HS08-0404S": "https://www.omc-stepperonline.com/nema-14-bipolar-1-8deg-5ncm-7-08oz-in-0-4a-10v-35x35x20mm-4-wires-14hs08-0404s",
    "14HS11-1004S": "https://www.omc-stepperonline.com/nema-14-bipolar-1-8deg-12-5ncm-17-7oz-in-1a-3-5v-35x35x28mm-4-wires-14hs11-1004s",
    "14HS13-0804S": "https://www.omc-stepperonline.com/nema-14-bipolar-1-8deg-18ncm-25-5oz-in-0-8a-5-4v-35x35x34mm-4-wires-14hs13-0804s",
    "14HS20-1504S": "https://www.omc-stepperonline.com/nema-14-bipolar-1-8deg-40ncm-56-7oz-in-1-5a-4-2v-35x35x52mm-4-wires-14hs20-1504s",
    "17HS08-1004S-H": "https://www.omc-stepperonline.com/nema-17-high-temp-stepper-motor-16ncm-22-7oz-in-extruder-motor-insulation-class-h-180c-17hs08-1004s-h",
    "17HS10-0704S": "https://www.omc-stepperonline.com/nema-17-bipolar-1-8deg-13ncm-18-4oz-in-0-7a-2-9v-42x42x25mm-4-wires-17hs10-0704s",
    "17HS13-0404S": "https://www.omc-stepperonline.com/nema-17-stepper-motor",
    "17HS15-1504S1": "https://www.omc-stepperonline.com/nema-17-bipolar-45ncm-63-74oz-in-1-5a-42x42x39mm-4-wires-w-1m-cable-connector-17hs15-1504s1",
    "17HS19-2004S1": "https://www.omc-stepperonline.com/nema-17-bipolar-59ncm-84oz-in-2a-42x48mm-4-wires-w-1m-cable-connector-17hs19-2004s1",
    "17HS24-2104S": "https://www.omc-stepperonline.com/nema-17-bipolar-1-8deg-65ncm-92oz-in-2-1a-3-36v-42x42x60mm-4-wires-17hs24-2104s",
    "23HS16-0884S": "https://www.omc-stepperonline.com/nema-23-bipolar-1-8deg-0-6nm-85oz-in-0-88a-6-6v-57x57x41mm-4-wires-23hs16-0884s",
    "23HS20-2004S": "https://www.omc-stepperonline.com/nema-23-bipolar-1-8deg-0-9-nm-127-5oz-in-2a-3-6v-57x57x52mm-4-wires-23hs20-2004s",
    "23HS22-2804S": "https://www.omc-stepperonline.com/nema-23-bipolar-1-8deg-1-26nm-178-4oz-in-2-8a-2-5v-57x57x56mm-4-wires-23hs22-2804s",
    "23HS30-2804S": "https://www.omc-stepperonline.com/nema-23-bipolar-1-8deg-1-9nm-269oz-in-2-8a-3-2v-57x57x76mm-4-wires-23hs30-2804s",
    "23HS41-1804S": "https://www.omc-stepperonline.com/nema-23-bipolar-1-8deg-2-4nm-340oz-in-1-8a-4-95v-57x57x104mm-4-wires-23hs41-1804s",
    "23HS45-4204S": "https://www.omc-stepperonline.com/nema-23-bipolar-3nm-425oz-in-4-2a-57x57x114mm-4-wires-stepper-motor-cnc-23hs45-4204s",
    "34HS27-4004S": "https://www.omc-stepperonline.com/nema-34-cnc-stepper-motor-3-4n-m-481-576oz-in-4-0a-85-8x85-8x68mm-4-wires-34hs27-4004s",
    "34HS31-5504S": "https://www.omc-stepperonline.com/nema-34-cnc-stepper-motor-4-5nm-637-25oz-in-5-5a-86x86x80mm-key-way-shaft-34hs31-5504s",
    "34HS38-5204S": "https://www.omc-stepperonline.com/nema-34-stepper-motor",
    "34HS46-6004S1": "https://www.omc-stepperonline.com/s-series-nema-34-stepper-motor-8-5nm-1203-94oz-in-14mm-key-way-shaft-1m-cable-34hs46-6004s1",
    "34HS59-6004S": "https://www.omc-stepperonline.com/s-series-nema-34-stepper-motor-bipolar-1-8deg-12-0-nm-1699-68oz-in-6-0a-86x86x151-5mm-4-wires-34hs59-6004s",
}


# The live omc-stepperonline.com download URLs block scripted clients, so link
# the Internet Archive snapshot of each drawing.
_DRAWING_SNAPSHOTS = {
    "8HS11-0204S": "20210507031148",
    "8HS13-0604S": "20201127192152",
    "8HS15-0304S": "20210423144809",
    "8HS15-0604S": "20201125164242",
    "11HS12-0674S": "20201019221555",
    "11HS18-0674S": "20210227235738",
    "11HS20-0674S": "20190921002955",
    "14HS08-0404S": "20250110130819",
    "14HS10-0404S": "20201202221441",
    "14HS11-1004S": "20210928192025",
    "14HS13-0804S": "20200926005847",
    "14HS20-1504S": "20201021155012",
    "17HS08-1004S-H": "20230507111758",
    "17HS10-0704S": "20220820044937",
    "17HS13-0404S": "20220120050445",
    "17HS15-1504S1": "20210612211949",
    "17HS19-2004S1": "20171114035657",
    "17HS24-2104S": "20220308045642",
    "23HS16-0884S": "20220626091450",
    "23HS20-2004S": "20201202223734",
    "23HS22-2804S": "20180202154059",
    "23HS30-2804S": "20190921004850",
    "23HS41-1804S": "20210419184529",
    "23HS45-4204S": "20180202153251",
    "34HS27-4004S": "20250110025405",
    "34HS31-5504S": "20201019222113",
    "34HS38-5204S": "20250110212944",
    "34HS46-6004S1": "20250110112214",
    "34HS59-6004S": "20211209015823",
}


NEMA17_DRAWINGS = (
    "https://raw.githubusercontent.com/TheJohannes58/BlueFlameCNC/"
    "b1ec77c4d566acd84794c3a5e77eb062ab5ffaa8/Build%20Resources/Electronics/Stepper%20Motors/PDF/"
)
# Newer (2022) drawing revisions of the first three NEMA 17 models, mirrored on GitHub.
# The 2019 archive copy of 17HS15-1504S1 gives a 42.0 MAX face; the 2022 revision gives 42.3 MAX.
_NEMA17_REVISED = {"17HS08-1004S-H", "17HS15-1504S1", "17HS19-2004S1"}


def _drawing(model: str) -> str:
    if model in _NEMA17_REVISED:
        return f"{NEMA17_DRAWINGS}{model}.pdf"
    live = f"https://www.omc-stepperonline.com/download/{model}.pdf"
    return f"https://web.archive.org/web/{_DRAWING_SNAPSHOTS[model]}/{live}"


def _legacy_dimensions(model: str) -> StepperDimensions:
    if model not in GENERATOR_DOMAINS["nema17_stepper"]["cases"][0]["model"]:
        raise ValueError(f"Unsupported StepperOnline NEMA 17 model: {model}")
    # Same drawing-sourced dimensions as stepperonline_stepper, so both generators agree per part id.
    return STEPPERONLINE_MODELS[model]


def _stepper_outline(width: float, corner: float, mode: Mode = Mode.ADD) -> None:
    a = width / 2
    b = a - corner
    Polygon((-b, -a), (b, -a), (a, -b), (a, b),
            (b, a), (-b, a), (-a, b), (-a, -b), mode=mode)


_STEPPER_APPROXIMATIONS = (
    "End cap thickness and split lines", "Rounded cap chamfers and stator corner chamfers",
    "Stator inset and sampled lamination grooves", "Annular mounting hole recesses",
    "Front face relief around pilot",
    "Rear bearing recess", "Rear screw heads and cross slots",
    "Flush cable grommet, wire ends and undimensioned rear cap placement",
)


def _stepper_case(face: float, body: float, centers: list[tuple[float, float]],
                  pilot: float, hole_d: float, depth: float) -> None:
    scale = face / 42.3
    # Limit the corner cuts by the available metal outside the mounting bores.
    margin = face / 2 - abs(centers[0][0])
    spot = hole_d / 2 + 0.62 * scale
    corner = min(4.8 * scale, 2 * margin - math.sqrt(2) * (spot + 0.15 * scale))
    # Leave one continuous core through both cap seams and all lamination grooves.
    cap = min(8.5 * scale, body * 0.30)
    stack = body - 2 * cap
    chamfer = 7.6 * scale
    if depth > cap:
        chamfer = min(chamfer, 2 * margin - math.sqrt(2) * hole_d / 2 - 0.6 * scale)
    with BuildSketch(Plane.XY.offset(-body)) as core:
        _stepper_outline(face - 0.16 * scale, chamfer)
    extrude(core.sketch, amount=body)
    for z in (-body, -cap):
        with BuildSketch(Plane.XY.offset(z)) as cover:
            _stepper_outline(face, corner)
            fillet(cover.vertices(), radius=1.6 * scale)
        extrude(cover.sketch, amount=cap)

    # Sample the fine laminations with a limited number of shallow perimeter cuts.
    layers = max(1, min(36, round(stack / (0.65 * scale))))
    groove_width = min(0.1 * scale, stack / 4)
    pitch = (stack - groove_width) / layers
    with BuildPart(mode=Mode.PRIVATE) as groove:
        with BuildSketch():
            _stepper_outline(face, chamfer - 0.1 * scale)
            _stepper_outline(face - 0.38 * scale, chamfer - 0.05 * scale, Mode.SUBTRACT)
        extrude(amount=groove_width)
    with Locations(*[(0, 0, -cap - groove_width - pitch * i) for i in range(layers + 1)]):
        insert(groove.part, mode=Mode.SUBTRACT)

    # Annular spot faces leave the full depth of the nominal bores intact.
    with BuildSketch() as front:
        Circle(min(pilot / 2 + 4.5 * scale, face / 2 - scale))
        Circle(pilot / 2, mode=Mode.SUBTRACT)
        with Locations(*centers):
            Circle(spot)
            Circle(hole_d / 2 + 0.25 * scale, mode=Mode.SUBTRACT)
    extrude(front.sketch, amount=-min(0.12 * scale, cap / 2), mode=Mode.SUBTRACT)

    # Keep rear recesses clear of the blind holes even on short custom bodies.
    rear_depth = min(1.2 * scale, (body - depth) * 0.45)
    screw = min(3.3 * scale, (2 * margin - corner) / math.sqrt(2) - 0.1 * scale)
    with BuildSketch(Plane.XY.offset(-body)) as rear:
        Circle(6.5 * scale)
        Circle(3.2 * scale, mode=Mode.SUBTRACT)
        with Locations(*centers):
            Circle(screw)
            Circle(screw - 0.5 * scale, mode=Mode.SUBTRACT)
    extrude(rear.sketch, amount=rear_depth, mode=Mode.SUBTRACT)
    with Locations(*[(x, y, -body) for x, y in centers]):
        for angle in (0, 90):
            Box(3.6 * scale, 0.7 * scale, rear_depth * (1.4 / 1.2), rotation=(0, 0, angle), mode=Mode.SUBTRACT)

    # Recess the grommet and four wire ends so nothing extends beyond the case.
    g = min(scale, cap / 5)
    exit_plane = Plane.XZ.offset(face / 2)
    with BuildSketch(exit_plane) as outlet:
        with Locations((0, -body + cap / 2)):
            RectangleRounded(7.4 * g, 4.4 * g, 0.8 * g)
            RectangleRounded(6.6 * g, 3.6 * g, 0.6 * g, mode=Mode.SUBTRACT)
            RectangleRounded(5.5 * g, 2.5 * g, 0.5 * g)
        with Locations(*[(x * g, -body + cap / 2) for x in (-1.95, -0.65, 0.65, 1.95)]):
            Circle(0.52 * g, mode=Mode.SUBTRACT)
    extrude(outlet.sketch, amount=-1.4 * g, mode=Mode.SUBTRACT)


def _shaft_feature(d: StepperDimensions) -> dict[str, Any]:
    f = d.feature
    r = d.diameter / 2
    if isinstance(f, Flat):
        with Locations((0, f.across - r, d.shaft)):
            Box(d.diameter, d.diameter - f.across, f.length,
                align=(Align.CENTER, Align.MIN, Align.MAX), mode=Mode.SUBTRACT)
        flat = {"across_mm": f.across, "length_mm": f.length, "normal": [0, 1, 0]}
        if f.double:
            with Locations((f.across - r, 0, d.shaft)):
                Box(d.diameter - f.across, d.diameter, f.length,
                    align=(Align.MIN, Align.CENTER, Align.MAX), mode=Mode.SUBTRACT)
            return {"flats": [flat, dict(flat, normal=[1, 0, 0])]}
        return {"flat": flat}
    if isinstance(f, Keyway):
        # Open at the tip, with a semicircular cutter runout towards the body.
        z = d.shaft - f.length + f.width / 2
        with Locations((-r + f.depth / 2, 0, z)):
            Box(f.depth, f.width, f.length - f.width / 2,
                align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
            Cylinder(f.width / 2, f.depth, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
        return {"keyway": {"width_mm": f.width, "length_mm": f.length,
                           "depth_mm": f.depth, "normal": [-1, 0, 0]}}
    if isinstance(f, FittedKey):
        # Section P-P dimensions the assembled key, including both rounded ends.
        height = f.over_key - r
        with Locations((height / 2, 0, d.shaft - f.length / 2)):
            Box(height, f.width, f.length - f.width)
        with Locations((height / 2, 0, d.shaft - f.width / 2),
                       (height / 2, 0, d.shaft - f.length + f.width / 2)):
            Cylinder(f.width / 2, height, rotation=(0, 90, 0))
        return {"key": {"width_mm": f.width, "length_mm": f.length,
                        "over_key_mm": f.over_key, "normal": [1, 0, 0]}}
    return {}


def gen_nema17_stepper(model: str) -> tuple[Shape, dict[str, Any]]:
    return _stepper(model, _legacy_dimensions(model), "nema17_stepper")


def gen_stepperonline_stepper(model: str) -> tuple[Shape, dict[str, Any]]:
    if model not in STEPPERONLINE_MODELS:
        raise ValueError(f"Unsupported StepperOnline model: {model}")
    return _stepper(model, STEPPERONLINE_MODELS[model], "stepperonline_stepper")


def _stepper(model: str, d: StepperDimensions, generator: str) -> tuple[Shape, dict[str, Any]]:
    half = d.pitch / 2
    centers = [(x, y) for x in (-half, half) for y in (-half, half)]
    depth = d.tap_depth or d.body
    holes = [_hole(f"mount_{i}", x, y, -depth / 2, -1, d.hole, depth, d.thread)
             for i, (x, y) in enumerate(centers, 1)]
    above = (Align.CENTER, Align.CENTER, Align.MIN)
    with BuildPart() as motor:
        # A through bore crosses the stack. Reserve rear relief space in the
        # cosmetic case builder, then drill the full body below.
        _stepper_case(d.face, d.body, centers, d.pilot, d.hole, d.tap_depth or d.body / 2)
        Cylinder(d.pilot / 2, d.pilot_height, align=above)
        Cylinder(d.diameter / 2, d.shaft, align=above)
        feature = _shaft_feature(d)
        with Locations(*centers):
            Cylinder(d.hole / 2, depth, align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.SUBTRACT)

    frame = "NEMA " + model.split("HS")[0]
    kind = {"flat": "D-shaft", "flats": "double-flat shaft", "key": "shaft with fitted key",
            "keyway": "shaft with keyway"}.get(next(iter(feature), ""), "round shaft")
    pattern = {"id": "mount_pattern", "kind": "bolt_square", "count": 4,
               "hole_ids": [hole["id"] for hole in holes], "center_mm": [0, 0, 0],
               "axis": [0, 0, 1], "pitch_mm": d.pitch, "diameter_mm": d.hole}
    if d.thread:
        pattern["thread_spec"] = d.thread
    manifest = _manifest(
        part_id=f"stepperonline-{model.lower()}", name=f"{frame} Stepper Motor {model} ({d.body:g} mm body)",
        summary=f"StepperOnline {model}, {d.pitch:g} mm mounting square, Ø{d.pilot:g} mm pilot and Ø{d.diameter:g} mm {kind}. Independently modeled from datasheet dimensions; not manufacturer-supplied.",
        category="motors", subcategory="stepper_motor",
        tags=[frame.replace(" ", "").lower(), "nema", "stepper", "motor", model.lower()],
        standards=[frame], supplier={"name": "StepperOnline", "mpn": model, "sku": None,
            "tier": "clean_room_envelope", "product_url": STEPPERONLINE_PRODUCT_URLS.get(model), "datasheet_url": _drawing(model)},
        provenance_notes=("Independently modeled by PartSpec from published StepperOnline drawing dimensions (p. 1); "
                          "not a manufacturer-supplied CAD model. See the official StepperOnline product page for the "
                          "manufacturer drawing. Nominal or maximum envelope. Shaft projection includes pilot. "
                          "External leads omitted. " + ("Nominal bores at minimum tap depth, thread helices omitted."
                                                       if d.thread else "Plain through bores.")),
        frame=_frame(frame.replace(" ", "") + " mounting face", "+Z", "+Z"),
        mating_faces=[{"id": "mounting_face", "role": "primary_mount", "origin_mm": [0, 0, 0], "normal": [0, 0, 1]}],
        holes=holes,
        shafts=[{"id": "output_shaft", "kind": "rotary_shaft", "origin_mm": [0, 0, 0], "axis": [0, 0, 1],
                 "center_mm": [0, 0, d.shaft / 2], "diameter_mm": d.diameter, "length_mm": d.shaft, **feature,
                 "spec": f"Ø{d.diameter:g} mm {kind}, {d.shaft:g} mm from mounting face"},
                {"id": "pilot_boss", "kind": "pilot_boss", "origin_mm": [0, 0, 0], "axis": [0, 0, 1],
                 "center_mm": [0, 0, d.pilot_height / 2], "diameter_mm": d.pilot, "length_mm": d.pilot_height,
                 "spec": f"Ø{d.pilot:g} mm pilot boss, {d.pilot_height:g} mm high"}],
        patterns=[pattern],
        critical=[{"name": "pilot_boss", "dimension_mm": d.pilot, "nominal_mm": d.pilot}],
        generator=generator, params={"model": model},
    )
    manifest["license"]["attribution"] = "Independently modeled from published datasheet dimensions by PartSpec; not manufacturer-supplied."
    manifest["provenance"]["approximated_features"] = list(_STEPPER_APPROXIMATIONS)
    return motor.part, manifest


def nema17_spec(params: dict) -> PartSpec:
    return _stepper_spec(params["model"], _legacy_dimensions(params["model"]))


def stepperonline_spec(params: dict) -> PartSpec:
    return _stepper_spec(params["model"], STEPPERONLINE_MODELS[params["model"]])


def _stepper_spec(model: str, d: StepperDimensions) -> PartSpec:
    url = _drawing(model)
    total = d.body + d.shaft
    # Section through the rear cap just inside its cosmetic recesses for through holes.
    tap = (d.body - d.tap_depth + 0.01 if d.tap_depth else 2 * d.face / 42.3) / total
    pilot = (d.body + d.pilot_height - 0.01) / total
    half = d.pitch / 2
    dimensions = [
        Dimension("flange width", d.face, 0.01, url, 1, ("bounds", "X")),
        Dimension("flange height", d.face, 0.01, url, 1, ("bounds", "Y")),
        Dimension("body plus shaft projection", total, 0.01, url, 1, ("bounds", "Z"),
                  CitationDerivation(((d.body, 1), (d.shaft, 1)), explanation="Body + shaft from mounting face")),
        Dimension("pilot diameter", d.pilot, 0.01, url, 1, ("section_bounds", pilot, "X")),
        Dimension("shaft diameter", d.diameter, 0.01, url, 1, ("section_bounds", pilot + 0.02 / total, "X")),
    ]
    checks = [
        Invariant(("inner_loops", tap), 4),
        Invariant(("inner_diameter", tap), d.hole, 0.01),
        Invariant(("bore_eccentricity", tap), d.pitch / math.sqrt(2), 0.01),
        Invariant(("section_bounds", (d.body + 0.01) / total, "X"), d.pilot, 0.01),
    ]
    if d.tap_depth:
        checks.append(Invariant(("inner_loops", tap - 0.02 / total), 0))
    checks.extend(Invariant(("closed_cavity", tap, 0.5 + x / d.face, 0.5 + y / d.face), 1)
                  for x in (-half, half) for y in (-half, half))
    f = d.feature
    if isinstance(f, Flat):
        for axis in ("XY" if f.double else "Y"):
            start = 1 - f.length / total
            dimensions.append(Dimension(f"shaft across flat {axis}", f.across, 0.01, url, 1,
                                        ("section_bounds", start + 0.01 / total, axis)))
            checks.append(Invariant(("section_bounds", start - 0.01 / total, axis), d.diameter, 0.01))
            checks.append(Invariant(("section_bounds", 1 - 0.01 / total, axis), f.across, 0.01))
    elif isinstance(f, FittedKey):
        dimensions.append(Dimension("shaft over key", f.over_key, 0.01, url, 1,
                                    ("section_bounds", 1 - f.length / (2 * total), "X")))
    elif isinstance(f, Keyway):
        # The keyway lips are the leftmost points of the remaining circle.
        width = d.diameter / 2 + math.sqrt(d.diameter**2 - f.width**2) / 2
        checks.append(Invariant(("section_bounds", 1 - f.length / (2 * total), "X"), width, 0.01))
    return PartSpec(tuple(dimensions), _closed() + tuple(checks))

GENERATORS = {
    "stepperonline_stepper": {
        "fn": gen_stepperonline_stepper,
        "description": "StepperOnline stepper motor by model (NEMA 8, 11, 14, 17, 23, 34)",
        "params": {"model": list(STEPPERONLINE_MODELS)},
        "domain": GENERATOR_DOMAINS["stepperonline_stepper"],
        "fidelity": "detailed",
    },
    "nema17_stepper": {
        "fn": gen_nema17_stepper,
        "description": "StepperOnline NEMA 17 stepper motor with D-shaft (by model)",
        "params": {"model": GENERATOR_DOMAINS["nema17_stepper"]["cases"][0]["model"]},
        "domain": GENERATOR_DOMAINS["nema17_stepper"],
        "fidelity": "detailed",
    },
}

SPEC_TABLES = {
    "stepperonline_stepper": stepperonline_spec,
    "nema17_stepper": nema17_spec,
}
