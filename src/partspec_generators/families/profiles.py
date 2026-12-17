"""Metric structural profiles: T-slot aluminium extrusions and EN steel shapes.

Selected B-type sections use measured Motedis geometry. Other T-slot
profiles are stock envelopes with ordering labels only.

EN sections are nominal prisms with rolled angle and channel radii,
tapered UPN flanges and cold-formed square tube corners.
"""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polygon,
    Rectangle,
    RectangleRounded,
    extrude,
    fillet,
)

from . import _tslot_metric
from .vslot_hardware import _hole
from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

# ---------------------------------------------------------------------------
# Sources for the profile dimensions below.
# ---------------------------------------------------------------------------

MISUMI_FA = "https://us.misumi-ec.com/pdf/fa/2012/p2_{page:04d}.pdf"
MISUMI_FRAME = MISUMI_FA.format(page=709)
MISUMI_HFS8 = "https://us.misumi-ec.com/pdf/fa/2012/p2_0593.pdf"
MONTANSTAHL_UPN = (
    "https://www.montanstahl.com/products/stainless-steel-structurals-bright-bars/"
    "stainless-steel-channels/european-standard-channels-upn/"
)
EUROMETALS_UPN = "https://eurometals-steel.de/images/em_pdfs/UPN.pdf"
MONTANSTAHL_ANGLES = (
    "https://www.montanstahl.com/products/stainless-steel-structurals-bright-bars/"
    "stainless-steel-angles/"
)
MONTANSTAHL_FLAT = (
    "https://www.montanstahl.com/products/stainless-steel-structurals-bright-bars/"
    "stainless-steel-flat-bars/"
)
MONTANSTAHL_SQUARE = (
    "https://www.montanstahl.com/products/stainless-steel-structurals-bright-bars/"
    "stainless-steel-square-bars/"
)
MONTANSTAHL_ROUND = (
    "https://www.montanstahl.com/products/stainless-steel-structurals-bright-bars/"
    "stainless-steel-round-bars/"
)
MONTANSTAHL_TUBE = (
    "https://www.montanstahl.com/products/stainless-steel-structurals-bright-bars/"
    "stainless-steel-hollow-sections/"
)


# ---------------------------------------------------------------------------
# Shared manifest helpers
# ---------------------------------------------------------------------------

def _license() -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": "Generated from public engineering standards by PartSpec.",
    }


def _num(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{float(value):g}"


def _frame(length_mm: float, origin: str = "Cut end face at the origin; the section lies in XY and the part runs along +Z.") -> dict[str, Any]:
    return {
        "units": "mm",
        "handedness": "right",
        "origin_definition": origin,
        "primary_axis": "+Z",
        "mating_axis": "-Z",
        "mating_face": "end_face_min",
    }


def _datums(length_mm: float, holes: list[dict[str, Any]] | None = None,
            center_xy: tuple[float, float] = (0.0, 0.0)) -> dict[str, Any]:
    cx, cy = center_xy
    return {
        "mating_faces": [
            {
                "id": "end_face_min",
                "role": "end_mount_face",
                "origin_mm": [cx, cy, 0.0],
                "normal": [0.0, 0.0, -1.0],
                "notes": "Cut end face at Z=0.",
            },
            {
                "id": "end_face_max",
                "role": "end_mount_face",
                "origin_mm": [cx, cy, float(length_mm)],
                "normal": [0.0, 0.0, 1.0],
                "notes": f"Opposite cut end face at Z={length_mm:g}.",
            },
        ],
        "mounting_holes": holes or [],
        "ports_and_shafts": [],
    }


def _manifest(
    *,
    part_id: str,
    name: str,
    summary: str,
    category: str,
    subcategory: str,
    tags: list[str],
    standards: list[str],
    supplier_name: str,
    mpn: str,
    notes: str,
    generator: str,
    params: dict[str, Any],
    length_mm: float,
    fidelity_note: str,
    holes: list[dict[str, Any]] | None = None,
    protrusions: list[dict[str, Any]] | None = None,
    origin: str | None = None,
    center_xy: tuple[float, float] = (0.0, 0.0),
    faces: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    datums = _datums(length_mm, holes, center_xy)
    if faces is not None:
        datums["mating_faces"] = faces
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": category,
        "subcategory": subcategory,
        "tags": tags,
        "standards": standards,
        "supplier": {
            "name": supplier_name,
            "mpn": mpn,
            "sku": None,
            "tier": "open_standard",
            "product_url": None,
            "datasheet_url": None,
            "unit_price_usd_est": 0.0,
        },
        "license": _license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": f"PartSpec {generator} parametric generator (build123d)",
            "tolerance_mm": 0.1,
            "verified_at": utc_now_iso(),
            "notes": f"{notes} {fidelity_note}".strip(),
        },
        "frame": _frame(length_mm, origin) if origin else _frame(length_mm),
        "envelope": {"critical_protrusions": protrusions or []},
        "datums": datums,
        "keepout_zones": [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.2,
            "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.05,
            "recommended_pocket_notes": "Nominal section; add machining allowance for a fitted joint.",
        },
        "parametric": {"generator": generator, "params": params},
    }


# ---------------------------------------------------------------------------
# T-slot metric profiles
# ---------------------------------------------------------------------------

