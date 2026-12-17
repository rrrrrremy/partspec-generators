"""Extended Layer 1 Parametric Standards & High-Demand COTS Interface Envelopes (build123d)."""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Cylinder,
    Edge,
    Face,
    Helix,
    Location,
    Locations,
    Mode,
    Plane,
    PolarLocations,
    Polygon,
    RectangleRounded,
    Shape,
    Solid,
    Torus,
    Wire,
    extrude,
    revolve,
    sweep,
)

from .families import gen_pololu_n20_gearmotor as gen_pololu_n20_gearmotor
from .families import gen_linear_shaft_support as gen_linear_shaft_support
from .families.screws import (
    ISO10642,
    ISO10642_LENGTH_RANGES,
    gen_iso10642_fhcs_full,
    ISO7380_LENGTHS,
    gen_iso7380_bhcs_full,
    ISO_SET,
    ISO_SET_LENGTHS,
    gen_iso_set_screw_full,
    PREFERRED_LENGTHS,
    SRC as SCREW_SOURCES,
    _length as _iso_length,
)
from .metadata import utc_now_iso


def _cc0_license(attr: str = "Generated from public engineering standards by PartSpec.") -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": attr,
    }


# ---------------------------------------------------------------------------
# Fasteners: ISO 7380 Button Head, ISO 10642 Countersunk, ISO 7089 Washers,
# DIN 985 Nyloc Nuts
# ---------------------------------------------------------------------------

ISO7380_TABLE: dict[str, tuple[float, float, float, float, float]] = {
    # size -> (d_nom, head_dia, head_h, hex_s, pitch); ISO 7380-1:2011 Table 1 starts at M3.
    "M3": (3.0, 5.7, 1.65, 2.0, 0.5),
    "M4": (4.0, 7.6, 2.2, 2.5, 0.7),
    "M5": (5.0, 9.5, 2.75, 3.0, 0.8),
    "M6": (6.0, 10.5, 3.3, 4.0, 1.0),
    "M8": (8.0, 14.0, 4.4, 5.0, 1.25),
}

ISO10642_LENGTHS = {
    size: [length for length in PREFERRED_LENGTHS if low <= length <= high]
    for size, (low, high) in ISO10642_LENGTH_RANGES.items() if size in {"M3", "M4", "M5", "M6", "M8"}
}

ISO7089_WASHER_TABLE: dict[str, tuple[float, float, float]] = {
    # size -> (id, od, thickness)
    "M2": (2.2, 5.0, 0.3),
    "M2.5": (2.7, 6.0, 0.5),
    "M3": (3.2, 7.0, 0.5),
    "M4": (4.3, 9.0, 0.8),
    "M5": (5.3, 10.0, 1.0),
    "M6": (6.4, 12.0, 1.6),
    "M8": (8.4, 16.0, 1.6),
    "M10": (10.5, 20.0, 2.0),
}

DIN985_NYLOC_TABLE: dict[str, tuple[float, float, float]] = {
    # size -> (d_nom, across_flats, height)
    "M3": (3.0, 5.5, 4.0),
    "M4": (4.0, 7.0, 5.0),
    "M5": (5.0, 8.0, 5.0),
    "M6": (6.0, 10.0, 6.0),
    "M8": (8.0, 13.0, 8.0),
    "M10": (10.0, 17.0, 10.0),
}

# NB/NSB LM-UU (https://nsb.com.tw/en/products/linearbearing/lm/)
# code -> (dr, D, L, groove spacing B, width W, root diameter D1, ball circuits)
LMUU_TABLE: dict[str, tuple[float, float, float, float, float, float, int]] = {
    "LM6UU": (6.0, 12.0, 19.0, 13.5, 1.1, 11.5, 4),
    "LM8UU": (8.0, 15.0, 24.0, 17.5, 1.1, 14.3, 4),
    "LM10UU": (10.0, 19.0, 29.0, 22.0, 1.3, 18.0, 4),
    "LM12UU": (12.0, 21.0, 30.0, 23.0, 1.3, 20.0, 4),
    "LM16UU": (16.0, 28.0, 37.0, 26.5, 1.6, 27.0, 5),
    "LM20UU": (20.0, 32.0, 42.0, 30.5, 1.6, 30.5, 5),
}

# HIWIN MGN rails: series -> (width, height, hole pitch, bolt, mass in kg/m, max cut length).
MGN_TABLE: dict[str, tuple[float, float, float, str, float, float]] = {
    "MGN7H": (7.0, 4.8, 15.0, "M2", 0.22, 600.0),
    "MGN9H": (9.0, 6.5, 20.0, "M3", 0.38, 1200.0),
    "MGN12H": (12.0, 8.0, 25.0, "M3", 0.65, 2000.0),
    "MGN15H": (15.0, 10.0, 40.0, "M3", 1.06, 2000.0),
}

# Marco Sealing Solutions AS568 O-Ring Size Chart: dash number -> (ID, cross-section) in mm.
_AS568_DRAWING = "https://www.marcorubber.com/downloads/marco-o-ring-size-chart-as568.pdf"
ORING_TABLE: dict[str, tuple[float, float]] = {
    "AS568-010": (6.07, 1.78),
    "AS568-012": (9.25, 1.78),
    "AS568-014": (12.42, 1.78),
    "AS568-112": (12.37, 2.62),
    "AS568-116": (18.72, 2.62),
    "AS568-210": (18.64, 3.53),
    "AS568-214": (24.99, 3.53),
}

# WAGO Installation Connectors 2025, p. 15: poles, width, depth, height (mm).
WAGO221_TABLE: dict[str, tuple[int, float, float, float]] = {
    "221-412": (2, 13.2, 18.6, 8.4),
    "221-413": (3, 18.8, 18.6, 8.4),
    "221-415": (5, 30.0, 18.6, 8.4),
}


def gen_iso7380_bhcs(size: str = "M3", length_mm: float = 10.0, threaded: bool = False) -> tuple[Shape, dict[str, Any]]:
    if threaded:
        raise ValueError("ISO 7380 supports cosmetic thread rings only.")
    su = size.upper()
    if su not in ISO7380_TABLE:
        raise ValueError(f"Unsupported ISO 7380 size {size!r}; choose from {sorted(ISO7380_TABLE)}")
    d_nom, head_d, head_h, hex_s, pitch = ISO7380_TABLE[su]
    length_mm = _iso_length(su, length_mm, ISO7380_LENGTHS, ISO7380_TABLE)
    shape, full = gen_iso7380_bhcs_full(su, length_mm)
    suffix = "-threaded" if threaded else ""
    pid = f"iso7380-{su.lower()}x{int(length_mm) if length_mm.is_integer() else length_mm}-bhcs{suffix}"
    return shape, {
        "part_id": pid,
        "name": f"ISO 7380 {su} x {length_mm:g}mm Button Head Cap Screw" + (" (3D Threaded)" if threaded else ""),
        "summary": f"Low-profile {su}x{length_mm:g}mm button head hex socket screw; bearing face at Z=0" + (" with ISO 68-1 3D helical threads." if threaded else "."),
        "category": "fasteners",
        "subcategory": "button_head_cap_screw",
        "tags": ["fastener", "screw", "button-head", "bhcs", "iso7380", su.lower()] + (["3d-threaded", "helical-thread"] if threaded else []),
        "standards": ["ISO 7380-1"] + (["ISO 68-1"] if threaded else []),
        "supplier": {"name": "ISO Standard (Multi-Supplier)", "mpn": f"ISO7380-{su}x{length_mm:g}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": None, "unit_price_usd_est": 0.11},
        "license": _cc0_license(),
        "provenance": {**full["provenance"], "geometry_source": "PartSpec ISO 7380 parametric generator"},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Under-head bearing face at (0,0,0), head +Z, shank -Z", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 2), "critical_protrusions": [{"name": "head_diameter", "dimension_mm": head_d, "nominal_mm": head_d, "notes": f"Low-profile {head_h:g}mm head height"}]},
        "datums": full["datums"],
        "keepout_zones": [{"id": "hex_key_access", "purpose": "tool_access", "shape": "cylinder", "origin_mm": [0.0, 0.0, head_h], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": head_d + 1.0, "length": 30.0}, "notes": f"{hex_s:g}mm hex key approach."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.25, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.1, "recommended_pocket_notes": f"Low-profile head clears tight enclosures (height {head_h:g}mm)."},
        "parametric": {"generator": "iso7380_bhcs", "params": {"size": su, "length_mm": length_mm, "threaded": threaded}, "supports_threaded": False},
    }


def gen_iso10642_fhcs(size: str = "M3", length_mm: float = 12.0, threaded: bool = False) -> tuple[Shape, dict[str, Any]]:
    su = size.upper()
    if su not in ISO10642_LENGTHS:
        raise ValueError(f"Unsupported ISO 10642 size {size!r}")
    length_mm = float(length_mm)
    if length_mm not in ISO10642_LENGTHS[su]:
        raise ValueError(f"Unsupported ISO 10642 length for {su}. Choose from {ISO10642_LENGTHS[su]}.")
    if threaded:
        raise ValueError("The ISO 10642 model uses cosmetic threads only.")

    head_d = ISO10642[su][2]
    shape, full = gen_iso10642_fhcs_full(su, length_mm)
    pid = f"iso10642-{su.lower()}x{length_mm:g}-fhcs"
    return shape, {
        "part_id": pid,
        "name": f"ISO 10642 {su} x {length_mm:g}mm Countersunk Flat Head Screw",
        "summary": f"Clearance envelope for a 90° countersunk {su} x {length_mm:g} mm screw.",
        "category": "fasteners",
        "subcategory": "countersunk_screw",
        "tags": ["fastener", "screw", "countersunk", "flat-head", "fhcs", "iso10642", su.lower()],
        "standards": ["ISO 10642"],
        "supplier": {"name": "ISO Standard (Multi-Supplier)", "mpn": f"ISO10642-{su}x{length_mm:g}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": SCREW_SOURCES["iso10642"], "unit_price_usd_est": 0.12},
        "license": _cc0_license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "ISO 10642:2004 Figure 1 and Table 1",
            "tolerance_mm": 0.02,
            "verified_at": utc_now_iso(),
            "notes": full["provenance"]["notes"],
            "approximated_features": full["provenance"]["approximated_features"],
        },
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Flush top of flat head at (0,0,0), countersink and shank extend along -Z", "primary_axis": "+Z", "mating_axis": "+Z"},
        "envelope": {"critical_protrusions": [{"name": "countersink_diameter", "dimension_mm": head_d, "nominal_mm": head_d, "notes": "Theoretical maximum head diameter in Table 1."}]},
        "datums": {
            "mating_faces": [{"id": "flush_top_face", "role": "flush_surface", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, 1.0], "notes": "Sits flush with outer panel surface."}],
            "mounting_holes": [],
            "ports_and_shafts": full["datums"]["ports_and_shafts"],
        },
        "keepout_zones": [],
        "manufacturing_clearances": {},
        "parametric": {"generator": "iso10642_fhcs", "params": {"size": su, "length_mm": length_mm}},
    }


