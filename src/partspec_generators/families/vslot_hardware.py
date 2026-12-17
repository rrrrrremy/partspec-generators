"""OpenBuilds V-slot interface geometry corroborated by BulkMan3D."""
from __future__ import annotations

from math import sqrt
from urllib.parse import quote

from build123d import (
    Align, Box, BuildPart, BuildSketch, Circle, Cylinder, Locations, Mode, Polygon, Rectangle, extrude,
)

from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec


def _drawing(title):
    root = "https://raw.githubusercontent.com/eric-wieser/2.12-robot/master/"
    return root + quote(f"hardware/Third-party/Openbuilds/PDF Drawings/{title}.PDF")


SPACER_DRAWING = _drawing("Aluminum Spacers")
SPACER_VENDOR = "https://bulkman3d.com/product/round-spacers-m3-m4-m5-m6-m8/"
RAIL_DRAWING = _drawing("V-Slot 20x40 Linear Rail")
RAIL_VENDOR = "https://bulkman3d.com/product/v-slot-2040/"
PLATE_DRAWINGS = {
    20: _drawing("V-Slot Gantry Plate 20mm"),
    40: _drawing("V-Slot Gantry Plate 20-80mm"),
}
PLATE_VENDORS = {
    20: "https://bulkman3d.com/product/pl0011-1/",
    40: "https://bulkman3d.com/product/pl0011-3/",
}

SPACER_LENGTHS = (3, 6, 6.35, 9, 20, 35, 38.1, 40)
RAIL_LENGTHS = (500, 1000, 1500)


def _hole(id_, x, y, diameter, depth):
    return {
        "id": id_, "center_mm": [x, y, depth / 2], "axis": [0, 0, 1],
        "diameter_mm": diameter, "depth_mm": depth, "hole_type": "through",
    }


def _manifest(part_id, name, category, subcategory, generator, params, length, primary, vendor,
              holes, notes):
    return {
        "part_id": part_id, "name": name, "summary": notes,
        "category": category, "subcategory": subcategory,
        "tags": ["v-slot", "openbuilds", "linear motion"],
        "supplier": {"name": "OpenBuilds", "product_url": vendor, "datasheet_url": primary,
                     "tier": "open_standard"},
        "license": {"spdx": "CC0-1.0", "redistributable": True, "commercial_use": True,
                    "ai_training_allowed": True, "attribution": "PartSpec parametric geometry"},
        "provenance": {"verification_tier": "standard_parametric", "verified_at": utc_now_iso(),
                       "geometry_source": f"PartSpec {generator}", "tolerance_mm": 0.05,
                       "notes": notes},
        "frame": {"units": "mm", "handedness": "right", "primary_axis": "+Z",
                  "mating_axis": "-Z", "origin_definition": "XY center at the bottom face"},
        "envelope": {},
        "datums": {
            "mating_faces": [
                {"id": "end_face_min", "role": "seat_face", "origin_mm": [0, 0, 0],
                 "normal": [0, 0, -1]},
                {"id": "end_face_max", "role": "seat_face", "origin_mm": [0, 0, length],
                 "normal": [0, 0, 1]},
            ],
            "mounting_holes": holes,
            "ports_and_shafts": [],
        },
        "parametric": {"generator": generator, "params": params},
    }


def gen_precision_spacer(length_mm=6):
    length = float(length_mm)
    if length not in SPACER_LENGTHS:
        raise ValueError(f"V-slot M5 spacer lengths are {SPACER_LENGTHS}")
    with BuildSketch() as section:
        Circle(5)
        Circle(2.55, mode=Mode.SUBTRACT)
    shape = extrude(section.sketch, amount=length)
    return shape, _manifest(
        f"vslot-precision-spacer-m5-l{length:g}", f"V-slot M5 Precision Spacer Ø10 × {length:g} mm",
        "fasteners", "spacer", "vslot_precision_spacer", {"length_mm": length}, length,
        SPACER_DRAWING, SPACER_VENDOR, [_hole("m5_bore", 0, 0, 5.1, length)],
        "Aluminium precision spacer with a 5.10 mm through bore.",
    )


def _v_groove():
    # Both OpenBuilds drawings dimension the same 20 mm cell.
    # Slot coordinates are tangent to the face and by depth below the face.
    # The inner diagonal is a 1.50 mm wall offset from the parallel diagonal.
    lip_half = 9.16 / 2
    throat_half = 6.25 / 2
    undercut_half = 11 / 2
    lip_depth = 1.80
    diagonal_wall = 1.50
    # Adjacent slots have parallel 45° walls, symmetrically located around
    # their cell's diagonal bisector. Convert the wall offset to a coordinate.
    diagonal_intercept = 10 - diagonal_wall / sqrt(2)
    inner_diagonal_start = diagonal_intercept - undercut_half
    floor = lip_depth + 4.30
    floor_half = diagonal_intercept - floor
    depth_at_throat = lip_half - throat_half
    slot = [
        (-lip_half, -1), (lip_half, -1), (lip_half, 0),
        (throat_half, depth_at_throat), (throat_half, lip_depth),
        (undercut_half, lip_depth), (undercut_half, inner_diagonal_start),
        (floor_half, floor), (-floor_half, floor),
        (-undercut_half, inner_diagonal_start), (-undercut_half, lip_depth),
        (-throat_half, lip_depth), (-throat_half, depth_at_throat), (-lip_half, 0),
    ]
    return slot, lip_depth, undercut_half, floor_half, floor


