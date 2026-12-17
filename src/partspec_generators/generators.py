"""Layer 1 Parametric Standards Engine + Clean-Room COTS Interface Envelopes (build123d / OpenCASCADE)."""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Box,
    BuildPart,
    Cylinder,
    Locations,
    Mode,
    Shape,
)

from .families import merged
from .families._heat_set_insert import RX, gen_heat_set_insert, gen_heat_set_insert_envelope
from .generators_extended import EXTENDED_GENERATORS
from .metadata import utc_now_iso

# ---------------------------------------------------------------------------
# Nominal engineering dimensions in millimetres
# ---------------------------------------------------------------------------

# ISO 4762 Socket Head Cap Screw: size -> (d_nom, head_dia, head_h, hex_s, pitch, clearance_normal (ISO 273 medium))
ISO4762_TABLE: dict[str, tuple[float, float, float, float, float, float]] = {
    "M2": (2.0, 3.8, 2.0, 1.5, 0.4, 2.4),
    "M2.5": (2.5, 4.5, 2.5, 2.0, 0.45, 2.9),
    "M3": (3.0, 5.5, 3.0, 2.5, 0.5, 3.4),
    "M4": (4.0, 7.0, 4.0, 3.0, 0.7, 4.5),
    "M5": (5.0, 8.5, 5.0, 4.0, 0.8, 5.5),
    "M6": (6.0, 10.0, 6.0, 5.0, 1.0, 6.6),
    "M8": (8.0, 13.0, 8.0, 6.0, 1.25, 9.0),
}

# ISO 4032 Hex Nut: size -> (d_nom, across_flats_s, thickness_m)
ISO4032_TABLE: dict[str, tuple[float, float, float]] = {
    "M3": (3.0, 5.5, 2.4),
    "M4": (4.0, 7.0, 3.2),
    "M5": (5.0, 8.0, 4.7),
    "M6": (6.0, 10.0, 5.2),
    "M8": (8.0, 13.0, 6.8),
}

# ISO 15 Deep Groove Ball Bearings: code -> (bore_id, outer_od, width_b)
ISO15_BEARING_TABLE: dict[str, tuple[float, float, float]] = {
    "608": (8.0, 22.0, 7.0),
    "6000": (10.0, 26.0, 8.0),
    "6001": (12.0, 28.0, 8.0),
    "6200": (10.0, 30.0, 9.0),
    "6201": (12.0, 32.0, 10.0),
    "6800": (10.0, 19.0, 5.0),
    "6802": (15.0, 24.0, 5.0),
    "6804": (20.0, 32.0, 7.0),
    "6700": (10.0, 15.0, 4.0),
}

# Ruthex RX: outside diameter, length, installation hole, minimum boss OD.
HEATSET_TABLE: dict[str, tuple[float, float, float, float]] = {
    size: (d.od, d.length, d.hole_d, d.min_boss_od) for size, d in RX.items()
}


def _standard_license() -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": "Generated from public engineering standards by PartSpec.",
    }


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------

