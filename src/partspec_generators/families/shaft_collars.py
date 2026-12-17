# SPDX-License-Identifier: CC0-1.0
"""DIN 705 Form A steel adjusting rings, supplied here as bare collar bodies."""

from __future__ import annotations

from typing import Any

from build123d import Axis, Plane, Polygon, Shape, Solid, revolve

from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

_GENERATOR = "din705_shaft_collar"
_FASTEN = "https://www.fasten.it/en/norms/norm/din_705"
_FULLER = "https://fullerfasteners.com/tech/din-705-specifications-adjusting-rings/"

# d1 (H8): d2, b, d3, set screw length (mm)
_SIZES = {
    3: (7, 5, "M2", 3),
    4: (8, 5, "M2.5", 3),
    5: (10, 6, "M3", 4),
    6: (12, 8, "M4", 5),
    8: (16, 8, "M4", 6),
    10: (20, 10, "M5", 8),
    12: (22, 12, "M6", 8),
    14: (25, 12, "M6", 8),
    15: (25, 12, "M6", 8),
    16: (28, 12, "M6", 8),
    18: (32, 14, "M6", 8),
    20: (32, 14, "M6", 8),
    22: (36, 14, "M6", 10),
    24: (40, 16, "M8", 12),
    25: (40, 16, "M8", 10),
    28: (45, 16, "M8", 12),
    30: (45, 16, "M8", 10),
    32: (50, 16, "M8", 12),
    35: (56, 16, "M8", 12),
    36: (56, 16, "M8", 12),
    40: (63, 18, "M10", 16),
    45: (70, 18, "M10", 16),
    50: (80, 18, "M10", 16),
}
_TAP_DRILL = {
    "M2": 1.6, "M2.5": 2.05, "M3": 2.5, "M4": 3.3,
    "M5": 4.2, "M6": 5.0, "M8": 6.8, "M10": 8.5,
}


def gen_din705_shaft_collar(bore_mm: float = 8.0) -> tuple[Shape, dict[str, Any]]:
    if not isinstance(bore_mm, (int, float)) or bore_mm not in _SIZES:
        raise ValueError(f"Unsupported DIN 705 bore_mm: {bore_mm!r}")
    d = float(bore_mm)
    od, b, thread, length = _SIZES[d]
    r, outer, c = d / 2, od / 2, 0.1 * b
    mid = (r + outer) / 2
    drill = _TAP_DRILL[thread]
    profile = Plane.XZ * Polygon(
        (r, 0), (outer, 0), (outer, b - c), (outer - c, b), (r, b), align=None,
    )
    # Start in the shaft void to break through the curved bore on one side only.
    radial = Plane(origin=(0, 0, b / 2), z_dir=(1, 0, 0))
    shape = revolve(profile, axis=Axis.Z) - Solid.make_cylinder(drill / 2, outer + 1, radial)

    return shape, {
        "part_id": f"din705-collar-d{d:g}",
        "name": f"DIN 705 Form A Shaft Collar Ø{d:g} mm",
        "summary": f"Steel adjusting ring with a nominal Ø{d:g} H8 bore and one radial {thread} tapping.",
        "category": "motion", "subcategory": "shaft_collar",
        "standards": ["DIN 705 Form A"],
        "tags": [
            "shaft-collar", "shaft collar", "collar", "adjusting-ring", "din705",
            "din-705", "set-screw", f"d{d:g}", thread.lower(), "motion",
        ],
        "supplier": {
            "name": "DIN Standard (Multi-Supplier)", "tier": "open_standard",
            "mpn": f"DIN 705 A {d:g}", "sku": None, "product_url": None,
            "datasheet_url": _FASTEN, "unit_price_usd_est": None,
        },
        "license": {
            "spdx": "CC0-1.0", "redistributable": True, "commercial_use": True,
            "ai_training_allowed": True,
            "attribution": "Generated from public engineering standards by PartSpec.",
        },
        "provenance": {
            "verification_tier": "standard_parametric", "geometry_fidelity": "detailed",
            "geometry_source": "PartSpec din705_shaft_collar parametric generator (build123d)",
            "verified_at": utc_now_iso(), "tolerance_mm": 0.02,
            "notes": "Nominal H8 bore. Steel body mass excludes the set screw.",
            "approximated_features": [
                "Helical thread represented by the metric tap drill",
                "Minor bore chamfer omitted",
                "Installed grub screw omitted",
                "Outer chamfer modeled at nominal 0.1 b × 45°",
            ],
        },
        "frame": {
            "units": "mm", "handedness": "right",
            "origin_definition": "Bore center on square seat at Z=0, set screw on +X",
            "primary_axis": "+Z", "mating_axis": "-Z", "mating_face": "seat_face",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * 0.00785, 2),
            "critical_protrusions": [],
        },
        "datums": {
            "mating_faces": [
                {"id": "seat_face", "role": "axial_seat",
                 "origin_mm": [0.8 * mid, 0.6 * mid, 0], "normal": [0, 0, -1]},
                {"id": "top_face", "role": "axial_end_face",
                 "origin_mm": [-0.8 * mid, -0.6 * mid, b], "normal": [0, 0, 1]},
            ],
            "mounting_holes": [
                {"id": "shaft_bore", "center_mm": [0, 0, b / 2], "axis": [0, 0, 1],
                 "diameter_mm": d, "depth_mm": b, "hole_type": "through", "notes": "H8"},
                {"id": "set_screw_hole", "center_mm": [mid, 0, b / 2], "axis": [1, 0, 0],
                 "diameter_mm": drill, "depth_mm": outer - r, "hole_type": "threaded",
                 "thread_spec": thread, "recommended_fastener": f"{thread} × {length} mm set screw"},
            ],
            "ports_and_shafts": [],
        },
        "keepout_zones": [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.25, "fdm_press_offset_mm": 0.1, "cnc_slip_offset_mm": 0.08,
            "recommended_pocket_notes": "Allow radial access for the set screw.",
        },
        "parametric": {"generator": _GENERATOR, "params": {"bore_mm": d}},
    }