def gen_rail_2040(length_mm=500):
    length = float(length_mm)
    if length not in RAIL_LENGTHS:
        raise ValueError(f"V-slot 2040 standard cut lengths are {RAIL_LENGTHS}")

    slot, lip_depth, undercut_half, floor_half, floor = _v_groove()
    # The central cavity follows the neighboring groove walls, offset by their thickness.
    shoulder = 10 - lip_depth
    cavity_shelf = 10 - undercut_half - lip_depth
    cavity_ramp = floor_half + floor - cavity_shelf
    central = [
        (shoulder, cavity_shelf), (shoulder, -cavity_shelf),
        (cavity_ramp, -cavity_shelf), (floor_half, -floor),
        (-floor_half, -floor), (-cavity_ramp, -cavity_shelf),
        (-shoulder, -cavity_shelf), (-shoulder, cavity_shelf),
        (-cavity_ramp, cavity_shelf), (-floor_half, floor),
        (floor_half, floor), (cavity_ramp, cavity_shelf),
    ]
    with BuildSketch() as section:
        Rectangle(20, 40)
        for side in (-1, 1):
            Polygon(*[(u, side * (20 - d)) for u, d in slot], align=None, mode=Mode.SUBTRACT)
            for y in (-10, 10):
                Polygon(*[(side * (10 - d), y + u) for u, d in slot],
                        align=None, mode=Mode.SUBTRACT)
        Polygon(*central, align=None, mode=Mode.SUBTRACT)
        with Locations((0, -10), (0, 10)):
            Circle(2.1, mode=Mode.SUBTRACT)
    shape = extrude(section.sketch, amount=length)
    holes = [_hole(f"end_bore_{i}", 0, y, 4.2, length) for i, y in enumerate((-10, 10), 1)]
    manifest = _manifest(
        f"vslot-2040-l{length:g}", f"V-slot 2040 Linear Rail × {length:g} mm",
        "extrusions", "vslot_rail", "vslot_rail_2040", {"length_mm": length}, length,
        RAIL_DRAWING, RAIL_VENDOR, holes,
        "20 × 40 mm V-groove extrusion, with untapped core bores. Outer corner radii omitted.",
    )
    manifest["provenance"]["approximated_features"] = ["Outer corner radii omitted"]
    for face in manifest["datums"]["mating_faces"]:
        face["contact_mm"] = [9.0, 0.0, face["origin_mm"][2]]
    return shape, manifest


def _plate_holes(rail_width_mm):
    if rail_width_mm == 20:
        for y in (-20, 0, 20):
            yield -19.85, y, 7.2
            yield 19.85, y, 5.1
        for y in (-10, 10):
            for x in (-19.85, 0, 19.85):
                yield x, y, 5.1
        for x in (-10, 0, 10):
            yield x, 0, 5.1
        return

    eccentric = (-49.85, -39.85, -29.85, -19.85)
    fixed = (19.85, 29.85, 39.85, 49.85)
    middle = (-9.69, 0, 9.69)
    for y in (-30.32, 0, 30.32):
        for x in eccentric:
            yield x, y, 7.1
        for x in fixed:
            yield x, y, 5.1
    for y in (-20.32, 0, 20.32):
        for x in middle:
            yield x, y, 5.1
    for y in (-20.32, 20.32):
        for x in (*eccentric, *fixed):
            yield x, y, 5.1
    for y in (-10, 10):
        for x in (-29.85, 0, 29.85):
            yield x, y, 5.1