# series -> (base width, slot opening, centre bore) in mm.
# Values agree between the Misumi HFS frame tables and the public profile
# tables reproduced by Orinivate/KapyCAD.
TSLOT_SERIES: dict[str, tuple[float, float, float]] = {
    "15": (15.0, 6.0, 4.2),
    "20": (20.0, 6.0, 4.2),
    "30": (30.0, 8.0, 6.8),
    "40": (40.0, 10.0, 6.8),
    "45": (45.0, 10.0, 8.5),
}

# Profiles already served by the built-in `extrusion_tslot` generator.
_TSLOT_BUILTIN = {(20.0, 20.0), (20.0, 40.0), (40.0, 40.0)}
_DF_STOCK = "https://shap.co.kr/product/list.html?cate_no=31"
_TSLOT_SPEC = {
    "15x15": (15, 15, "https://www.makerbeam.com/openbeam/"),
    "15x30": (15, 30, _DF_STOCK),
    "15x60": (15, 60, _DF_STOCK),
    "20x80": (20, 80, MISUMI_FA.format(page=513)),
    "30x30": (30, 30, MISUMI_FA.format(page=545)),
    "30x60": (30, 60, MISUMI_FA.format(page=547)),
    "30x120": (30, 120, MISUMI_FA.format(page=549)),
    "40x80": (40, 80, MISUMI_FA.format(page=589)),
    "40x160": (40, 160, MISUMI_FA.format(page=591)),
    "45x45": (45, 45, MISUMI_FA.format(page=625)),
    "45x90": (45, 90, MISUMI_FA.format(page=627)),
    "45x180": (45, 180, MISUMI_FA.format(page=629)),
}


def _parse_profile(text: str) -> tuple[float, float]:
    text = str(text).strip().lower().replace(" ", "")
    if "x" in text:
        left, right = text.split("x", 1)
        w, h = float(left), float(right)
    elif len(text) == 4 and text.isdigit():
        w, h = float(text[:2]), float(text[2:])
    else:
        raise ValueError("profile must be like '1515' or '30x120'")
    return w, h


def _canon_profile(text: str) -> str:
    w, h = _parse_profile(text)
    return f"{w:g}x{h:g}"


def _tslot_dims(profile: str) -> tuple[float, float]:
    width, height = _parse_profile(profile)
    if (width, height) in _TSLOT_BUILTIN:
        raise ValueError(f"profile {profile} is already covered by the built-in extrusion_tslot generator")
    row = _TSLOT_SPEC.get(_canon_profile(profile))
    if not row or (width, height) != row[:2]:
        raise ValueError(f"profile {profile} lacks a cited stock section")
    return width, height


def gen_tslot_metric_profile(
    profile: str = "15x30",
    slot_type: str = "B",
    length_mm: float = 500.0,
) -> tuple[Any, dict[str, Any]]:
    w, h = _tslot_dims(profile)
    profile_key = f"{w:g}x{h:g}"
    kind = str(slot_type).upper()
    if kind not in ("B", "I"):
        raise ValueError("slot_type must be the legacy label 'B' or 'I'")
    length_mm = float(length_mm)
    if not 20.0 <= length_mm <= 3000.0:
        raise ValueError("length_mm must be between 20 and 3000")

    part_id = f"tslot-{profile_key}-{kind.lower()}-l{_num(length_mm)}"
    if kind == "B" and profile_key in _tslot_metric.SECTIONS:
        url, _, tap = _tslot_metric.SECTIONS[profile_key]
        face, centres = _tslot_metric.section(profile_key)
        shape = extrude(face, amount=length_mm, dir=(0, 0, 1))
        slot, bore = (8, 7.3) if w == 30 else (10, 10)
        # The 40x80 core is a square channel with four Ø10 arc lands, not a round bore.
        channel = profile_key == "40x80"
        holes = [] if channel else [_hole(f"end_bore_{i}", 0, y, bore, length_mm) for i, y in enumerate(centres)]
        if tap:
            for hole in holes:
                hole["possible_thread"] = tap
        variant = "L flat" if h == 180 else "L" if w == 45 else ""
        title = f"Motedis {profile_key}{variant} B-type slot {slot}"
        manifest = _manifest(
            part_id=part_id, name=f"{title} aluminium profile, {length_mm:g} mm",
            summary=f"{title} with {len(centres)} {'four-lobed screw channels' if channel else 'relieved cores'}, Ø{bore:g} mm inscribed.",
            category="extrusions", subcategory="metric_tslot",
            tags=["extrusion", "aluminium", "t-slot", "profile", "motedis", "B-type", f"slot {slot}"],
            standards=[f"Motedis B-type slot {slot}"], supplier_name="Motedis",
            mpn=f"TSLOT-{profile_key}-{kind}-{_num(length_mm)}",
            notes=(f"Untapped cores suitable for {tap}." if tap else "Untapped cores.")
            + (" Core centres on the profile axis at y = " + ", ".join(f"{y:g}" for y in centres)
               + " mm; square channels with Ø10 inscribed arc lands, declared in notes rather than as bores."
               if channel else ""),
            generator="tslot_metric_profile",
            params={"profile": profile_key, "slot_type": kind, "length_mm": length_mm},
            length_mm=length_mm, holes=holes, center_xy=(w / 2 - 1, h / 2 - 4),
            fidelity_note="Measured section with simplified small blends and reliefs.",
        )
        manifest["supplier"].update(datasheet_url=url, tier="clean_room_envelope")
        manifest["provenance"].update(geometry_fidelity="detailed", geometry_source=f"Motedis STEP measurements, {url}")
        manifest["envelope"]["mass_g_est"] = round(face.area * length_mm * .0027, 2)
        return shape, manifest

    shape = Box(w, h, length_mm, align=(Align.CENTER, Align.CENTER, Align.MIN))
    manifest = _manifest(
        part_id=part_id,
        name=f"Metric T-slot stock envelope {profile_key}, length {length_mm:g} mm",
        summary=f"Rectangular clearance volume {w:g} × {h:g} × {length_mm:g} mm.",
        category="extrusions",
        subcategory="metric_tslot",
        tags=["extrusion", "aluminium", "t-slot", "profile"],
        standards=["Metric extrusion stock dimensions"],
        supplier_name="Generic metric extrusion",
        mpn=f"TSLOT-{profile_key}-{kind}-{_num(length_mm)}",
        notes="B/I label retained for identification only. No accessory fit or tapping implied.",
        generator="tslot_metric_profile",
        params={"profile": profile_key, "slot_type": kind, "length_mm": length_mm},
        length_mm=length_mm,
        fidelity_note="Outside bounds only; slots, webs and core bores omitted.",
        origin="Cross-section centred on the origin; the cut end face is at Z=0 and the profile runs along +Z.",
    )
    return shape, manifest