GENERATOR_META = {
    "fn": gen_din705_shaft_collar,
    "fidelity": "detailed",
    "description": "DIN 705 Form A metric set-screw shaft collar (adjusting ring)",
    "params": {"bore_mm": [float(d) for d in _SIZES]},
}
GENERATORS = {_GENERATOR: GENERATOR_META}

# Separate transcription of Fuller's d2 and b columns for the measurement gate.
_SPEC_OD_WIDTH = {
    3: (7, 5), 4: (8, 5), 5: (10, 6), 6: (12, 8), 8: (16, 8),
    10: (20, 10), 12: (22, 12), 14: (25, 12), 15: (25, 12), 16: (28, 12),
    18: (32, 14), 20: (32, 14), 22: (36, 14), 24: (40, 16), 25: (40, 16),
    28: (45, 16), 30: (45, 16), 32: (50, 16), 35: (56, 16), 36: (56, 16),
    40: (63, 18), 45: (70, 18), 50: (80, 18),
}


def _collar_spec(params: dict) -> PartSpec:
    d = params["bore_mm"]
    od, b = _SPEC_OD_WIDTH[d]
    return PartSpec((
        Dimension("outside diameter X", od, 0.02, _FULLER, 1, ("bounds", "X")),
        Dimension("outside diameter Y", od, 0.02, _FULLER, 1, ("bounds", "Y")),
        Dimension("width", b, 0.02, _FULLER, 1, ("bounds", "Z")),
        Dimension("seat bore", d, 0.02, _FASTEN, 1, ("inner_diameter", 0.2)),
        Dimension("top bore", d, 0.02, _FASTEN, 1, ("inner_diameter", 0.8)),
    ), (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", 0.2), 1),
        Invariant(("inner_loops", 0.5), 0),
        Invariant(("section_bounds", (b - 0.01) / b, "X"), od - 2 * (b / 10 - 0.01), 0.02),
    ))


SPEC_TABLES = {_GENERATOR: _collar_spec}
