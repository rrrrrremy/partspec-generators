"""Metric nuts and washers: hex, nyloc, flange, square, cap, flat and lock washers.

One generator per part class, each driven by the standard's own size table. The
generators cover the preferred metric sizes from M1.6 to M24 (M14 included as a
commonly stocked size), except where a standard defines a narrower range. The
spec tables below are a separate transcription of the published tables so that a
change to a modelling constant cannot move the value the gate compares against.

Dimension records cite the source for each table.
"""

from __future__ import annotations

import math
from typing import Any

from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    CenterArc,
    Cylinder,
    Helix,
    Location,
    Mode,
    Plane,
    Polyline,
    RegularPolygon,
    Shape,
    Solid,
    chamfer,
    extrude,
    make_face,
    revolve,
    sweep,
)

from ..dimensions import Dimension, Invariant, PartSpec

# ---------------------------------------------------------------------------
# Shared data
# ---------------------------------------------------------------------------

# ISO metric coarse pitch, mm (ISO 261).
_PITCH: dict[str, float] = {
    "M1.6": 0.35, "M2": 0.4, "M2.5": 0.45, "M3": 0.5, "M4": 0.7, "M5": 0.8,
    "M6": 1.0, "M8": 1.25, "M10": 1.5, "M12": 1.75, "M14": 2.0, "M16": 2.0,
    "M20": 2.5, "M24": 3.0,
}

_SIZES = ("M1.6", "M2", "M2.5", "M3", "M4", "M5", "M6", "M8", "M10", "M12",
          "M14", "M16", "M20", "M24")

_LADDER = {size: i for i, size in enumerate(_SIZES)}


def _size(size: str) -> str:
    value = str(size).upper()
    if value not in _PITCH:
        raise ValueError(f"Unsupported metric size {size!r}; choose from {list(_SIZES)}")
    return value


def _hex_circumradius(across_flats: float) -> float:
    """Radius of the circle through the hexagon corners for a given width across flats."""
    return across_flats / math.sqrt(3.0)


def _license() -> dict[str, Any]:
    return {
        "spdx": "CC0-1.0",
        "redistributable": True,
        "commercial_use": True,
        "ai_training_allowed": True,
        "attribution": "Generated from public engineering standards by PartSpec.",
    }


def _supplier(mpn: str) -> dict[str, Any]:
    return {
        "name": "ISO/DIN Standard (Multi-Supplier)",
        "mpn": mpn,
        "sku": None,
        "tier": "open_standard",
        "product_url": None,
        "datasheet_url": None,
        "unit_price_usd_est": 0.05,
    }


def _datum_faces(height: float, *, top: bool = True) -> list[dict[str, Any]]:
    faces = [{
        "id": "bottom_seat",
        "role": "clamping_seat",
        "origin_mm": [0.0, 0.0, 0.0],
        "normal": [0.0, 0.0, -1.0],
        "notes": "Bearing face; seats flush against the clamped part.",
    }]
    if top:
        faces.append({
            "id": "top_face",
            "role": "fastener_seat",
            "origin_mm": [0.0, 0.0, height],
            "normal": [0.0, 0.0, 1.0],
            "notes": "Opposite bearing face.",
        })
    return faces


def _manifest(
    *,
    part_id: str,
    name: str,
    summary: str,
    subcategory: str,
    tags: list[str],
    standards: list[str],
    mpn: str,
    shape: Shape,
    height: float,
    hole: dict[str, Any] | None,
    notes: str,
    generator: str,
    params: dict[str, Any],
    protrusions: list[dict[str, Any]] | None = None,
    keepouts: list[dict[str, Any]] | None = None,
    mating_faces: list[dict[str, Any]] | None = None,
    density: float = 0.00785,
    origin: str | None = None,
) -> dict[str, Any]:
    origin = origin or "Bottom bearing face centered at (0, 0, 0), height along +Z"
    return {
        "part_id": part_id,
        "name": name,
        "summary": summary,
        "category": "fasteners",
        "subcategory": subcategory,
        "tags": ["fastener", *tags],
        "standards": standards,
        "supplier": _supplier(mpn),
        "license": _license(),
        "provenance": {
            "verification_tier": "standard_parametric",
            "geometry_source": f"PartSpec {generator} parametric generator (build123d)",
            "tolerance_mm": 0.05,
            "verified_at": "2026-12-10T00:00:00+00:00",
            "notes": notes,
        },
        "frame": {
            "units": "mm",
            "handedness": "right",
            "origin_definition": origin,
            "primary_axis": "+Z",
            "mating_axis": "-Z",
            "mating_face": "bottom_seat",
        },
        "envelope": {
            "mass_g_est": round(float(shape.volume) * density, 2),
            "critical_protrusions": protrusions or [],
        },
        "datums": {
            "mating_faces": _datum_faces(height) if mating_faces is None else mating_faces,
            "mounting_holes": [hole] if hole else [],
            "ports_and_shafts": [],
        },
        "keepout_zones": keepouts or [],
        "manufacturing_clearances": {
            "fdm_slip_offset_mm": 0.25,
            "fdm_press_offset_mm": 0.1,
            "cnc_slip_offset_mm": 0.08,
            "recommended_pocket_notes": "Size pockets from the nut across-flats or the washer outside diameter plus printer offset.",
        },
        "parametric": {"generator": generator, "params": params},
    }


def _nut_hole(size: str, diameter: float, depth: float, center_z: float,
              *, threaded: bool = True, notes: str = "") -> dict[str, Any]:
    return {
        "id": "center_thread" if threaded else "center_bore",
        "center_mm": [0.0, 0.0, round(center_z, 3)],
        "axis": [0.0, 0.0, 1.0],
        "diameter_mm": round(diameter, 3),
        "depth_mm": round(depth, 3),
        "hole_type": "threaded" if threaded else "through",
        "thread_spec": size if threaded else None,
        "recommended_fastener": f"{size} machine screw",
        "notes": notes or "Nominal internal metric thread bore; the helix is not cut.",
    }


def _socket_keepout(across_flats: float, height: float) -> list[dict[str, Any]]:
    return [{
        "id": "socket_wrench_clearance",
        "purpose": "wrench_swing",
        "shape": "cylinder",
        "origin_mm": [0.0, 0.0, 0.0],
        "direction": [0.0, 0.0, 1.0],
        "dimensions_mm": {"diameter": round(across_flats * 1.5, 2), "length": round(height + 15.0, 2)},
        "notes": f"Socket clearance for a {across_flats:g} mm across-flats nut.",
    }]


# ---------------------------------------------------------------------------
# Generator tables (modelling inputs)
# ---------------------------------------------------------------------------

# Hex nuts: size -> (thread d, across flats s, height m)
_HEX: dict[str, dict[str, tuple[float, float, float]]] = {
    "ISO 4032": {
        "M1.6": (1.6, 3.2, 1.3), "M2": (2.0, 4.0, 1.6), "M2.5": (2.5, 5.0, 2.0),
        "M3": (3.0, 5.5, 2.4), "M4": (4.0, 7.0, 3.2), "M5": (5.0, 8.0, 4.7),
        "M6": (6.0, 10.0, 5.2), "M8": (8.0, 13.0, 6.8), "M10": (10.0, 16.0, 8.4),
        "M12": (12.0, 18.0, 10.8), "M14": (14.0, 21.0, 12.8), "M16": (16.0, 24.0, 14.8),
        "M20": (20.0, 30.0, 18.0), "M24": (24.0, 36.0, 21.5),
    },
    "ISO 4033": {
        "M5": (5.0, 8.0, 5.1), "M6": (6.0, 10.0, 5.7), "M8": (8.0, 13.0, 7.5),
        "M10": (10.0, 16.0, 9.3), "M12": (12.0, 18.0, 12.0), "M14": (14.0, 21.0, 14.1),
        "M16": (16.0, 24.0, 16.4), "M20": (20.0, 30.0, 20.3), "M24": (24.0, 36.0, 23.9),
    },
    "ISO 4035": {
        "M1.6": (1.6, 3.2, 1.0), "M2": (2.0, 4.0, 1.2), "M2.5": (2.5, 5.0, 1.6),
        "M3": (3.0, 5.5, 1.8), "M4": (4.0, 7.0, 2.2), "M5": (5.0, 8.0, 2.7),
        "M6": (6.0, 10.0, 3.2), "M8": (8.0, 13.0, 4.0), "M10": (10.0, 16.0, 5.0),
        "M12": (12.0, 18.0, 6.0), "M14": (14.0, 21.0, 7.0), "M16": (16.0, 24.0, 8.0),
        "M20": (20.0, 30.0, 10.0), "M24": (24.0, 36.0, 12.0),
    },
}

