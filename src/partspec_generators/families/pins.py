# SPDX-License-Identifier: CC0-1.0
"""Metric parallel pins with two nominal 15 degree lead-in chamfers."""

from __future__ import annotations

import math
from typing import Any

from build123d import Axis, Plane, Polygon, Shape, revolve

from ..domains import GENERATOR_DOMAINS
from ..metadata import utc_now_iso
from ..dimensions import Dimension, Invariant, PartSpec

_GENERATOR = "dowel_pin_metric"
_CHAMFER_MM = {
    1: 0.2, 1.5: 0.3, 2: 0.35, 2.5: 0.4, 3: 0.5, 4: 0.63, 5: 0.8,
    6: 1.2, 8: 1.6, 10: 2.0, 12: 2.5, 16: 3.0, 20: 3.5,
}
_LENGTHS = {
    (case["standard"][0], case["diameter_mm"][0]): case["length_mm"]
    for case in GENERATOR_DOMAINS[_GENERATOR]["cases"]
}


def _standard(value: str) -> str:
    key = str(value).strip().upper()
    if key in ("ISO8734", "ISO 8734"):
        return "ISO 8734"
    if key in ("ISO2338", "ISO 2338"):
        return "ISO 2338"
    raise ValueError(f"Unsupported dowel pin standard: {value!r}")


def _nominal(value: float, choices, label: str) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        for nominal in choices:
            if abs(value - nominal) <= 1e-9:
                return float(nominal)
    raise ValueError(f"Unsupported dowel pin {label}: {value!r}")


def gen_dowel_pin_metric(
    standard: str = "ISO 8734", diameter_mm: float = 6.0, length_mm: float = 20.0,
) -> tuple[Shape, dict[str, Any]]:
    standard = _standard(standard)
    d = _nominal(diameter_mm, _CHAMFER_MM, "diameter_mm")
    length = _nominal(length_mm, _LENGTHS[standard, d], "length_mm")
    c = _CHAMFER_MM[d]
    r = d / 2
    r_end = r - c * math.tan(math.radians(15))
    if r_end <= 0 or length <= 2 * c:
        raise ValueError("Chamfers leave no flat end or cylindrical land")
    profile = Plane.XZ * Polygon(
        (0, 0), (r_end, 0), (r, c), (r, length - c), (r_end, length), (0, length),
        align=None,
    )
    shape = revolve(profile, axis=Axis.Z)

    hardened = standard == "ISO 8734"
    std_slug = standard.lower().replace(" ", "")
    size = f"{d:g}x{length:g}"
    fit = "m6" if hardened else "h8"
    name = (f"ISO 8734 Hardened Dowel Pin Ø{d:g}×{length:g} mm (m6)" if hardened
            else f"ISO 2338 Parallel Dowel Pin Ø{d:g}×{length:g} mm")
    return shape, {
        "part_id": f"dowel-pin-{std_slug}-d{size.replace('.', '_')}",
        "name": name,
        "summary": f"{standard} locating pin with a {fit} cylindrical land and two chamfered ends.",
        "category": "fasteners",
        "subcategory": "dowel_pin",
        "standards": [standard],
        "tags": [
            "fastener", "pin", "dowel-pin", "parallel-pin", "locating-pin",
            std_slug, f"d{d:g}", f"{d:g}mm", size,
            *(["hardened"] if hardened else ["unhardened", "stainless"]), fit,
        ],
        "supplier": {
            "name": "ISO Standard (Multi-Supplier)", "tier": "open_standard",
            "mpn": f"{standard} {size}", "sku": None, "product_url": None,
            "datasheet_url": None, "unit_price_usd_est": None,
        },
        "license": {
            "spdx": "CC0-1.0", "redistributable": True, "commercial_use": True,
            "ai_training_allowed": True,
            "attribution": "Generated from public engineering standards by PartSpec.",
        },
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec dowel_pin_metric parametric generator (build123d)",
            "verified_at": utc_now_iso(),
            "tolerance_mm": 0.02,
            "notes": "Nominal dimensions only. Fit tolerances are not applied to the solid.",
            "approximated_features": [
                "Nominal 15 deg chamfer angle per ISO ~15 deg drawing note",
                "Flat circular end faces (optional center recess omitted)",
            ],
        },
        "frame": {
            "units": "mm", "handedness": "right",
            "origin_definition": "Bottom end face centered at (0, 0, 0); pin axis along +Z",
            "primary_axis": "+Z", "mating_axis": "-Z", "mating_face": "end_min",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * 0.00785, 2),
            "critical_protrusions": [],
        },
        "datums": {
            "mating_faces": [
                {"id": "end_min", "role": "axial_end_face",
                 "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, -1.0]},
                {"id": "end_max", "role": "axial_end_face",
                 "origin_mm": [0.0, 0.0, round(length, 3)], "normal": [0.0, 0.0, 1.0]},
            ],
            "mounting_holes": [],
            "ports_and_shafts": [{
                "id": "pin_body", "kind": "shaft", "center_mm": [0.0, 0.0, round(length / 2, 3)],
                "axis": [0.0, 0.0, 1.0], "diameter_mm": d,
                "length_mm": round(length - 2 * c, 3), "spec": f"{standard} Ø{d:g} {fit}",
            }],
        },
        "keepout_zones": [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.25, "fdm_press_offset_mm": 0.1, "cnc_slip_offset_mm": 0.08,
            "recommended_pocket_notes": "Select the mating bore tolerance for the required pin fit.",
        },
        "parametric": {
            "generator": _GENERATOR,
            "params": {"standard": standard, "diameter_mm": d, "length_mm": length},
        },
    }