def gen_iso4762_shcs(size: str = "M4", length_mm: float = 16.0, threaded: bool = False) -> tuple[Shape, dict[str, Any]]:
    from .families.screws import SRC, gen_iso4762_shcs_full

    if threaded:
        raise ValueError("The ISO 4762 model uses cosmetic threads only.")
    size_u = size.upper()
    if size_u not in ISO4762_TABLE:
        raise ValueError(f"Unsupported ISO 4762 size {size!r}; choose from {sorted(ISO4762_TABLE)}")
    d_nom, head_d, head_h, hex_s, pitch, clr_d = ISO4762_TABLE[size_u]
    length_mm = float(length_mm)
    shape, detailed = gen_iso4762_shcs_full(size_u, length_mm)
    part_id = f"iso4762-{size_u.lower()}x{length_mm:g}-shcs"
    density_steel_g_mm3 = 0.00785
    manifest = {
        "part_id": part_id,
        "name": f"ISO 4762 {size_u} x {length_mm:g}mm Socket Head Cap Screw",
        "summary": f"Nominal ISO 4762 {size_u}x{length_mm:g}mm socket head cap screw with bearing face at Z=0.",
        "category": "fasteners",
        "subcategory": "socket_head_cap_screw",
        "tags": ["fastener", "screw", "shcs", "iso4762", "din912", size_u.lower(), f"hex-{hex_s:g}mm"],
        "standards": ["ISO 4762", "DIN 912"],
        "supplier": {
            "name": "ISO Standard (Multi-Supplier)",
            "mpn": f"ISO4762-{size_u}x{length_mm:g}",
            "sku": None,
            "tier": "open_standard",
            "product_url": None,
            "datasheet_url": SRC["iso4762"],
            "unit_price_usd_est": 0.12,
        },
        "license": _standard_license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec ISO 4762 parametric generator (build123d)",
            "tolerance_mm": 0.01,
            "verified_at": utc_now_iso(),
            "approximated_features": detailed["provenance"]["approximated_features"],
            "notes": "Nominal shank and head envelope with a hex socket. The helical thread is omitted.",
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": "Under-head bearing face centered at (0, 0, 0); head along +Z, shank along -Z",
            "primary_axis": "+Z",
            "mating_axis": "-Z",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * density_steel_g_mm3, 2),
            "critical_protrusions": [
                {"name": "head_diameter", "dimension_mm": head_d, "nominal_mm": head_d, "notes": f"Counterbore min Ø{head_d + 0.6:g}mm"},
                {"name": "head_height", "dimension_mm": head_h, "nominal_mm": head_h, "notes": f"Counterbore depth min {head_h + 0.3:g}mm"},
            ],
        },
        "datums": {
            "mating_faces": [
                {
                    "id": "bearing_face",
                    "role": "clamping_seat",
                    "origin_mm": [0.0, 0.0, 0.0],
                    "normal": [0.0, 0.0, -1.0],
                    "notes": "Under-head bearing surface seats flush against clamped part or washer.",
                }
            ],
            "mounting_holes": [],
            "ports_and_shafts": [
                {
                    "id": "threaded_shank",
                    "kind": "external_thread",
                    # The shank starts under the head (Z=0) and runs -Z, so its midpoint is -length/2.
                    "origin_mm": [0.0, 0.0, 0.0],
                    "center_mm": [0.0, 0.0, round(-length_mm / 2.0, 4)],
                    "axis": [0.0, 0.0, -1.0],
                    "diameter_mm": d_nom,
                    "length_mm": length_mm,
                    "spec": f"{size_u}x{pitch:g} (clearance hole Ø{clr_d:g}mm)",
                }
            ],
        },
        "keepout_zones": [
            {
                "id": "hex_key_access",
                "purpose": "tool_access",
                "shape": "cylinder",
                "origin_mm": [0.0, 0.0, head_h],
                "direction": [0.0, 0.0, 1.0],
                "dimensions_mm": {"diameter": round(head_d + 1.0, 2), "length": 35.0},
                "notes": f"Clearance corridor for {hex_s:g}mm Allen/hex driver insertion and screw drop-in.",
            },
            {
                "id": "insertion_travel",
                "purpose": "fastener_insertion",
                "shape": "cylinder",
                "origin_mm": [0.0, 0.0, head_h],
                "direction": [0.0, 0.0, 1.0],
                "dimensions_mm": {"diameter": round(head_d + 0.6, 2), "length": length_mm},
                "notes": "Axial clearance needed above head to insert screw without colliding with adjacent walls.",
            },
        ],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.25,
            "fdm_press_offset_mm": 0.05,
            "cnc_slip_offset_mm": 0.1,
            "recommended_pocket_notes": f"Through clearance hole: Ø{clr_d:g}mm (CNC) / Ø{clr_d + 0.2:g}mm (FDM); counterbore Ø{head_d + 0.8:g}mm x {head_h + 0.4:g}mm.",
        },
        "parametric": {"generator": "iso4762_shcs", "params": {"size": size_u, "length_mm": length_mm, "threaded": False}},
    }
    return shape, manifest