# Nyloc nuts: size -> (thread d, across flats s, total height h)
_NYLOC: dict[str, dict[str, tuple[float, float, float]]] = {
    "ISO 10511": {
        "M3": (3.0, 5.5, 3.9), "M4": (4.0, 7.0, 5.0), "M5": (5.0, 8.0, 5.0),
        "M6": (6.0, 10.0, 6.0), "M8": (8.0, 13.0, 6.76), "M10": (10.0, 16.0, 8.56),
        "M12": (12.0, 18.0, 10.23), "M14": (14.0, 21.0, 11.32), "M16": (16.0, 24.0, 12.42),
        "M20": (20.0, 30.0, 14.9), "M24": (24.0, 36.0, 17.8),
    },
    "DIN 985": {
        "M3": (3.0, 5.5, 4.0), "M4": (4.0, 7.0, 5.0), "M5": (5.0, 8.0, 5.0),
        "M6": (6.0, 10.0, 6.0), "M8": (8.0, 13.0, 8.0), "M10": (10.0, 17.0, 10.0),
        "M12": (12.0, 19.0, 12.0), "M14": (14.0, 22.0, 14.0), "M16": (16.0, 24.0, 16.0),
        "M20": (20.0, 30.0, 20.0), "M24": (24.0, 36.0, 24.0),
    },
}

# Minimum wrenching height in mm.
_NYLOC_MW = {
    "ISO 10511": {
        "M3": 1.24, "M4": 1.56, "M5": 1.96, "M6": 2.32, "M8": 2.96, "M10": 3.76,
        "M12": 4.56, "M14": 5.14, "M16": 5.94, "M20": 7.28, "M24": 8.72,
    },
    "DIN 985": {
        "M3": 1.65, "M4": 2.20, "M5": 2.75, "M6": 3.30, "M8": 4.40, "M10": 5.50,
        "M12": 6.60, "M14": 7.70, "M16": 8.80, "M20": 11.00, "M24": 13.20,
    },
}

# Flange nuts DIN 6923: size -> (thread d, across flats s, height m, flange dc, edge thickness c, bearing diameter dw)
_FLANGE: dict[str, tuple[float, float, float, float, float, float]] = {
    "M5": (5.0, 8.0, 5.0, 11.8, 1.0, 9.8), "M6": (6.0, 10.0, 6.0, 14.2, 1.1, 12.2),
    "M8": (8.0, 13.0, 8.0, 17.9, 1.2, 15.8), "M10": (10.0, 16.0, 10.0, 21.8, 1.5, 19.6),
    "M12": (12.0, 18.0, 12.0, 26.0, 1.8, 23.8), "M14": (14.0, 21.0, 14.0, 29.9, 2.1, 27.6),
    "M16": (16.0, 24.0, 16.0, 34.5, 2.4, 31.9), "M20": (20.0, 30.0, 20.0, 42.8, 3.0, 39.9),
}

# Square nuts: size -> (thread d, width s, height m)
_SQUARE: dict[str, dict[str, tuple[float, float, float]]] = {
    "DIN 562": {
        "M1.6": (1.6, 3.2, 1.0), "M2": (2.0, 4.0, 1.2), "M2.5": (2.5, 5.0, 1.6),
        "M3": (3.0, 5.5, 1.8), "M4": (4.0, 7.0, 2.2), "M5": (5.0, 8.0, 2.7),
        "M6": (6.0, 10.0, 3.2), "M8": (8.0, 13.0, 4.0), "M10": (10.0, 16.0, 5.0),
    },
    "DIN 557": {
        "M5": (5.0, 8.0, 4.0), "M6": (6.0, 10.0, 5.0), "M8": (8.0, 13.0, 6.5),
        "M10": (10.0, 17.0, 8.0), "M12": (12.0, 19.0, 10.0), "M16": (16.0, 24.0, 13.0),
    },
}

# Cap nuts DIN 1587: size -> (across flats s, total height h, hex height m,
# dome base diameter dk, dome radius r, midpoint of blind depth t)
_CAP: dict[str, tuple[float, float, float, float, float, float]] = {
    "M4": (7.0, 8.0, 3.2, 6.5, 3.25, 5.5),
    "M5": (8.0, 10.0, 4.0, 7.5, 3.75, 7.5),
    "M6": (10.0, 12.0, 5.0, 9.5, 4.75, 8.0),
    "M8": (13.0, 15.0, 6.5, 12.5, 6.25, 11.0),
    "M10": (16.0, 18.0, 8.0, 15.0, 7.5, 13.0),
    "M12": (18.0, 22.0, 10.0, 17.0, 8.5, 16.0),
    "M14": (21.0, 25.0, 11.0, 20.0, 10.0, 18.0),
    "M16": (24.0, 28.0, 13.0, 23.0, 11.5, 21.0),
    "M20": (30.0, 34.0, 16.0, 28.0, 14.0, 26.0),
    "M24": (36.0, 42.0, 19.0, 34.0, 17.0, 31.0),
}

# Flat washers: size -> (clearance bore d1, outside diameter d2, thickness h)
_FLAT: dict[str, dict[str, tuple[float, float, float]]] = {
    "ISO 7089": {
        "M1.6": (1.7, 4.0, 0.3), "M2": (2.2, 5.0, 0.3), "M2.5": (2.7, 6.0, 0.5),
        "M3": (3.2, 7.0, 0.5), "M4": (4.3, 9.0, 0.8), "M5": (5.3, 10.0, 1.0),
        "M6": (6.4, 12.0, 1.6), "M8": (8.4, 16.0, 1.6), "M10": (10.5, 20.0, 2.0),
        "M12": (13.0, 24.0, 2.5), "M14": (15.0, 28.0, 2.5), "M16": (17.0, 30.0, 3.0),
        "M20": (21.0, 37.0, 3.0), "M24": (25.0, 44.0, 4.0),
    },
    "ISO 7090": {
        "M5": (5.3, 10.0, 1.0), "M6": (6.4, 12.0, 1.6), "M8": (8.4, 16.0, 1.6),
        "M10": (10.5, 20.0, 2.0), "M12": (13.0, 24.0, 2.5), "M14": (15.0, 28.0, 2.5),
        "M16": (17.0, 30.0, 3.0), "M20": (21.0, 37.0, 3.0), "M24": (25.0, 44.0, 4.0),
    },
    "ISO 7092": {
        "M1.6": (1.7, 3.5, 0.3), "M2": (2.2, 4.5, 0.3), "M2.5": (2.7, 5.0, 0.5),
        "M3": (3.2, 6.0, 0.5), "M4": (4.3, 8.0, 0.5), "M5": (5.3, 9.0, 1.0),
        "M6": (6.4, 11.0, 1.6), "M8": (8.4, 15.0, 1.6), "M10": (10.5, 18.0, 1.6),
        "M12": (13.0, 20.0, 2.0), "M14": (15.0, 24.0, 2.5), "M16": (17.0, 28.0, 2.5),
        "M20": (21.0, 34.0, 3.0), "M24": (25.0, 39.0, 4.0),
    },
    "ISO 7093": {
        "M3": (3.2, 9.0, 0.8), "M4": (4.3, 12.0, 1.0), "M5": (5.3, 15.0, 1.0),
        "M6": (6.4, 18.0, 1.6), "M8": (8.4, 24.0, 2.0), "M10": (10.5, 30.0, 2.5),
        "M12": (13.0, 37.0, 3.0), "M14": (15.0, 44.0, 3.0), "M16": (17.0, 50.0, 3.0),
        "M20": (21.0, 60.0, 4.0), "M24": (25.0, 72.0, 5.0),
    },
    "ISO 7094": {
        "M5": (5.5, 18.0, 2.0), "M6": (6.6, 22.0, 2.0), "M8": (9.0, 28.0, 3.0),
        "M10": (11.0, 34.0, 3.0), "M12": (13.5, 44.0, 4.0), "M14": (15.5, 50.0, 4.0),
        "M16": (17.5, 56.0, 5.0), "M20": (22.0, 72.0, 6.0), "M24": (26.0, 85.0, 6.0),
    },
}

# Split spring washers DIN 127 B: size -> (inner d1 max, outer d2 max, section s, free height h nominal)
_LOCK127: dict[str, tuple[float, float, float, float]] = {
    "M2": (2.4, 4.4, 0.5, 1.1), "M2.5": (2.9, 5.1, 0.6, 1.3),
    "M3": (3.4, 6.2, 0.8, 1.75), "M4": (4.4, 7.6, 0.9, 1.95),
    "M5": (5.4, 9.2, 1.2, 2.6), "M6": (6.5, 11.8, 1.6, 3.5),
    "M8": (8.5, 14.8, 2.0, 4.35), "M10": (10.7, 18.1, 2.2, 4.8),
    "M12": (12.7, 21.1, 2.5, 5.45), "M14": (14.7, 24.1, 3.0, 6.55),
    "M16": (17.0, 27.4, 3.5, 7.65), "M20": (21.2, 33.6, 4.0, 8.7),
    "M24": (25.5, 40.0, 5.0, 10.9),
}