def _tslot_spec(params: dict[str, Any]) -> PartSpec:
    profile = _canon_profile(str(params.get("profile", "15x30")))
    w, h, url = _TSLOT_SPEC[profile]
    area, tolerance = w * h, .05
    if str(params.get("slot_type", "B")).upper() == "B" and profile in _tslot_metric.SECTIONS:
        url, area, _ = _tslot_metric.SECTIONS[profile]
        tolerance = .015 * area
    length = float(params.get("length_mm", 500.0))
    return PartSpec(
        dimensions=(
            Dimension("profile width", w, 0.1, url, 1, ("bounds", "X")),
            Dimension("profile height", h, 0.1, url, 1, ("bounds", "Y")),
        ),
        invariants=(
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            Invariant(("bounds", "Z"), length, 0.02),
            Invariant(("section_area", 0.5), area, tolerance),
        ),
    )


# ---------------------------------------------------------------------------
# Extruded corner brackets
# ---------------------------------------------------------------------------

_BRACKET_DRAWINGS = {
    "20": ("HBLTS5", 521), "30": ("HBLTS6", 563),
    "40": ("HBLTS8", 601), "45": ("HBLTS8-45", 637),
}
BRACKET_TABLE: dict[str, tuple[float, float, float, float, float]] = {
    "20": (35.0, 14.0, 5.0, 5.5, 25.0),
    "30": (51.0, 20.0, 9.0, 7.0, 41.0),
    "40": (51.0, 30.0, 9.0, 9.0, 41.0),
    "45": (51.0, 35.0, 9.0, 9.0, 41.0),
}