def gen_iso4032_hex_nut(size: str = "M4", threaded: bool = False) -> tuple[Shape, dict[str, Any]]:
    if threaded:
        raise ValueError("The ISO 4032 clearance envelope has a plain bore.")
    size_u = size.upper()
    if size_u not in ISO4032_TABLE:
        raise ValueError(f"Unsupported ISO 4032 size {size!r}; choose from {sorted(ISO4032_TABLE)}")
    d_nom, flats_s, thick_m = ISO4032_TABLE[size_u]
    circum_r = flats_s / math.sqrt(3.0)

    # The detailed metric nut family owns the geometry; its ISO 4032 table matches this one.
    from .families.nuts_washers import gen_hex_nut_metric

    shape, detailed = gen_hex_nut_metric(size_u, "ISO 4032")
    detailed_hole = detailed["datums"]["mounting_holes"][0]
    manifest = {
        "part_id": f"iso4032-{size_u.lower()}-hex-nut",
        "name": f"ISO 4032 {size_u} Standard Hex Nut",
        "summary": f"Clearance envelope for a {size_u} hex nut with {flats_s:g}mm across flats and {thick_m:g}mm thickness.",
        "category": "fasteners",
        "subcategory": "hex_nut",
        "tags": ["fastener", "nut", "hex", "iso4032", size_u.lower()],
        "standards": ["ISO 4032"],
        "supplier": {
            "name": "ISO Standard (Multi-Supplier)",
            "mpn": f"ISO4032-{size_u}",
            "sku": None,
            "tier": "open_standard",
            "product_url": None,
            "datasheet_url": "https://www.fasteners.eu/standards/iso/4032/",
            "unit_price_usd_est": 0.04,
        },
        "license": _standard_license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec ISO 4032 parametric generator (build123d)",
            "tolerance_mm": 0.01,
            "verified_at": utc_now_iso(),
            "notes": "Six-flat nut with a nominal bore at the thread major diameter. Face chamfers, countersinks and thread rings are cosmetic.",
            "approximated_features": detailed["provenance"]["approximated_features"],
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": "Bottom bearing face centered at (0, 0, 0), nut height along +Z",
            "primary_axis": "+Z",
            "mating_axis": "-Z",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * 0.00785, 2),
            "critical_protrusions": [
                {"name": "across_flats", "dimension_mm": flats_s, "nominal_mm": flats_s, "notes": f"Captive FDM hex pocket: {flats_s + 0.35:g}mm across flats"},
                {"name": "across_corners", "dimension_mm": round(circum_r * 2.0, 3), "nominal_mm": round(circum_r * 2.0, 3), "notes": "Minimum cylindrical swing diameter"},
            ],
        },
        "datums": {
            "mating_faces": [
                {"id": "bottom_seat", "role": "clamping_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Seats flush against part."},
                {"id": "top_face", "role": "top_face", "origin_mm": [0.0, 0.0, thick_m], "normal": [0.0, 0.0, 1.0], "notes": "Top bearing face."},
            ],
            "mounting_holes": [
                {
                    "id": "center_thread",
                    "center_mm": [0.0, 0.0, thick_m / 2.0],
                    "axis": [0.0, 0.0, 1.0],
                    "diameter_mm": d_nom,
                    "depth_mm": thick_m,
                    "hole_type": "threaded",
                    "thread_spec": size_u,
                    "recommended_fastener": f"{size_u} machine screw",
                    "notes": "Nominal bore represents the internal metric thread.",
                    "edge_chamfer_mm": detailed_hole["edge_chamfer_mm"],
                }
            ],
            "ports_and_shafts": [],
        },
        "keepout_zones": [
            {
                "id": "socket_wrench_clearance",
                "purpose": "wrench_swing",
                "shape": "cylinder",
                "origin_mm": [0.0, 0.0, 0.0],
                "direction": [0.0, 0.0, 1.0],
                "dimensions_mm": {"diameter": round(circum_r * 2.0 + 4.0, 2), "length": thick_m + 15.0},
                "notes": f"Socket outer OD clearance for {flats_s:g}mm hex socket.",
            }
        ],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.2,
            "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.08,
            "recommended_pocket_notes": f"For FDM captive nut pocket: use {flats_s + 0.35:g}mm across flats x {thick_m + 0.3:g}mm depth.",
        },
        "parametric": {"generator": "iso4032_hex_nut", "params": {"size": size_u, "threaded": False}},
    }
    return shape, manifest