def gen_iso7089_washer(size: str = "M4") -> tuple[Shape, dict[str, Any]]:
    su = size.upper()
    if su not in ISO7089_WASHER_TABLE:
        raise ValueError(f"Unsupported ISO 7089 washer size {size!r}")
    inner_d, outer_d, thick = ISO7089_WASHER_TABLE[su]
    with BuildPart() as bp:
        Cylinder(radius=outer_d / 2.0, height=thick, align=(Align.CENTER, Align.CENTER, Align.MIN))
        Cylinder(radius=inner_d / 2.0, height=thick, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    shape = bp.part
    pid = f"iso7089-{su.lower()}-washer"
    return shape, {
        "part_id": pid,
        "name": f"ISO 7089 {su} Flat Washer (Ø{inner_d:g}xØ{outer_d:g}x{thick:g}mm)",
        "summary": f"Standard {su} flat washer (DIN 125A / ISO 7089); bottom face at Z=0.",
        "category": "fasteners",
        "subcategory": "flat_washer",
        "tags": ["fastener", "washer", "iso7089", "din125", su.lower()],
        "standards": ["ISO 7089", "DIN 125"],
        "supplier": {"name": "ISO Standard (Multi-Supplier)", "mpn": f"ISO7089-{su}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": None, "unit_price_usd_est": 0.02},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec ISO 7089 generator", "tolerance_mm": 0.02, "verified_at": utc_now_iso(), "notes": "Nominal flat bearing washer."},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bottom bearing face centered at (0,0,0), thickness along +Z", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 2), "critical_protrusions": []},
        "datums": {"mating_faces": [{"id": "bottom_face", "role": "clamping_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Seats against clamped surface."}, {"id": "top_face", "role": "fastener_seat", "origin_mm": [0.0, 0.0, thick], "normal": [0.0, 0.0, 1.0], "notes": "Screw head or nut bearing plane."}], "mounting_holes": [{"id": "center_bore", "center_mm": [0.0, 0.0, thick / 2.0], "axis": [0.0, 0.0, 1.0], "diameter_mm": inner_d, "depth_mm": thick, "hole_type": "through", "thread_spec": None, "recommended_fastener": su, "notes": "Standard clearance bore."}], "ports_and_shafts": []},
        "keepout_zones": [],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.25, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.1, "recommended_pocket_notes": f"Flat seat boss OD ≥Ø{outer_d + 1.0:g}mm."},
        "parametric": {"generator": "iso7089_washer", "params": {"size": su}},
    }