# Serrated lock washers DIN 6798: size -> (d1 min, d1 max, d2 max, d2 min, thickness, teeth)
_SERRATED: dict[str, dict[str, tuple[float, float, float, float, float, int]]] = {
    "DIN 6798 A": {
        "M1.6": (1.7, 1.84, 3.6, 3.3, 0.3, 9), "M2": (2.2, 2.34, 4.5, 4.2, 0.3, 9),
        "M2.5": (2.7, 2.84, 5.5, 5.2, 0.4, 9), "M3": (3.2, 3.38, 6.0, 5.7, 0.4, 9),
        "M4": (4.3, 4.48, 8.0, 7.64, 0.5, 11), "M5": (5.3, 5.48, 10.0, 9.64, 0.6, 11),
        "M6": (6.4, 6.62, 11.0, 10.57, 0.7, 12), "M8": (8.4, 8.62, 15.0, 14.57, 0.8, 14),
        "M10": (10.5, 10.77, 18.0, 17.57, 0.9, 16), "M12": (13.0, 13.27, 20.5, 19.98, 1.0, 16),
        "M14": (15.0, 15.27, 24.0, 23.48, 1.0, 18), "M16": (17.0, 17.27, 26.0, 25.48, 1.2, 18),
        "M20": (21.0, 21.33, 33.0, 32.38, 1.4, 20), "M24": (25.0, 25.33, 38.0, 37.38, 1.5, 20),
    },
    "DIN 6798 J": {
        "M2": (2.2, 2.34, 4.5, 4.2, 0.3, 7), "M2.5": (2.7, 2.84, 5.5, 5.2, 0.4, 7),
        "M3": (3.2, 3.38, 6.0, 5.7, 0.4, 7), "M4": (4.3, 4.48, 8.0, 7.64, 0.5, 8),
        "M5": (5.3, 5.48, 10.0, 9.64, 0.6, 8), "M6": (6.4, 6.62, 11.0, 10.57, 0.7, 9),
        "M8": (8.4, 8.62, 15.0, 14.57, 0.8, 10), "M10": (10.5, 10.77, 18.0, 17.57, 0.9, 12),
        "M12": (13.0, 13.27, 20.5, 19.98, 1.0, 12), "M14": (15.0, 15.27, 24.0, 23.48, 1.0, 14),
        "M16": (17.0, 17.27, 26.0, 25.48, 1.2, 14), "M20": (21.0, 21.33, 33.0, 32.38, 1.4, 16),
        "M24": (25.0, 25.33, 38.0, 37.38, 1.5, 16),
    },
}


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------

def _threaded_bore_profile(
    su: str, d: float, m: float, shoulder: float,
) -> tuple[list[tuple[float, float]], dict[str, Any]]:
    """Lower countersink and pitch-spaced rings, leaving the upper mouth to the caller."""
    bore = d / 2
    sink = 0.04 * d
    pitch = _PITCH[su]
    # Pitch-spaced V rings cut outward only, leaving the nominal bore at mid-height.
    half_width = 0.28 * pitch
    pairs = math.floor((m / 2 - sink - half_width) / pitch + 0.5)
    if d < 3:
        # Sub-M3 lands are too narrow for the bore detector to see the nominal thread.
        pairs = 0
    wall = [(bore + sink, 0), (bore, sink)]
    for i in range(-pairs, pairs):
        z = m / 2 + (i + 0.5) * pitch
        if z + half_width > shoulder:
            break
        wall.extend([(bore, z - half_width), (bore + 0.3 * pitch, z), (bore, z + half_width)])

    hole = _nut_hole(su, d, m, m / 2.0)
    hole["edge_chamfer_mm"] = sink
    return wall, hole


def _hex_chamfer_dimensions(s: float) -> tuple[float, float, float]:
    # Approximate the bearing diameter dw at 97% of s, above the ISO 4032
    # minimum. Extend the cones past the corners to avoid tangent edges.
    seat = 0.97 * s / 2
    outer = _hex_circumradius(s) + 0.01 * s
    rise = (outer - seat) * math.tan(math.radians(30))
    return seat, outer, rise


def _threaded_hex_body(
    su: str, d: float, s: float, m: float, *, mw: float | None = None,
) -> tuple[Shape, dict[str, Any]]:
    """Intersect the hex with a turned profile, adding an insert collar when mw is supplied."""
    seat, outer, rise = _hex_chamfer_dimensions(s)
    # Reserve the full wrenching height between the two conical cuts.
    shoulder = m if mw is None else max(0.69 * m, mw + 2 * rise)
    wall, hole = _threaded_bore_profile(su, d, m, shoulder)
    bore = d / 2
    sink = hole["edge_chamfer_mm"]
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RegularPolygon(radius=_hex_circumradius(s), side_count=6)
        extrude(amount=m)
        with BuildSketch(Plane.XZ):
            with BuildLine():
                if mw is None:
                    Polyline(*wall, (bore, m - sink), (bore + sink, m), (seat, m))
                else:
                    # One continuous section through the recessed insert and rolled lip.
                    gap = seat - bore
                    lip = bore + 0.44 * gap
                    radius = 0.42 * gap
                    Polyline(*wall, (bore, m - sink), (lip, m - sink),
                             (lip, m - sink / 2), (lip + sink / 2, m), (seat - radius, m))
                    CenterArc((seat - radius, m - radius), radius, 90, -90)
                    Polyline((seat, m - radius), (seat, shoulder))
                Polyline((seat, shoulder), (outer, shoulder - rise), (outer, rise), (seat, 0), wall[0])
            make_face()
        revolve(axis=Axis.Z, mode=Mode.INTERSECT)
    return bp.part, hole


def gen_hex_nut_metric(size: str = "M8", standard: str = "ISO 4032") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if standard not in _HEX or su not in _HEX[standard]:
        raise ValueError(f"Unsupported {standard} hex nut size {size!r}")
    d, s, m = _HEX[standard][su]
    shape, hole = _threaded_hex_body(su, d, s, m)
    slug = standard.lower().replace(" ", "")
    pid = f"hex-nut-{slug}-{su.lower()}"
    style = {"ISO 4032": "regular", "ISO 4033": "high", "ISO 4035": "thin"}[standard]
    manifest = _manifest(
        part_id=pid,
        name=f"{standard} {su} Hex Nut ({style})",
        summary=f"Metric {su} hexagon {style} nut, {s:g} mm across flats, {m:g} mm high.",
        subcategory="hex_nut",
        # No DIN 934 alias: DIN 934 (withdrawn) keeps the pre-1982 widths at
        # M10/M12/M14 (17/19/22 mm) and taller or shorter heights from M5 up,
        # so it is not the same nut as ISO 4032.
        tags=["nut", "hex", standard.lower().replace(" ", ""), su.lower()],
        standards=[standard],
        mpn=f"{standard.replace(' ', '')}-{su}",
        shape=shape,
        height=m,
        hole=hole,
        notes="Nominal thread bore; the helical thread is cosmetic and not cut.",
        generator="hex_nut_metric",
        params={"size": su, "standard": standard},
        protrusions=[{"name": "across_flats", "dimension_mm": s, "nominal_mm": s,
                      "notes": f"{s:g} mm wrench size"}],
        keepouts=_socket_keepout(s, m),
    )
    manifest["provenance"]["approximated_features"] = [
        "30° conical chamfers on both faces with bearing diameter 0.97 s",
        "45° countersinks at both thread mouths",
        "Pitch-spaced annular grooves instead of a helical thread",
    ]
    return shape, manifest


def gen_nyloc_nut_metric(size: str = "M8", standard: str = "ISO 10511") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if standard not in _NYLOC or su not in _NYLOC[standard]:
        raise ValueError(f"Unsupported {standard} nyloc size {size!r}")
    d, s, h = _NYLOC[standard][su]
    shape, hole = _threaded_hex_body(su, d, s, h, mw=_NYLOC_MW[standard][su])
    slug = standard.lower().replace(" ", "")
    pid = f"nyloc-nut-{slug}-{su.lower()}"
    manifest = _manifest(
        part_id=pid,
        name=f"{standard} {su} Nylon-Insert Lock Nut",
        summary=f"Metric {su} nylon-insert lock nut, {s:g} mm across flats, {h:g} mm high.",
        subcategory="lock_nut",
        tags=["nut", "nyloc", "locknut", standard.lower().replace(" ", ""), su.lower()],
        standards=[standard],
        mpn=f"{standard.replace(' ', '')}-{su}",
        shape=shape,
        height=h,
        hole=hole,
        notes="Collar and recessed nylon insert modelled as one solid with a nominal thread bore.",
        generator="nyloc_nut_metric",
        params={"size": su, "standard": standard},
        protrusions=[{"name": "across_flats", "dimension_mm": s, "nominal_mm": s, "notes": "Wrench size"}],
        keepouts=_socket_keepout(s, h),
    )
    manifest["provenance"]["approximated_features"] = [
        "30° conical bearing and shoulder chamfers with bearing diameter 0.97 s",
        "45° lower countersink and pitch-spaced cosmetic thread grooves in the metal body",
        "Collar OD 0.97 s, rounded dome profile and shoulder height above minimum wrenching height",
        "Insert ID equal to nominal thread diameter, estimated ring width and recess of 0.04 d",
    ]
    return shape, manifest