def gen_iso15_bearing(series: str = "608") -> tuple[Shape, dict[str, Any]]:
    from .families.bearings import ISO15_URL

    code = str(series).strip()
    if code not in ISO15_BEARING_TABLE:
        raise ValueError(f"Unsupported ISO 15 bearing {code!r}; choose from {sorted(ISO15_BEARING_TABLE)}")
    bore_id, outer_od, width_b = ISO15_BEARING_TABLE[code]

    with BuildPart() as bp:
        Cylinder(radius=outer_od / 2.0, height=width_b, align=(Align.CENTER, Align.CENTER, Align.MIN))
        Cylinder(radius=bore_id / 2.0, height=width_b, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

    shape = bp.part
    part_id = f"iso15-{code}-2rs-bearing"
    manifest = {
        "part_id": part_id,
        "name": f"ISO 15 {code}-2RS Deep Groove Ball Bearing ({bore_id:g}x{outer_od:g}x{width_b:g}mm)",
        "summary": f"ISO 15 boundary envelope for a {code}-2RS bearing.",
        "category": "bearings",
        "subcategory": "deep_groove_ball_bearing",
        "tags": ["bearing", "ball-bearing", "iso15", code, f"{code}-2rs", "radial"],
        "standards": ["ISO 15", "DIN 625"],
        "supplier": {
            "name": "ISO Standard (SKF / NSK / FAG compatible)",
            "mpn": f"{code}-2RS",
            "sku": None,
            "tier": "open_standard",
            "product_url": None,
            "datasheet_url": ISO15_URL,
            "unit_price_usd_est": 2.5,
        },
        "license": _standard_license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec ISO 15 parametric generator (build123d)",
            "tolerance_mm": 0.01,
            "verified_at": utc_now_iso(),
            "notes": "Annular boundary envelope. Race and seal geometry are omitted.",
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": "Bottom face centered on shaft axis at (0, 0, 0); width along +Z",
            "primary_axis": "+Z",
            "mating_axis": "-Z",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * 0.0078, 1),
            "critical_protrusions": [
                {"name": "outer_diameter", "dimension_mm": outer_od, "nominal_mm": outer_od, "notes": "Nominal housing interface"},
                {"name": "inner_bore", "dimension_mm": bore_id, "nominal_mm": bore_id, "notes": "Nominal shaft interface"},
            ],
        },
        "datums": {
            "mating_faces": [
                {"id": "bottom_race_face", "role": "axial_shoulder_seat", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0], "notes": "Axial datum at the bottom of the bearing envelope."},
                {"id": "top_race_face", "role": "axial_retainer_face", "origin_mm": [0.0, 0.0, width_b], "normal": [0.0, 0.0, 1.0], "notes": "Axial datum at the top of the bearing envelope."},
            ],
            "mounting_holes": [
                {
                    "id": "shaft_bore",
                    "center_mm": [0.0, 0.0, width_b / 2.0],
                    "axis": [0.0, 0.0, 1.0],
                    "diameter_mm": bore_id,
                    "depth_mm": width_b,
                    "hole_type": "through",
                    "thread_spec": None,
                    "recommended_fastener": f"Ø{bore_id:g}mm precision shaft",
                    "notes": "Rotating inner race bore.",
                }
            ],
            "ports_and_shafts": [],
        },
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.15,
            "fdm_press_offset_mm": 0.05,
            "cnc_slip_offset_mm": 0.02,
            "recommended_pocket_notes": f"Nominal housing bore Ø{outer_od:g}mm.",
        },
        "parametric": {"generator": "iso15_bearing", "params": {"series": code}},
    }
    return shape, manifest


def gen_extrusion_tslot(profile: str = "2020", length_mm: float = 200.0) -> tuple[Shape, dict[str, Any]]:
    prof = str(profile).strip()
    if prof == "2020":
        from .families.rails_2020 import gen_tslot_2020
        return gen_tslot_2020(length_mm)
    if prof in ("2040", "4040"):
        from .families._rails_multicore import gen_tslot_multicore
        return gen_tslot_multicore(prof, length_mm)
    raise ValueError(f"Unsupported extrusion profile {prof!r}; choose from 2020, 2040, 4040")