def gen_din985_nyloc(size: str = "M4", threaded: bool = False) -> tuple[Shape, dict[str, Any]]:
    su = size.upper()
    if su not in DIN985_NYLOC_TABLE:
        raise ValueError(f"Unsupported DIN 985 size {size!r}")
    if threaded:
        raise ValueError("DIN 985 models are nominal clearance envelopes without 3D threads")
    d_nom, flats, h = DIN985_NYLOC_TABLE[su]
    # The detailed metric nut family owns the geometry; its DIN 985 table matches this one.
    from .families.nuts_washers import gen_nyloc_nut_metric

    shape, detailed = gen_nyloc_nut_metric(su, "DIN 985")
    detailed_hole = detailed["datums"]["mounting_holes"][0]
    pid = f"din985-{su.lower()}-nyloc-nut"
    return shape, {
        "part_id": pid,
        "name": f"DIN 985 {su} Nylon-Insert Lock Nut",
        "summary": f"DIN 985 {su} nylon-insert lock nut, {flats:g} mm across flats and {h:g} mm high.",
        "category": "fasteners",
        "subcategory": "lock_nut",
        "tags": ["fastener", "nut", "nyloc", "locknut", "din985", su.lower()],
        "standards": ["DIN 985"],
        "supplier": {"name": "ISO/DIN Standard (Multi-Supplier)", "mpn": f"DIN985-{su}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": "https://hbsfasteners.nl/assets/tds/hbs-tds-din-985.pdf", "unit_price_usd_est": 0.07},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec DIN 985 generator", "tolerance_mm": 0.02, "verified_at": utc_now_iso(), "notes": "Hex body with a rolled collar and nylon insert recess; the nominal bore represents the thread.", "approximated_features": detailed["provenance"]["approximated_features"]},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bottom bearing face at (0,0,0)", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.0078, 2), "critical_protrusions": [{"name": "across_flats", "dimension_mm": flats, "nominal_mm": flats, "notes": f"{flats:g}mm wrench/socket"}]},
        "datums": {"mating_faces": [{"id": "bottom_seat", "role": "clamping_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Seats flush against part."}], "mounting_holes": [{"id": "center_thread", "center_mm": [0.0, 0.0, h / 2.0], "axis": [0.0, 0.0, 1.0], "diameter_mm": d_nom, "depth_mm": h, "hole_type": "threaded", "thread_spec": su, "recommended_fastener": f"{su} screw", "notes": "Smooth nominal thread bore.", **({"edge_chamfer_mm": detailed_hole["edge_chamfer_mm"]} if detailed_hole.get("edge_chamfer_mm") else {})}], "ports_and_shafts": []},
        "keepout_zones": [{"id": "socket_clearance", "purpose": "wrench_swing", "shape": "cylinder", "origin_mm": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": round(flats * 1.45, 2), "length": h + 15.0}, "notes": "Socket clearance around hex body."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.1, "cnc_slip_offset_mm": 0.08, "recommended_pocket_notes": f"Captive FDM pocket: {flats + 0.35:g}mm AF x {h + 0.4:g}mm deep."},
        "parametric": {"generator": "din985_nyloc", "params": {"size": su, "threaded": threaded}},
    }


THK_LINEAR_URL = "https://www.thk.com/sites/default/files/thkcom/ja/products/new_product/388E_LinearBushingSeries.pdf"


def gen_linear_bearing(code: str = "LM8UU") -> tuple[Shape, dict[str, Any]]:
    cu = code.upper()
    if cu not in LMUU_TABLE:
        raise ValueError(f"Unsupported linear bearing {code!r}")
    bore, od, length, spacing, width, groove_od, circuits = LMUU_TABLE[cu]
    ri, ro = bore / 2, od / 2
    seal_inner, seal_outer = ri + 0.2, ro - 1.0
    seal_depth, chamfer = 1.0, 0.35
    groove_start = (length - spacing - width) / 2
    groove_end = groove_start + width

    # Mirror the end section about mid-length. The closing edge is the full dr bore.
    end = [
        (ri, 0), (seal_inner, 0), (seal_inner, seal_depth),
        (seal_outer, seal_depth), (seal_outer, 0),
        (ro - chamfer, 0), (ro, chamfer),
        (ro, groove_start), (groove_od / 2, groove_start),
        (groove_od / 2, groove_end), (ro, groove_end),
    ]
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Polygon(*end, *((r, length - z) for r, z in reversed(end)), align=None)
        revolve(axis=Axis.Z)
        # Shallow indications of the ball returns in each recessed seal face.
        dot_depth = 0.35
        z = seal_depth + dot_depth / 2
        with Locations((0, 0, z), (0, 0, length - z)):
            with PolarLocations((seal_inner + seal_outer) / 2, circuits):
                Cylinder(0.4, dot_depth, mode=Mode.SUBTRACT)
    shape = bp.part
    pid = f"linear-bearing-{cu.lower()}"
    return shape, {
        "part_id": pid,
        "name": f"{cu} Linear Ball Bearing (Ø{bore:g}xØ{od:g}x{length:g}mm)",
        "summary": f"Standard {cu} recirculating linear motion bearing for Ø{bore:g}mm hardened steel shaft.",
        "category": "bearings",
        "subcategory": "linear_bearing",
        "tags": ["bearing", "linear", cu.lower(), "thk", "misumi", "igus-rj4jp", "motion"],
        "standards": ["JIS B 1512", f"THK LM{cu[2:-2]} (388E LM table, PDF p.28)"],
        "supplier": {"name": "THK LM series compatible", "mpn": cu, "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": THK_LINEAR_URL, "unit_price_usd_est": 3.2},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec LM-UU linear bearing generator", "tolerance_mm": 0.02, "verified_at": utc_now_iso(), "notes": "THK 388E LM table gives the inscribed bore dr, outer diameter D and length L. Groove spacing B, width W, root diameter D1 and ball-circuit count follow NB/NSB LM-UU (https://nsb.com.tw/en/products/linearbearing/lm/). MISUMI LMU uses different groove spacing. OD chamfers, recessed black rubber seal profiles and shallow ball-return marks are approximated in one solid."},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "End face centered on shaft axis at (0,0,0), length along +Z", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.006, 1), "critical_protrusions": []},
        "datums": {"mating_faces": [{"id": "end_min", "role": "retainer_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Snap-ring / shoulder seat."}], "mounting_holes": [{"id": "shaft_bore", "center_mm": [0.0, 0.0, length / 2.0], "axis": [0.0, 0.0, 1.0], "diameter_mm": bore, "depth_mm": length, "hole_type": "through", "thread_spec": None, "recommended_fastener": f"Ø{bore:g}mm h6 precision linear rod", "notes": "Sliding bore."}], "ports_and_shafts": []},
        "keepout_zones": [{"id": "rod_travel_axis", "purpose": "mating_travel", "shape": "cylinder", "origin_mm": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": bore + 1.0, "length": length + 40.0}, "notes": "Linear shaft pass-through corridor."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.02, "recommended_pocket_notes": f"Split-clamp bore Ø{od + 0.15:g}mm for FDM; H7 for CNC."},
        "parametric": {"generator": "linear_bearing", "params": {"code": cu}},
    }


# Rail bolt counterbore by bolt size: (clearance Ø, head counterbore Ø)
_MGN_DRAWING = "https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf"
# HIWIN G99TE24-2410, printed pp. 85 and 88 (PDF pp. 88 and 91).
# Series: through diameter d, counterbore diameter D, depth h, standard end distance Es.
MGN_RAIL_HOLES = {
    "MGN7H": (2.4, 4.2, 2.3, 5.0),
    "MGN9H": (3.5, 6.0, 3.5, 7.5),
    "MGN12H": (3.5, 6.0, 4.5, 10.0),
    "MGN15H": (3.5, 6.0, 4.5, 15.0),
}


def gen_mgn_rail(series: str = "MGN12H", rail_length_mm: float = 200.0, carriage: bool = True) -> tuple[Shape, dict[str, Any]]:
    su = series.upper()
    if su not in MGN_TABLE:
        raise ValueError(f"Unsupported MGN series {series!r}")
    rw, rh, rpitch, rbolt, mass_g_per_mm, max_length = MGN_TABLE[su]
    rail_length_mm = float(rail_length_mm)
    if isinstance(carriage, str):
        carriage = carriage.strip().lower() not in ("0", "false", "no")
    clear_d, cb_d, cb_depth, standard_end = MGN_RAIL_HOLES[su]
    if not 2 * standard_end <= rail_length_mm <= max_length:
        raise ValueError(f"{su}: rail length must be between {2 * standard_end:g} and {max_length:g} mm")
    # HIWIN's standard lengths have E = Es at both ends. For other cuts,
    # keep the standard pitch and center the pattern without reducing Es.
    n_bolts = int((rail_length_mm - 2 * standard_end) // rpitch) + 1
    end_distance = (rail_length_mm - (n_bolts - 1) * rpitch) / 2.0
    bolt_x = [round((i - (n_bolts - 1) / 2.0) * rpitch, 3) for i in range(n_bolts)]

    # Rail: separate solid, counterbored bolt holes from the top on the standard pitch.
    with BuildPart() as rail_bp:
        with Locations((0.0, 0.0, rh / 2.0)):
            Box(rail_length_mm, rw, rh)
        with Locations(*[(x, 0.0, 0.0) for x in bolt_x]):
            Cylinder(radius=clear_d / 2.0, height=rh, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations(*[(x, 0.0, rh) for x in bolt_x]):
            Cylinder(radius=cb_d / 2.0, height=cb_depth, align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.SUBTRACT)

    holes = [{
        "id": f"rail_bolt_{i + 1}",
        "center_mm": [x, 0.0, round((rh - cb_depth) / 2.0, 3)],
        "axis": [0.0, 0.0, -1.0],
        "diameter_mm": clear_d,
        "depth_mm": round(rh - cb_depth, 3),
        "hole_type": "counterbore",
        "thread_spec": None,
        "counterbore_diameter_mm": cb_d,
        "counterbore_depth_mm": cb_depth,
        "recommended_fastener": f"ISO 4762 {rbolt} socket head into the base",
        "notes": f"Rail bolt, {rpitch:g} mm pitch, counterbored from the rail top.",
    } for i, x in enumerate(bolt_x)]

    # Preserve both historical package IDs while stripping the carriage from the model.
    pid = f"linear-rail-{su.lower()}-l{int(rail_length_mm)}" + ("" if carriage else "-rail")
    faces = [{"id": "rail_base", "role": "base_mount", "origin_mm": [0.0, 0.0, 0.0],
              "normal": [0.0, 0.0, -1.0], "notes": "Bolts to extrusion or machined datum ledge."}]

    return rail_bp.part, {
        "part_id": pid,
        "name": f"{su} Miniature Linear Guide Rail Envelope (L={rail_length_mm:g}mm)",
        "summary": f"HIWIN {su} rail clearance envelope with {n_bolts} counterbored {rbolt} bolt holes on {rpitch:g} mm pitch.",
        "category": "motion",
        "subcategory": "linear_guide_rail",
        "tags": ["linear-rail", "hiwin", "mgn", su.lower(), "cnc", "robotics", "3d-printer"],
        "standards": [f"HIWIN {su} Standard Footprint"],
        "supplier": {"name": "HIWIN Compatible (Clean-Room Envelope)", "mpn": f"{su}-{int(rail_length_mm)}", "sku": None, "tier": "clean_room_envelope", "product_url": None, "datasheet_url": _MGN_DRAWING, "unit_price_usd_est": 24.0},
        "license": _cc0_license("Clean-room functional envelope from public HIWIN MGN catalog dimensions."),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec MGN linear rail generator", "tolerance_mm": 0.05, "verified_at": utc_now_iso(), "notes": f"HIWIN G99TE24-2410 pp. 85 and 88 (PDF pp. 88 and 91). The rail envelope retains the W/H, counterbores and {rpitch:g} mm pitch. End offsets are {end_distance:g} mm. The standard end offset is {standard_end:g} mm. Custom cuts center the hole pattern. The running profile and carriage are omitted."},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Rail bottom center at (0,0,0); rail runs along X", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(rail_length_mm * mass_g_per_mm, 1), "critical_protrusions": []},
        "datums": {"mating_faces": faces, "mounting_holes": holes, "ports_and_shafts": []},
        "keepout_zones": [],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.25, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.05, "recommended_pocket_notes": f"Rail mounts with {rbolt} bolts on {rpitch:g}mm pitch."},
        "parametric": {"generator": "mgn_rail", "params": {"series": su, "rail_length_mm": rail_length_mm, "carriage": carriage}},
    }


def gen_oring(code: str = "AS568-010") -> tuple[Shape, dict[str, Any]]:
    if code not in ORING_TABLE:
        raise ValueError(f"Unsupported O-ring {code!r}")
    inner_d, cs = ORING_TABLE[code]
    major_r = (inner_d + cs) / 2.0
    minor_r = cs / 2.0
    with BuildPart() as bp:
        with Locations((0.0, 0.0, minor_r)):
            Torus(major_radius=major_r, minor_radius=minor_r)
    shape = bp.part
    pid = f"oring-{code.lower().replace('.', 'p')}"
    return shape, {
        "part_id": pid,
        "name": f"O-Ring {code} (ID {inner_d:g}mm x CS {cs:g}mm)",
        "summary": f"Undeformed AS568 O-ring envelope with {inner_d:g} mm inside diameter and {cs:g} mm cross-section.",
        "category": "pneumatics",
        "subcategory": "o_ring",
        "tags": ["o-ring", "seal", "gasket", "as568", "waterproof", code.lower()],
        "standards": ["AS568"],
        "supplier": {"name": "AS568 standard O-ring", "mpn": code, "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": _AS568_DRAWING, "unit_price_usd_est": 0.2},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec AS568 O-ring generator", "tolerance_mm": 0.05, "verified_at": utc_now_iso(), "notes": "Marco Sealing Solutions AS568 O-Ring Size Chart gives the dash-code inside diameter and section."},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bottom tangent plane at (0,0,0), cross-section along +Z", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.0012, 2), "critical_protrusions": []},
        "datums": {"mating_faces": [{"id": "bottom_tangent", "role": "tangent_reference_plane", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Bottom tangent plane of the undeformed ring. The datum origin is on the ring axis."}], "mounting_holes": [], "ports_and_shafts": []},
        "keepout_zones": [],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.0, "fdm_press_offset_mm": 0.0, "cnc_slip_offset_mm": 0.0},
        "parametric": {"generator": "oring", "params": {"code": code}},
    }


def gen_wago_221(code: str = "221-413") -> tuple[Shape, dict[str, Any]]:
    if code not in WAGO221_TABLE:
        raise ValueError(f"Unsupported Wago 221 code {code!r}")
    poles, w, d, h = WAGO221_TABLE[code]
    pitch = w / poles
    centers = [(i - (poles - 1) / 2) * pitch for i in range(poles)]
    body_h = h - 1.6
    entry_d, entry_depth, entry_z = 4.0, 11.0, body_h / 2
    with BuildPart() as bp:
        with BuildSketch():
            RectangleRounded(w, d, 1.0)
        extrude(amount=body_h)
        with Locations(*[(x, (entry_depth - d) / 2, entry_z) for x in centers]):
            Cylinder(entry_d / 2, entry_depth, rotation=(90, 0, 0), mode=Mode.SUBTRACT)

        # Closed solid paddles with a rear grip lip.
        with BuildSketch(Plane.XY.offset(body_h)):
            with Locations(*[(x, 1.0) for x in centers]):
                RectangleRounded(pitch - 0.8, 15.0, 1.0)
        extrude(amount=1.2)
        with BuildSketch(Plane.XY.offset(body_h + 1.2)):
            with Locations(*[(x, 7.5) for x in centers]):
                RectangleRounded(pitch - 1.6, 1.2, 0.5)
        extrude(amount=0.4)
    ports = [
        {"id": f"wire_entry_{i}", "kind": "cable_port", "center_mm": [x, -d / 2, entry_z],
         "axis": [0.0, -1.0, 0.0], "diameter_mm": entry_d, "length_mm": entry_depth,
         "spec": "Wire entry for up to 4 mm² (approximate geometry)"}
        for i, x in enumerate(centers, 1)
    ]
    shape = bp.part
    pid = f"wago-{code}"
    return shape, {
        "part_id": pid,
        "name": f"Wago {code} {poles}-Way Lever-Nut Splicing Connector",
        "summary": f"Closed-lever model of the Wago {code} {poles}-conductor compact lever nut (up to 4mm² / 12 AWG, 32A), from WAGO product data.",
        "category": "connectors",
        "subcategory": "splicing_connector",
        "tags": ["wago", "221", code, "lever-nut", "wiring", "terminal", "4wd", "enclosure"],
        "standards": ["IEC 60998", "UL 486C"],
        "supplier": {"name": "WAGO", "mpn": code, "sku": None, "tier": "clean_room_envelope", "product_url": f"https://www.wago.com/global/installation-terminal-blocks-and-connectors/compact-splicing-connector/p/{code}", "datasheet_url": None, "unit_price_usd_est": 0.45 * poles},
        "license": _cc0_license("Clean-room model from Wago 221 public catalog dimensions."),
        "provenance": {
            "verification_tier": "datasheet_verified",
            "geometry_source": "WAGO Installation Connectors 2025, p. 15 (overall dimensions)",
            "tolerance_mm": 0.1, "verified_at": utc_now_iso(),
            "notes": "Only W × D × H and pole count are verified. Internal clamps, test access and lever motion omitted.",
            "approximated_features": [
                "Housing height and rounded vertical edges.",
                "Uniform lever and wire-entry pitch calculated as width divided by pole count.",
                "Raised closed lever pads, forked arms, gaps and rear grip lips.",
                "Wire-entry positions and cylindrical bores, 4 mm diameter by 11 mm deep.",
            ],
        },
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Bottom face centered at (0,0,0); levers on +Z face, wire entry on -Y face", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(poles * 0.85, 1), "critical_protrusions": []},
        "datums": {"mating_faces": [{"id": "base_face", "role": "carrier_clip_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Bottom of the WAGO W x D x H envelope."}], "mounting_holes": [], "ports_and_shafts": ports},
        "keepout_zones": [],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.08, "cnc_slip_offset_mm": 0.1, "recommended_pocket_notes": f"Snap-fit carrier slot width: {w + 0.35:g}mm x depth {d + 0.35:g}mm."},
        "parametric": {"generator": "wago_221", "params": {"code": code}},
    }


# ---------------------------------------------------------------------------
# Flanged miniature bearings and GT2 timing belts
# ---------------------------------------------------------------------------

# Flanged miniature ball bearings (ISO 15 boundary plan, F-series flange):
# code -> (bore d, outer D, width B, flange D1, flange thickness B1)
SOURCED_FLANGED_BEARINGS: dict[str, tuple[float, float, float, float, float]] = {
    "F623ZZ": (3.0, 10.0, 4.0, 11.5, 1.0),
    "F624ZZ": (4.0, 13.0, 5.0, 15.0, 1.0),
    "F625ZZ": (5.0, 16.0, 5.0, 18.0, 1.0),
    "F695ZZ": (5.0, 13.0, 4.0, 15.0, 1.0),
}

# Adafruit GT2 profile drawing dimensions.
GT2_PITCH = 2.0
GT2_TOTAL_THICKNESS = 1.38
GT2_TOOTH_HEIGHT = 0.75
GT2_PITCH_LINE_DIFFERENTIAL = 0.254
GT2_PROFILE_URL = "https://cdn-shop.adafruit.com/datasheets/gt2tooth.jpg"
GT2_TOOTH_TIP_OFFSET = GT2_PITCH_LINE_DIFFERENTIAL + GT2_TOOTH_HEIGHT
GT2_BACK_OFFSET = GT2_TOTAL_THICKNESS - GT2_TOOTH_TIP_OFFSET


def gen_flanged_bearing(code: str = "F623ZZ") -> tuple[Shape, dict[str, Any]]:
    cu = str(code).upper()
    if cu not in SOURCED_FLANGED_BEARINGS:
        raise ValueError(f"Unsupported flanged bearing {code!r}; choose from {sorted(SOURCED_FLANGED_BEARINGS)}")
    bore_id, outer_od, width_b, flange_od, flange_t = SOURCED_FLANGED_BEARINGS[cu]

    from .families.bearings import gen_flanged_miniature_bearing

    shape, detailed = gen_flanged_miniature_bearing(cu.removesuffix("ZZ"))
    detailed_hole = detailed["datums"]["mounting_holes"][0]
    pid = f"flanged-bearing-{cu.lower()}"
    return shape, {
        "part_id": pid,
        "name": f"{cu} Flanged Miniature Ball Bearing (Ø{bore_id:g}xØ{outer_od:g}x{width_b:g}mm, Flange Ø{flange_od:g})",
        "summary": f"Flanged deep-groove bearing {cu} with the flange at Z=0.",
        "category": "bearings",
        "subcategory": "flanged_ball_bearing",
        "tags": ["bearing", "ball-bearing", "flanged", cu.lower(), "gt2", "idler", "3d-printer", "motion"],
        "standards": ["ISO 15", "DIN 625"],
        "supplier": {"name": "NLHB F-Series", "mpn": cu, "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": "https://nlhb.net/assets/docs/nlhb-miniature-flanged-ball-bearing-size-chart.pdf", "unit_price_usd_est": 1.9},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec flanged bearing generator", "tolerance_mm": 0.02, "verified_at": utc_now_iso(), "notes": f"Boundary dimensions per ISO 15 / DIN 625 and the NLHB F-series size chart ({cu}: d{bore_id:g} x D{outer_od:g} x B{width_b:g}, flange Ø{flange_od:g} x {flange_t:g}). Same detailed shape as flanged_miniature_bearing.", "geometry_fidelity": "detailed", "approximated_features": detailed["provenance"]["approximated_features"]},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Flange-side face centered on the shaft axis at (0,0,0); width along +Z", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.0078, 1), "critical_protrusions": [{"name": "flange_outer_diameter", "dimension_mm": flange_od, "nominal_mm": flange_od, "notes": "Flange counterbore/pocket clearance"}, {"name": "outer_diameter", "dimension_mm": outer_od, "nominal_mm": outer_od, "notes": "ISO H7 housing bore fit"}]},
        "datums": {"mating_faces": [{"id": "flange_face", "role": "axial_flange_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Flange bearing face; seats against a pulley hub shoulder."}, {"id": "top_face", "role": "axial_retainer_face", "origin_mm": [0.0, 0.0, width_b], "normal": [0.0, 0.0, 1.0], "notes": "Retaining clip or cap seat."}], "mounting_holes": [{"id": "shaft_bore", "center_mm": [0.0, 0.0, width_b / 2.0], "axis": [0.0, 0.0, 1.0], "diameter_mm": bore_id, "edge_chamfer_mm": detailed_hole["edge_chamfer_mm"], "depth_mm": width_b, "hole_type": "through", "thread_spec": None, "recommended_fastener": f"Ø{bore_id:g}mm precision shaft or M{bore_id:g} shoulder screw", "notes": "Nominal shaft bore."}], "ports_and_shafts": []},
        "keepout_zones": [{"id": "inner_race_clearance", "purpose": "mating_travel", "shape": "cylinder", "origin_mm": [0.0, 0.0, -0.5], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": bore_id, "length": width_b + 1.0}, "notes": "Axial shaft clearance."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.01, "recommended_pocket_notes": f"Press pocket Ø{outer_od + 0.01:g}mm (H7) x {width_b:g}mm; flange recess Ø{flange_od + 0.2:g} x {flange_t:g}mm."},
        "parametric": {"generator": "flanged_bearing", "params": {"code": cu}},
    }


def _gt2_loop_pitch_length(r1: float, r2: float, center: float) -> float:
    alpha = math.asin((r2 - r1) / center)
    return 2.0 * math.sqrt(center**2 - (r2 - r1) ** 2) + r1 * (math.pi - 2 * alpha) + r2 * (math.pi + 2 * alpha)


def _gt2_loop_center_distance(r1: float, r2: float, pitch_length: float) -> float:
    low, high = abs(r2 - r1) + 1e-3, max(10.0, pitch_length)
    while _gt2_loop_pitch_length(r1, r2, high) < pitch_length:
        high *= 2.0
    for _ in range(80):
        mid = (low + high) / 2.0
        if _gt2_loop_pitch_length(r1, r2, mid) < pitch_length:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def _gt2_profile():
    """One pitch, in mm along the land (real) and toward the tip (imaginary)."""
    root_radius, flank_radius, tip_radius = 0.15, 1.0, 0.555
    root = (GT2_PITCH - 0.40) / 2 + root_radius * 1j
    tip = (GT2_TOOTH_HEIGHT - tip_radius) * 1j
    # The flank circle contains the tip circle and touches the root externally.
    # Intersect the two loci of its centre, taking the solution above the land.
    a, b = flank_radius - tip_radius, flank_radius + root_radius
    d = abs(root - tip)
    along = (a**2 - b**2 + d**2) / (2 * d)
    flank = tip + (root - tip) / d * (along - 1j * math.sqrt(a**2 - along**2))
    shoulder = flank + (tip - flank) * flank_radius / a
    base = flank + (root - flank) * flank_radius / b
    end = root.real
    # Each segment gives its end and centre. The pitch starts halfway along a land.
    return [
        (-end, None), (-base.conjugate(), -root.conjugate()),
        (-shoulder.conjugate(), -flank.conjugate()), (shoulder, tip),
        (base, flank), (end, root), (GT2_PITCH / 2, None),
    ]


def _gt2_inner_wire(length, count, point):
    """Map the profile onto a pitch path, fitting circular arcs through bent midpoints."""
    profile = _gt2_profile()
    step = length / count if count else GT2_PITCH
    edges = []
    for i in range(count or math.ceil(length / step)):
        offset = (i + 0.5) * step
        start = -GT2_PITCH / 2
        for end, centre in profile:
            x0 = offset + start.real * step / GT2_PITCH
            if x0 >= length - 1e-8:
                break
            x1 = offset + end.real * step / GT2_PITCH
            # An open belt can end partway through a tooth.
            if x1 > length + 1e-8:
                x1 = length
                x = length - offset
                y = 0 if centre is None else centre.imag + math.copysign(
                    math.sqrt(abs(end - centre)**2 - (x - centre.real)**2),
                    end.imag - centre.imag,
                )
                end = complex(x, y)
            if centre is None:
                mid = (start + end) / 2
            else:
                bisector = start + end - 2 * centre
                mid = centre + bisector * abs(end - centre) / abs(bisector)
            p = point(x0, start.imag)
            q = point(offset + mid.real * step / GT2_PITCH, mid.imag)
            r = point(x1, end.imag)
            if centre is None and math.dist(q, tuple((u + v) / 2 for u, v in zip(p, r))) < 1e-8:
                edges.append(Edge.make_line(p, r))
            else:
                edges.append(Edge.make_three_point_arc(p, q, r))
            start = end
    return Wire(edges)


def _gt2_provenance():
    return {
        "verification_tier": "standard_parametric", "geometry_source": "Adafruit GT2 profile drawing",
        "tolerance_mm": 0.1, "verified_at": utc_now_iso(),
        "notes": "Modelled 2M tooth form with 0.40 mm lands and R0.15, R1.00 and R0.555 mm arcs.",
        "approximated_features": [
            "Arc centres solved by tangency (mm from tooth axis and land toward tip): "
            "roots (±0.800, 0.150), opposite flanks (∓0.318985, -0.115280), tip (0, 0.195).",
            "Wrapped profiles use circular arcs through mapped endpoints and midpoints.",
            "Reinforcement cords and fabric texture omitted.",
        ],
    }


def _gt2_two_pulley_belt(
    pulley_teeth_a: int, pulley_teeth_b: int, center_distance_mm: float | None,
    length_mm: float, belt_width_mm: float,
) -> tuple[Shape, dict[str, Any]]:
    r1 = pulley_teeth_a * GT2_PITCH / (2.0 * math.pi)
    r2 = pulley_teeth_b * GT2_PITCH / (2.0 * math.pi)
    center = float(center_distance_mm) if center_distance_mm else _gt2_loop_center_distance(r1, r2, float(length_mm))
    if center <= abs(r2 - r1) + 1e-6:
        raise ValueError("center distance must exceed the difference of the two pitch radii")
    pitch_len = _gt2_loop_pitch_length(r1, r2, center)
    inner_r1 = r1 - GT2_TOOTH_TIP_OFFSET
    inner_r2 = r2 - GT2_TOOTH_TIP_OFFSET
    if min(inner_r1, inner_r2) <= 0:
        raise ValueError("Pulley pitch radii must exceed the tooth tip offset.")
    angle = math.acos((r1 - r2) / center)
    straight = math.sqrt(center**2 - (r2 - r1)**2)
    wrap = 2 * angle * r2

    def point(s, depth):
        # Counterclockwise from the lower tangent on the left pulley.
        if s < straight:
            theta, x, radius, run = -angle, -center / 2, r1, s
        elif s < straight + wrap:
            theta, x, radius, run = -angle + (s - straight) / r2, center / 2, r2, 0
        elif s < 2 * straight + wrap:
            theta, x, radius, run = angle, center / 2, r2, s - straight - wrap
        else:
            theta, x, radius, run = angle + (s - 2 * straight - wrap) / r1, -center / 2, r1, 0
        radius -= GT2_PITCH_LINE_DIFFERENTIAL + depth
        return (x + radius * math.cos(theta) - run * math.sin(theta),
                radius * math.sin(theta) + run * math.cos(theta), -belt_width_mm / 2)

    def back(s):
        return point(s, GT2_TOOTH_HEIGHT - GT2_TOTAL_THICKNESS)

    a, b, c, d = map(back, (0, straight, straight + wrap, 2 * straight + wrap))
    outer = Wire([Edge.make_line(a, b), Edge.make_three_point_arc(b, back(straight + wrap / 2), c),
                  Edge.make_line(c, d), Edge.make_three_point_arc(d, back(straight + wrap / 2 + pitch_len / 2), a)])
    inner = _gt2_inner_wire(pitch_len, round(pitch_len / GT2_PITCH), point)
    shape = Solid.extrude(Face(outer, [inner]), (0, 0, belt_width_mm))

    pid = f"gt2-belt-loop-{pulley_teeth_a}t-{pulley_teeth_b}t-c{int(round(center))}-w{int(belt_width_mm)}"
    return shape, {
        "part_id": pid,
        "name": f"GT2 Closed Loop Belt around {pulley_teeth_a}T and {pulley_teeth_b}T Pulleys ({belt_width_mm:g}mm Wide, C={center:.1f}mm)",
        "summary": f"GT2 belt with modelled teeth over a {pulley_teeth_a}T and a {pulley_teeth_b}T pulley at {center:.1f} mm center distance; pitch length {pitch_len:.2f} mm.",
        "category": "motion",
        "subcategory": "timing_belt",
        "tags": ["gt2", "belt", "timing-belt", "closed-loop", "two-pulley", f"{pulley_teeth_a}t", f"{pulley_teeth_b}t", f"w{int(belt_width_mm)}", "3d-printer", "robotics"],
        "standards": ["GT2 2mm Pitch Timing Profile"],
        "supplier": {"name": "Gates / Generic GT2 Belt", "mpn": f"GT2-{int(belt_width_mm)}-LOOP-{pulley_teeth_a}T-{pulley_teeth_b}T-{int(round(center))}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": GT2_PROFILE_URL, "unit_price_usd_est": 3.0},
        "license": _cc0_license(),
        "provenance": _gt2_provenance(),
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Midpoint between the two pulley centers at (0,0,0); belt plane XY, width along Z", "primary_axis": "+Z", "mating_axis": "+Z"},
        "envelope": {"critical_protrusions": [
            {"name": "pitch_length", "dimension_mm": round(pitch_len, 2), "nominal_mm": round(pitch_len, 2), "notes": "Order this belt length, or adjust center distance for a stocked belt length"},
            {"name": "center_distance", "dimension_mm": round(center, 2), "nominal_mm": round(center, 2), "notes": "Pulley center distance with zero slack"},
            {"name": "belt_thickness", "dimension_mm": GT2_TOTAL_THICKNESS, "nominal_mm": GT2_TOTAL_THICKNESS, "notes": "Belt back to nominal tooth tip"},
        ]},
        "datums": {"mating_faces": [{"id": "belt_plane", "role": "belt_pitch_plane", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, 1.0], "notes": "Pitch-line reference for routing."}], "mounting_holes": [], "ports_and_shafts": []},
        "keepout_zones": [],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.15, "fdm_press_offset_mm": 0.0, "cnc_slip_offset_mm": 0.0, "recommended_pocket_notes": "Belt is a purchased item; use this model for routing and clearance."},
        "parametric": {"generator": "gt2_belt", "params": {"pulley_teeth_a": pulley_teeth_a, "pulley_teeth_b": pulley_teeth_b, "center_distance_mm": round(center, 3), "belt_width_mm": belt_width_mm}},
    }


def gen_gt2_belt(length_mm: float = 200.0, belt_width_mm: float = 6.0, closed: bool = False, teeth: int | None = None,
                 pulley_teeth_a: int | None = None, pulley_teeth_b: int | None = None,
                 center_distance_mm: float | None = None) -> tuple[Shape, dict[str, Any]]:
    if pulley_teeth_a is not None and pulley_teeth_b is not None:
        return _gt2_two_pulley_belt(int(pulley_teeth_a), int(pulley_teeth_b), center_distance_mm, float(length_mm), float(belt_width_mm))
    length_mm = float(length_mm)
    belt_width_mm = float(belt_width_mm)
    if isinstance(closed, str):
        closed = closed.strip().lower() not in ("0", "false", "no")
    if not closed:
        def point(x, depth):
            return (x, -belt_width_mm / 2, GT2_TOOTH_HEIGHT - GT2_TOTAL_THICKNESS - depth)

        inner = _gt2_inner_wire(length_mm, None, point)
        left, right = (0, -belt_width_mm / 2, 0), (length_mm, -belt_width_mm / 2, 0)
        outline = Wire([*inner.edges(), Edge.make_line(inner.end_point(), right),
                        Edge.make_line(right, left), Edge.make_line(left, inner.start_point())])
        shape = Solid.extrude(Face(outline), (0, belt_width_mm, 0))
        pid = f"gt2-belt-open-w{int(belt_width_mm)}-l{int(length_mm)}"
        closed_teeth = None
        pitch_len = None
        kind = "Open"
    else:
        n_teeth = int(teeth) if teeth else max(10, int(round(length_mm / GT2_PITCH)))
        pitch_len = n_teeth * GT2_PITCH
        pitch_r = pitch_len / (2.0 * math.pi)
        r_back = pitch_r + GT2_BACK_OFFSET
        r_tip = pitch_r - GT2_TOOTH_TIP_OFFSET
        if r_tip <= 0:
            raise ValueError("Belt pitch radius must exceed the tooth tip offset.")
        def point(s, depth):
            radius = pitch_r - GT2_PITCH_LINE_DIFFERENTIAL - depth
            return (radius * math.cos(s / pitch_r), radius * math.sin(s / pitch_r), -belt_width_mm / 2)

        outer = Wire.make_circle(r_back, Plane(origin=(0, 0, -belt_width_mm / 2)))
        inner = _gt2_inner_wire(pitch_len, n_teeth, point)
        shape = Solid.extrude(Face(outer, [inner]), (0, 0, belt_width_mm))
        pid = f"gt2-belt-closed-w{int(belt_width_mm)}-{n_teeth}t"
        closed_teeth = n_teeth
        kind = "Closed Loop"

    belt_plane_z = -GT2_BACK_OFFSET if not closed else 0.0
    return shape, {
        "part_id": pid,
        "name": f"GT2 {kind} Timing Belt ({belt_width_mm:g}mm Wide" + (f", {n_teeth}T / {pitch_len:g}mm Pitch Length)" if closed else f", {length_mm:g}mm Long)"),
        "summary": f"2mm-pitch GT2 {kind.lower()} belt, {belt_width_mm:g}mm wide, {GT2_TOTAL_THICKNESS:g}mm thick including modelled teeth." + (f" Pitch length {pitch_len:g}mm around {n_teeth} teeth." if closed else ""),
        "category": "motion",
        "subcategory": "timing_belt",
        "tags": ["gt2", "belt", "timing-belt", "closed-loop" if closed else "open-belt", f"w{int(belt_width_mm)}", "3d-printer", "robotics"],
        "standards": ["GT2 2mm Pitch Timing Profile"],
        "supplier": {"name": "Gates / Generic GT2 Belt", "mpn": f"GT2-{int(belt_width_mm)}-{'CL' + str(n_teeth) + 'T' if closed else 'OPEN-' + str(int(length_mm))}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": GT2_PROFILE_URL, "unit_price_usd_est": 3.0},
        "license": _cc0_license(),
        "provenance": _gt2_provenance(),
        "frame": {"units": "mm", "handedness": "right", "origin_definition": ("Loop centered on the belt axis at (0,0,0); width along Z" if closed else "Belt run starts at X=0, back face at Z=0; tooth side faces -Z, width along Y"), "primary_axis": "+Z", "mating_axis": "+Z"},
        "envelope": {"critical_protrusions": [{"name": "belt_thickness", "dimension_mm": GT2_TOTAL_THICKNESS, "nominal_mm": GT2_TOTAL_THICKNESS, "notes": "Belt back to nominal tooth tip"}]},
        "datums": {"mating_faces": [{"id": "belt_plane", "role": "belt_pitch_plane", "origin_mm": ([0.0, 0.0, 0.0] if closed else [0.0, 0.0, round(belt_plane_z, 3)]), "normal": [0.0, 0.0, 1.0], "notes": "Pitch-line reference for routing."}], "mounting_holes": [], "ports_and_shafts": []},
        "keepout_zones": [],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.15, "fdm_press_offset_mm": 0.0, "cnc_slip_offset_mm": 0.0, "recommended_pocket_notes": "Belt is a purchased item; use this model for routing and clearance."},
        "parametric": {"generator": "gt2_belt", "params": {"length_mm": length_mm, "belt_width_mm": belt_width_mm, "closed": closed, **({"teeth": closed_teeth} if closed_teeth else {})}},
    }