def gen_flange_nut_metric(size: str = "M8", standard: str = "ISO 4161") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if standard not in ("ISO 4161", "DIN 6923"):
        raise ValueError(f"Unsupported flange nut standard {standard!r}")
    if su not in _FLANGE:
        raise ValueError(f"Unsupported DIN 6923 flange nut size {size!r}")
    d, s, m, dc, c, dw = _FLANGE[su]
    # DIN 6923 kept the old 15 mm wrench at M10; ISO 4161 / EN 1661 use 16 mm.
    if standard == "DIN 6923" and su == "M10":
        s = 15.0
    body, hole = _threaded_hex_body(su, d, s, m)
    # DIN 6923 detail X. Bury the inner edge inside the hex land so the
    # pressed flange covers the lower hex chamfer without filling the grooves.
    inner = 0.45 * s
    angle = 20
    slope = math.tan(math.radians(angle))
    rim = 0.4 * c
    tangent_r = dc / 2 - rim * (1 - math.sin(math.radians(angle)))
    rim_z = c - rim * math.cos(math.radians(angle))
    with BuildPart() as flange:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((inner, 0), (dw / 2, 0), (dc / 2, 0.2 * c), (dc / 2, rim_z))
                CenterArc((dc / 2 - rim, rim_z), rim, 0, 90 - angle)
                Polyline((tangent_r, c), (inner, c + (tangent_r - inner) * slope), (inner, 0))
            make_face()
        revolve(axis=Axis.Z)
    shape = body + flange.part
    slug = "iso4161" if standard == "ISO 4161" else "din6923"
    pid = f"flange-nut-{slug}-{su.lower()}"
    manifest = _manifest(
        part_id=pid,
        name=f"{standard} {su} Hex Flange Nut",
        summary=f"Metric {su} hexagon nut with an integrated {dc:g} mm flange, {s:g} mm across flats, {m:g} mm high.",
        subcategory="flange_nut",
        tags=["nut", "hex", "flange", slug, su.lower()],
        standards=["ISO 4161", "EN 1661"] if standard == "ISO 4161" else ["DIN 6923"],
        mpn=f"{standard.replace(' ', '')}-{su}",
        shape=shape,
        height=m,
        hole=hole,
        notes="Plain bearing face. Serrations are omitted because the tooth count is not standardized.",
        generator="flange_nut_metric",
        params={"size": su, "standard": standard},
        protrusions=[
            {"name": "flange_diameter", "dimension_mm": dc, "nominal_mm": dc, "notes": "Washer-face outside diameter"},
            {"name": "bearing_diameter", "dimension_mm": dw, "nominal_mm": dw, "notes": "Plain bearing face"},
            {"name": "across_flats", "dimension_mm": s, "nominal_mm": s, "notes": "Wrench size"},
        ],
        keepouts=_socket_keepout(s, m),
    )
    manifest["provenance"]["approximated_features"] = [
        "20° pressed flange transition with rounded rim of radius 0.4 c",
        "Bearing-face edge chamfer rising 0.2 c from dw to dc",
        "30° conical top chamfer with top diameter 0.97 s",
        "45° countersinks at both thread mouths",
        "Pitch-spaced annular grooves instead of a helical thread",
    ]
    return shape, manifest


def gen_square_nut_metric(size: str = "M8", standard: str = "DIN 562") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if standard not in _SQUARE or su not in _SQUARE[standard]:
        raise ValueError(f"Unsupported {standard} square nut size {size!r}")
    d, s, m = _SQUARE[standard][su]
    thin = standard == "DIN 562"
    features = []
    bore = d / 2
    with BuildPart() as bp:
        Box(s, s, m, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if thin:
            chamfer(bp.edges().filter_by(Axis.Z, reverse=True), length=0.06 * m)
            features.append("45° perimeter edge breaks of 0.06 m on both faces")
        else:
            # Extend the turned crown beyond the corners, leaving the base square.
            seat = 0.97 * s / 2
            outer = s / math.sqrt(2) + 0.01 * s
            rise = (outer - seat) * math.tan(math.radians(30))
            with BuildSketch(Plane.XZ):
                with BuildLine():
                    Polyline((0, 0), (outer, 0), (outer, m - rise), (seat, m), (0, m), close=True)
                make_face()
            revolve(axis=Axis.Z, mode=Mode.INTERSECT)
            features.append("30° conical top chamfer with top diameter 0.97 s")

        if d < 3:
            Cylinder(radius=bore, height=m, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
            hole = _nut_hole(su, d, m, m / 2)
            features.append("Thread represented by a nominal cylinder")
        else:
            wall, hole = _threaded_bore_profile(su, d, m, m)
            sink = hole["edge_chamfer_mm"]
            with BuildSketch(Plane.XZ):
                with BuildLine():
                    Polyline((0, 0), *wall, (bore, m - sink), (bore + sink, m), (0, m), close=True)
                make_face()
            revolve(axis=Axis.Z, mode=Mode.SUBTRACT)
            features.extend([
                "45° countersinks at both thread mouths",
                "Pitch-spaced annular grooves instead of a helical thread",
            ])
    shape = bp.part
    slug = standard.lower().replace(" ", "")
    pid = f"square-nut-{slug}-{su.lower()}"
    kind = "thin" if thin else "standard"
    manifest = _manifest(
        part_id=pid,
        name=f"{standard} {su} Square Nut ({kind})",
        summary=f"Metric {su} square nut, {s:g} mm square, {m:g} mm high.",
        subcategory="square_nut",
        tags=["nut", "square", standard.lower().replace(" ", ""), su.lower()],
        standards=[standard],
        mpn=f"{standard.replace(' ', '')}-{su}",
        shape=shape,
        height=m,
        hole=hole,
        notes="Nominal thread bore with cosmetic rings and countersinks from M3 upward.",
        generator="square_nut_metric",
        params={"size": su, "standard": standard},
        protrusions=[{"name": "square_width", "dimension_mm": s, "nominal_mm": s, "notes": "Wrench size"}],
    )
    manifest["provenance"]["approximated_features"] = features
    return shape, manifest


def gen_cap_nut_metric(size: str = "M8") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if su not in _CAP:
        raise ValueError(f"Unsupported DIN 1587 cap nut size {size!r}")
    s, h, m, dk, r, depth = _CAP[su]
    d = float(su[1:])
    seat, outer, rise = _hex_chamfer_dimensions(s)
    wall, hole = _threaded_bore_profile(su, d, depth, depth)
    hole["notes"] = f"Blind nominal thread bore {depth:g} mm deep."
    # A narrow relief at the base of the neck represents the visible joint.
    step = 0.015 * dk
    neck = dk / 2
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RegularPolygon(radius=_hex_circumradius(s), side_count=6)
        extrude(amount=h)
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*wall, (d / 2, depth), (0, depth), (0, h))
                CenterArc((0, h - r), r, 90, -90)
                Polyline((neck, h - r), (neck, m + step), (neck - step, m),
                         (seat, m), (outer, m - rise), (outer, rise), (seat, 0), wall[0])
            make_face()
        revolve(axis=Axis.Z, mode=Mode.INTERSECT)
    shape = bp.part
    pid = f"cap-nut-din1587-{su.lower()}"
    manifest = _manifest(
        part_id=pid,
        name=f"DIN 1587 {su} Hex Domed Cap Nut",
        summary=f"Nominal {su} cap nut, {s:g} mm across flats, {h:g} mm high, with a {depth:g} mm blind bore.",
        subcategory="cap_nut",
        tags=["nut", "cap", "acorn", "domed", "din1587", su.lower()],
        standards=["DIN 1587"],
        mpn=f"DIN1587-{su}",
        shape=shape,
        height=h,
        hole=hole,
        notes="Blind thread depth uses the midpoint of the Bossard DIN 1587 t range.",
        generator="cap_nut_metric",
        params={"size": su},
        protrusions=[
            {"name": "dome_diameter", "dimension_mm": dk, "nominal_mm": dk, "notes": "Dome outside diameter"},
            {"name": "across_flats", "dimension_mm": s, "nominal_mm": s, "notes": "Wrench size"},
        ],
        keepouts=_socket_keepout(s, h),
        # The dome apex is a point, not a bearing face: the only real seat is the hex underside.
        mating_faces=_datum_faces(h, top=False),
    )
    manifest["provenance"]["approximated_features"] = [
        "30° bearing-face chamfer with bearing diameter 0.97 s",
        "30° conical chamfer across the upper hex corners",
        "45° joint relief of 0.015 dk at the base of the dome neck",
        "45° countersink at the blind bore entrance",
        "Pitch-spaced annular grooves instead of a helical thread",
    ]
    return shape, manifest


def gen_flat_washer_metric(size: str = "M8", standard: str = "ISO 7089") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if standard not in _FLAT or su not in _FLAT[standard]:
        raise ValueError(f"Unsupported {standard} washer size {size!r}")
    bore, outer, thick = _FLAT[standard][su]
    # ISO 7090 is the chamfered series: ISO 7089's dimensions with both outer
    # edges broken at 45 degrees. The standard does not print a chamfer size,
    # so a quarter-thickness chamfer is a cosmetic modelling choice (recorded
    # in provenance) that keeps every cited dimension unchanged.
    chamfer = thick / 4.0 if standard == "ISO 7090" else 0.0
    r_in, r_out = bore / 2.0, outer / 2.0
    if chamfer:
        profile = [(r_in, 0.0), (r_out - chamfer, 0.0), (r_out, chamfer),
                   (r_out, thick - chamfer), (r_out - chamfer, thick), (r_in, thick)]
    else:
        profile = [(r_in, 0.0), (r_out, 0.0), (r_out, thick), (r_in, thick)]
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*profile, close=True)
            make_face()
        revolve(axis=Axis.Z)
    shape = bp.part
    slug = standard.lower().replace(" ", "")
    pid = f"flat-washer-{slug}-{su.lower()}"
    series = {
        "ISO 7089": "normal", "ISO 7090": "normal, chamfered", "ISO 7092": "small",
        "ISO 7093": "large", "ISO 7094": "extra large",
    }[standard]
    # DIN 125 A is dimensionally identical to ISO 7089 (same table values), so
    # the washer the world searches for as DIN 125 must be findable.
    aliases = ["DIN 125"] if standard == "ISO 7089" else []
    alias_tags = ["din125"] if standard == "ISO 7089" else []
    manifest = _manifest(
        part_id=pid,
        name=f"{standard} {su} Flat Washer (Ø{bore:g}xØ{outer:g}x{thick:g} mm)",
        summary=f"Metric {su} plain washer, {series} series, {thick:g} mm thick.",
        subcategory="flat_washer",
        tags=["washer", "flat", standard.lower().replace(" ", ""), su.lower(), *alias_tags],
        standards=[standard, *aliases],
        mpn=f"{standard.replace(' ', '')}-{su}",
        shape=shape,
        height=thick,
        hole={
            "id": "center_bore",
            "center_mm": [0.0, 0.0, round(thick / 2.0, 3)],
            "axis": [0.0, 0.0, 1.0],
            "diameter_mm": bore,
            "depth_mm": thick,
            "hole_type": "through",
            "thread_spec": None,
            "recommended_fastener": su,
            "notes": "Standard clearance bore.",
        },
        notes=f"{series.capitalize()} series flat washer."
        + (" Outer edges chamfered at 45 degrees by h/4 (cosmetic; the standard prints no chamfer size)."
           if standard == "ISO 7090" else ""),
        generator="flat_washer_metric",
        params={"size": su, "standard": standard},
        protrusions=[{"name": "outside_diameter", "dimension_mm": outer, "nominal_mm": outer,
                      "notes": "Bearing outside diameter"}],
    )
    if chamfer:
        manifest["provenance"]["approximated_features"] = ["ISO 7090 outer 45° chamfer depth h/4"]
    return shape, manifest