def gen_anderson_sb50() -> tuple[Shape, dict[str, Any]]:
    """Anderson SB50 bounding outline with the two mounting bores from 111923S1."""
    body_w = 36.5
    body_h = 15.9
    body_l = 48.0
    hole_d = 3.7
    hole_z2 = -body_l + 6.4
    hole_z1 = hole_z2 + 19.1

    with BuildPart() as bp:
        Box(body_w, body_h, body_l, align=(Align.CENTER, Align.CENTER, Align.MAX))
        # Ø3.7 mm mounting holes along Y axis, as printed on drawing 111923S1
        for hz in (hole_z1, hole_z2):
            with Locations((0.0, 0.0, hz)):
                Cylinder(
                    radius=hole_d / 2.0,
                    height=body_h + 2.0,
                    rotation=(90.0, 0.0, 0.0),
                    mode=Mode.SUBTRACT,
                )

    shape = bp.part
    part_id = "anderson-sb50-housing"
    manifest = {
        "part_id": part_id,
        "name": "Anderson Power SB50 50A Connector Housing (Mounting Envelope)",
        "summary": "Anderson SB50 50A maximum housing outline with two Ø3.7 mm mounting bores.",
        "category": "connectors",
        "subcategory": "high_current_dc",
        "tags": ["anderson", "sb50", "50a", "connector", "dc-power", "4wd", "robotics", "battery"],
        "standards": ["Anderson SB50 50A / 600V"],
        "supplier": {
            "name": "Anderson Power Products (Clean-Room Envelope)",
            "mpn": "992 / 992G1 (SB50 Grey)",
            "sku": None,
            "tier": "clean_room_envelope",
            "product_url": "https://www.andersonpower.com/us/en/resources/PowerPoleResourcesPage.html",
            "datasheet_url": "https://p1.aprimocdn.net/idealindustries/d7c0a682-e691-4b60-8e76-b3f000737d74/ap-web_product-assets_default_data-sheets_ds-sb50_Original%20file.pdf",
            "unit_price_usd_est": 4.25,
        },
        "license": {
            "spdx": "CC0-1.0",
            "redistributable": True,
            "commercial_use": True,
            "ai_training_allowed": True,
            "attribution": "Clean-room functional interface envelope built from public dimensions (not OEM geometry).",
        },
        "provenance": {
            "verification_tier": "datasheet_verified",
            "geometry_source": "Anderson drawing 111923S1 sheet 1",
            "tolerance_mm": 0.1,
            "verified_at": utc_now_iso(),
            "notes": "Bounding outline and mounting bores from Anderson drawing 111923S1.",
            "simplifications": "The housing uses the maximum width along its length. Hood profile, grip ribs, contact pockets and wire entry are omitted.",
            "approximated_features": [],
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": "Front mating face centered at (0, 0, 0); housing extends -Z",
            "primary_axis": "+Z",
            "mating_axis": "+Z",
        },
        "envelope": {"mass_g_est": 22.0},
        "datums": {
            "mating_faces": [
                {
                    "id": "front_mating_face",
                    "role": "connector_mating_plane",
                    "origin_mm": [0.0, 0.0, 0.0],
                    "normal": [0.0, 0.0, 1.0],
                    "notes": "Housing front plane for layout. Contact engagement is omitted.",
                }
            ],
            "mounting_holes": [
                {
                    "id": "mount_front",
                    "center_mm": [0.0, 0.0, hole_z1],
                    "axis": [0.0, 1.0, 0.0],
                    "diameter_mm": hole_d,
                    "depth_mm": body_h,
                    "hole_type": "through",
                    "thread_spec": None,
                    "recommended_fastener": "ISO 4762 M3 x 25mm (or #6-32)",
                    "notes": "Factory through-hole; do NOT specify M4 without drilling note.",
                },
                {
                    "id": "mount_rear",
                    "center_mm": [0.0, 0.0, hole_z2],
                    "axis": [0.0, 1.0, 0.0],
                    "diameter_mm": hole_d,
                    "depth_mm": body_h,
                    "hole_type": "through",
                    "thread_spec": None,
                    "recommended_fastener": "ISO 4762 M3 x 25mm (or #6-32)",
                    "notes": "19.1 mm center-to-center behind mount_front.",
                },
            ],
            "ports_and_shafts": [],
        },
        "keepout_zones": [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.3,
            "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.15,
            "recommended_pocket_notes": "Use the maximum housing outline and add clearance suited to the manufacturing process.",
        },
        "parametric": {"generator": "anderson_sb50", "params": {}},
    }
    return shape, manifest