def gen_gantry_plate(rail_width_mm=40):
    if rail_width_mm not in (20, 40):
        raise ValueError("Standard V-slot gantry plates are available for 20 mm or 40 mm rail")
    width, length = (65.5, 65.5) if rail_width_mm == 20 else (127, 88)
    with BuildPart() as plate:
        Box(width, length, 3, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for x, y, diameter in _plate_holes(rail_width_mm):
            with Locations((x, y, 0)):
                Cylinder(diameter / 2, 3, align=(Align.CENTER, Align.CENTER, Align.MIN),
                         mode=Mode.SUBTRACT)

    # The dense universal grid is checked in section. Claim only the four
    # wheel-axis bores for this rail configuration in its placement manifest.
    wheel_x = 19.85 if rail_width_mm == 20 else 29.85
    wheel_y = 20 if rail_width_mm == 20 else 30.32
    holes = [
        _hole(f"{'fixed' if x > 0 else 'eccentric'}_wheel_{'rear' if y > 0 else 'front'}",
              x, y, d, 3)
        for x, y, d in _plate_holes(rail_width_mm) if abs(x) == wheel_x and abs(y) == wheel_y
    ]
    manifest = _manifest(
        f"vslot-gantry-plate-standard-{rail_width_mm}", f"V-slot Standard Gantry Plate for {rail_width_mm} mm Rail",
        "motion", "gantry_plate", "vslot_gantry_plate", {"rail_width_mm": rail_width_mm}, 3,
        PLATE_DRAWINGS[rail_width_mm], PLATE_VENDORS[rail_width_mm], holes,
        "Standard plate with fixed and eccentric wheel bores and the orthogonal mounting grid. "
        "Belt slots, corner rounds and the unconfirmed universal mounting bores are omitted.",
    )
    manifest["provenance"]["approximated_features"] = ["Corner rounds omitted"]
    return plate.part, manifest


def _dimensions(primary, vendor, rows):
    return tuple(Dimension(name, value, 0.02, url, page, measure)
                 for name, value, measure in rows
                 for url, page in ((primary, 1), (vendor, 1)))


def _spacer_spec(params):
    return PartSpec(_dimensions(SPACER_DRAWING, SPACER_VENDOR, (
        ("outside diameter", 10, ("bounds", "X")),
        ("length", float(params["length_mm"]), ("bounds", "Z")),
        ("bore", 5.1, ("inner_diameter", 0.5)),
    )), _closed(1))


def _rail_spec(params):
    # Probe inside each open groove at the lip and at the undercut. An
    # enclosed cavity at the same XY position cannot satisfy these probes.
    grooves = tuple(
        Invariant(("outside_profile", z, x, y), 1)
        for z in (0.25, 0.75)
        for x, y in ((0.025, 0.25), (0.975, 0.25), (0.025, 0.75), (0.975, 0.75),
                     (0.5, 0.0125), (0.5, 0.9875),
                     (0.125, 0.35), (0.875, 0.35), (0.125, 0.65), (0.875, 0.65),
                     (0.7, 0.0625), (0.7, 0.9375))
    )
    return PartSpec(_dimensions(RAIL_DRAWING, RAIL_VENDOR, (
        ("width", 20, ("bounds", "X")),
        ("height", 40, ("bounds", "Y")),
        ("length", float(params["length_mm"]), ("bounds", "Z")),
        ("core bore", 4.2, ("bore_diameter", "Z")),
        ("core pitch", 20, ("bore_pitch", "Z", "Y")),
    )), _closed(3) + (Invariant(("bore_count", "Z"), 2),) + grooves)


def _plate_spec(params):
    width = params["rail_width_mm"]
    x, y, loops = (65.5, 65.5, 15) if width == 20 else (127, 88, 55)
    cross_pitch, travel_pitch = (39.7, 40) if width == 20 else (59.7, 60.64)
    wheel_axes = tuple(
        Invariant(("closed_cavity", 0.5, 0.5 + sx * cross_pitch / (2 * x),
                   0.5 + sy * travel_pitch / (2 * y)), 1)
        for sx in (-1, 1) for sy in (-1, 1)
    )
    return PartSpec(_dimensions(PLATE_DRAWINGS[width], PLATE_VENDORS[width], (
        ("width", x, ("bounds", "X")),
        ("length", y, ("bounds", "Y")),
        ("thickness", 3, ("bounds", "Z")),
    )), _closed(loops) + wheel_axes)


def _closed(loops):
    return (Invariant(("solid_count",), 1), Invariant(("closed_solids",), 1),
            Invariant(("inner_loops", 0.5), loops))


GENERATORS = {
    "vslot_precision_spacer": {
        "fn": gen_precision_spacer, "description": "Ø10 OpenBuilds V-slot M5 precision spacer",
        "params": {"length_mm": list(SPACER_LENGTHS)}, "fidelity": "detailed",
        "domain": {"length_mm": list(SPACER_LENGTHS)},
    },
    "vslot_rail_2040": {
        "fn": gen_rail_2040, "description": "OpenBuilds V-slot rail 2040 with six V-grooves",
        "params": {"length_mm": list(RAIL_LENGTHS)}, "fidelity": "detailed",
        "domain": {"length_mm": list(RAIL_LENGTHS)},
    },
    "vslot_gantry_plate": {
        "fn": gen_gantry_plate, "description": "OpenBuilds standard V-slot gantry plate mounting grid",
        "params": {"rail_width_mm": [20, 40]}, "fidelity": "detailed",
        "domain": {"rail_width_mm": [20, 40]},
    },
}
SPEC_TABLES = {"vslot_precision_spacer": _spacer_spec, "vslot_rail_2040": _rail_spec,
               "vslot_gantry_plate": _plate_spec}