def gen_lock_washer_metric(size: str = "M8", standard: str = "DIN 127 B") -> tuple[Shape, dict[str, Any]]:
    su = _size(size)
    if standard == "DIN 127 B":
        if su not in _LOCK127:
            raise ValueError(f"Unsupported DIN 127 B size {size!r}")
        d1, d2, s, h = _LOCK127[su]
        pitch = h - s
        r_in, r_out = d1 / 2.0, d2 / 2.0
        mean_r = (r_in + r_out) / 2.0
        # Sweep the inner edge past the nominal bore, then cut a true cylindrical bore at d1.
        # The helical sweep alone leaves a helicoid inner face that the hole detector cannot see.
        margin = min(0.8, (r_out - r_in) * 0.4)
        helix = Helix(pitch=pitch, height=pitch, radius=mean_r, center=(0.0, 0.0, 0.0))
        with BuildLine() as profile:
            Polyline((r_in - margin, 0.0, -s / 2.0), (r_out, 0.0, -s / 2.0),
                     (r_out, 0.0, s / 2.0), (r_in - margin, 0.0, s / 2.0), close=True)
        shape = sweep(make_face(profile.wires()), path=helix, is_frenet=True)
        bb = shape.bounding_box()
        bore = Cylinder(radius=r_in, height=bb.size.Z + 2.0,
                        align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0.0, 0.0, bb.min.Z - 1.0)))
        shape = (shape - bore).moved(Location((0.0, 0.0, s / 2.0)))
        pid = f"lock-washer-din127b-{su.lower()}"
        manifest = _manifest(
            part_id=pid,
            name=f"DIN 127 B {su} Spring Lock Washer",
            summary=f"Metric {su} split spring washer, {d2:g} mm outside, {s:g} mm section.",
            subcategory="lock_washer",
            tags=["washer", "lock", "spring", "split", "din127", su.lower()],
            standards=["DIN 127 B"],
            mpn=f"DIN127B-{su}",
            shape=shape,
            height=h,
            hole={
                "id": "center_bore",
                "center_mm": [0.0, 0.0, round(h / 2.0, 3)],
                "axis": [0.0, 0.0, 1.0],
                "diameter_mm": d1,
                "depth_mm": h,
                "hole_type": "through",
                "thread_spec": None,
                "recommended_fastener": su,
                "notes": "Split-ring bore; the ring is open at one angular position.",
            },
            notes="Helical split ring with square-cut ends; the free height is the nominal table value.",
            generator="lock_washer_metric",
            params={"size": su, "standard": standard},
            protrusions=[{"name": "outside_diameter", "dimension_mm": d2, "nominal_mm": d2,
                          "notes": "Maximum outside diameter"}],
            mating_faces=[{
                # The ring is helical, so its bottom is not a planar face: this
                # datum is a reference plane, not material to mate against.
                "id": "bottom_seat", "role": "reference_plane", "origin_mm": [0.0, 0.0, 0.0],
                "normal": [0.0, 0.0, -1.0], "notes": "Reference mounting plane; the ring is helical.",
            }],
            origin="Helical ring centered on the bolt axis, low end at Z=0, free height along +Z",
        )

        manifest["provenance"]["approximated_features"] = ["Uniform helical rise between the square-cut split ends"]
        return shape, manifest

    if standard not in _SERRATED or su not in _SERRATED[standard]:
        raise ValueError(f"Unsupported {standard} serrated washer size {size!r}")
    d1min, _, d2max, _, thick, teeth = _SERRATED[standard][su]
    form = standard[-1]
    inner, outer = d1min / 2, d2max / 2
    height = 3 * thick  # Approximate profile span in the Bossard BN 675 drawing.
    root = inner + (0.45 if form == "A" else 0.55) * (outer - inner)
    ring_inner, ring_outer = (inner, root) if form == "A" else (root, outer)
    ring = Cylinder(ring_outer, thick) - Cylinder(ring_inner, thick)

    # Trim inclined sheet to an annular sector so the bore and OD stay cylindrical.
    # Approximate each slot as 12% of one pitch. The widest chord sets the tilt:
    # chord * sin(tilt) + thick = height * cos(tilt).
    tip = outer if form == "A" else inner
    small, large = sorted((root, tip))
    pitch = 360 / teeth
    span = 0.88 * pitch
    chord = 2 * large * math.sin(math.radians(span / 2))
    tilt = math.acos(thick / math.hypot(height, chord)) - math.atan2(chord, height)
    sector = Solid.make_cylinder(large, height, angle=span).rotate(Axis.Z, -span / 2)
    sector = sector.moved(Location((0, 0, -height / 2))) - Cylinder(small, height)
    sheet = Box(2 * d2max, 2 * d2max, thick).rotate(Axis.X, math.degrees(tilt))
    tab = sector & sheet
    pair = (tab, tab.rotate(Axis.X, 180))
    # Offset the pattern to keep slots off the bounding axes even for odd counts.
    tabs = [pair[i % 2].rotate(Axis.Z, (i + 0.125) * pitch) for i in range(teeth)]
    shape = ring.fuse(*tabs).moved(Location((0, 0, height / 2)))
    pid = f"lock-washer-din6798{form.lower()}-{su.lower()}"
    manifest = _manifest(
        part_id=pid,
        name=f"DIN 6798 {form} {su} Serrated Lock Washer",
        summary=f"Metric {su} serrated lock washer, {d2max:g} mm outside, {thick:g} mm thick.",
        subcategory="lock_washer",
        tags=["washer", "lock", "serrated", "din6798", f"form-{form.lower()}", su.lower()],
        standards=[standard],
        mpn=f"DIN6798{form}-{su}",
        shape=shape,
        height=height,
        hole=_nut_hole(su, d1min, height, height / 2.0, threaded=False,
                       notes="Minimum clear opening from the DIN 6798 diameter table."),
        notes=f"{teeth} alternating inclined tabs with approximate 3s profile span (Bossard BN 675).",
        origin="Bolt axis at the lowest tooth contact plane, height along +Z",
        generator="lock_washer_metric",
        params={"size": su, "standard": standard},
        protrusions=[{"name": "outside_diameter", "dimension_mm": d2max, "nominal_mm": d2max,
                      "notes": "Maximum outside diameter"}],
    )
    for face in manifest["datums"]["mating_faces"]:
        face["role"] = "reference_plane"
        face["notes"] = "Reference plane through the unloaded tooth tips."
    manifest["provenance"]["approximated_features"] = [
        "Tooth root circle at 55% of radial width from the toothed edge",
        "Tooth twist angle represented by alternating flat inclined tabs",
        "Radial slot width of 12% of tooth pitch",
    ]
    return shape, manifest