BUILTINS = {
    "iso4762_shcs": {
        "fn": gen_iso4762_shcs,
        "description": "ISO 4762 / DIN 912 Socket Head Cap Screw (M2–M8, standard lengths and cosmetic threads)",
        "params": {"size": sorted(ISO4762_TABLE), "length_mm": "float (per-size ISO 4762 range)"},
    },
    "iso4032_hex_nut": {
        "fn": gen_iso4032_hex_nut,
        "description": "ISO 4032 Standard Hex Nut (M3–M8, clearance envelope)",
        "params": {"size": sorted(ISO4032_TABLE)},
    },
    "iso15_bearing": {
        "fn": gen_iso15_bearing,
        "description": "ISO 15 Deep Groove Ball Bearing clearance envelope",
        "params": {"series": sorted(ISO15_BEARING_TABLE)},
    },
    "heat_set_insert": {
        "fn": gen_heat_set_insert,
        "envelope_fn": gen_heat_set_insert_envelope,
        "description": "Ruthex RX Metric Brass Heat-Set Threaded Insert (M2–M6)",
        "params": {"size": sorted(HEATSET_TABLE)},
    },
    "extrusion_tslot": {
        "fn": gen_extrusion_tslot,
        "description": "Motedis B-type slot 6 T-slot extrusion (2020, 2040, 4040)",
        "params": {"profile": ["2020", "2040", "4040"], "length_mm": "float (2020: 20–3000, others: 20–2000)"},
    },
    "anderson_sb50": {
        "fn": gen_anderson_sb50,
        "description": "Anderson Power SB50 50A Connector Housing (Mounting Envelope)",
        "params": {},
    },
}


# Ceilings far above every orderable size, so an absurd input (length_mm=1e9, teeth=999999) is
# refused before OpenCASCADE runs. The largest real values today: 6000 mm EN structural-shape
# stock lengths, long rails and 400-tooth GT2 belts (see domains.py).
MAX_PARAM_VALUE = 10_000.0
MAX_TOOTH_COUNT = 2_000
# Dimension-like keys whose value may also arrive as a numeric string ("1e9").
_DIMENSION_SUFFIXES = ("_mm", "_deg", "_inch")


def _param_ceiling(key: str) -> float:
    return MAX_TOOTH_COUNT if "teeth" in key else MAX_PARAM_VALUE


def _reject_bad_numbers(generator_name: str, params: dict[str, Any]) -> None:
    """Refuse NaN, infinite, zero, negative or absurdly large numeric parameters before any
    geometry is built.

    Every numeric generator parameter is a size, length, count or angle of a physical part, so
    none of them can be zero, negative or non-finite, and none comes near `MAX_PARAM_VALUE`
    (teeth: `MAX_TOOTH_COUNT`). Generators still check their own ranges.
    """
    for key, value in params.items():
        if isinstance(value, str) and (key.endswith(_DIMENSION_SUFFIXES) or "teeth" in key):
            try:
                value = float(value)
            except ValueError:
                continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{generator_name}: parameter {key}={value!r} must be a finite number greater than 0")
        ceiling = _param_ceiling(key)
        if value > ceiling:
            raise ValueError(f"{generator_name}: parameter {key}={value!r} is larger than any real part (max {ceiling:g})")


GENERATOR_FIDELITY = {
    "iso4762_shcs": "detailed",
    "iso7380_bhcs": "detailed",
    "iso10642_fhcs": "envelope",
    "iso4032_hex_nut": "envelope",
    "din985_nyloc": "envelope",
    "iso7089_washer": "detailed",
    "heat_set_insert": "detailed",
    "iso15_bearing": "envelope",
    "linear_bearing": "detailed",
    "oring": "detailed",
    "extrusion_tslot": "detailed",
    "mgn_rail": "envelope",
    "flanged_bearing": "detailed",
    "gt2_belt": "envelope",
    "lead_screw": "detailed",
    "linear_rod": "detailed",
    "anderson_sb50": "envelope",
    "wago_221": "envelope",
    "iso_set_screw": "detailed",
}

GENERATOR_REGISTRY = {**BUILTINS, **EXTENDED_GENERATORS}
for name, entry in merged("GENERATORS", dict).items():
    if name in GENERATOR_REGISTRY:
        raise RuntimeError(f"Duplicate generator: {name}")
    GENERATOR_REGISTRY[name] = entry
    GENERATOR_FIDELITY[name] = entry["fidelity"]