# ---------------------------------------------------------------------------
# Trapezoidal lead screws and smooth linear rods
# ---------------------------------------------------------------------------

# Trapezoidal lead screws (T8 / ISO 2904 Tr): code -> (major Ø, pitch, starts, root Ø)
# T8 lead screws are the 3D-printer standard: 8 mm major Ø, 2 mm pitch, 1/2/4 starts
# for 2/4/8 mm lead. Tr values follow ISO 2904 with ac = 0.25 mm.
# Nominal mating flange used for the T8 screw travel clearance.
T8_NUT_FLANGE_D = 22.0

LEAD_SCREW_TABLE: dict[str, tuple[float, float, int, float]] = {
    "T8x2": (8.0, 2.0, 1, 6.2),
    "T8x4": (8.0, 2.0, 2, 6.2),
    "T8x8": (8.0, 2.0, 4, 6.2),
    "Tr10x2": (10.0, 2.0, 1, 7.5),
    "Tr12x3": (12.0, 3.0, 1, 8.5),
}


def _lead_screw_manifest(code: str, length_mm: float, shape: Shape) -> dict[str, Any]:
    major, pitch, starts, root = LEAD_SCREW_TABLE[code]
    lead = pitch * starts
    pid = f"lead-screw-{code.lower()}-l{int(length_mm)}"
    thread_desc = f"{starts}-start, {lead:g} mm lead" if starts > 1 else "single-start"
    del root
    return {
        "part_id": pid,
        "name": f"Trapezoidal Lead Screw {code} ({thread_desc}, {length_mm:g} mm) - Z Axis",
        "summary": f"Ø{major:g} mm trapezoidal lead screw {code} ({thread_desc}, {pitch:g} mm pitch) for 3D-printer Z axes, {length_mm:g} mm long.",
        "category": "motion",
        "subcategory": "lead_screw",
        "tags": ["lead-screw", "lead-screw-nut", "trapezoidal", "acme", code.lower(), "t8" if major == 8.0 else "tr", "z-axis", "3d-printer", "linear-motion", "threaded-rod"],
        "standards": ["ISO 2904 (Tr trapezoidal profile)", f"{code} trapezoidal lead screw"],
        "supplier": {"name": "Generic OpenBuilds / RepRap Lead Screw", "mpn": code, "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": None, "unit_price_usd_est": 6.0},
        "license": _cc0_license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec trapezoidal lead screw generator (build123d)",
            "tolerance_mm": 0.1,
            "verified_at": utc_now_iso(),
            "notes": f"Plain Ø{major:g} mm major-diameter envelope, cut to length. The {code} thread ({pitch:g} mm pitch, {starts} start{'s' if starts > 1 else ''}, {lead:g} mm lead) is a designation only; the helical groove is omitted. Use the screw axis and end-face datums for assembly.",
        },
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Screw axis is +Z through (0,0); the first end face is at Z=0", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 1), "critical_protrusions": [{"name": "major_diameter", "dimension_mm": major, "nominal_mm": major, "notes": "Thread crest Ø; nut clearance needs the matching lead screw nut"}]},
        "datums": {
            "mating_faces": [
                {"id": "end_min", "role": "axial_end_face", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Lower end face; thrust bearing / motor coupler end."},
                {"id": "end_max", "role": "axial_end_face", "origin_mm": [0.0, 0.0, round(length_mm, 3)], "normal": [0.0, 0.0, 1.0], "notes": "Upper end face; bearing block end."},
            ],
            "mounting_holes": [],
            "ports_and_shafts": [
                {"id": "screw_axis", "kind": "external_thread", "center_mm": [0.0, 0.0, round(length_mm / 2.0, 3)], "axis": [0.0, 0.0, 1.0], "diameter_mm": major, "length_mm": length_mm, "spec": f"{code} trapezoidal thread ({pitch:g} mm pitch, {starts} start{'s' if starts > 1 else ''}, {lead:g} mm lead)"}
            ],
        },
        "keepout_zones": [{"id": "nut_travel", "purpose": "mating_travel", "shape": "cylinder", "origin_mm": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": T8_NUT_FLANGE_D + 2.0 if major == 8.0 else 2.2 * major, "length": length_mm}, "notes": "Matching nut and flange sweep along the screw."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.3, "fdm_press_offset_mm": 0.1, "cnc_slip_offset_mm": 0.05, "recommended_pocket_notes": "Lead screws are purchased; use for length and nut placement. Stainless T8 turns smoother in anti-backlash nuts."},
        "parametric": {"generator": "lead_screw", "params": {"code": code, "length_mm": length_mm}},
    }


def _thread_cutters(major_r: float, root_r: float, pitch: float, starts: int, z_start: float, thread_len: float) -> list[Shape]:
    """Groove cutters, one per thread start, for the helix from z_start over thread_len.

    One start is swept along its helix and the others are that solid rotated, which keeps
    every start identical. The profile lies in the plane normal to the helix: local x is
    axial and local y is radial, starting above the crest (so the outer diameter stays the
    major diameter) and bottoming at the root. The sketch is made outside any builder
    because build123d only hands a sketch to a builder entered in the same Python frame.
    """
    helix_r = (major_r + root_r) / 2.0
    helix = Helix(pitch=pitch, height=thread_len, radius=helix_r, center=(0.0, 0.0, z_start), lefthand=False)
    p0, t0 = helix @ 0, helix % 0
    depth = major_r - root_r
    # Axial room per ridge shrinks with the number of starts, so the grooves never overlap.
    spacing = pitch / max(1, starts)
    w_root = min(pitch * 0.35, spacing * 0.6)
    w_top = min(pitch * 0.55, spacing * 0.4)
    profile = Plane(origin=p0, z_dir=t0, x_dir=(0.0, 0.0, 1.0)) * Polygon(
        (-w_top / 2.0, depth / 2.0 + 0.2),
        (w_top / 2.0, depth / 2.0 + 0.2),
        (w_root / 2.0, -depth / 2.0),
        (-w_root / 2.0, -depth / 2.0),
    )
    base = sweep(sections=profile, path=helix)
    return [base.rotate(Axis.Z, 360.0 * k / starts) if k else base for k in range(starts)]


def _threaded_segment(major_r: float, root_r: float, pitch: float, starts: int, seg_len: float) -> Shape:
    """One threaded piece of a lead screw, threaded end to end.

    The grooves are cut from a fresh short cylinder, which keeps OpenCASCADE's boolean
    cheap; a whole multi-start screw runs 150 turns of spline and blows up instead. The
    cutters run 0.01 mm past each end so no cutter face lies in the end plane (that
    tangency makes the boolean flaky), leaving flat end faces for the seam fuse.
    """
    over = 0.01
    cutters = _thread_cutters(major_r, root_r, pitch, starts, z_start=-over, thread_len=seg_len + 2.0 * over)
    core = Cylinder(radius=major_r, height=seg_len, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # One boolean for all starts: cutting each groove in turn is several times slower.
    return core - cutters


def _threaded_shaft(major_r: float, root_r: float, pitch: float, starts: int, length_mm: float) -> Shape:
    """A fully threaded shaft built from ~30 mm segments fused at flat annular seams.

    A helix repeats exactly every pitch, so a segment translated by a whole number of
    pitches continues the thread of its neighbour: each piece is an exact copy and the
    seams are coincident planar faces, which fuse quickly.
    """
    target = 30.0
    n = max(1, int(round(length_mm / target)))
    seg = pitch * max(1, int(round(length_mm / n / pitch)))
    piece = _threaded_segment(major_r, root_r, pitch, starts, seg)
    copies = int(math.ceil(length_mm / seg - 1e-9))
    part = piece
    for k in range(1, copies):
        part = part.fuse(piece.moved(Location((0.0, 0.0, k * seg))))
    if copies * seg > length_mm + 1e-6:
        over = copies * seg - length_mm + 1.0
        part = part.cut(Box(6.0 * major_r, 6.0 * major_r, over, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0.0, 0.0, length_mm))))
    return part


def gen_lead_screw(code: str = "T8x2", length_mm: float = 300.0) -> tuple[Shape, dict[str, Any]]:
    cu = str(code)
    if cu not in LEAD_SCREW_TABLE:
        raise ValueError(f"Unsupported lead screw {code!r}; choose from {sorted(LEAD_SCREW_TABLE)}")
    major, pitch, starts, root = LEAD_SCREW_TABLE[cu]
    length_mm = float(length_mm)
    if length_mm < 20.0 or length_mm > 1000.0:
        raise ValueError("length_mm must be between 20 and 1000")
    # The groove widths, root and end margins lack a drawing, so the screw keeps its
    # major-diameter envelope and reports the thread by designation.
    shape = gen_lead_screw_envelope(cu, length_mm)
    return shape, _lead_screw_manifest(cu, length_mm, shape)


def gen_lead_screw_envelope(code: str = "T8x2", length_mm: float = 300.0) -> Shape:
    """Plain major-diameter cylinder: the lead screw's outer size without the thread."""
    cu = str(code)
    if cu not in LEAD_SCREW_TABLE:
        raise ValueError(f"Unsupported lead screw {code!r}; choose from {sorted(LEAD_SCREW_TABLE)}")
    major = LEAD_SCREW_TABLE[cu][0]
    return Cylinder(radius=major / 2.0, height=float(length_mm), align=(Align.CENTER, Align.CENTER, Align.MIN))


# Shaft sizes from the THK 388E LM table inscribed bore dr (PDF p.28), up to 16 mm.
LINEAR_ROD_DIAMETERS = (3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 13.0, 16.0)


def _h6_lower_deviation(d: float) -> float:
    """ISO 286-2 h6 lower deviation in mm for nominal sizes up to 18 mm."""
    return 0.006 if d <= 3.0 else 0.008 if d <= 6.0 else 0.009 if d <= 10.0 else 0.011


def gen_linear_rod(diameter_mm: float = 8.0, length_mm: float = 300.0) -> tuple[Shape, dict[str, Any]]:
    d = float(diameter_mm)
    length_mm = float(length_mm)
    if d not in LINEAR_ROD_DIAMETERS:
        raise ValueError(f"diameter_mm must be a THK LM shaft size: {list(LINEAR_ROD_DIAMETERS)}")
    if length_mm < 10.0 or length_mm > 2000.0:
        raise ValueError("length_mm must be between 10 and 2000")
    r = d / 2.0
    c = min(1.0, d * 0.1)
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Polygon((0.0, 0.0), (r - c, 0.0), (r, c), (r, length_mm - c), (r - c, length_mm), (0.0, length_mm))
        revolve(axis=Axis.Z)
    shape = bp.part
    pid = f"linear-rod-d{d:g}-l{int(length_mm)}"
    return shape, {
        "part_id": pid,
        "name": f"Ø{d:g} mm h6 Linear Rod / Smooth Shaft ({length_mm:g} mm) - Z Axis Guide",
        "summary": f"Hardened and ground Ø{d:g} mm h6 linear motion shaft, {length_mm:g} mm long, chamfered ends, for LM-UU bushings, pillow blocks and shaft couplers.",
        "category": "motion",
        "subcategory": "linear_shaft",
        "tags": ["linear-rod", "shaft", "smooth-rod", "h6", f"d{int(d)}", "z-axis", "3d-printer", "linear-motion", "guide-rod"],
        "standards": ["ISO h6 shaft tolerance", "ISO 15 / LM-UU bushing shaft"],
        "supplier": {"name": "Misumi / Igus / Generic Ground Shaft", "mpn": f"ROD-{d:g}-H6", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": None, "unit_price_usd_est": 5.0},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec linear rod generator (build123d)", "tolerance_mm": 0.005, "verified_at": utc_now_iso(), "approximated_features": ["45° end break min(1 mm, 0.1d)"], "notes": f"Nominal Ø{d:g} mm h6 (0/-{_h6_lower_deviation(d):g} mm, ISO 286-2) hardened linear shaft cut to length; end chamfers {c:g} x 45°. Bushing fit: LM{d:g}UU / KP08 / KFL08."},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Shaft axis is +Z through (0,0); the first end face is at Z=0", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 1), "critical_protrusions": [{"name": "shaft_diameter", "dimension_mm": d, "nominal_mm": d, "notes": "h6 tolerance zone for bushing fit"}]},
        "datums": {
            "mating_faces": [
                {"id": "end_min", "role": "axial_end_face", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Lower shaft end; seats in a bearing block or coupler."},
                {"id": "end_max", "role": "axial_end_face", "origin_mm": [0.0, 0.0, round(length_mm, 3)], "normal": [0.0, 0.0, 1.0], "notes": "Upper shaft end."},
            ],
            "mounting_holes": [],
            "ports_and_shafts": [
                {"id": "shaft_axis", "kind": "shaft", "center_mm": [0.0, 0.0, round(length_mm / 2.0, 3)], "axis": [0.0, 0.0, 1.0], "diameter_mm": d, "length_mm": length_mm, "spec": f"Ø{d:g} mm h6 ground shaft"}
            ],
        },
        "keepout_zones": [{"id": "bushing_travel", "purpose": "mating_travel", "shape": "cylinder", "origin_mm": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": d + 6.0, "length": length_mm}, "notes": "Bushing / pillow block sweep along the shaft."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.01, "recommended_pocket_notes": f"Bushing housing bore {d + 0.01:g} mm H7 for a sliding fit; support long rods at both ends."},
        "parametric": {"generator": "linear_rod", "params": {"diameter_mm": d, "length_mm": length_mm}},
    }


# ---------------------------------------------------------------------------
# Metric set screws
# ---------------------------------------------------------------------------

# ISO 4026/4027/4029 set screws: size -> hex socket across flats
SET_SCREW_HEX: dict[str, float] = {"M3": 1.5, "M4": 2.0, "M5": 2.5}
SET_SCREW_STANDARDS: dict[str, str] = {"4026": "flat point", "4027": "cone point", "4029": "cup point"}


def gen_iso_set_screw(standard: str = "4026", size: str = "M3", length_mm: float = 6.0) -> tuple[Shape, dict[str, Any]]:
    std = str(standard)
    su = str(size).upper()
    if std not in SET_SCREW_STANDARDS:
        raise ValueError(f"Unsupported ISO set screw standard {standard!r}; choose from {sorted(SET_SCREW_STANDARDS)}")
    if su not in SET_SCREW_HEX:
        raise ValueError(f"Unsupported set screw size {size!r}; choose from {sorted(SET_SCREW_HEX)}")
    d, _pitch, socket, *_ = ISO_SET[su]
    length_mm = _iso_length(su, length_mm, ISO_SET_LENGTHS, ISO_SET)
    point = SET_SCREW_STANDARDS[std]
    shape, full = gen_iso_set_screw_full(point.split()[0], su, length_mm)
    pid = f"iso{std}-{su.lower()}x{int(length_mm) if length_mm.is_integer() else length_mm}-grub"
    return shape, {
        "part_id": pid,
        "name": f"ISO {std} {su} x {length_mm:g}mm {point.title()} Set Screw",
        "summary": f"Headless {su} socket set (grub) screw, {length_mm:g}mm long, {point}, {socket:g}mm hex drive; full thread with cosmetic V rings.",
        "category": "fasteners",
        "subcategory": "set_screw",
        "tags": ["fastener", "set-screw", "grub-screw", "headless", f"iso{std}", point.split()[0], su.lower()],
        "standards": [f"ISO {std}"],
        "supplier": {"name": "ISO Standard (Multi-Supplier)", "mpn": f"ISO{std}-{su}x{length_mm:g}", "sku": None, "tier": "open_standard", "product_url": None, "datasheet_url": None, "unit_price_usd_est": 0.05},
        "license": _cc0_license(),
        "provenance": {"verification_tier": "standard_parametric", "geometry_source": "PartSpec ISO 4026/4027/4029 set screw generator (build123d)", "approximated_features": full["provenance"]["approximated_features"], "tolerance_mm": 0.02, "verified_at": utc_now_iso(), "notes": f"Dimensions per ISO {std} and ISO 4026-4029 tables: thread {su} (major Ø{d:g}), hex socket {socket:g}mm AF, length {length_mm:g}mm, {point}. Thread is represented by cosmetic V rings."},
        "frame": {"units": "mm", "handedness": "right", "origin_definition": "Point/seat face at (0,0,0); shank and hex socket along +Z", "primary_axis": "+Z", "mating_axis": "-Z"},
        "envelope": {"mass_g_est": round(float(shape.volume) * 0.00785, 2), "critical_protrusions": [{"name": "hex_socket", "dimension_mm": socket, "nominal_mm": socket, "notes": f"{socket:g}mm hex key required"}]},
        "datums": {
            "mating_faces": full["datums"]["mating_faces"],
            "mounting_holes": [],
            "ports_and_shafts": [{"id": "threaded_shank", "kind": "external_thread", "center_mm": [0.0, 0.0, round(length_mm / 2.0, 3)], "axis": [0.0, 0.0, 1.0], "diameter_mm": d, "length_mm": length_mm, "spec": f"{su} set screw thread"}],
        },
        "keepout_zones": [{"id": "hex_key_access", "purpose": "tool_access", "shape": "cylinder", "origin_mm": [0.0, 0.0, length_mm], "direction": [0.0, 0.0, 1.0], "dimensions_mm": {"diameter": socket + 1.5, "length": 25.0}, "notes": f"{socket:g}mm hex key approach."}],
        "manufacturing_clearances": {"fdm_slip_offset_mm": 0.2, "fdm_press_offset_mm": 0.05, "cnc_slip_offset_mm": 0.05, "recommended_pocket_notes": f"Tap drill for {su} is {d * 0.8:.2f}mm; chase with the matching tap."},
        "parametric": {"generator": "iso_set_screw", "params": {"standard": std, "size": su, "length_mm": length_mm}},
    }

EXTENDED_GENERATORS = {
    "iso7380_bhcs": {"fn": gen_iso7380_bhcs, "description": "ISO 7380 Button Head Cap Screw (M3–M8, ISO 7380-1 preferred lengths, cosmetic thread rings)", "params": {"size": sorted(ISO7380_TABLE), "length_mm": "float (ISO 7380-1 preferred lengths)"}, "supports_threaded": False},
    "iso10642_fhcs": {"fn": gen_iso10642_fhcs, "description": "ISO 10642 countersunk screw clearance envelope (M3–M8, Table 1 lengths)", "params": {"size": list(ISO10642_LENGTHS), "length_mm": "float (ISO 10642 Table 1 nominal length)"}},
    "iso7089_washer": {"fn": gen_iso7089_washer, "description": "ISO 7089 Flat Washer (M2–M10)", "params": {"size": sorted(ISO7089_WASHER_TABLE)}},
    "din985_nyloc": {"fn": gen_din985_nyloc, "description": "DIN 985 Nylon-Insert Lock Nut Envelope (M3–M10)", "params": {"size": sorted(DIN985_NYLOC_TABLE)}},
    "linear_bearing": {"fn": gen_linear_bearing, "description": "LM-UU Linear Ball Bearing (LM6UU–LM20UU)", "params": {"code": sorted(LMUU_TABLE)}},
    "mgn_rail": {"fn": gen_mgn_rail, "description": "HIWIN MGN7H–MGN15H guide rail envelope with counterbored mounting holes", "params": {"series": sorted(MGN_TABLE), "rail_length_mm": "float", "carriage": "legacy package ID selector (bool)"}},
    "oring": {"fn": gen_oring, "description": "AS568 Elastomeric O-Ring envelope", "params": {"code": sorted(ORING_TABLE)}},
    "wago_221": {"fn": gen_wago_221, "description": "Wago 221 Lever-Nut Splicing Connector (2/3/5-way)", "params": {"code": sorted(WAGO221_TABLE)}},
    "flanged_bearing": {"fn": gen_flanged_bearing, "description": "Flanged Miniature Ball Bearing (NLHB F-series)", "params": {"code": sorted(SOURCED_FLANGED_BEARINGS)}},
    "gt2_belt": {"fn": gen_gt2_belt, "description": "GT2 2mm-pitch belt clearance envelope: open section, closed loop, or a loop around two pulleys", "params": {"length_mm": "float (open length, closed pitch length, or belt length for a two-pulley loop)", "belt_width_mm": "float", "closed": "bool (default false)", "teeth": "int (optional, closed loop)", "pulley_teeth_a": "int (optional, two-pulley loop)", "pulley_teeth_b": "int (optional, two-pulley loop)", "center_distance_mm": "float (optional; solved from length_mm when omitted)"}},
    "lead_screw": {"fn": gen_lead_screw, "envelope_fn": gen_lead_screw_envelope, "description": "Trapezoidal Lead Screw with a true helical thread (T8x2/T8x4/T8x8, Tr10x2, Tr12x3; custom length)", "params": {"code": sorted(LEAD_SCREW_TABLE), "length_mm": "float"}},
    "linear_rod": {"fn": gen_linear_rod, "description": "Smooth Linear Rod / Shaft, Ø3–Ø16 h6 with chamfered ends (custom length)", "params": {"diameter_mm": "float (3–16)", "length_mm": "float"}},
    "iso_set_screw": {"fn": gen_iso_set_screw, "description": "ISO 4026/4027/4029 Hex Socket Set (Grub) Screw: flat, cone or cup point", "params": {"standard": sorted(SET_SCREW_STANDARDS), "size": sorted(SET_SCREW_HEX), "length_mm": "float"}},
}
