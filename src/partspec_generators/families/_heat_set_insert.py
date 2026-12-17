# SPDX-License-Identifier: CC0-1.0
"""Ruthex RX standard brass inserts. Axial dimensions are in mm, bottom up."""

from dataclasses import dataclass
from math import pi, sqrt
from typing import Any

from build123d import Axis, Face, Shape, Solid, Wire

from ..metadata import utc_now_iso


@dataclass(frozen=True)
class Insert:
    mpn: str
    od: float
    length: float
    pilot_d: float
    hole_d: float
    min_depth: float
    min_wall: float
    min_boss_od: float
    bot_ch: float
    pilot_h: float
    u1_d: float
    u1_h: float
    flare_h: float
    low_d: float
    low_h: float
    waist_d: float
    waist_h: float
    up_h: float
    top_ch: float
    url: str


RX = {
    "M2": Insert("RX-M2x4.0", 3.6, 4.0, 3.20, 3.2, 5.0, 1.3, 5.8,
                 0.10, 0.50, 2.90, 0.60, 0.30, 3.50, 0.90, 3.03, 0.60, 1.00, 0.25,
                 "https://www.ruthex.de/products/ruthex-gewindeeinsatz-m2-70-stuck-rx-m2x4-messing-gewindebuchsen"),
    "M2.5": Insert("RX-M2.5x5.7", 4.6, 5.7, 3.91, 4.0, 6.7, 1.6, 7.2,
                   0.10, 0.90, 3.55, 0.60, 0.425, 4.40, 1.475, 4.00, 0.50, 1.70, 0.30,
                   "https://www.ruthex.de/products/ruthex-gewindeeinsatz-m2-5-70-stuck-rx-m2-5x5-7-messing-gewindebuchsen"),
    "M3": Insert("RX-M3x5.7", 4.6, 5.7, 3.91, 4.0, 6.7, 1.6, 7.2,
                 0.10, 0.90, 3.55, 0.60, 0.425, 4.40, 1.475, 4.00, 0.50, 1.70, 0.25,
                 "https://www.ruthex.de/products/ruthex-gewindeeinsatz-m3-100-stuck-rx-m3x5-7-messing-gewindebuchsen"),
    "M4": Insert("RX-M4x8.1", 6.3, 8.1, 5.54, 5.6, 9.1, 2.1, 9.8,
                 0.10, 0.90, 5.00, 0.90, 0.50, 6.00, 2.35, 5.20, 1.00, 2.35, 0.33,
                 "https://www.ruthex.de/products/ruthex-gewindeeinsatz-m4-50-stuck-rx-m4x8-1-messing-gewindebuchsen"),
    "M5": Insert("RX-M5x9.5", 7.1, 9.5, 6.40, 6.4, 10.5, 2.6, 11.6,
                 0.10, 1.10, 5.90, 0.80, 0.475, 6.83, 3.025, 6.30, 1.00, 3.00, 0.33,
                 "https://www.ruthex.de/products/ruthex-gewindeeinsatz-m5-50-stuck-rx-m5x9-5-messing-gewindebuchsen"),
    "M6": Insert("RX-M6x12.7", 8.7, 12.7, 7.95, 8.0, 13.7, 3.3, 14.6,
                 0.20, 1.70, 7.35, 1.60, 0.53, 8.38, 3.47, 7.70, 1.35, 3.85, 0.53,
                 "https://www.ruthex.de/products/ruthex-gewindeeinsatz-m6-25-stuck-rx-m6x12-7-messing-gewindebuchsen-fur-3d-druck"),
}


def _dimensions(size: str) -> Insert:
    try:
        return RX[size.upper()]
    except KeyError:
        raise ValueError(f"Unsupported heat-set insert {size!r}; choose from {sorted(RX)}") from None


def gen_heat_set_insert_envelope(size: str = "M3") -> Solid:
    """Revolve the annular section including both bore lead-ins."""
    d = _dimensions(size)
    bore = float(size[1:]) / 2
    bottom = -d.length
    skirt = bottom + d.bot_ch
    groove = skirt + d.pilot_h
    flare = groove + d.u1_h
    lower = flare + d.flare_h
    waist = lower + d.low_h
    upper = waist + d.waist_h
    profile = [
        (d.pilot_d / 2 - d.bot_ch, bottom), (d.pilot_d / 2, skirt),
        (d.pilot_d / 2, groove), (d.u1_d / 2, groove),
        (d.u1_d / 2, flare), (d.low_d / 2, lower),
        (d.low_d / 2, waist), (d.waist_d / 2, waist),
        (d.waist_d / 2, upper), (d.od / 2, upper), (d.od / 2, 0),
        (bore + d.top_ch, 0), (bore, -d.top_ch),
        (bore, bottom + 0.15), (bore + 0.15, bottom),
    ]
    section = Face(Wire.make_polygon([(r, 0, z) for r, z in profile]))
    return Solid.revolve(section, 360, Axis.Z)