# ---------------------------------------------------------------------------
# Registry entries
# ---------------------------------------------------------------------------

GENERATORS: dict[str, dict[str, Any]] = {
    "hex_nut_metric": {
        "fn": gen_hex_nut_metric,
        "description": "Metric hexagon nuts ISO 4032 / 4033 / 4035 (M1.6–M24)",
        "params": {"size": list(_SIZES), "standard": sorted(_HEX)},
        "fidelity": "detailed",
    },
    "nyloc_nut_metric": {
        "fn": gen_nyloc_nut_metric,
        "description": "Metric nylon-insert lock nut clearance envelopes ISO 10511 / DIN 985 (M3–M24)",
        "params": {"size": list(_SIZES), "standard": sorted(_NYLOC)},
        "fidelity": "envelope",
    },
    "flange_nut_metric": {
        "fn": gen_flange_nut_metric,
        "description": "Metric hexagon flange nuts ISO 4161 / DIN 6923 (M5–M20)",
        "params": {"size": sorted(_FLANGE), "standard": ["ISO 4161", "DIN 6923"]},
        "fidelity": "detailed",
    },
    "square_nut_metric": {
        "fn": gen_square_nut_metric,
        "description": "Metric square nuts DIN 562 / DIN 557 (M1.6–M16)",
        "params": {"size": list(_SIZES), "standard": sorted(_SQUARE)},
        "fidelity": "detailed",
    },
    "cap_nut_metric": {
        "fn": gen_cap_nut_metric,
        "description": "Metric hexagon domed cap nut with blind bore DIN 1587 (M4–M24)",
        "params": {"size": sorted(_CAP)},
        "fidelity": "detailed",
    },
    "flat_washer_metric": {
        "fn": gen_flat_washer_metric,
        "description": "Metric plain washers ISO 7089 / 7090 / 7092 / 7093 / 7094 (M1.6–M24)",
        "params": {"size": list(_SIZES), "standard": sorted(_FLAT)},
        "fidelity": "detailed",
    },
    "lock_washer_metric": {
        "fn": gen_lock_washer_metric,
        "description": "Metric DIN 127 B spring washers and DIN 6798 A/J serrated lock washers (M1.6–M24)",
        "params": {"size": list(_SIZES), "standard": ["DIN 127 B", "DIN 6798 A", "DIN 6798 J"]},
        "fidelity": "detailed",
    },
}


# Built-in generators already publish these sizes under their own part ids.
_BUILTIN_HEX = {"M3", "M4", "M5", "M6", "M8"}
_BUILTIN_NYLOC = {"M3", "M4", "M5", "M6", "M8", "M10"}
_BUILTIN_FLAT = {"M2", "M2.5", "M3", "M4", "M5", "M6", "M8", "M10"}


# ---------------------------------------------------------------------------
# Spec tables (independent transcription of the published tables)
# ---------------------------------------------------------------------------

_SRC: dict[str, str] = {
    "ISO 4032": "https://www.fasteners.eu/standards/iso/4032/",
    "ISO 4033": "https://taurusfix.com/standards/iso-4033",
    "ISO 4035": "https://fullerfasteners.com/tech/iso-4035-specifications-hex-thin-nuts/",
    "ISO 10511": "https://normtorial.com/nuts/iso-10511-din-985/",
    "DIN 985": "https://hbsfasteners.nl/standards/din-985",
    "DIN 6923": "https://normtorial.com/nuts/din-6923/",
    "DIN 562": "https://eshop.boellhoff.cz/out/media/pdf/DIN_562_Edelstahl_A2___en.pdf",
    "DIN 557": "https://eshop.boellhoff.de/out/media/pdf/DIN_557_Stahl_5___en.pdf",
    "DIN 1587": "http://hbsfasteners.nl/assets/tds/hbs-tds-din-1587.pdf",
    "ISO 7089": "https://www.iso.org/obp/ui/#iso:std:iso:7089:ed-1:v1:en",
    "ISO 7090": "https://www.westfieldfasteners.co.uk/Standards/Washer-ISO7090-M.html",
    "ISO 7092": "https://www.fasteners.eu/standards/iso/7092",
    "ISO 7093": "https://mechcodex.com/reference/flat-washer-dimensions-metric",
    "ISO 7094": "https://cdn.standards.iteh.ai/samples/26413/9a12fc4a7cd74852b152821e164ea9fb/ISO-7094-2000.pdf",
    "DIN 127 B": "https://www.fasteners.eu/standards/DIN/127-B",
    "DIN 6798 A": "https://www.fasteners.eu/standards/DIN/6798-A",
    "DIN 6798 J": "https://www.fasteners.eu/standards/DIN/6798-J",
}

_TOL = 0.05


def _dimensions(rows: tuple) -> tuple[Dimension, ...]:
    return tuple(Dimension(*row) for row in rows)


def _nut_invariants(fractions: tuple[float, ...] = (0.1, 0.5, 0.9)) -> tuple[Invariant, ...]:
    return (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        *tuple(Invariant(("inner_loops", f), 1) for f in fractions),
    )


def _washer_invariants(fractions: tuple[float, ...] = (0.1, 0.5, 0.9)) -> tuple[Invariant, ...]:
    return (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        *tuple(Invariant(("inner_loops", f), 1) for f in fractions),
    )


def _nut_rows(d: float, s: float, m: float, url: str, *, flat_fraction: float = 0.5) -> tuple:
    return (
        ("width across flats", s, _TOL, url, 1, ("section_bounds", flat_fraction, "Y")),
        ("nut height", m, _TOL, url, 1, ("bounds", "Z")),
        ("thread nominal diameter", d, _TOL, url, 1, ("inner_diameter", 0.5)),
    )


# Independent copies of the standard tables used by the spec tables.
_SPEC_HEX: dict[str, dict[str, tuple[float, float, float]]] = {
    "ISO 4032": {
        "M1.6": (1.6, 3.2, 1.3), "M2": (2.0, 4.0, 1.6), "M2.5": (2.5, 5.0, 2.0),
        "M3": (3.0, 5.5, 2.4), "M4": (4.0, 7.0, 3.2), "M5": (5.0, 8.0, 4.7),
        "M6": (6.0, 10.0, 5.2), "M8": (8.0, 13.0, 6.8), "M10": (10.0, 16.0, 8.4),
        "M12": (12.0, 18.0, 10.8), "M14": (14.0, 21.0, 12.8), "M16": (16.0, 24.0, 14.8),
        "M20": (20.0, 30.0, 18.0), "M24": (24.0, 36.0, 21.5),
    },
    "ISO 4033": {
        "M5": (5.0, 8.0, 5.1), "M6": (6.0, 10.0, 5.7), "M8": (8.0, 13.0, 7.5),
        "M10": (10.0, 16.0, 9.3), "M12": (12.0, 18.0, 12.0), "M14": (14.0, 21.0, 14.1),
        "M16": (16.0, 24.0, 16.4), "M20": (20.0, 30.0, 20.3), "M24": (24.0, 36.0, 23.9),
    },
    "ISO 4035": {
        "M1.6": (1.6, 3.2, 1.0), "M2": (2.0, 4.0, 1.2), "M2.5": (2.5, 5.0, 1.6),
        "M3": (3.0, 5.5, 1.8), "M4": (4.0, 7.0, 2.2), "M5": (5.0, 8.0, 2.7),
        "M6": (6.0, 10.0, 3.2), "M8": (8.0, 13.0, 4.0), "M10": (10.0, 16.0, 5.0),
        "M12": (12.0, 18.0, 6.0), "M14": (14.0, 21.0, 7.0), "M16": (16.0, 24.0, 8.0),
        "M20": (20.0, 30.0, 10.0), "M24": (24.0, 36.0, 12.0),
    },
}