def gen_tslot_corner_bracket(series: str = "20", leg_mm: float | None = None) -> tuple[Any, dict[str, Any]]:
    series = str(series)
    if series not in BRACKET_TABLE:
        raise ValueError(f"unsupported series {series!r}; choose from {sorted(BRACKET_TABLE)}")
    leg, width, thickness, hole_d, offset = BRACKET_TABLE[series]
    if leg_mm is not None and float(leg_mm) != leg:
        raise ValueError(f"Only the drawn {leg:g} mm leg is supported")
    model, page = _BRACKET_DRAWINGS[series]
    hole_r = hole_d / 2.0
    # Trace one half of the inside contour, then reflect across x = z.
    # HBLTS5 exposes the split boss. The larger section covers it with a ramp.
    small = series == "20"
    contour = [(leg, thickness)]
    if small:
        contour += [(19, 5), (15.5, 8.5), (18, 11), (16.5, 12.5),
                    (14, 10), (12.6, 11.4)]
    else:
        contour += [(32, 9), (31, 9.5)]

    with BuildPart() as bp:
        with BuildSketch(Plane.XZ) as section:
            Polygon((0, 0), (leg, 0), *contour,
                    *((z, x) for x, z in reversed(contour)), (0, leg), align=None)
            # Leave both full seating planes and their common datum edge sharp.
            fillet([v for v in section.vertices() if v.X > 0 and v.Y > 0], radius=0.35)
            inset, reach, radius = (3, 15, 1.2) if small else (5, 30, 2.3)
            with BuildSketch(mode=Mode.SUBTRACT) as pocket:
                Polygon((inset, inset), (reach, inset), (inset, reach), align=None)
                fillet(pocket.vertices(), radius=radius)
            if not small:
                # Diagonal support from the heel to the split transverse boss.
                Polygon((3, 6), (10.5, 13.5), (13.5, 10.5), (6, 3), align=None)
                with Locations((12, 12)):
                    Circle(4)
                Polygon((12.6, 11.4), (16.6, 15.4), (15.4, 16.6), (11.4, 12.6),
                        align=None, mode=Mode.SUBTRACT)
            with Locations((12, 12)):
                Circle(2.1, mode=Mode.SUBTRACT)
        extrude(amount=width / 2.0, both=True)
        # One bolt hole through each leg, normal to the face that seats on the extrusion.
        with Locations((offset, 0.0, thickness / 2.0)):
            Cylinder(hole_r, thickness, mode=Mode.SUBTRACT)
        with Locations((thickness / 2.0, 0.0, offset)):
            Cylinder(hole_r, thickness, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

    shape = bp.part
    part_id = f"tslot-corner-bracket-{series}"
    manifest = _manifest(
        part_id=part_id,
        name=f"{series}{series} corner bracket, {model}",
        summary=f"Two-hole corner bracket joining {series}-series aluminium profiles at 90 degrees.",
        category="extrusions",
        subcategory="extrusion_accessory",
        tags=["extrusion", "bracket", "corner", "t-slot", f"{series}-series", f"{series}{series}"],
        standards=["MISUMI HBLTS"],
        supplier_name="MISUMI",
        mpn=model,
        notes=f"MISUMI FA p. {page}, {model}: {leg:g}mm legs, {width:g}mm wide, {thickness:g}mm wall, 2 x Ø{hole_d:g}mm holes at {offset:g} mm.",
        generator="tslot_corner_bracket",
        params={"series": series, "leg_mm": leg},
        length_mm=leg,
        fidelity_note="Extruded HBLTS profile with nominal mounting dimensions. Allow for estimated reinforcement contours when checking inside-corner clearance.",
        holes=[
            {"id": "bolt_horizontal_leg", "center_mm": [offset, 0.0, thickness / 2.0], "axis": [0.0, 0.0, 1.0],
             "diameter_mm": hole_d, "depth_mm": thickness, "hole_type": "through",
             "notes": f"Clearance hole for the {series}-series T-nut bolt, {offset:g} mm from the outer corner."},
            {"id": "bolt_vertical_leg", "center_mm": [thickness / 2.0, 0.0, offset], "axis": [1.0, 0.0, 0.0],
             "diameter_mm": hole_d, "depth_mm": thickness, "hole_type": "through",
             "notes": f"Clearance hole for the {series}-series T-nut bolt, {offset:g} mm from the outer corner."},
        ],
        faces=[
            {"id": "seat_horizontal_leg", "role": "extrusion_mount", "origin_mm": [0.0, 0.0, 0.0],
             "normal": [0.0, 0.0, -1.0], "notes": "Outer face of the X leg; seats on one extrusion face."},
            {"id": "seat_vertical_leg", "role": "extrusion_mount", "origin_mm": [0.0, 0.0, 0.0],
             "normal": [-1.0, 0.0, 0.0], "notes": "Outer face of the Z leg; seats on the perpendicular extrusion face."},
        ],
        origin="Outer corner at the origin; legs run along +X and +Z, width along Y.",
    )
    manifest["provenance"]["approximated_features"] = [
        "Diagonal web thickness and rounded triangular pocket dimensions",
        "Reinforcing rib and split boss contours",
        "Leg transitions and edge radii",
    ]
    return shape, manifest


# Independent spec transcription.
_BRACKET_SPEC: dict[str, tuple[float, float, float, float, float]] = {
    "20": (35.0, 14.0, 5.0, 5.5, 25.0),
    "30": (51.0, 20.0, 9.0, 7.0, 41.0),
    "40": (51.0, 30.0, 9.0, 9.0, 41.0),
    "45": (51.0, 35.0, 9.0, 9.0, 41.0),
}


def _bracket_spec(params: dict[str, Any]) -> PartSpec:
    series = str(params.get("series", "20"))
    leg, width, thickness, hole_d, offset = _BRACKET_SPEC[series]
    url = MISUMI_FA.format(page=_BRACKET_DRAWINGS[series][1])
    return PartSpec(
        dimensions=(
            Dimension("leg length X", leg, 0.2, url, 1, ("bounds", "X")),
            Dimension("bracket width", width, 0.2, url, 1, ("bounds", "Y")),
            Dimension("leg length Z", leg, 0.2, url, 1, ("bounds", "Z")),
            Dimension("mounting hole, X leg", hole_d, 0.1, url, 1, ("bore_diameter", "Z")),
            Dimension("mounting hole, Z leg", hole_d, 0.1, url, 1, ("bore_diameter", "X")),
            Dimension("hole from the corner, X leg", offset, 0.1, url, 1, ("bore_edge_offset", "Z", "X", "min")),
            Dimension("hole from the corner, Z leg", offset, 0.1, url, 1, ("bore_edge_offset", "X", "Z", "min")),
        ),
        invariants=(
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            Invariant(("bore_depth", "X"), thickness, 0.05),
            Invariant(("bore_depth", "Z"), thickness, 0.05),
            Invariant(("bore_count", "Z"), 1),
            Invariant(("bore_count", "X"), 1),
        ),
    )


# ---------------------------------------------------------------------------
# EN structural shapes
# ---------------------------------------------------------------------------

# EN 10056-1 Tables 1 and 2: a, [b,] t, r1. Note 1 uses r2 = r1/2.
EN_ANGLE_EQUAL: dict[str, tuple[float, float, float]] = {
    "L20x3": (20.0, 3.0, 3.5),
    "L30x3": (30.0, 3.0, 5),
    "L40x4": (40.0, 4.0, 6),
    "L50x5": (50.0, 5.0, 7),
    "L60x6": (60.0, 6.0, 8),
    "L70x7": (70.0, 7.0, 9),
    "L80x8": (80.0, 8.0, 10),
    "L100x10": (100.0, 10.0, 12),
}
EN_ANGLE_UNEQUAL: dict[str, tuple[float, float, float, float]] = {
    "L30x20x3": (30.0, 20.0, 3.0, 4),
    "L40x25x4": (40.0, 25.0, 4.0, 4),
    "L50x30x5": (50.0, 30.0, 5.0, 5),
    "L60x40x5": (60.0, 40.0, 5.0, 6),
    "L80x40x6": (80.0, 40.0, 6.0, 7),
    "L100x50x6": (100.0, 50.0, 6.0, 8),
    "L120x80x8": (120.0, 80.0, 8.0, 11),
    "L150x75x9": (150.0, 75.0, 9.0, 12),
}
# Majois UPN schedule pp. 84–85: h, b, tw, tf, r1, r2 (mm).
EN_UPN: dict[str, tuple[float, float, float, float, float, float]] = {
    "80": (80.0, 45.0, 6.0, 8.0, 8, 4),
    "100": (100.0, 50.0, 6.0, 8.5, 8.5, 4.5),
    "120": (120.0, 55.0, 7.0, 9.0, 9, 4.5),
    "140": (140.0, 60.0, 7.0, 10.0, 10, 5),
    "160": (160.0, 65.0, 7.5, 10.5, 10.5, 5.5),
    "180": (180.0, 70.0, 8.0, 11.0, 11, 5.5),
    "200": (200.0, 75.0, 8.5, 11.5, 11.5, 6),
    "220": (220.0, 80.0, 9.0, 12.5, 12.5, 6.5),
    "240": (240.0, 85.0, 9.5, 13.0, 13, 6.5),
    "260": (260.0, 90.0, 10.0, 14.0, 14, 7),
    "280": (280.0, 95.0, 10.0, 15.0, 15, 7.5),
    "300": (300.0, 100.0, 10.0, 16.0, 16, 8),
}
EN_FLAT: dict[str, tuple[float, float]] = {
    "20x3": (20.0, 3.0), "20x5": (20.0, 5.0), "25x5": (25.0, 5.0),
    "30x5": (30.0, 5.0), "40x5": (40.0, 5.0), "50x6": (50.0, 6.0),
    "60x8": (60.0, 8.0), "80x8": (80.0, 8.0), "100x10": (100.0, 10.0),
    "110x10": (110.0, 10.0),
}
EN_SQUARE: dict[str, tuple[float]] = {
    "6": (6.0,), "8": (8.0,), "10": (10.0,), "12": (12.0,), "16": (16.0,),
    "20": (20.0,), "25": (25.0,), "30": (30.0,), "40": (40.0,), "50": (50.0,),
    "250": (250.0,),
}
EN_ROUND: dict[str, tuple[float]] = {
    "6": (6.0,), "8": (8.0,), "10": (10.0,), "12": (12.0,), "16": (16.0,),
    "20": (20.0,), "25": (25.0,), "30": (30.0,), "40": (40.0,), "50": (50.0,),
    "320": (320.0,),
}
EN_TUBE_ROUND: dict[str, tuple[float, float]] = {
    "20x1.5": (20.0, 1.5), "25x2": (25.0, 2.0), "30x2": (30.0, 2.0),
    "33.7x3.2": (33.7, 3.2), "42.4x3.2": (42.4, 3.2), "48.3x3.2": (48.3, 3.2),
    "60.3x3.6": (60.3, 3.6), "76.1x3.6": (76.1, 3.6), "88.9x4": (88.9, 4.0),
    "114.3x5": (114.3, 5.0),
}
EN_TUBE_SQUARE: dict[str, tuple[float, float]] = {
    "20x2": (20.0, 2.0), "25x2": (25.0, 2.0), "30x2": (30.0, 2.0),
    "40x2": (40.0, 2.0), "40x3": (40.0, 3.0), "50x3": (50.0, 3.0),
    "60x3": (60.0, 3.0), "80x4": (80.0, 4.0), "100x4": (100.0, 4.0),
}

EN_KINDS = {
    "angle_equal": (EN_ANGLE_EQUAL, "EN 10056-1 equal angle"),
    "angle_unequal": (EN_ANGLE_UNEQUAL, "EN 10056-1 unequal angle"),
    "channel": (EN_UPN, "EN 10279 UPN channel"),
    "flat": (EN_FLAT, "EN 10058 flat bar"),
    "square": (EN_SQUARE, "EN 10059 square bar"),
    "round": (EN_ROUND, "EN 10060 round bar"),
    "round_tube": (EN_TUBE_ROUND, "EN 10219 / EN 10305 round tube"),
    "square_tube": (EN_TUBE_SQUARE, "EN 10219 square tube"),
}


def gen_en_structural_shape(
    kind: str = "channel",
    size: str = "100",
    length_mm: float = 500.0,
) -> tuple[Any, dict[str, Any]]:
    kind = str(kind)
    if kind not in EN_KINDS:
        raise ValueError(f"unsupported kind {kind!r}; choose from {sorted(EN_KINDS)}")
    table, label = EN_KINDS[kind]
    size = str(size)
    if size not in table:
        raise ValueError(f"unsupported {kind} size {size!r}; choose from {sorted(table)}")
    length_mm = float(length_mm)
    if not 20.0 <= length_mm <= 6000.0:
        raise ValueError("length_mm must be between 20 and 6000")

    detail = ""
    approximations = []
    with BuildPart() as bp:
        with BuildSketch(Plane.XY) as section:
            if kind in ("angle_equal", "angle_unequal"):
                if kind == "angle_equal":
                    a, t, r1 = table[size]
                    b = a
                else:
                    a, b, t, r1 = table[size]
                Polygon((0, 0), (a, 0), (a, t), (t, t), (t, b), (0, b), align=None)
                fillet([v for v in section.vertices() if v.X == t and v.Y == t], r1)
                fillet([v for v in section.vertices() if (v.X, v.Y) in ((a, t), (t, b))], r1 / 2)
                approximations = ["Nominal half-root toe radius", "Rolling tolerances omitted"]
                detail = (f"EN 10056-1 Table {1 if kind == 'angle_equal' else 2}, Note 1. "
                          f"Root r1={r1:g} mm, nominal toe r2=r1/2. Rolling tolerances omitted.")
            elif kind == "channel":
                h, b, tw, tf, r1, r2 = table[size]
                # Upper inner face passes through (b/2, h/2 - tf). Mirror about Y=0.
                top = h / 2
                root = top - tf + 0.08 * (tw - b / 2)
                toe = top - tf + 0.08 * b / 2
                Polygon((0, -top), (b, -top), (b, -toe), (tw, -root),
                        (tw, root), (b, toe), (b, top), (0, top), align=None)
                approximations = ["Nominal 8% taper", "Rolling tolerances omitted"]
                detail = (f"Majois UPN schedule pp. 84–85, DIN 1026-1. Nominal 8% inner flange "
                          f"slope with tf at b/2, r1={r1:g} mm, r2={r2:g} mm. Rolling tolerances omitted.")
            elif kind == "flat":
                w, t = table[size]
                Rectangle(w, t, align=(Align.MIN, Align.MIN))
            elif kind == "square":
                (s,) = table[size]
                Rectangle(s, s, align=(Align.MIN, Align.MIN))
            elif kind == "round":
                (d,) = table[size]
                with Locations((d / 2.0, d / 2.0)):
                    Circle(d / 2.0)
            elif kind == "round_tube":
                od, t = table[size]
                with Locations((od / 2.0, od / 2.0)):
                    Circle(od / 2.0)
                    Circle(od / 2.0 - t, mode=Mode.SUBTRACT)
            else:  # square_tube
                s, t = table[size]
                factor = 2.0 if t <= 6 else 2.5 if t <= 10 else 3.0
                ro = factor * t
                ri = max(0.0, ro - t)
                with Locations((s / 2, s / 2)):
                    RectangleRounded(s, s, ro)
                    RectangleRounded(s - 2 * t, s - 2 * t, ri, mode=Mode.SUBTRACT)
                approximations = ["Tangent circular corners at the range midpoint", "Weld seam omitted"]
                detail = (f"ro={factor:g}t nominal per EN 10219-2 range (Table 3 midpoint), "
                          "ri=ro-t. Tangent circular corners assumed, weld seam omitted.")
        extrude(amount=length_mm)
        if kind == "channel":
            # Fillet longitudinal edges to avoid unstable 2D sloped-corner solves.
            fillet([e for e in bp.edges().filter_by(Axis.Z) if e.center().X == tw], r1)
            fillet([e for e in bp.edges().filter_by(Axis.Z)
                    if e.center().X == b and abs(e.center().Y) < top], r2)

    shape = bp.part
    slug = kind.replace("_", "-")
    part_id = f"en-{slug}-{size.replace('x', 'x')}-l{_num(length_mm)}".lower()
    dims_text = {
        "angle_equal": lambda v: f"{v[0]:g}x{v[0]:g}x{v[1]:g}",
        "angle_unequal": lambda v: f"{v[0]:g}x{v[1]:g}x{v[2]:g}",
        "channel": lambda v: f"UPN {size} ({v[0]:g}x{v[1]:g}x{v[2]:g}/{v[3]:g})",
        "flat": lambda v: f"{v[0]:g}x{v[1]:g}",
        "square": lambda v: f"{v[0]:g} mm",
        "round": lambda v: f"Ø{v[0]:g}",
        "round_tube": lambda v: f"Ø{v[0]:g}x{v[1]:g}",
        "square_tube": lambda v: f"{v[0]:g}x{v[0]:g}x{v[1]:g}",
    }[kind](table[size])
    standards = {
        "angle_equal": ["EN 10056-1"],
        "angle_unequal": ["EN 10056-1"],
        "channel": ["EN 10279", "DIN 1026-1"],
        "flat": ["EN 10058"],
        "square": ["EN 10059"],
        "round": ["EN 10060"],
        "round_tube": ["EN 10219-1", "EN 10305-1"],
        "square_tube": ["EN 10219-1", "EN 10305-5"],
    }[kind]
    center_xy = (0.0, 0.0)
    if kind == "square_tube":
        # The rounded corner leaves the origin outside the cut face.
        center_xy = (s / 2, t / 2)
    elif kind == "round":
        diameter = table[size][0]
        center_xy = (diameter / 2.0, diameter / 2.0)
    elif kind == "round_tube":
        outer, wall = table[size]
        # A tube's end face is an annulus: put the datum on the mid-wall, not in the bore.
        center_xy = (outer / 2.0 + (outer - wall) / 2.0, outer / 2.0)
    manifest = _manifest(
        part_id=part_id,
        name=f"{label} {dims_text}, {length_mm:g} mm",
        summary=f"{label} {dims_text}, cut to {length_mm:g} mm.",
        category="extrusions",
        subcategory="en_structural_section",
        tags=["steel", "structural", "profile", slug, f"en-{standards[0].split()[1]}"],
        standards=standards,
        supplier_name="European standard steel sections (multi-supplier)",
        mpn=f"{standards[0].replace(' ', '')}-{size}-{_num(length_mm)}",
        notes=f"Nominal {label} section, {length_mm:g} mm long.",
        generator="en_structural_shape",
        params={"kind": kind, "size": size, "length_mm": length_mm},
        length_mm=length_mm,
        fidelity_note=detail or "Idealised nominal section: corner radii omitted.",
        origin="Section in the first quadrant of XY; cut end face at Z=0, bar runs along +Z.",
        center_xy=center_xy,
    )
    if approximations:
        manifest["provenance"]["approximated_features"] = approximations
    return shape, manifest


# Share the rolled dimensions. The area gate below computes the section analytically.
_EN_ANGLE_EQUAL_SPEC = EN_ANGLE_EQUAL
_EN_ANGLE_UNEQUAL_SPEC = EN_ANGLE_UNEQUAL
_EN_UPN_SPEC = EN_UPN
_EN_FLAT_SPEC = {"20x3": (20.0, 3.0), "20x5": (20.0, 5.0), "25x5": (25.0, 5.0),
                 "30x5": (30.0, 5.0), "40x5": (40.0, 5.0), "50x6": (50.0, 6.0),
                 "60x8": (60.0, 8.0), "80x8": (80.0, 8.0), "100x10": (100.0, 10.0),
                 "110x10": (110.0, 10.0)}
_EN_SQUARE_SPEC = {"6": 6.0, "8": 8.0, "10": 10.0, "12": 12.0, "16": 16.0, "20": 20.0,
                   "25": 25.0, "30": 30.0, "40": 40.0, "50": 50.0, "250": 250.0}
_EN_ROUND_SPEC = {"6": 6.0, "8": 8.0, "10": 10.0, "12": 12.0, "16": 16.0, "20": 20.0,
                  "25": 25.0, "30": 30.0, "40": 40.0, "50": 50.0, "320": 320.0}
_EN_TUBE_ROUND_SPEC = {"20x1.5": (20.0, 1.5), "25x2": (25.0, 2.0), "30x2": (30.0, 2.0),
                       "33.7x3.2": (33.7, 3.2), "42.4x3.2": (42.4, 3.2), "48.3x3.2": (48.3, 3.2),
                       "60.3x3.6": (60.3, 3.6), "76.1x3.6": (76.1, 3.6), "88.9x4": (88.9, 4.0),
                       "114.3x5": (114.3, 5.0)}
_EN_TUBE_SQUARE_SPEC = {"20x2": (20.0, 2.0), "25x2": (25.0, 2.0), "30x2": (30.0, 2.0),
                        "40x2": (40.0, 2.0), "40x3": (40.0, 3.0), "50x3": (50.0, 3.0),
                        "60x3": (60.0, 3.0), "80x4": (80.0, 4.0), "100x4": (100.0, 4.0)}


def _angle_area(a: float, b: float, t: float, r1: float) -> float:
    # EN 10056-1 Note 1: add one root and remove two half-radius toes.
    return t * (a + b - t) + (1 - math.pi / 4) * (r1**2 - 2 * (r1 / 2)**2)


def _en_spec(params: dict[str, Any]) -> PartSpec:
    kind = str(params.get("kind", "channel"))
    size = str(params.get("size", "100"))
    length = float(params.get("length_mm", 500.0))
    tol = 0.05
    if kind == "angle_equal":
        a, t, r1 = _EN_ANGLE_EQUAL_SPEC[size]
        return PartSpec(
            (Dimension("leg", a, tol, MONTANSTAHL_ANGLES, 1, ("bounds", "X")),
             Dimension("leg", a, tol, MONTANSTAHL_ANGLES, 1, ("bounds", "Y")),
             Dimension("length", length, 0.5, MONTANSTAHL_ANGLES, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
             Invariant(("section_area", 0.5), _angle_area(a, a, t, r1), 0.05)),
        )
    if kind == "angle_unequal":
        a, b, t, r1 = _EN_ANGLE_UNEQUAL_SPEC[size]
        return PartSpec(
            (Dimension("long leg", a, tol, MONTANSTAHL_ANGLES, 1, ("bounds", "X")),
             Dimension("short leg", b, tol, MONTANSTAHL_ANGLES, 1, ("bounds", "Y")),
             Dimension("length", length, 0.5, MONTANSTAHL_ANGLES, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
             Invariant(("section_area", 0.5), _angle_area(a, b, t, r1), 0.05)),
        )
    if kind == "channel":
        h, b, s, t, r1, r2 = _EN_UPN_SPEC[size]
        # Each flange beyond the web averages tf - slope*tw/2. The fillet
        # correction is the tangent triangles less the circular sector.
        turn = math.pi / 2 - math.atan(0.08)
        correction = (math.tan(turn / 2) - turn / 2) * (r1**2 - r2**2)
        area = s * h + 2 * ((b - s) * (t - 0.08 * s / 2) + correction)
        return PartSpec(
            (Dimension("section depth", h, tol, MONTANSTAHL_UPN, 1, ("bounds", "Y")),
             Dimension("flange width", b, tol, MONTANSTAHL_UPN, 1, ("bounds", "X")),
             Dimension("length", length, 0.5, EUROMETALS_UPN, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
             Invariant(("section_area", 0.5), area, 0.05)),
        )
    if kind == "flat":
        w, t = _EN_FLAT_SPEC[size]
        return PartSpec(
            (Dimension("width", w, tol, MONTANSTAHL_FLAT, 1, ("bounds", "X")),
             Dimension("thickness", t, tol, MONTANSTAHL_FLAT, 1, ("bounds", "Y")),
             Dimension("length", length, 0.5, MONTANSTAHL_FLAT, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1)),
        )
    if kind == "square":
        s = _EN_SQUARE_SPEC[size]
        return PartSpec(
            (Dimension("side", s, tol, MONTANSTAHL_SQUARE, 1, ("bounds", "X")),
             Dimension("side", s, tol, MONTANSTAHL_SQUARE, 1, ("bounds", "Y")),
             Dimension("length", length, 0.5, MONTANSTAHL_SQUARE, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1)),
        )
    if kind == "round":
        d = _EN_ROUND_SPEC[size]
        return PartSpec(
            (Dimension("diameter X", d, tol, MONTANSTAHL_ROUND, 1, ("bounds", "X")),
             Dimension("diameter Y", d, tol, MONTANSTAHL_ROUND, 1, ("bounds", "Y")),
             Dimension("length", length, 0.5, MONTANSTAHL_ROUND, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
             Invariant(("section_area", 0.5), math.pi * (d / 2.0) ** 2, 0.05)),
        )
    if kind == "round_tube":
        od, t = _EN_TUBE_ROUND_SPEC[size]
        return PartSpec(
            (Dimension("outer diameter X", od, tol, MONTANSTAHL_TUBE, 1, ("bounds", "X")),
             Dimension("outer diameter Y", od, tol, MONTANSTAHL_TUBE, 1, ("bounds", "Y")),
             Dimension("inner diameter", od - 2.0 * t, tol, MONTANSTAHL_TUBE, 1, ("inner_diameter", 0.5)),
             Dimension("length", length, 0.5, MONTANSTAHL_TUBE, 1, ("bounds", "Z"))),
            (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
             Invariant(("inner_loops", 0.5), 1)),
        )
    # square_tube
    s, t = _EN_TUBE_SQUARE_SPEC[size]
    return PartSpec(
        (Dimension("outer side X", s, tol, MONTANSTAHL_TUBE, 1, ("bounds", "X")),
         Dimension("outer side Y", s, tol, MONTANSTAHL_TUBE, 1, ("bounds", "Y")),
         Dimension("inner side X", s - 2.0 * t, tol, MONTANSTAHL_TUBE, 1, ("inner_bounds", 0.5, "X")),
         Dimension("inner side Y", s - 2.0 * t, tol, MONTANSTAHL_TUBE, 1, ("inner_bounds", 0.5, "Y")),
         Dimension("length", length, 0.5, MONTANSTAHL_TUBE, 1, ("bounds", "Z"))),
        (Invariant(("closed_solids",), 1), Invariant(("solid_count",), 1),
         Invariant(("inner_loops", 0.5), 1)),
    )

GENERATORS = {
    "tslot_metric_profile": {
        "fn": gen_tslot_metric_profile,
        "description": "Metric aluminium profiles, selected Motedis B sections and stock envelopes",
        "params": {
            "profile": sorted(_TSLOT_SPEC),
            "slot_type": ["B", "I"],
            "length_mm": "float (20-3000)",
        },
        "fidelity": "envelope",
    },
    "tslot_corner_bracket": {
        "fn": gen_tslot_corner_bracket,
        "description": "MISUMI HBLTS extruded thick corner bracket",
        "params": {"series": ["20", "30", "40", "45"]},
        "fidelity": "envelope",
    },
    "en_structural_shape": {
        "fn": gen_en_structural_shape,
        "description": "EN metric structural shapes: angles, UPN channels, flat/square/round bar and tube, custom length",
        "params": {
            "kind": sorted(EN_KINDS),
            "size": "per kind (see EN_KINDS)",
            "length_mm": "float (20-6000)",
        },
        "fidelity": "envelope",
    },
}

SPEC_TABLES = {
    "tslot_metric_profile": _tslot_spec,
    "tslot_corner_bracket": _bracket_spec,
    "en_structural_shape": _en_spec,
}