def _flutes(diameter: float, top: float, height: float, hand: int, depth: float):
    # Center the straight cut on the tangent at mid-height. Extending the
    # lower cutters into the cone lets the flutes run out on the flare.
    count = 14
    radius = diameter / 2
    slope = hand / sqrt(3)
    travel = height + depth * 2
    y = -travel * slope / 2
    z = top - height / 2 - travel / 2
    width = 0.68 * pi * diameter / count
    triangle = Face(Wire.make_polygon([
        (radius - depth, y, z),
        (radius + depth, y - width, z),
        (radius + depth, y + width, z),
    ]))
    cutter = Solid.extrude(triangle, (0, travel * slope, travel))
    return [cutter.rotate(Axis.Z, i * 360 / count) for i in range(count)]


def gen_heat_set_insert(size: str = "M3") -> tuple[Shape, dict[str, Any]]:
    from ..generators import _standard_license

    size_u = size.upper()
    d = _dimensions(size_u)
    od, length = d.od, d.length
    d_nom = float(size_u[1:])
    upper = _flutes(od, 0, d.up_h, 1, 0.48 * (od - d.waist_d))
    lower = _flutes(d.low_d, -d.up_h - d.waist_h, d.low_h, -1, 0.48 * (d.low_d - d.waist_d))
    shape = gen_heat_set_insert_envelope(size_u).cut(*upper, *lower)
    installation = (
        f"Pilot hole Ø{d.hole_d:g} mm, minimum depth {d.min_depth:g} mm, "
        f"minimum wall {d.min_wall:g} mm, minimum boss OD {d.min_boss_od:g} mm."
    )
    part_id = f"heatset-{size_u.lower()}-standard"
    manifest = {
        "part_id": part_id,
        "name": f"{size_u} Brass Heat-Set Threaded Insert ({od:g}mm OD x {length:g}mm)",
        "summary": f"Standard {size_u} ultrasonic/heat-set brass insert (Ruthex RX) for 3D-printed thermoplastics.",
        "category": "inserts",
        "subcategory": "heat_set_insert",
        "tags": ["insert", "heat-set", "threaded-insert", "3d-printing", "ruthex", size_u.lower()],
        "standards": ["Ruthex RX Standard"],
        "supplier": {
            "name": "Ruthex",
            "mpn": d.mpn,
            "sku": None,
            "tier": "open_standard",
            "product_url": d.url,
            "datasheet_url": "https://www.ruthex.de/pages/cad-daten",
            "unit_price_usd_est": 0.15,
        },
        "license": _standard_license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": "PartSpec heat-set insert generator (build123d)",
            "geometry_fidelity": "detailed",
            "approximated_features": [
                "Nominal cylindrical thread bore omitting internal helix",
                "Straight-tilted V-flute approximation of helical knurling",
            ],
            "tolerance_mm": 0.05,
            "verified_at": utc_now_iso(),
            "notes": installation,
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": "Flush top face at (0, 0, 0), insert body extends along -Z into plastic boss",
            "primary_axis": "+Z",
            "mating_axis": "+Z",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * 0.0085, 2),
            "critical_protrusions": [
                {
                    "name": "recommended_pilot_hole_dia",
                    "dimension_mm": d.hole_d, "nominal_mm": d.hole_d,
                    "notes": "Recommended installation hole diameter.",
                },
                {
                    "name": "min_plastic_boss_od",
                    "dimension_mm": d.min_boss_od, "nominal_mm": d.min_boss_od,
                    "notes": "Minimum outside diameter of the plastic boss.",
                },
            ],
        },
        "datums": {
            "mating_faces": [
                {"id": "flush_face", "role": "mating_face", "origin_mm": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, 1.0], "notes": "Installed flush with plastic surface."},
            ],
            "mounting_holes": [
                {
                    "id": "internal_thread",
                    "center_mm": [0.0, 0.0, -length / 2.0],
                    "axis": [0.0, 0.0, 1.0],
                    "diameter_mm": d_nom,
                    "depth_mm": length,
                    "hole_type": "threaded",
                    "thread_spec": size_u,
                    "edge_chamfer_mm": d.top_ch,
                    "recommended_fastener": f"ISO 4762 {size_u}",
                    "notes": installation,
                }
            ],
            "ports_and_shafts": [],
        },
        "keepout_zones": [
            {
                "id": "soldering_iron_approach",
                "purpose": "tool_access",
                "shape": "cylinder",
                "origin_mm": [0.0, 0.0, 0.0],
                "direction": [0.0, 0.0, 1.0],
                "dimensions_mm": {"diameter": 12.0, "length": 45.0},
                "notes": "Straight-in clearance for soldering iron heat-set tip during installation.",
            }
        ],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.0,
            "fdm_press_offset_mm": 0.0,
            "cnc_slip_offset_mm": 0.0,
            "recommended_pocket_notes": installation,
        },
        "parametric": {"generator": "heat_set_insert", "params": {"size": size_u}},
    }
    return shape, manifest