_SPEC_NYLOC: dict[str, dict[str, tuple[float, float, float]]] = {
    "ISO 10511": {
        "M3": (3.0, 5.5, 3.9), "M4": (4.0, 7.0, 5.0), "M5": (5.0, 8.0, 5.0),
        "M6": (6.0, 10.0, 6.0), "M8": (8.0, 13.0, 6.76), "M10": (10.0, 16.0, 8.56),
        "M12": (12.0, 18.0, 10.23), "M14": (14.0, 21.0, 11.32), "M16": (16.0, 24.0, 12.42),
        "M20": (20.0, 30.0, 14.9), "M24": (24.0, 36.0, 17.8),
    },
    "DIN 985": {
        "M3": (3.0, 5.5, 4.0), "M4": (4.0, 7.0, 5.0), "M5": (5.0, 8.0, 5.0),
        "M6": (6.0, 10.0, 6.0), "M8": (8.0, 13.0, 8.0), "M10": (10.0, 17.0, 10.0),
        "M12": (12.0, 19.0, 12.0), "M14": (14.0, 22.0, 14.0), "M16": (16.0, 24.0, 16.0),
        "M20": (20.0, 30.0, 20.0), "M24": (24.0, 36.0, 24.0),
    },
}

_SPEC_FLANGE: dict[str, tuple[float, float, float, float]] = {
    "M5": (5.0, 8.0, 5.0, 11.8), "M6": (6.0, 10.0, 6.0, 14.2),
    "M8": (8.0, 13.0, 8.0, 17.9), "M10": (10.0, 16.0, 10.0, 21.8),
    "M12": (12.0, 18.0, 12.0, 26.0), "M14": (14.0, 21.0, 14.0, 29.9),
    "M16": (16.0, 24.0, 16.0, 34.5), "M20": (20.0, 30.0, 20.0, 42.8),
}

_SPEC_SQUARE: dict[str, dict[str, tuple[float, float, float]]] = {
    "DIN 562": {
        "M1.6": (1.6, 3.2, 1.0), "M2": (2.0, 4.0, 1.2), "M2.5": (2.5, 5.0, 1.6),
        "M3": (3.0, 5.5, 1.8), "M4": (4.0, 7.0, 2.2), "M5": (5.0, 8.0, 2.7),
        "M6": (6.0, 10.0, 3.2), "M8": (8.0, 13.0, 4.0), "M10": (10.0, 16.0, 5.0),
    },
    "DIN 557": {
        "M5": (5.0, 8.0, 4.0), "M6": (6.0, 10.0, 5.0), "M8": (8.0, 13.0, 6.5),
        "M10": (10.0, 17.0, 8.0), "M12": (12.0, 19.0, 10.0), "M16": (16.0, 24.0, 13.0),
    },
}

_SPEC_CAP: dict[str, tuple[float, float, float, float, float]] = {
    # size -> (thread d, across flats s, total height h, hex height m, dome dk)
    "M4": (4.0, 7.0, 8.0, 3.2, 6.5), "M5": (5.0, 8.0, 10.0, 4.0, 7.5),
    "M6": (6.0, 10.0, 12.0, 5.0, 9.5), "M8": (8.0, 13.0, 15.0, 6.5, 12.5),
    "M10": (10.0, 16.0, 18.0, 8.0, 15.0), "M12": (12.0, 18.0, 22.0, 10.0, 17.0),
    "M14": (14.0, 21.0, 25.0, 11.0, 20.0), "M16": (16.0, 24.0, 28.0, 13.0, 23.0),
    "M20": (20.0, 30.0, 34.0, 16.0, 28.0), "M24": (24.0, 36.0, 42.0, 19.0, 34.0),
}

_SPEC_FLAT: dict[str, dict[str, tuple[float, float, float]]] = {
    "ISO 7089": {
        "M1.6": (1.7, 4.0, 0.3), "M2": (2.2, 5.0, 0.3), "M2.5": (2.7, 6.0, 0.5),
        "M3": (3.2, 7.0, 0.5), "M4": (4.3, 9.0, 0.8), "M5": (5.3, 10.0, 1.0),
        "M6": (6.4, 12.0, 1.6), "M8": (8.4, 16.0, 1.6), "M10": (10.5, 20.0, 2.0),
        "M12": (13.0, 24.0, 2.5), "M14": (15.0, 28.0, 2.5),
        "M16": (17.0, 30.0, 3.0), "M20": (21.0, 37.0, 3.0), "M24": (25.0, 44.0, 4.0),
    },
    "ISO 7090": {
        "M5": (5.3, 10.0, 1.0), "M6": (6.4, 12.0, 1.6), "M8": (8.4, 16.0, 1.6),
        "M10": (10.5, 20.0, 2.0), "M12": (13.0, 24.0, 2.5), "M14": (15.0, 28.0, 2.5),
        "M16": (17.0, 30.0, 3.0), "M20": (21.0, 37.0, 3.0), "M24": (25.0, 44.0, 4.0),
    },
    "ISO 7092": {
        "M1.6": (1.7, 3.5, 0.3), "M2": (2.2, 4.5, 0.3), "M2.5": (2.7, 5.0, 0.5),
        "M3": (3.2, 6.0, 0.5), "M4": (4.3, 8.0, 0.5), "M5": (5.3, 9.0, 1.0),
        "M6": (6.4, 11.0, 1.6), "M8": (8.4, 15.0, 1.6), "M10": (10.5, 18.0, 1.6),
        "M12": (13.0, 20.0, 2.0), "M14": (15.0, 24.0, 2.5), "M16": (17.0, 28.0, 2.5),
        "M20": (21.0, 34.0, 3.0), "M24": (25.0, 39.0, 4.0),
    },
    "ISO 7093": {
        "M3": (3.2, 9.0, 0.8), "M4": (4.3, 12.0, 1.0), "M5": (5.3, 15.0, 1.0),
        "M6": (6.4, 18.0, 1.6), "M8": (8.4, 24.0, 2.0), "M10": (10.5, 30.0, 2.5),
        "M12": (13.0, 37.0, 3.0), "M14": (15.0, 44.0, 3.0), "M16": (17.0, 50.0, 3.0),
        "M20": (21.0, 60.0, 4.0), "M24": (25.0, 72.0, 5.0),
    },
    "ISO 7094": {
        "M5": (5.5, 18.0, 2.0), "M6": (6.6, 22.0, 2.0), "M8": (9.0, 28.0, 3.0),
        "M10": (11.0, 34.0, 3.0), "M12": (13.5, 44.0, 4.0), "M14": (15.5, 50.0, 4.0),
        "M16": (17.5, 56.0, 5.0), "M20": (22.0, 72.0, 6.0), "M24": (26.0, 85.0, 6.0),
    },
}

_SPEC_LOCK127: dict[str, tuple[float, float, float, float, float]] = {
    # size -> (d1 max, d2 max, section s, h min, h max)
    "M2": (2.4, 4.4, 0.5, 1.0, 1.2), "M2.5": (2.9, 5.1, 0.6, 1.2, 1.4),
    "M3": (3.4, 6.2, 0.8, 1.6, 1.9), "M4": (4.4, 7.6, 0.9, 1.8, 2.1),
    "M5": (5.4, 9.2, 1.2, 2.4, 2.8), "M6": (6.5, 11.8, 1.6, 3.2, 3.8),
    "M8": (8.5, 14.8, 2.0, 4.0, 4.7), "M10": (10.7, 18.1, 2.2, 4.4, 5.2),
    "M12": (12.7, 21.1, 2.5, 5.0, 5.9), "M14": (14.7, 24.1, 3.0, 6.0, 7.1),
    "M16": (17.0, 27.4, 3.5, 7.0, 8.3), "M20": (21.2, 33.6, 4.0, 8.0, 9.4),
    "M24": (25.5, 40.0, 5.0, 10.0, 11.8),
}