GENERATORS = {
    _GENERATOR: {
        "fn": gen_dowel_pin_metric,
        "fidelity": "detailed",
        "description": "ISO 8734 hardened / ISO 2338 unhardened metric dowel pin (parallel pin)",
        "params": {
            "standard": ["ISO 8734", "ISO 2338"],
            "diameter_mm": "float (1-20 mm)",
            "length_mm": "float (per-size standard commercial length)",
        },
    },
}

_SPEC_C = {
    1.0: 0.20, 1.5: 0.30, 2.0: 0.35, 2.5: 0.40, 3.0: 0.50, 4.0: 0.63,
    5.0: 0.80, 6.0: 1.20, 8.0: 1.60, 10.0: 2.00, 12.0: 2.50, 16.0: 3.00, 20.0: 3.50,
}
_SPEC_URL = {
    "ISO 8734": "https://www.fasten.it/en/norms/norm/din_en_iso_8734",
    "ISO 2338": "https://www.fasten.it/en/norms/norm/din_en_iso_2338",
}


def _dowel_pin_spec(params: dict) -> PartSpec:
    url = _SPEC_URL[_standard(params["standard"])]
    d, length = params["diameter_mm"], params["length_mm"]
    c = _SPEC_C[d]
    fraction = 0.5 * c / length
    halfway_diameter = d - c * math.tan(math.radians(15))
    area = math.pi * (d / 2) ** 2
    return PartSpec((
        Dimension("diameter X", d, 0.02, url, 1, ("bounds", "X")),
        Dimension("diameter Y", d, 0.02, url, 1, ("bounds", "Y")),
        Dimension("length", length, 0.02, url, 1, ("bounds", "Z")),
        Dimension("land diameter", d, 0.02, url, 1, ("section_bounds", 0.5, "X")),
    ), (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("section_bounds", fraction, "X"), halfway_diameter, 0.02),
        Invariant(("section_bounds", 1 - fraction, "X"), halfway_diameter, 0.02),
        Invariant(("section_area", 0.5), area, 0.004 * area),
    ))


SPEC_TABLES = {_GENERATOR: _dowel_pin_spec}