_SPEC_SERRATED: dict[str, dict[str, tuple[float, float, float, float, float, int]]] = {
    # size -> (d1 min, d1 max, d2 max, d2 min, thickness, teeth)
    "DIN 6798 A": {
        "M1.6": (1.7, 1.84, 3.6, 3.3, 0.3, 9), "M2": (2.2, 2.34, 4.5, 4.2, 0.3, 9),
        "M2.5": (2.7, 2.84, 5.5, 5.2, 0.4, 9), "M3": (3.2, 3.38, 6.0, 5.7, 0.4, 9),
        "M4": (4.3, 4.48, 8.0, 7.64, 0.5, 11), "M5": (5.3, 5.48, 10.0, 9.64, 0.6, 11),
        "M6": (6.4, 6.62, 11.0, 10.57, 0.7, 12), "M8": (8.4, 8.62, 15.0, 14.57, 0.8, 14),
        "M10": (10.5, 10.77, 18.0, 17.57, 0.9, 16), "M12": (13.0, 13.27, 20.5, 19.98, 1.0, 16),
        "M14": (15.0, 15.27, 24.0, 23.48, 1.0, 18), "M16": (17.0, 17.27, 26.0, 25.48, 1.2, 18),
        "M20": (21.0, 21.33, 33.0, 32.38, 1.4, 20), "M24": (25.0, 25.33, 38.0, 37.38, 1.5, 20),
    },
    "DIN 6798 J": {
        "M2": (2.2, 2.34, 4.5, 4.2, 0.3, 7), "M2.5": (2.7, 2.84, 5.5, 5.2, 0.4, 7),
        "M3": (3.2, 3.38, 6.0, 5.7, 0.4, 7), "M4": (4.3, 4.48, 8.0, 7.64, 0.5, 8),
        "M5": (5.3, 5.48, 10.0, 9.64, 0.6, 8), "M6": (6.4, 6.62, 11.0, 10.57, 0.7, 9),
        "M8": (8.4, 8.62, 15.0, 14.57, 0.8, 10), "M10": (10.5, 10.77, 18.0, 17.57, 0.9, 12),
        "M12": (13.0, 13.27, 20.5, 19.98, 1.0, 12), "M14": (15.0, 15.27, 24.0, 23.48, 1.0, 14),
        "M16": (17.0, 17.27, 26.0, 25.48, 1.2, 14), "M20": (21.0, 21.33, 33.0, 32.38, 1.4, 16),
        "M24": (25.0, 25.33, 38.0, 37.38, 1.5, 16),
    },
}


def _spec_hex_nut(params: dict) -> PartSpec:
    standard, size = params["standard"], params["size"]
    d, s, m = _SPEC_HEX[standard][size]
    invariants = _nut_invariants() + (
        # Across corners is exactly 2s/sqrt(3) for a regular hexagon. A cylinder
        # of the same across-flats is 13.0 mm wide at M8 where the nut is 15.011.
        Invariant(("bounds", "X"), 2.0 * s / math.sqrt(3.0), _TOL),
    )
    return PartSpec(_dimensions(_nut_rows(d, s, m, _SRC[standard])), invariants)


def _spec_nyloc_nut(params: dict) -> PartSpec:
    standard, size = params["standard"], params["size"]
    d, s, h = _SPEC_NYLOC[standard][size]
    invariants = _nut_invariants() + (Invariant(("bounds", "X"), 2.0 * s / math.sqrt(3.0), _TOL),)
    return PartSpec(_dimensions(_nut_rows(d, s, h, _SRC[standard])), invariants)


def _spec_flange_nut(params: dict) -> PartSpec:
    size = params["size"]
    d, s, m, dc = _SPEC_FLANGE[size]
    if params.get("standard") == "DIN 6923" and size == "M10":
        s = 15.0
    url = _SRC["DIN 6923"]
    rows = (
        ("flange diameter", dc, _TOL, url, 1, ("bounds", "X")),
        ("width across flats", s, _TOL, url, 1, ("section_bounds", 0.9, "Y")),
        ("nut height", m, _TOL, url, 1, ("bounds", "Z")),
        ("thread nominal diameter", d, _TOL, url, 1, ("inner_diameter", 0.5)),
    )
    return PartSpec(_dimensions(rows), _nut_invariants())


def _spec_square_nut(params: dict) -> PartSpec:
    standard, size = params["standard"], params["size"]
    d, s, m = _SPEC_SQUARE[standard][size]
    url = _SRC[standard]
    rows = (
        ("width across X", s, _TOL, url, 1, ("section_bounds", 0.5, "X")),
        ("width across Y", s, _TOL, url, 1, ("section_bounds", 0.5, "Y")),
        ("nut height", m, _TOL, url, 1, ("bounds", "Z")),
        ("thread nominal diameter", d, _TOL, url, 1, ("inner_diameter", 0.5)),
    )
    invariants = _nut_invariants() + (
        # Mid-section area of a square with a central bore: s² - pi(d/2)². A
        # 13 mm cylinder with an 8 mm bore is 82.47 mm², the DIN 562 M8 nut 118.73.
        Invariant(("section_area", 0.5), s * s - math.pi * (d / 2.0) ** 2, 0.5),
    )
    return PartSpec(_dimensions(rows), invariants)


def _spec_cap_nut(params: dict) -> PartSpec:
    size = params["size"]
    d, s, h, m, dk = _SPEC_CAP[size]
    shoulder_section = (m + h - dk / 2.0) / (2.0 * h)
    depth = _CAP[size][-1]
    url = _SRC["DIN 1587"]
    rows = (
        ("width across flats", s, _TOL, url, 1, ("section_bounds", 0.2, "Y")),
        ("overall height", h, _TOL, url, 1, ("bounds", "Z")),
        ("nominal bore diameter", d, _TOL, url, 1, ("inner_diameter", depth / (2 * h))),
        ("head diameter", dk, _TOL, url, 1, ("section_bounds", shoulder_section, "X")),
    )
    invariants = (
        Invariant(("closed_solids",), 1),
        Invariant(("solid_count",), 1),
        Invariant(("inner_loops", (depth - 0.05) / h), 1),
        Invariant(("inner_loops", (depth + 0.05) / h), 0),
        Invariant(("inner_loops", 0.95), 0),
        # The dome is a sphere of radius dk/2 tangent to the shoulder, so the
        # section at 0.95 h is a small disc. A cylinder of the same envelope is
        # 132.73 mm² at M8; the dome is 27.69 mm².
        Invariant(("section_area", 0.95),
                  math.pi * max((dk / 2.0) ** 2 - (0.95 * h - (h - dk / 2.0)) ** 2, 0.0), 1.0),
    )
    return PartSpec(_dimensions(rows), invariants)


def _spec_flat_washer(params: dict) -> PartSpec:
    standard, size = params["standard"], params["size"]
    bore, outer, thick = _SPEC_FLAT[standard][size]
    url = _SRC[standard]
    rows = (
        ("bore diameter", bore, _TOL, url, 1, ("inner_diameter", 0.5)),
        ("outside diameter X", outer, _TOL, url, 1, ("bounds", "X")),
        ("outside diameter Y", outer, _TOL, url, 1, ("bounds", "Y")),
        ("thickness", thick, _TOL, url, 1, ("bounds", "Z")),
    )
    return PartSpec(_dimensions(rows), _washer_invariants())


def _spec_lock_washer(params: dict) -> PartSpec:
    standard, size = params["standard"], params["size"]
    if standard == "DIN 127 B":
        _d1, d2, _s, hmin, hmax = _SPEC_LOCK127[size]
        url = _SRC["DIN 127 B"]
        h = round((hmin + hmax) / 2.0, 3)
        rows = (
            ("outside diameter X", d2, _TOL, url, 1, ("bounds", "X")),
            ("outside diameter Y", d2, _TOL, url, 1, ("bounds", "Y")),
            ("free height", h, round((hmax - hmin) / 2.0 + 0.01, 3), url, 1, ("bounds", "Z")),
        )
        invariants = (
            Invariant(("closed_solids",), 1),
            Invariant(("solid_count",), 1),
            # The split ring's bore has no inner loop, but it is a real through hole:
            # counting and measuring it rejects a bounding box, hull or void-filled copy.
            Invariant(("bore_count", "Z"), 1),
            Invariant(("bore_diameter", "Z"), _d1, _TOL),
            # A split ring has no inner loop at mid-height; a closed ring has one.
            Invariant(("inner_loops", 0.5), 0),
        )
        return PartSpec(_dimensions(rows), invariants)
    d1min, _, d2max, _, thick, _ = _SPEC_SERRATED[standard][size]
    url = _SRC[standard]
    rows = (
        ("minimum clear bore", d1min, _TOL, url, 1, ("inner_clear_diameter", 0.5)),
        ("outside diameter X", d2max, _TOL, url, 1, ("bounds", "X")),
        ("outside diameter Y", d2max, _TOL, url, 1, ("bounds", "Y")),
        ("approximate profile height", 3 * thick, 0.3 * thick,
         "https://tvsat.com.pl/PDF/B/bn_675_bossard.pdf", 1, ("bounds", "Z")),
    )
    return PartSpec(_dimensions(rows), _washer_invariants((0.5,)))


SPEC_TABLES: dict[str, Any] = {
    "hex_nut_metric": _spec_hex_nut,
    "nyloc_nut_metric": _spec_nyloc_nut,
    "flange_nut_metric": _spec_flange_nut,
    "square_nut_metric": _spec_square_nut,
    "cap_nut_metric": _spec_cap_nut,
    "flat_washer_metric": _spec_flat_washer,
    "lock_washer_metric": _spec_lock_washer,
}
